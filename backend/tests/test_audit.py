"""Tests for RN-020 transactional audit consistency, rollback atomicity, and secret redaction."""

import json
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.audit.service import record_audit_event
from app.core.constants import AuditActorKind
from app.core.logging import REDACTED_VALUE
from app.core.metrics import BackendMetricHooks
from app.core.time import format_utc_iso
from app.db.models import AuditLog, User
from app.db.session import DatabaseManager


def _create_synthetic_user(user_id: str, login: str) -> User:
    return User(
        id=user_id,
        login_normalized=login,
        password_hash="synthetic-argon2id-hash",  # noqa: S106
        display_name="Usuario Sintético",
        email="usuario@example.test",
        role="ADMINISTRADOR",
        is_active=1,
        version=1,
        created_at=format_utc_iso(),
    )


def test_committed_change_persists_matching_redacted_audit(
    db_manager: DatabaseManager,
    metric_hooks: BackendMetricHooks,
) -> None:
    admin_id = str(uuid.uuid4())
    correlation_id = str(uuid.uuid4())

    with db_manager.transaction_scope() as session:
        session.add(_create_synthetic_user(admin_id, "admin.sintetico"))
        session.flush()
        record_audit_event(
            session,
            actor_kind=AuditActorKind.HUMAN,
            actor_user_id=admin_id,
            action="USER_CREATED",
            subject_id=admin_id,
            outcome="SUCCEEDED",
            correlation_id=correlation_id,
            details={
                "role": "ADMINISTRADOR",
                "password": "super-secret-password-never-persist",
                "authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.payload123.signature456",
                "nested": {
                    "api_key": "AIzaSyFakeSyntheticKey1234567890123456",
                    "raw_note": "Header Bearer syntheticTokenXYZ should be scrubbed",
                    "document_content": b"%PDF-1.7 raw bytes",
                },
            },
        )

    with db_manager.read_session() as session:
        users = session.scalars(select(User)).all()
        audits = session.scalars(select(AuditLog)).all()
        assert len(users) == 1
        assert len(audits) == 1
        entry = audits[0]
        assert entry.actor_kind == "HUMAN"
        assert entry.actor_user_id == admin_id
        assert entry.service_principal is None
        assert entry.correlation_id == correlation_id
        assert entry.outcome == "SUCCEEDED"

        parsed_details = json.loads(entry.details)
        assert parsed_details["role"] == "ADMINISTRADOR"
        assert parsed_details["password"] == REDACTED_VALUE
        assert parsed_details["authorization"] == REDACTED_VALUE
        assert parsed_details["nested"]["api_key"] == REDACTED_VALUE
        assert parsed_details["nested"]["document_content"] == REDACTED_VALUE
        assert "syntheticTokenXYZ" not in entry.details
        assert "super-secret-password" not in entry.details
        assert "%PDF-1.7" not in entry.details

    # Metric hook incremented only after commit
    committed_metric = metric_hooks.audit_events_total.labels(
        actor_kind="HUMAN",
        outcome="SUCCEEDED",
    )._value.get()
    assert committed_metric == 1.0


def test_failed_transaction_rolls_back_business_change_and_audit(
    db_manager: DatabaseManager,
    metric_hooks: BackendMetricHooks,
) -> None:
    user_id = str(uuid.uuid4())

    with pytest.raises(RuntimeError, match="simulated failure"):
        with db_manager.transaction_scope() as session:
            session.add(_create_synthetic_user(user_id, "rollback.user"))
            session.flush()
            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=user_id,
                action="USER_CREATED",
                subject_id=user_id,
                outcome="SUCCEEDED",
                details={"role": "ADMINISTRADOR"},
            )
            raise RuntimeError("simulated failure after audit flush")

    with db_manager.read_session() as session:
        assert session.scalars(select(User)).all() == []
        assert session.scalars(select(AuditLog)).all() == []

    # Rolled-back transaction must NOT leave a phantom audit metric
    metric_val = metric_hooks.audit_events_total.labels(
        actor_kind="HUMAN",
        outcome="SUCCEEDED",
    )._value.get()
    assert metric_val == 0.0
    rollback_tx = metric_hooks.db_transactions_total.labels(outcome="rolled_back")._value.get()
    assert rollback_tx == 1.0


def test_failed_audit_insert_rolls_back_preceding_business_write(
    db_manager: DatabaseManager,
) -> None:
    user_id = str(uuid.uuid4())

    # Attempting to audit with nonexistent actor_user_id violates FK -> rolls back User insert too
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(_create_synthetic_user(user_id, "atomic.rollback"))
            session.flush()
            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=str(uuid.uuid4()),  # non-existent FK
                action="USER_CREATED",
                outcome="SUCCEEDED",
            )

    with db_manager.read_session() as session:
        assert session.scalars(select(User)).all() == []
        assert session.scalars(select(AuditLog)).all() == []


def test_audit_actor_identity_invariants_enforced_in_helper_and_db(
    db_manager: DatabaseManager,
) -> None:
    # Helper rejects HUMAN without actor_user_id and INTERNAL with actor_user_id
    with db_manager.read_session() as session:
        with pytest.raises(ValueError):
            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=None,
                service_principal="system",
                action="TEST",
                outcome="SUCCEEDED",
            )
        with pytest.raises(ValueError):
            record_audit_event(
                session,
                actor_kind=AuditActorKind.INTERNAL,
                actor_user_id=str(uuid.uuid4()),
                service_principal=None,
                action="TEST",
                outcome="SUCCEEDED",
            )

    # Valid TECHNICAL audit entry succeeds
    with db_manager.transaction_scope() as session:
        record_audit_event(
            session,
            actor_kind=AuditActorKind.TECHNICAL,
            service_principal="uipath-attended-sintetico",
            action="RPA_HEARTBEAT",
            outcome="SUCCEEDED",
        )

    # Direct ORM insert bypassing helper still blocked by SQLite CHECK constraint
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                AuditLog(
                    id=str(uuid.uuid4()),
                    actor_kind="HUMAN",
                    actor_user_id=None,
                    service_principal="forbidden-for-human",
                    action="BYPASS",
                    outcome="FAILED",
                    correlation_id=str(uuid.uuid4()),
                    details="{}",
                    occurred_at=format_utc_iso(),
                )
            )
            session.flush()
