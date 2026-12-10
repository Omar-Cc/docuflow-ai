"""Deterministic business rules engine for DF-01 Reembolsos (RN-R01 .. RN-R08, IMP-015).

Strictly implements docs/domain/business-rules.md and ADR D06 / A06:
- RN-R01: Completitud documental (DOC-R01, DOC-R02, DOC-R03).
- RN-R02: Monto solicitado vs total comprobante (PEN, |diff| <= 1 céntimo).
- RN-R03: Importe pago vs total comprobante (PEN, |diff| <= 1 céntimo).
- RN-R04: Coherencia cronológica (ninguna fecha posterior a la presentación local America/Lima).
- RN-R05: Positividad estricta (> 0, sin tolerancia) de todos los importes obligatorios.
- RN-R06: Detección de duplicidad (WARN, nunca BLOCK) por hash SHA-256, clave comercial
  completa normalizada o indicio incompleto en otros expedientes != BORRADOR.
- RN-R07: Identidad legible del emisor en DOC-R02.
- RN-R08: Formato de RUC (exactamente 11 dígitos, solo formato, sin consulta SUNAT).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    CURRENCY_PEN,
    MONETARY_TOLERANCE_MINOR,
    DocumentType,
    PublicState,
    ValidationOutcome,
    ValidationSeverity,
)
from app.core.monetary import format_minor_units, quantize_to_minor_units
from app.db.models import Document, DocumentRevision, Expedient, ExtractionResult, RevisionDocument
from app.modules.ai.contracts import compute_commercial_key

RUC_FORMAT_PATTERN = re.compile(r"^\d{11}$")

_DF01_REQUIRED_SLOTS: tuple[DocumentType, ...] = (
    DocumentType.DOC_R01,
    DocumentType.DOC_R02,
    DocumentType.DOC_R03,
)

_STATE_GROUP_MAP: dict[str, str] = {
    PublicState.PRESENTADO.value: "PENDIENTE",
    PublicState.EN_PROCESAMIENTO_IA.value: "PENDIENTE",
    PublicState.EN_EVALUACION.value: "PENDIENTE",
    PublicState.OBSERVADO.value: "PENDIENTE",
    PublicState.RECHAZADO.value: "RECHAZADO",
    PublicState.APROBADO.value: "APROBADO",
    PublicState.PENDIENTE_REGISTRO.value: "APROBADO",
    PublicState.REGISTRO_EN_PROCESO.value: "APROBADO",
    PublicState.ERROR_RPA.value: "APROBADO",
    PublicState.REGISTRADO.value: "REGISTRADO",
}


@dataclass(frozen=True)
class EvaluatedFinding:
    """Deterministic validation finding persisted into `validation_results`."""

    rule_id: str
    subject_key: str
    outcome: ValidationOutcome
    severity: ValidationSeverity
    message: str
    evidence: dict[str, Any]


@dataclass(frozen=True)
class Df01EvaluationOutput:
    """All DF-01 findings plus exact minor-unit summary columns for `validation_runs`."""

    findings: list[EvaluatedFinding]
    requested_amount_minor: int | None
    document_total_minor: int | None
    paid_amount_minor: int | None


def _norm_upper(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip()).upper()
    return cleaned if cleaned else None


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _try_quantize(raw: Any, *, field: str) -> int | None:
    if raw is None:
        return None
    return quantize_to_minor_units(raw, field=field)


def _evaluate_rn_r06_duplicates(
    session: Session,
    *,
    expedient_id: str,
    revision_documents: dict[DocumentType, Document],
    effective_by_type: dict[DocumentType, dict[str, Any]],
) -> EvaluatedFinding:
    """Evaluate RN-R06 across other non-BORRADOR expedients (WARN only, privacy-safe)."""
    doc_r02 = revision_documents.get(DocumentType.DOC_R02)
    r02_data = effective_by_type.get(DocumentType.DOC_R02)

    if doc_r02 is None or r02_data is None:
        return EvaluatedFinding(
            rule_id="RN-R06",
            subject_key="DOC-R02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.WARN,
            message="Verificación de duplicidad pendiente: falta comprobante DOC-R02 extraído.",
            evidence={"matchType": "NONE", "reason": "DOC_R02_ABSENT"},
        )

    # 1. Exact file hash match across any submitted document of OTHER non-BORRADOR expedients
    revision_hashes = {doc.sha256 for doc in revision_documents.values()}
    hash_stmt = (
        select(Expedient.id, Expedient.state, Document.doc_type)
        .join(Document, Document.expedient_id == Expedient.id)
        .join(RevisionDocument, RevisionDocument.document_id == Document.id)
        .where(
            Expedient.id != expedient_id,
            Expedient.state != PublicState.BORRADOR.value,
            Document.sha256.in_(revision_hashes),
        )
    )
    hash_matches: dict[str, str] = {}
    for other_exp_id, other_state, _other_doc_type in session.execute(hash_stmt).all():
        hash_matches[other_exp_id] = other_state

    # 2. Complete commercial key match & incomplete hint match across other non-BORRADOR expedients
    commercial_key = compute_commercial_key(DocumentType.DOC_R02, r02_data)
    cur_ruc = _norm_upper(r02_data.get("issuerRuc"))
    cur_number = _norm_upper(r02_data.get("number"))
    cur_series = _norm_upper(r02_data.get("series"))

    commercial_matches: dict[str, str] = {}
    hint_matches: dict[str, str] = {}

    if commercial_key is not None:
        ck_stmt = (
            select(Expedient.id, Expedient.state)
            .join(DocumentRevision, DocumentRevision.expedient_id == Expedient.id)
            .join(ExtractionResult, ExtractionResult.revision_id == DocumentRevision.id)
            .where(
                Expedient.id != expedient_id,
                Expedient.state != PublicState.BORRADOR.value,
                ExtractionResult.commercial_key == commercial_key,
            )
        )
        for other_exp_id, other_state in session.execute(ck_stmt).all():
            commercial_matches[other_exp_id] = other_state
    elif cur_ruc and cur_number:
        # Incomplete key hint: compare against other DOC-R02 extractions without claiming match
        other_extractions_stmt = (
            select(Expedient.id, Expedient.state, ExtractionResult.original_data)
            .join(DocumentRevision, DocumentRevision.expedient_id == Expedient.id)
            .join(ExtractionResult, ExtractionResult.revision_id == DocumentRevision.id)
            .join(Document, Document.id == ExtractionResult.document_id)
            .where(
                Expedient.id != expedient_id,
                Expedient.state != PublicState.BORRADOR.value,
                Document.doc_type == DocumentType.DOC_R02.value,
            )
        )
        for other_exp_id, other_state, raw_orig in session.execute(other_extractions_stmt).all():
            try:
                parsed = json.loads(raw_orig)
                odata = parsed.get("data", {}) if isinstance(parsed, dict) else {}
            except (ValueError, TypeError, json.JSONDecodeError):
                odata = {}
            other_ruc = _norm_upper(odata.get("issuerRuc"))
            other_number = _norm_upper(odata.get("number"))
            other_series = _norm_upper(odata.get("series"))
            if other_ruc == cur_ruc and other_number == cur_number:
                if cur_series is None or other_series is None or cur_series == other_series:
                    hint_matches[other_exp_id] = other_state

    def _group_counts(matches: dict[str, str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for st in matches.values():
            grp = _STATE_GROUP_MAP.get(st, "PENDIENTE")
            counts[grp] = counts.get(grp, 0) + 1
        return counts

    if hash_matches or commercial_matches:
        match_types: list[str] = []
        combined: dict[str, str] = {}
        if hash_matches:
            match_types.append("HASH_IDENTICO")
            combined.update(hash_matches)
        if commercial_matches:
            match_types.append("CLAVE_COMERCIAL_COMPLETA")
            combined.update(commercial_matches)
        groups = _group_counts(combined)
        states_summary = ", ".join(f"{k}: {v}" for k, v in sorted(groups.items()))
        return EvaluatedFinding(
            rule_id="RN-R06",
            subject_key="DOC-R02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.WARN,
            message=(
                f"Alerta de posible duplicidad ({' + '.join(match_types)}). "
                f"Coincidencias en otros expedientes ({states_summary}). Requiere revisión humana."
            ),
            evidence={
                "matchTypes": match_types,
                "matchedExpedientCount": len(combined),
                "stateGroups": groups,
                "originalStates": sorted(set(combined.values())),
            },
        )

    if hint_matches:
        groups = _group_counts(hint_matches)
        states_summary = ", ".join(f"{k}: {v}" for k, v in sorted(groups.items()))
        return EvaluatedFinding(
            rule_id="RN-R06",
            subject_key="DOC-R02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.WARN,
            message=(
                f"Indicio incompleto de posible duplicidad (clave comercial incompleta; "
                f"estados relacionados: {states_summary}). Requiere verificación humana."
            ),
            evidence={
                "matchTypes": ["INDICIO_INCOMPLETO"],
                "matchedExpedientCount": len(hint_matches),
                "stateGroups": groups,
                "originalStates": sorted(set(hint_matches.values())),
            },
        )

    return EvaluatedFinding(
        rule_id="RN-R06",
        subject_key="DOC-R02",
        outcome=ValidationOutcome.PASS,
        severity=ValidationSeverity.WARN,
        message="Sin coincidencias de duplicidad detectadas en otros expedientes presentados.",
        evidence={
            "matchTypes": [],
            "commercialKeyComplete": commercial_key is not None,
        },
    )


def evaluate_df01_rules(
    session: Session,
    *,
    expedient_id: str,
    submission_local_date: date,
    revision_documents: dict[DocumentType, Document],
    effective_by_type: dict[DocumentType, dict[str, Any]],
) -> Df01EvaluationOutput:
    """Evaluate all 8 deterministic DF-01 rules (RN-R01 .. RN-R08)."""
    findings: list[EvaluatedFinding] = []

    r01 = effective_by_type.get(DocumentType.DOC_R01)
    r02 = effective_by_type.get(DocumentType.DOC_R02)
    r03 = effective_by_type.get(DocumentType.DOC_R03)

    # RN-R01: Completitud documental
    missing_slots = [dt.value for dt in _DF01_REQUIRED_SLOTS if dt not in revision_documents]
    unextracted_slots = [
        dt.value
        for dt in _DF01_REQUIRED_SLOTS
        if dt in revision_documents and dt not in effective_by_type
    ]
    if not missing_slots and not unextracted_slots:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R01",
                subject_key="DF-01",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Los 3 documentos obligatorios de DF-01 (DOC-R01, DOC-R02, DOC-R03) "
                    "están presentes."
                ),
                evidence={"present": [dt.value for dt in _DF01_REQUIRED_SLOTS], "missing": []},
            )
        )
    else:
        details = []
        if missing_slots:
            details.append(f"faltantes: {', '.join(missing_slots)}")
        if unextracted_slots:
            details.append(f"sin extracción válida: {', '.join(unextracted_slots)}")
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R01",
                subject_key="DF-01",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=f"Completitud documental DF-01 pendiente ({'; '.join(details)}).",
                evidence={"missing": missing_slots, "unextracted": unextracted_slots},
            )
        )

    # Quantize monetary amounts with MONETARY_OVERFLOW guard
    req_minor = _try_quantize(
        r01.get("requestedAmount") if r01 else None,
        field="requestedAmount",
    )
    doc_total_minor = _try_quantize(
        r02.get("totalAmount") if r02 else None,
        field="totalAmount",
    )
    paid_minor = _try_quantize(
        r03.get("paidAmount") if r03 else None,
        field="paidAmount",
    )

    r01_curr = r01.get("currency") if r01 else None
    r02_curr = r02.get("currency") if r02 else None
    r03_curr = r03.get("currency") if r03 else None

    # RN-R02: Monto solicitado vs total comprobante (PEN, |diff| <= 1 céntimo)
    if req_minor is None or doc_total_minor is None or r01_curr is None or r02_curr is None:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R02",
                subject_key="DOC-R01/DOC-R02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="Falta monto o moneda en DOC-R01 o DOC-R02 para contrastar el total.",
                evidence={
                    "requestedAmountMinor": req_minor,
                    "documentTotalMinor": doc_total_minor,
                    "currencies": [r01_curr, r02_curr],
                },
            )
        )
    elif r01_curr != CURRENCY_PEN or r02_curr != CURRENCY_PEN:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R02",
                subject_key="DOC-R01/DOC-R02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Moneda no conforme en RN-R02: se exige PEN "
                    f"(DOC-R01={r01_curr}, DOC-R02={r02_curr})."
                ),
                evidence={"r01Currency": r01_curr, "r02Currency": r02_curr, "expected": "PEN"},
            )
        )
    else:
        diff_r02 = abs(req_minor - doc_total_minor)
        if diff_r02 <= MONETARY_TOLERANCE_MINOR:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R02",
                    subject_key="DOC-R01/DOC-R02",
                    outcome=ValidationOutcome.PASS,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"Monto solicitado ({format_minor_units(req_minor)} PEN) coincide con "
                        f"comprobante ({format_minor_units(doc_total_minor)} PEN, "
                        f"diff={diff_r02} cént.)."
                    ),
                    evidence={
                        "requestedAmountMinor": req_minor,
                        "documentTotalMinor": doc_total_minor,
                        "diffMinor": diff_r02,
                        "toleranceMinor": MONETARY_TOLERANCE_MINOR,
                    },
                )
            )
        else:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R02",
                    subject_key="DOC-R01/DOC-R02",
                    outcome=ValidationOutcome.FAIL,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"Discrepancia entre monto solicitado "
                        f"({format_minor_units(req_minor)} PEN) "
                        f"y comprobante ({format_minor_units(doc_total_minor)} PEN): "
                        f"diferencia de {format_minor_units(diff_r02)} PEN supera S/ 0.01."
                    ),
                    evidence={
                        "requestedAmountMinor": req_minor,
                        "documentTotalMinor": doc_total_minor,
                        "diffMinor": diff_r02,
                        "toleranceMinor": MONETARY_TOLERANCE_MINOR,
                    },
                )
            )

    # RN-R03: Importe pago vs total comprobante (PEN, |diff| <= 1 céntimo)
    if paid_minor is None or doc_total_minor is None or r03_curr is None or r02_curr is None:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R03",
                subject_key="DOC-R03/DOC-R02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="Falta importe o moneda en DOC-R03 o DOC-R02 para contrastar el pago.",
                evidence={
                    "paidAmountMinor": paid_minor,
                    "documentTotalMinor": doc_total_minor,
                    "currencies": [r03_curr, r02_curr],
                },
            )
        )
    elif r03_curr != CURRENCY_PEN or r02_curr != CURRENCY_PEN:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R03",
                subject_key="DOC-R03/DOC-R02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Moneda no conforme en RN-R03: se exige PEN "
                    f"(DOC-R03={r03_curr}, DOC-R02={r02_curr})."
                ),
                evidence={"r03Currency": r03_curr, "r02Currency": r02_curr, "expected": "PEN"},
            )
        )
    else:
        diff_r03 = abs(paid_minor - doc_total_minor)
        if diff_r03 <= MONETARY_TOLERANCE_MINOR:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R03",
                    subject_key="DOC-R03/DOC-R02",
                    outcome=ValidationOutcome.PASS,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"Importe pagado ({format_minor_units(paid_minor)} PEN) coincide con "
                        f"comprobante ({format_minor_units(doc_total_minor)} PEN, "
                        f"diff={diff_r03} cént.)."
                    ),
                    evidence={
                        "paidAmountMinor": paid_minor,
                        "documentTotalMinor": doc_total_minor,
                        "diffMinor": diff_r03,
                        "toleranceMinor": MONETARY_TOLERANCE_MINOR,
                    },
                )
            )
        else:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R03",
                    subject_key="DOC-R03/DOC-R02",
                    outcome=ValidationOutcome.FAIL,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"Discrepancia entre pago ({format_minor_units(paid_minor)} PEN) y "
                        f"comprobante ({format_minor_units(doc_total_minor)} PEN): "
                        f"diferencia de {format_minor_units(diff_r03)} PEN supera S/ 0.01."
                    ),
                    evidence={
                        "paidAmountMinor": paid_minor,
                        "documentTotalMinor": doc_total_minor,
                        "diffMinor": diff_r03,
                        "toleranceMinor": MONETARY_TOLERANCE_MINOR,
                    },
                )
            )

    # RN-R04: Ninguna fecha posterior a la fecha de presentación local (America/Lima)
    date_entries = {
        "DOC-R01.requestDate": _parse_iso_date(r01.get("requestDate") if r01 else None),
        "DOC-R02.issueDate": _parse_iso_date(r02.get("issueDate") if r02 else None),
        "DOC-R03.paymentDate": _parse_iso_date(r03.get("paymentDate") if r03 else None),
    }
    future_dates = {
        k: v.isoformat()
        for k, v in date_entries.items()
        if v is not None and v > submission_local_date
    }
    missing_dates = [k for k, v in date_entries.items() if v is None]
    if future_dates:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R04",
                subject_key="DF-01",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Fecha documental posterior a la presentación "
                    f"({submission_local_date.isoformat()} "
                    f"America/Lima): {', '.join(f'{k}={v}' for k, v in future_dates.items())}."
                ),
                evidence={
                    "submissionLocalDate": submission_local_date.isoformat(),
                    "futureDates": future_dates,
                },
            )
        )
    elif missing_dates:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R04",
                subject_key="DF-01",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Fechas pendientes de verificación para RN-R04: "
                    f"{', '.join(missing_dates)}."
                ),
                evidence={
                    "submissionLocalDate": submission_local_date.isoformat(),
                    "missingDates": missing_dates,
                },
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R04",
                subject_key="DF-01",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Todas las fechas documentales son <= fecha de presentación "
                    f"({submission_local_date.isoformat()} America/Lima)."
                ),
                evidence={
                    "submissionLocalDate": submission_local_date.isoformat(),
                    "dates": {k: v.isoformat() for k, v in date_entries.items() if v is not None},
                },
            )
        )

    # RN-R05: Positividad estricta (> 0, sin tolerancia)
    amount_map = {
        "DOC-R01.requestedAmount": req_minor,
        "DOC-R02.totalAmount": doc_total_minor,
        "DOC-R03.paidAmount": paid_minor,
    }
    non_positive = {
        k: format_minor_units(v) for k, v in amount_map.items() if v is not None and v <= 0
    }
    missing_amounts = [k for k, v in amount_map.items() if v is None]
    if non_positive:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R05",
                subject_key="DF-01",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Todos los importes obligatorios deben ser estrictamente > 0: "
                    + ", ".join(f"{k}={v}" for k, v in non_positive.items())
                ),
                evidence={"nonPositive": non_positive},
            )
        )
    elif missing_amounts:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R05",
                subject_key="DF-01",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=f"Importes pendientes de verificación: {', '.join(missing_amounts)}.",
                evidence={"missingAmounts": missing_amounts},
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R05",
                subject_key="DF-01",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message="Todos los importes obligatorios de DF-01 son estrictamente positivos.",
                evidence={"amountsMinor": amount_map},
            )
        )

    # RN-R06: Detección de duplicidad (WARN)
    findings.append(
        _evaluate_rn_r06_duplicates(
            session,
            expedient_id=expedient_id,
            revision_documents=revision_documents,
            effective_by_type=effective_by_type,
        )
    )

    # RN-R07: Identidad legible del emisor
    issuer_name = r02.get("issuerName") if r02 else None
    issuer_ruc = r02.get("issuerRuc") if r02 else None
    missing_issuer: list[str] = []
    if not isinstance(issuer_name, str) or not issuer_name.strip():
        missing_issuer.append("issuerName")
    if not isinstance(issuer_ruc, str) or not issuer_ruc.strip():
        missing_issuer.append("issuerRuc")

    if r02 is None or missing_issuer:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R07",
                subject_key="DOC-R02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Identidad del emisor incompleta o ilegible en DOC-R02 "
                    f"(faltantes: {', '.join(missing_issuer) if missing_issuer else 'DOC-R02'})."
                ),
                evidence={"missingFields": missing_issuer},
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R07",
                subject_key="DOC-R02",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message="Emisor legible e identificado en DOC-R02.",
                evidence={"issuerNamePresent": True, "issuerRucPresent": True},
            )
        )

    # RN-R08: Formato de RUC (exactamente 11 dígitos, solo formato)
    if r02 is None or not isinstance(issuer_ruc, str) or not issuer_ruc.strip():
        findings.append(
            EvaluatedFinding(
                rule_id="RN-R08",
                subject_key="DOC-R02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="RUC del emisor ausente o ilegible en DOC-R02.",
                evidence={"issuerRuc": None},
            )
        )
    else:
        normalized_ruc = issuer_ruc.strip()
        if RUC_FORMAT_PATTERN.fullmatch(normalized_ruc):
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R08",
                    subject_key="DOC-R02",
                    outcome=ValidationOutcome.PASS,
                    severity=ValidationSeverity.BLOCK,
                    message="RUC del emisor cumple formato de 11 dígitos.",
                    evidence={"length": len(normalized_ruc), "validFormat": True},
                )
            )
        else:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-R08",
                    subject_key="DOC-R02",
                    outcome=ValidationOutcome.FAIL,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"RUC inválido en DOC-R02: debe contener exactamente 11 dígitos "
                        f"(observado longitud {len(normalized_ruc)})."
                    ),
                    evidence={"length": len(normalized_ruc), "validFormat": False},
                )
            )

    return Df01EvaluationOutput(
        findings=findings,
        requested_amount_minor=req_minor,
        document_total_minor=doc_total_minor,
        paid_amount_minor=paid_minor,
    )
