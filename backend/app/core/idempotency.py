"""Transactional REST idempotency primitives conforming to A05 and `idempotency_requests`.

Contractual invariants (`docs/domain/data-model.md`, `docs/contracts/openapi.yaml`):
- Primary key: `(principal_key, operation_key, idempotency_key)`.
- 24-hour REST replay window (`expires_at`).
- Same key + same normalized fingerprint within 24h -> replay confirmed response without
  re-executing the business mutation.
- Same key + different fingerprint within 24h -> HTTP 409 `CONFLICT`.
- Expired (> 24h) record -> purged and business rules apply anew.
- Any failure prior to commit rolls back the idempotency row together with the mutation.
- Never stores JWTs, passwords, credentials, or internal storage paths.
"""

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ValidationDomainError
from app.core.time import format_utc_iso, utc_now
from app.db.models import IdempotencyRequest

IDEMPOTENCY_WINDOW_HOURS = 24


@dataclass(frozen=True)
class IdempotencyReplay:
    """Stored confirmed response ready to be replayed within the 24h A05 window."""

    status_code: int
    resource_id: str | None
    payload: dict[str, Any] | None


def parse_idempotency_key(raw_header: str | None) -> str:
    """Validate required UUID `Idempotency-Key` header and return canonical lowercase UUID."""
    if raw_header is None or not raw_header.strip():
        raise ValidationDomainError(
            message="Invariante o campo inválido",
            field="Idempotency-Key",
            field_code="MISSING_IDEMPOTENCY_KEY",
        )
    try:
        parsed = uuid.UUID(raw_header.strip())
    except ValueError as exc:
        raise ValidationDomainError(
            message="Invariante o campo inválido",
            field="Idempotency-Key",
            field_code="INVALID_UUID",
        ) from exc
    return str(parsed)


def compute_request_hash(fingerprint_data: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 fingerprint over normalized request body/preconditions."""
    canonical = json.dumps(
        fingerprint_data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def resolve_idempotency(
    session: Session,
    *,
    principal_key: str,
    operation_key: str,
    idempotency_key: str,
    request_hash: str,
    now: datetime | None = None,
) -> IdempotencyReplay | None:
    """Check existing idempotency state inside an active transaction.

    - Returns `IdempotencyReplay` when an unexpired matching record exists.
    - Raises `ConflictError` (HTTP 409) when an unexpired record has a different request hash.
    - Deletes expired records (> 24h) and returns `None` so business execution proceeds.
    """
    current_dt = utc_now() if now is None else now
    now_iso = format_utc_iso(current_dt)

    existing = session.scalar(
        select(IdempotencyRequest).where(
            IdempotencyRequest.principal_key == principal_key,
            IdempotencyRequest.operation_key == operation_key,
            IdempotencyRequest.idempotency_key == idempotency_key,
        )
    )
    if existing is None:
        return None

    if existing.expires_at <= now_iso:
        # 24h REST replay window elapsed: remove expired slot and re-apply business rules.
        session.delete(existing)
        session.flush()
        return None

    if existing.request_hash != request_hash:
        raise ConflictError()

    parsed_result: dict[str, Any] | None = None
    if existing.result is not None:
        loaded = json.loads(existing.result)
        if isinstance(loaded, dict):
            parsed_result = loaded

    return IdempotencyReplay(
        status_code=existing.status_code,
        resource_id=existing.resource_id,
        payload=parsed_result,
    )


def record_idempotency(
    session: Session,
    *,
    principal_key: str,
    operation_key: str,
    idempotency_key: str,
    request_hash: str,
    status_code: int,
    resource_id: str | None,
    response_payload: dict[str, Any] | None,
    now: datetime | None = None,
) -> IdempotencyRequest:
    """Persist an idempotency record inside the caller's active transaction (24h TTL)."""
    current_dt = utc_now() if now is None else now
    expires_iso = format_utc_iso(current_dt + timedelta(hours=IDEMPOTENCY_WINDOW_HOURS))
    serialized_result = (
        json.dumps(
            response_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        if response_payload is not None
        else None
    )

    row = IdempotencyRequest(
        principal_key=principal_key,
        operation_key=operation_key,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        status_code=status_code,
        resource_id=resource_id,
        result=serialized_result,
        expires_at=expires_iso,
    )
    session.add(row)
    session.flush()
    return row
