"""Sanitized RN-020 audit helpers for expedient creation and lifecycle tracking."""

from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.constants import AuditActorKind
from app.db.models import AuditLog, Expedient
from app.modules.expedients.assignment import InitialAssignmentResult


def audit_expedient_created(
    session: Session,
    *,
    actor_user_id: str,
    expedient: Expedient,
    assignment: InitialAssignmentResult,
    correlation_id: str | None = None,
    occurred_at: str | None = None,
) -> AuditLog:
    """Persist RN-020 audit entry for expedient draft creation and initial assignment outcome."""
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        expedient_id=expedient.id,
        action="EXPEDIENT_CREATED",
        subject_id=expedient.id,
        outcome="SUCCEEDED",
        correlation_id=correlation_id,
        occurred_at=occurred_at,
        details={
            "code": expedient.code,
            "procedure_code": expedient.procedure_code,
            "state": expedient.state,
            "version": expedient.version,
            "assignee_id": expedient.assignee_id,
            "assignment_status": assignment.status,
            "assignment_reason": assignment.reason,
            "configured_evaluator_id": assignment.configured_evaluator_id,
        },
    )
