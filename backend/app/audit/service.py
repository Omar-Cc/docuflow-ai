"""Transactional audit helper enforcing RN-020 and strict secret redaction.

RN-020 guarantees:
- Audit entries are written inside the SAME SQLAlchemy Session/transaction as
  the business mutation (never autocommitted separately).
- If the enclosing transaction rolls back, the audit row rolls back atomically.
- If the audit insert fails (e.g. actor constraint violation), the enclosing
  business mutation also rolls back atomically.
- Sensitive keys and credential/token patterns are redacted before serialization.
"""

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.constants import AuditActorKind
from app.core.logging import get_correlation_id, sanitize_data
from app.core.time import format_utc_iso
from app.db.models import AuditLog


def record_audit_event(
    session: Session,
    *,
    actor_kind: AuditActorKind,
    action: str,
    outcome: str,
    actor_user_id: str | None = None,
    service_principal: str | None = None,
    expedient_id: str | None = None,
    subject_id: str | None = None,
    correlation_id: str | None = None,
    details: dict[str, Any] | None = None,
    occurred_at: str | None = None,
) -> AuditLog:
    """Append an immutable, redacted AuditLog row inside the caller's active transaction.

    Note: This helper flushes within the active transaction so DB constraints
    (including FK and CHECK invariants) fail early inside the transaction scope,
    without committing. The caller's `transaction_scope` owns commit/rollback
    and only emits audit metrics after commit succeeds.
    """
    action_clean = action.strip()
    outcome_clean = outcome.strip()
    if not action_clean:
        raise ValueError("La acción de auditoría no puede estar vacía.")
    if not outcome_clean:
        raise ValueError("El resultado de auditoría no puede estar vacío.")

    if actor_kind == AuditActorKind.HUMAN:
        if not actor_user_id or service_principal is not None:
            raise ValueError(
                "AuditLog HUMAN requiere actor_user_id no vacío y service_principal=None."
            )
    else:
        if not service_principal or not service_principal.strip() or actor_user_id is not None:
            raise ValueError(
                "AuditLog TECHNICAL/INTERNAL requiere service_principal no vacío "
                "y actor_user_id=None."
            )

    resolved_correlation = correlation_id or get_correlation_id()
    sanitized_details = sanitize_data(details or {})
    serialized_details = json.dumps(
        sanitized_details,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )

    entry = AuditLog(
        id=str(uuid.uuid4()),
        expedient_id=expedient_id,
        actor_user_id=actor_user_id,
        service_principal=service_principal.strip() if service_principal else None,
        actor_kind=actor_kind.value,
        action=action_clean,
        subject_id=subject_id,
        outcome=outcome_clean,
        correlation_id=resolved_correlation,
        details=serialized_details,
        occurred_at=occurred_at or format_utc_iso(),
    )
    session.add(entry)
    session.flush()
    session.info.setdefault("pending_audit_metrics", []).append((actor_kind.value, outcome_clean))
    return entry
