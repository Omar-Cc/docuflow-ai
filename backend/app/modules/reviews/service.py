"""Human extraction correction and administrative review decision service (IMP-019).

Contractual guarantees (D02, D06, RN-010..RN-015, RN-020, A04, A05):
- `PATCH /api/v1/extractions/{id}`: append-only `extraction_corrections`, preserves
  immutable `extraction_results.original_data`, validates effective payload against the
  frozen DOC schema, increments `effective_input_seq` + `expedients.version` via CAS,
  and synchronously re-runs deterministic validations.
- `POST /api/v1/expedients/{id}/review`:
  * Strictly human authorized reviewer (assigned EVALUADOR or assigned ADMINISTRADOR).
  * Re-validates D06 rules at exact America/Lima decision time.
  * `APPROVE`: blocked if any mandatory BLOCK/PEND/ERR rule is FAIL or PENDING (`RN-011`)
    or if active `RN-R06` WARN lacks `duplicateReview.note`. Atomically persists `Review`,
    `AutomationJob` (`PENDING` + minimal `RpaSnapshot`), two consecutive `WorkflowEvent`s
    (`ReviewDecided` at `v+1`, `RpaTaskQueued` at `v+2`), and RN-020 audit rows.
  * `OBSERVE` / `REJECT`: requires non-blank reason (`RN-013`), atomically persists
    `Review`, `WorkflowEvent`, durable `WF-01` / `WF-02` notification + outbox, and audit.
"""

from __future__ import annotations

import copy
import json
import uuid
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select

from app.audit.service import record_audit_event
from app.core.constants import (
    CURRENCY_PEN,
    AuditActorKind,
    AutomationJobStatus,
    DocumentType,
    NotificationWorkflow,
    PublicState,
    ReviewDecision,
    WorkflowEventType,
)
from app.core.errors import (
    ConflictError,
    NotFoundError,
    StaleVersionError,
    ValidationDomainError,
)
from app.core.etag import assert_matching_version, format_etag, parse_if_match
from app.core.idempotency import (
    compute_request_hash,
    parse_idempotency_key,
    record_idempotency,
    resolve_idempotency,
)
from app.core.logging import get_correlation_id
from app.core.metrics import BackendMetricHooks
from app.core.time import format_utc_iso, utc_now
from app.db.models import (
    AutomationJob,
    Document,
    DocumentRevision,
    ExtractionCorrection,
    ExtractionResult,
    Review,
    WorkflowEvent,
)
from app.db.session import DatabaseManager
from app.modules.ai.contracts import DATA_MODEL_BY_DOC_TYPE
from app.modules.ai.repository import AiProcessingRepository
from app.modules.documents.repository import DocumentRepository
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.dependencies import authorize_expedient_or_raise
from app.modules.identity.policies import ExpedientAction
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.notifications.outbox import (
    NotificationOutboxDispatcher,
    enqueue_notification_in_tx,
)
from app.modules.reviews.schemas import (
    CorrectionRequest,
    CorrectionResultResponse,
    ReviewRequest,
    ReviewResultResponse,
)
from app.modules.validation.engine import (
    has_blocking_findings,
    has_warn_findings,
    run_validation_for_revision,
)
from app.modules.validation.json_pointer import set_pointer_value_immutable


def _correction_op_key(extraction_id: str) -> str:
    return f"PATCH:/api/v1/extractions/{extraction_id}"


def _review_op_key(expedient_id: str) -> str:
    return f"POST:/api/v1/expedients/{expedient_id}/review"


class ReviewService:
    """Orchestrates human corrections and final administrative review decisions."""

    def __init__(
        self,
        *,
        db_manager: DatabaseManager,
        outbox_dispatcher: NotificationOutboxDispatcher,
        metrics: BackendMetricHooks | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.outbox_dispatcher = outbox_dispatcher
        self.metrics = metrics

    def correct_extraction(
        self,
        *,
        actor: AuthenticatedHuman,
        extraction_id: uuid.UUID,
        payload: CorrectionRequest,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        request_path: str,
        correlation_id: str | None = None,
    ) -> tuple[CorrectionResultResponse, int, str]:
        """Append human corrections to an extraction, bump inputSeq, and revalidate (RN-010)."""
        extraction_id_str = str(extraction_id)
        revision_id_str = str(payload.revisionId)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            ext_check = session.get(ExtractionResult, extraction_id_str)
            rev_check = (
                session.get(DocumentRevision, ext_check.revision_id)
                if ext_check is not None
                else None
            )
            exp_check = (
                ExpedientRepository.get_by_id(session, rev_check.expedient_id)
                if rev_check is not None
                else None
            )

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=exp_check,
            action=ExpedientAction.REVIEW_OR_DECIDE,
            request_path=request_path,
            requested_resource_id=extraction_id_str,
        )
        assert ext_check is not None and exp_check is not None

        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _correction_op_key(extraction_id_str)
        request_hash = compute_request_hash(
            {
                "extractionId": extraction_id_str,
                "expectedVersion": expected_version,
                "revisionId": revision_id_str,
                "changes": [{"field": c.field, "value": c.value} for c in payload.changes],
                "reason": payload.reason,
            }
        )

        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            extraction = session.get(ExtractionResult, extraction_id_str)
            if extraction is None:
                raise NotFoundError()
            revision = session.get(DocumentRevision, extraction.revision_id)
            if revision is None:
                raise NotFoundError()
            expedient = ExpedientRepository.get_by_id(session, revision.expedient_id)
            if expedient is None or expedient.assignee_id != actor.id:
                raise NotFoundError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = CorrectionResultResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            if (
                expedient.state != PublicState.EN_EVALUACION.value
                or expedient.current_revision_no != revision.revision_no
                or extraction.revision_id != revision_id_str
            ):
                raise ConflictError()

            job = AiProcessingRepository.get_job_by_revision(session, revision.id)
            if job is None or job.published_attempt_id != extraction.attempt_id:
                raise ConflictError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=expedient.version,
            )

            doc = session.get(Document, extraction.document_id)
            if doc is None:
                raise NotFoundError()
            doc_type = DocumentType(doc.doc_type)

            # Build current effective data without mutating immutable original_data
            envelope = json.loads(extraction.original_data)
            effective_data: dict[str, Any] = copy.deepcopy(envelope["data"])
            existing_corrs = list(
                session.scalars(
                    select(ExtractionCorrection)
                    .where(
                        ExtractionCorrection.revision_id == revision.id,
                        ExtractionCorrection.extraction_id == extraction.id,
                    )
                    .order_by(
                        ExtractionCorrection.input_seq.asc(),
                        ExtractionCorrection.created_at.asc(),
                    )
                ).all()
            )
            for corr in existing_corrs:
                effective_data, _ = set_pointer_value_immutable(
                    effective_data,
                    corr.field_pointer,
                    json.loads(corr.new_value),
                )

            applied_changes: list[tuple[str, Any, Any]] = []
            for ch in payload.changes:
                try:
                    effective_data, prev_val = set_pointer_value_immutable(
                        effective_data,
                        ch.field,
                        ch.value,
                    )
                except (KeyError, IndexError, ValueError) as exc:
                    raise ValidationDomainError(
                        message="Invariante o campo inválido",
                        field=ch.field,
                        field_code="INVALID_FIELD_POINTER",
                    ) from exc
                applied_changes.append((ch.field, prev_val, ch.value))

            # Validate full corrected data against frozen DOC Pydantic schema (strict)
            data_model_cls = DATA_MODEL_BY_DOC_TYPE[doc_type]
            try:
                data_model_cls.model_validate(effective_data)
            except ValidationError as exc:
                first_err = exc.errors()[0] if exc.errors() else {}
                err_field = ".".join(str(p) for p in first_err.get("loc", ())) or "changes"
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field=err_field,
                    field_code="INVALID_CORRECTION_VALUE",
                ) from exc

            new_input_seq = max(1, expedient.effective_input_seq) + 1
            for field_ptr, prev_val, new_val in applied_changes:
                session.add(
                    ExtractionCorrection(
                        id=str(uuid.uuid4()),
                        extraction_id=extraction.id,
                        revision_id=revision.id,
                        input_seq=new_input_seq,
                        field_pointer=field_ptr,
                        previous_value=json.dumps(
                            prev_val,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        new_value=json.dumps(
                            new_val,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        reason=payload.reason,
                        actor_id=actor.id,
                        created_at=now_iso,
                    )
                )
            session.flush()

            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=expected_version,
                updated_at=now_iso,
                extra_values={"effective_input_seq": new_input_seq},
            )
            if not bumped:
                raise StaleVersionError()
            new_version = expected_version + 1

            # Synchronously re-run deterministic validations (raises MONETARY_OVERFLOW on overflow)
            val_bundle = run_validation_for_revision(
                session,
                expedient=expedient,
                revision=revision,
                input_seq=new_input_seq,
                evaluated_at_dt=now_dt,
            )

            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=actor.id,
                action="EXTRACTION_CORRECTED",
                outcome="SUCCESS",
                expedient_id=expedient.id,
                subject_id=extraction.id,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
                details={
                    "revisionId": revision.id,
                    "inputSeq": new_input_seq,
                    "validationRunId": val_bundle.run.id,
                    "fields": [c[0] for c in applied_changes],
                    "reason": payload.reason,
                },
            )

            response = CorrectionResultResponse(
                extractionId=extraction.id,
                revisionId=revision.id,
                inputSeq=new_input_seq,
                version=new_version,
            )
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=200,
                resource_id=extraction.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        return response, 200, format_etag(response.version)

    def decide_expedient(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        payload: ReviewRequest,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        request_path: str,
        correlation_id: str | None = None,
    ) -> tuple[ReviewResultResponse, int, str]:
        """Record final human review decision (APPROVE / OBSERVE / REJECT) atomically."""
        expedient_id_str = str(expedient_id)
        revision_id_str = str(payload.revisionId)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            exp_check = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=exp_check,
            action=ExpedientAction.REVIEW_OR_DECIDE,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )

        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _review_op_key(expedient_id_str)
        request_hash = compute_request_hash(
            {
                "expedientId": expedient_id_str,
                "expectedVersion": expected_version,
                "revisionId": revision_id_str,
                "inputSeq": payload.inputSeq,
                "decision": payload.decision.value,
                "reason": payload.reason,
                "duplicateReview": (
                    payload.duplicateReview.model_dump(mode="json")
                    if payload.duplicateReview
                    else None
                ),
            }
        )

        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        enqueued_notification = False

        with self.db_manager.transaction_scope() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)
            if expedient is None or expedient.assignee_id != actor.id:
                raise NotFoundError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = ReviewResultResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            if (
                expedient.state != PublicState.EN_EVALUACION.value
                or expedient.current_revision_no is None
            ):
                raise ConflictError()

            revision = DocumentRepository.get_current_revision(
                session,
                expedient_id=expedient.id,
                current_revision_no=expedient.current_revision_no,
            )
            if revision is None or revision.id != revision_id_str:
                raise ConflictError()

            if payload.inputSeq != expedient.effective_input_seq:
                raise ConflictError()

            existing_review = session.scalar(
                select(Review).where(Review.revision_id == revision.id)
            )
            if existing_review is not None:
                raise ConflictError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=expedient.version,
            )

            # Re-evaluate deterministic rules at exact decision date (America/Lima, D06)
            val_bundle = run_validation_for_revision(
                session,
                expedient=expedient,
                revision=revision,
                input_seq=expedient.effective_input_seq,
                evaluated_at_dt=now_dt,
            )

            review_id = str(uuid.uuid4())

            if payload.decision == ReviewDecision.APPROVE:
                if has_blocking_findings(val_bundle.results):
                    raise ValidationDomainError(
                        message=(
                            "No se puede aprobar: existen requisitos obligatorios "
                            "no conformes o pendientes (RN-011)."
                        ),
                        field="decision",
                        field_code="BLOCKING_VALIDATION_FAILED",
                    )

                if has_warn_findings(val_bundle.results) and payload.duplicateReview is None:
                    raise ValidationDomainError(
                        message=(
                            "Alerta de duplicidad RN-R06 activa: debe registrar "
                            "duplicateReview con revisión humana documentada."
                        ),
                        field="duplicateReview",
                        field_code="DUPLICATE_REVIEW_REQUIRED",
                    )

                # Atomic 2-step: EN_EVALUACION -> APROBADO (v+1) -> PENDIENTE_REGISTRO (v+2)
                v_approved = expected_version + 1
                v_pending = expected_version + 2
                rpa_job_id = str(uuid.uuid4())

                review_reason = (
                    payload.duplicateReview.note
                    if payload.duplicateReview is not None
                    else payload.reason
                )
                review = Review(
                    id=review_id,
                    revision_id=revision.id,
                    expedient_id=expedient.id,
                    validation_run_id=val_bundle.run.id,
                    decision=ReviewDecision.APPROVE.value,
                    reason=review_reason,
                    reviewer_id=actor.id,
                    decided_at=now_iso,
                )
                session.add(review)
                session.flush()

                snapshot: dict[str, Any] = {
                    "jobId": rpa_job_id,
                    "reviewId": review_id,
                    "revisionId": revision.id,
                    "expedientCode": expedient.code,
                    "procedureCode": expedient.procedure_code,
                    "approvedAt": now_iso,
                    "currency": CURRENCY_PEN,
                }
                if (
                    val_bundle.run.document_total_minor is not None
                    and val_bundle.run.document_total_minor >= 0
                ):
                    snapshot["approvedAmountMinor"] = val_bundle.run.document_total_minor

                rpa_job = AutomationJob(
                    id=rpa_job_id,
                    review_id=review_id,
                    expedient_id=expedient.id,
                    revision_id=revision.id,
                    review_decision=ReviewDecision.APPROVE.value,
                    status=AutomationJobStatus.PENDING.value,
                    active_attempt_id=None,
                    external_code=None,
                    payload_snapshot=json.dumps(
                        snapshot,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    created_at=now_iso,
                    version=1,
                )
                session.add(rpa_job)
                session.flush()

                # CAS directly to version + 2 (state = PENDIENTE_REGISTRO)
                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=expected_version,
                    updated_at=now_iso,
                    extra_values={
                        "state": PublicState.PENDIENTE_REGISTRO.value,
                        "version": v_pending,
                    },
                )
                if not bumped:
                    raise StaleVersionError()

                ev_approved_payload = {
                    "reviewId": review_id,
                    "decision": ReviewDecision.APPROVE.value,
                    "state": PublicState.APROBADO.value,
                    "actorKind": "HUMAN",
                    "fromState": PublicState.EN_EVALUACION.value,
                    "toState": PublicState.APROBADO.value,
                }
                ExpedientRepository.add_workflow_event(
                    session,
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=expedient.id,
                        revision_id=revision.id,
                        event_type=WorkflowEventType.REVIEW_DECIDED.value,
                        schema_version=1,
                        aggregate_version=v_approved,
                        correlation_id=resolved_corr,
                        payload=json.dumps(
                            ev_approved_payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        occurred_at=now_iso,
                    ),
                )

                ev_rpa_payload = {
                    "jobId": rpa_job_id,
                    "reviewId": review_id,
                    "state": PublicState.PENDIENTE_REGISTRO.value,
                    "actorKind": "SYSTEM",
                    "fromState": PublicState.APROBADO.value,
                    "toState": PublicState.PENDIENTE_REGISTRO.value,
                }
                ExpedientRepository.add_workflow_event(
                    session,
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=expedient.id,
                        revision_id=revision.id,
                        event_type=WorkflowEventType.RPA_TASK_QUEUED.value,
                        schema_version=1,
                        aggregate_version=v_pending,
                        correlation_id=resolved_corr,
                        payload=json.dumps(
                            ev_rpa_payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        occurred_at=now_iso,
                    ),
                )

                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.HUMAN,
                    actor_user_id=actor.id,
                    action="REVIEW_APPROVED",
                    outcome="SUCCESS",
                    expedient_id=expedient.id,
                    subject_id=review_id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={
                        "revisionId": revision.id,
                        "validationRunId": val_bundle.run.id,
                        "inputSeq": expedient.effective_input_seq,
                        "duplicateReviewRecorded": payload.duplicateReview is not None,
                    },
                )
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal="internal-review-service",
                    action="RPA_TASK_QUEUED",
                    outcome="SUCCESS",
                    expedient_id=expedient.id,
                    subject_id=rpa_job_id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={"reviewId": review_id, "revisionId": revision.id},
                )

                response = ReviewResultResponse(
                    reviewId=review_id,
                    expedientId=expedient.id,
                    revisionId=revision.id,
                    state="PENDIENTE_REGISTRO",
                    version=v_pending,
                    rpaJobId=rpa_job_id,
                )
            else:
                # OBSERVE or REJECT
                assert payload.reason is not None and payload.reason.strip()
                target_state = (
                    PublicState.OBSERVADO
                    if payload.decision == ReviewDecision.OBSERVE
                    else PublicState.RECHAZADO
                )
                workflow = (
                    NotificationWorkflow.WF_01
                    if payload.decision == ReviewDecision.OBSERVE
                    else NotificationWorkflow.WF_02
                )
                new_version = expected_version + 1

                review = Review(
                    id=review_id,
                    revision_id=revision.id,
                    expedient_id=expedient.id,
                    validation_run_id=val_bundle.run.id,
                    decision=payload.decision.value,
                    reason=payload.reason,
                    reviewer_id=actor.id,
                    decided_at=now_iso,
                )
                session.add(review)
                session.flush()

                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=expected_version,
                    updated_at=now_iso,
                    extra_values={"state": target_state.value},
                )
                if not bumped:
                    raise StaleVersionError()

                ev_payload = {
                    "reviewId": review_id,
                    "decision": payload.decision.value,
                    "state": target_state.value,
                    "reason": payload.reason,
                    "actorKind": "HUMAN",
                    "fromState": PublicState.EN_EVALUACION.value,
                    "toState": target_state.value,
                }
                wf_event = ExpedientRepository.add_workflow_event(
                    session,
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=expedient.id,
                        revision_id=revision.id,
                        event_type=WorkflowEventType.REVIEW_DECIDED.value,
                        schema_version=1,
                        aggregate_version=new_version,
                        correlation_id=resolved_corr,
                        payload=json.dumps(
                            ev_payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        occurred_at=now_iso,
                    ),
                )

                enqueue_notification_in_tx(
                    session,
                    event=wf_event,
                    expedient=expedient,
                    workflow=workflow,
                    occurred_at=now_iso,
                )
                enqueued_notification = True

                action_name = (
                    "REVIEW_OBSERVED"
                    if payload.decision == ReviewDecision.OBSERVE
                    else "REVIEW_REJECTED"
                )
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.HUMAN,
                    actor_user_id=actor.id,
                    action=action_name,
                    outcome="SUCCESS",
                    expedient_id=expedient.id,
                    subject_id=review_id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={
                        "revisionId": revision.id,
                        "validationRunId": val_bundle.run.id,
                        "inputSeq": expedient.effective_input_seq,
                        "workflow": workflow.value,
                    },
                )

                response = ReviewResultResponse(
                    reviewId=review_id,
                    expedientId=expedient.id,
                    revisionId=revision.id,
                    state=target_state.value,  # type: ignore[arg-type]
                    version=new_version,
                    rpaJobId=None,
                )

            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=200,
                resource_id=review_id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        if enqueued_notification:
            self.outbox_dispatcher.notify()

        return response, 200, format_etag(response.version)
