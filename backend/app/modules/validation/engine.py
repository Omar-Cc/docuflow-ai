"""Validation orchestrator combining effective data, DF-01/DF-02 engines, and persistence (IMP-017).

Reused identically by:
- AI publication (`EN_PROCESAMIENTO_IA -> EN_EVALUACION`, `input_seq = 1`).
- Human extraction correction (`PATCH /api/v1/extractions/{id}`, `input_seq += 1`).
- Human decision verification (`POST /api/v1/expedients/{id}/review`, re-evaluating D06
  validity at exact `America/Lima` decision date before allowing `APPROVE`).
"""

from __future__ import annotations

import copy
import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    DocumentType,
    ProcedureCode,
    ValidationOutcome,
    ValidationSeverity,
)
from app.core.time import LIMA_TIMEZONE_NAME, format_utc_iso, to_local_date, utc_now
from app.db.models import (
    Document,
    DocumentRevision,
    Expedient,
    ExtractionCorrection,
    ExtractionResult,
    ProcessingJob,
    RevisionDocument,
    ValidationResult,
    ValidationRun,
)
from app.modules.validation.json_pointer import set_pointer_value_immutable
from app.modules.validation.rules_df01 import EvaluatedFinding, evaluate_df01_rules
from app.modules.validation.rules_df02 import evaluate_df02_rules

RULES_VERSION = "rules.v1.0.0"


@dataclass(frozen=True)
class EffectiveExtractionBundle:
    """Immutable original data + effective corrected data + metadata for one extraction."""

    extraction: ExtractionResult
    document: Document
    doc_type: DocumentType
    original_data: dict[str, Any]
    effective_data: dict[str, Any]
    field_evidence: dict[str, Any]
    unknown_fields: list[dict[str, Any]]


@dataclass(frozen=True)
class ValidationRunBundle:
    """Persisted `ValidationRun` and its ordered `ValidationResult` rows."""

    run: ValidationRun
    results: list[ValidationResult]
    findings: list[EvaluatedFinding]


def load_effective_extractions(
    session: Session,
    *,
    revision_id: str,
    up_to_input_seq: int | None = None,
) -> list[EffectiveExtractionBundle]:
    """Load published extractions for `revision_id` and apply corrections up to sequence."""
    job = session.scalar(select(ProcessingJob).where(ProcessingJob.revision_id == revision_id))
    if job is None:
        return []
    target_attempt_id = job.published_attempt_id or job.active_attempt_id
    if target_attempt_id is None:
        return []

    stmt = (
        select(ExtractionResult, Document)
        .join(Document, Document.id == ExtractionResult.document_id)
        .where(
            ExtractionResult.revision_id == revision_id,
            ExtractionResult.attempt_id == target_attempt_id,
        )
        .order_by(ExtractionResult.created_at.desc(), ExtractionResult.id.desc())
    )
    rows = session.execute(stmt).all()
    if not rows:
        return []

    corr_stmt = (
        select(ExtractionCorrection)
        .where(ExtractionCorrection.revision_id == revision_id)
        .order_by(ExtractionCorrection.input_seq.asc(), ExtractionCorrection.created_at.asc())
    )
    if up_to_input_seq is not None:
        corr_stmt = corr_stmt.where(ExtractionCorrection.input_seq <= up_to_input_seq)
    corrections_by_extraction: dict[str, list[ExtractionCorrection]] = {}
    for corr in session.scalars(corr_stmt).all():
        corrections_by_extraction.setdefault(corr.extraction_id, []).append(corr)

    bundles: list[EffectiveExtractionBundle] = []
    for extraction, doc in rows:
        envelope = json.loads(extraction.original_data)
        original_data = copy.deepcopy(envelope["data"])
        effective_data = copy.deepcopy(original_data)
        for corr in corrections_by_extraction.get(extraction.id, ()):
            parsed_new_val = json.loads(corr.new_value)
            effective_data, _ = set_pointer_value_immutable(
                effective_data,
                corr.field_pointer,
                parsed_new_val,
            )
        bundles.append(
            EffectiveExtractionBundle(
                extraction=extraction,
                document=doc,
                doc_type=DocumentType(doc.doc_type),
                original_data=original_data,
                effective_data=effective_data,
                field_evidence=envelope.get("fieldEvidence", {}),
                unknown_fields=envelope.get("unknownFields", []),
            )
        )
    return bundles


def run_validation_for_revision(
    session: Session,
    *,
    expedient: Expedient,
    revision: DocumentRevision,
    input_seq: int,
    evaluated_at_dt: datetime | None = None,
    classification_discrepancies: list[EvaluatedFinding] | None = None,
) -> ValidationRunBundle:
    """Execute DF-01/DF-02 deterministic rules and persist run + result rows."""
    now_dt = utc_now() if evaluated_at_dt is None else evaluated_at_dt
    evaluated_iso = format_utc_iso(now_dt)

    # Load revision documents map
    rev_doc_rows = session.execute(
        select(RevisionDocument, Document)
        .join(Document, Document.id == RevisionDocument.document_id)
        .where(RevisionDocument.revision_id == revision.id)
    ).all()
    revision_documents: dict[DocumentType, Document] = {
        DocumentType(rev_doc.doc_type): doc for rev_doc, doc in rev_doc_rows
    }

    bundles = load_effective_extractions(
        session,
        revision_id=revision.id,
        up_to_input_seq=input_seq,
    )
    effective_by_type: dict[DocumentType, dict[str, Any]] = {
        b.doc_type: b.effective_data for b in bundles
    }

    proc_code = ProcedureCode(expedient.procedure_code)
    if proc_code == ProcedureCode.DF_01:
        sub_dt = datetime.fromisoformat(revision.submitted_at.replace("Z", "+00:00"))
        submission_local_date = to_local_date(sub_dt, LIMA_TIMEZONE_NAME)
        df01_out = evaluate_df01_rules(
            session,
            expedient_id=expedient.id,
            submission_local_date=submission_local_date,
            revision_documents=revision_documents,
            effective_by_type=effective_by_type,
        )
        findings = list(df01_out.findings)
        req_minor = df01_out.requested_amount_minor
        doc_total_minor = df01_out.document_total_minor
        paid_minor = df01_out.paid_amount_minor
    else:
        reference_local_date = to_local_date(now_dt, LIMA_TIMEZONE_NAME)
        df02_out = evaluate_df02_rules(
            reference_local_date=reference_local_date,
            revision_documents=revision_documents,
            effective_by_type=effective_by_type,
        )
        findings = list(df02_out.findings)
        req_minor = df02_out.requested_amount_minor
        doc_total_minor = df02_out.document_total_minor
        paid_minor = df02_out.paid_amount_minor

    if classification_discrepancies:
        findings.extend(classification_discrepancies)

    run = ValidationRun(
        id=str(uuid.uuid4()),
        revision_id=revision.id,
        input_seq=input_seq,
        evaluated_at=evaluated_iso,
        rules_version=RULES_VERSION,
        requested_amount_minor=req_minor,
        document_total_minor=doc_total_minor,
        paid_amount_minor=paid_minor,
    )
    session.add(run)
    session.flush()

    persisted_results: list[ValidationResult] = []
    for item in findings:
        evidence_payload = {
            "message": item.message,
            "details": item.evidence,
        }
        row = ValidationResult(
            run_id=run.id,
            rule_id=item.rule_id,
            subject_key=item.subject_key,
            outcome=item.outcome.value,
            severity=item.severity.value,
            evidence=json.dumps(
                evidence_payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ),
        )
        session.add(row)
        persisted_results.append(row)
    session.flush()

    return ValidationRunBundle(run=run, results=persisted_results, findings=findings)


def has_blocking_findings(results: list[ValidationResult]) -> bool:
    """Return True if any mandatory blocking/pending rule blocks approval (RN-011).

    Per business-rules.md:
    - WARN (e.g. RN-R06) and INFO NEVER block approval on their own.
    - BLOCK, PEND, or ERR with outcome FAIL or PENDING strictly block approval.
    """
    blocking_severities = {
        ValidationSeverity.BLOCK.value,
        ValidationSeverity.PEND.value,
        ValidationSeverity.ERR.value,
    }
    blocking_outcomes = {
        ValidationOutcome.FAIL.value,
        ValidationOutcome.PENDING.value,
    }
    return any(
        row.severity in blocking_severities and row.outcome in blocking_outcomes for row in results
    )


def has_warn_findings(results: list[ValidationResult]) -> bool:
    """Return True if any active WARN finding (e.g. RN-R06 FAIL) requires human alert ack."""
    return any(
        row.severity == ValidationSeverity.WARN.value
        and row.outcome == ValidationOutcome.FAIL.value
        for row in results
    )
