"""Transactional RN-020 audit helpers for AI submission, processing, and recovery."""

from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.constants import AuditActorKind

AI_WORKER_PRINCIPAL = "internal-ai-worker"


def audit_expedient_submitted(
    session: Session,
    *,
    actor_user_id: str,
    expedient_id: str,
    revision_id: str,
    revision_no: int,
    processing_job_id: str,
    source_state: str,
    document_count: int,
    new_version: int,
    correlation_id: str,
    occurred_at: str,
) -> None:
    record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        action="EXPEDIENT_SUBMITTED",
        outcome="SUCCESS",
        expedient_id=expedient_id,
        subject_id=revision_id,
        correlation_id=correlation_id,
        occurred_at=occurred_at,
        details={
            "sourceState": source_state,
            "targetState": "PRESENTADO",
            "revisionNo": revision_no,
            "processingJobId": processing_job_id,
            "documentCount": document_count,
            "version": new_version,
        },
    )


def audit_processing_requested(
    session: Session,
    *,
    actor_user_id: str,
    expedient_id: str,
    job_id: str,
    revision_id: str,
    previous_status: str,
    new_status: str,
    correlation_id: str,
    occurred_at: str,
) -> None:
    action = (
        "AI_PROCESSING_RETRY_REQUESTED"
        if previous_status == "FAILED"
        else "AI_PROCESSING_REQUESTED"
    )
    record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        action=action,
        outcome="SUCCESS",
        expedient_id=expedient_id,
        subject_id=job_id,
        correlation_id=correlation_id,
        occurred_at=occurred_at,
        details={
            "revisionId": revision_id,
            "previousStatus": previous_status,
            "newStatus": new_status,
        },
    )


def audit_ai_worker_event(
    session: Session,
    *,
    action: str,
    outcome: str,
    expedient_id: str | None,
    subject_id: str | None,
    correlation_id: str,
    occurred_at: str,
    details: dict[str, object],
) -> None:
    record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal=AI_WORKER_PRINCIPAL,
        action=action,
        outcome=outcome,
        expedient_id=expedient_id,
        subject_id=subject_id,
        correlation_id=correlation_id,
        occurred_at=occurred_at,
        details=details,
    )
