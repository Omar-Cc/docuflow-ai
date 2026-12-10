"""Sanitized security audit helpers reusing RN-020 transactional audit infrastructure.

Security guarantees:
- Reuses `app.audit.service.record_audit_event` inside the caller's transaction.
- Never persists passwords, hashes, JWTs, technical tokens, API keys, or Authorization headers.
- Always binds the active request `correlation_id`.
- Does NOT introduce incompatible `WorkflowEventType` domain events.
"""

from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.constants import AuditActorKind, HumanRole
from app.db.models import AuditLog

AUTH_SERVICE_PRINCIPAL = "docuidentity-auth"
TECHNICAL_AUTH_SERVICE_PRINCIPAL = "docuidentity-technical-auth"
SEED_SERVICE_PRINCIPAL = "docuidentity-seed"


def audit_login_succeeded(
    session: Session,
    *,
    user_id: str,
    role: HumanRole,
    rehashed: bool,
    correlation_id: str | None = None,
) -> AuditLog:
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=user_id,
        action="AUTH_LOGIN_SUCCEEDED",
        subject_id=user_id,
        outcome="SUCCEEDED",
        correlation_id=correlation_id,
        details={
            "role": role.value,
            "rehashed": rehashed,
        },
    )


def audit_login_failed(
    session: Session,
    *,
    reason: str,
    login_normalized: str,
    subject_user_id: str | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal=AUTH_SERVICE_PRINCIPAL,
        action="AUTH_LOGIN_FAILED",
        subject_id=subject_user_id,
        outcome="FAILED",
        correlation_id=correlation_id,
        details={
            "reason": reason,
            "login_normalized": login_normalized[:254],
        },
    )


def audit_token_rejected(
    session: Session,
    *,
    reason: str,
    request_path: str,
    http_status: int,
    subject_user_id: str | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal=AUTH_SERVICE_PRINCIPAL,
        action="AUTH_TOKEN_REJECTED",
        subject_id=subject_user_id,
        outcome="DENIED",
        correlation_id=correlation_id,
        details={
            "reason": reason,
            "path": request_path[:200],
            "http_status": http_status,
        },
    )


def audit_technical_auth_failed(
    session: Session,
    *,
    expected_scheme: str,
    reason: str,
    request_path: str,
    http_status: int,
    correlation_id: str | None = None,
) -> AuditLog:
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal=TECHNICAL_AUTH_SERVICE_PRINCIPAL,
        action="TECHNICAL_AUTH_FAILED",
        outcome="DENIED",
        correlation_id=correlation_id,
        details={
            "expected_scheme": expected_scheme,
            "reason": reason,
            "path": request_path[:200],
            "http_status": http_status,
        },
    )


def audit_access_denied(
    session: Session,
    *,
    actor_user_id: str,
    actor_role: HumanRole,
    reason: str,
    http_status: int,
    request_path: str,
    resource_type: str | None = None,
    expedient_id: str | None = None,
    subject_id: str | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    details: dict[str, object] = {
        "actor_role": actor_role.value,
        "reason": reason,
        "http_status": http_status,
        "path": request_path[:200],
    }
    if resource_type:
        details["resource_type"] = resource_type
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        expedient_id=expedient_id,
        action="AUTHZ_ACCESS_DENIED",
        subject_id=subject_id,
        outcome="DENIED",
        correlation_id=correlation_id,
        details=details,
    )


def audit_seed_user_created(
    session: Session,
    *,
    user_id: str,
    login_normalized: str,
    role: HumanRole,
    correlation_id: str | None = None,
) -> AuditLog:
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal=SEED_SERVICE_PRINCIPAL,
        action="USER_SEED_CREATED",
        subject_id=user_id,
        outcome="SUCCEEDED",
        correlation_id=correlation_id,
        details={
            "login_normalized": login_normalized,
            "role": role.value,
        },
    )
