"""Tests for expedient draft creation, RF-005 recovery, RN-001 uniqueness, A04/A05, RN-020."""

import json
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.core.errors import StaleVersionError, ValidationDomainError, VersionRequiredError
from app.core.etag import assert_matching_version, format_etag, parse_if_match
from app.core.time import format_utc_iso, utc_now
from app.db.models import (
    AuditLog,
    Expedient,
    IdempotencyRequest,
    ProcedureType,
    WorkflowEvent,
)
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.expedients import service as expedients_service_module
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.passwords import PasswordService
from app.modules.identity.repository import UserRepository
from app.modules.identity.seed import SeedCredentials, seed_initial_users
from app.modules.procedures.seed import seed_procedure_catalog

REPO_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)

SOL_2_ID = "00000000-0000-4000-8000-000000000018"
SOL_2_PASSWORD = "Synthetic!Solicitante2#2026"  # noqa: S105


def _seed_world(settings: Settings) -> None:
    manager = DatabaseManager(settings.database_path)
    pw = PasswordService()
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS, password_service=pw)
        with manager.transaction_scope() as session:
            UserRepository.create_user(
                session,
                user_id=SOL_2_ID,
                login="solicitante2.sintetico",
                password_hash=pw.hash_password(SOL_2_PASSWORD),
                display_name="Solicitante Dos Sintético",
                email="solicitante2@example.test",
                role=HumanRole.SOLICITANTE,
            )
        seed_procedure_catalog(manager, auto_select_default_evaluator=True)
    finally:
        manager.dispose()


def _login_headers(client: TestClient, login: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['accessToken']}"}


def test_create_draft_df01_df02_recovery_rf005_and_openapi_contract(
    test_settings: Settings,
) -> None:
    _seed_world(test_settings)
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    expedient_required = set(spec["components"]["schemas"]["Expedient"]["required"])
    etag_pattern = re.compile(spec["components"]["headers"]["ETag"]["schema"]["pattern"])

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        corr_id = "00000000-0000-4000-8000-000000001010"

        r1 = client.post(
            "/api/v1/expedients",
            headers={
                **sol_headers,
                "Idempotency-Key": str(uuid.uuid4()),
                "X-Correlation-Id": corr_id,
            },
            json={"procedureCode": "DF-01"},
        )
        assert r1.status_code == 201
        assert etag_pattern.fullmatch(r1.headers["etag"])
        assert r1.headers["etag"] == '"v1"'
        body1 = r1.json()
        assert set(body1.keys()) == expedient_required
        assert "rpaJob" not in body1
        uuid.UUID(body1["id"])
        assert re.fullmatch(r"EXP-\d{4}-\d{6}", body1["code"])
        assert body1["procedureCode"] == "DF-01"
        assert body1["state"] == "BORRADOR"
        assert body1["version"] == 1
        assert body1["revisionId"] is None
        assert body1["assigneeId"] == "00000000-0000-4000-8000-000000000009"

        r2 = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        )
        assert r2.status_code == 201
        body2 = r2.json()
        assert body2["procedureCode"] == "DF-02"
        assert body2["id"] != body1["id"]
        assert body2["code"] != body1["code"]

        # RF-005 recovery: fresh login retrieves persisted draft via detail + list + ETag
        fresh_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        detail = client.get(f"/api/v1/expedients/{body1['id']}", headers=fresh_headers)
        assert detail.status_code == 200
        assert detail.headers["etag"] == '"v1"'
        assert detail.json() == body1

        listing = client.get("/api/v1/expedients", headers=fresh_headers)
        assert listing.status_code == 200
        listed_ids = {item["id"] for item in listing.json()["items"]}
        assert {body1["id"], body2["id"]}.issubset(listed_ids)

    # Verify workflow_events + audit_logs persistence (RN-020)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            events = session.scalars(
                select(WorkflowEvent).where(WorkflowEvent.expedient_id == body1["id"])
            ).all()
            assert len(events) == 1
            assert events[0].event_type == "ExpedientCreated"
            assert events[0].schema_version == 1
            assert events[0].aggregate_version == 1
            assert events[0].revision_id is None
            assert events[0].correlation_id == corr_id

            audits = session.scalars(
                select(AuditLog).where(
                    AuditLog.expedient_id == body1["id"],
                    AuditLog.action == "EXPEDIENT_CREATED",
                )
            ).all()
            assert len(audits) == 1
            assert audits[0].actor_kind == "HUMAN"
            assert audits[0].actor_user_id == "00000000-0000-4000-8000-000000000008"
            assert audits[0].correlation_id == corr_id
    finally:
        manager.dispose()


def test_create_expedient_rejects_invalid_procedure_extra_fields_and_bad_idempotency_key(
    test_settings: Settings,
) -> None:
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )

        # Unknown procedureCode -> 422 (RN-002)
        r_invalid = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-03"},
        )
        assert r_invalid.status_code == 422
        assert r_invalid.json()["code"] == "INVALID_INPUT"

        # Privileged / arbitrary client-supplied fields rejected -> 422
        for forbidden_payload in (
            {"procedureCode": "DF-01", "ownerId": SOL_2_ID},
            {"procedureCode": "DF-01", "assigneeId": "00000000-0000-4000-8000-000000000010"},
            {"procedureCode": "DF-01", "state": "APROBADO"},
            {"procedureCode": "DF-01", "code": "EXP-FORCED-0001"},
        ):
            r_extra = client.post(
                "/api/v1/expedients",
                headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
                json=forbidden_payload,
            )
            assert r_extra.status_code == 422
            assert r_extra.json()["code"] == "INVALID_INPUT"

        # Missing Idempotency-Key -> 422
        r_no_key = client.post(
            "/api/v1/expedients",
            headers=sol_headers,
            json={"procedureCode": "DF-01"},
        )
        assert r_no_key.status_code == 422
        assert r_no_key.json()["code"] == "INVALID_INPUT"

        # Malformed Idempotency-Key -> 422
        r_bad_key = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": "not-a-uuid"},
            json={"procedureCode": "DF-01"},
        )
        assert r_bad_key.status_code == 422
        assert r_bad_key.json()["code"] == "INVALID_INPUT"

        # Inactive procedure type in DB -> 422
        with application.state.db.transaction_scope() as session:
            df02 = session.get(ProcedureType, "DF-02")
            assert df02 is not None
            df02.active = 0

        r_inactive = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        )
        assert r_inactive.status_code == 422
        assert r_inactive.json()["code"] == "INVALID_INPUT"


def test_create_expedient_idempotency_replay_conflict_isolation_and_24h_expiry(
    test_settings: Settings,
) -> None:
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol1_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        sol2_headers = _login_headers(client, "solicitante2.sintetico", SOL_2_PASSWORD)
        shared_key = str(uuid.uuid4())

        # 1. First request creates expedient
        first = client.post(
            "/api/v1/expedients",
            headers={**sol1_headers, "Idempotency-Key": shared_key},
            json={"procedureCode": "DF-01"},
        )
        assert first.status_code == 201
        first_body = first.json()

        # 2. Exact replay by same principal returns same resource and ETag without duplicating rows
        replay = client.post(
            "/api/v1/expedients",
            headers={**sol1_headers, "Idempotency-Key": shared_key},
            json={"procedureCode": "DF-01"},
        )
        assert replay.status_code == 201
        assert replay.headers["etag"] == '"v1"'
        assert replay.json() == first_body

        # 3. Same key with different payload -> 409 CONFLICT
        conflict = client.post(
            "/api/v1/expedients",
            headers={**sol1_headers, "Idempotency-Key": shared_key},
            json={"procedureCode": "DF-02"},
        )
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "CONFLICT"

        # 4. Different principal using same key creates its own distinct expedient
        other_user = client.post(
            "/api/v1/expedients",
            headers={**sol2_headers, "Idempotency-Key": shared_key},
            json={"procedureCode": "DF-01"},
        )
        assert other_user.status_code == 201
        assert other_user.json()["id"] != first_body["id"]
        assert other_user.json()["code"] != first_body["code"]

        with application.state.db.read_session() as session:
            all_exps = session.scalars(select(Expedient)).all()
            assert len(all_exps) == 2

        # 5. Expire SOL1's idempotency record (> 24h) -> allows new expedient creation
        with application.state.db.transaction_scope() as session:
            row = session.scalar(
                select(IdempotencyRequest).where(
                    IdempotencyRequest.principal_key
                    == "human:00000000-0000-4000-8000-000000000008",
                    IdempotencyRequest.idempotency_key == shared_key,
                )
            )
            assert row is not None
            row.expires_at = format_utc_iso(utc_now() - timedelta(hours=25))

        after_expiry = client.post(
            "/api/v1/expedients",
            headers={**sol1_headers, "Idempotency-Key": shared_key},
            json={"procedureCode": "DF-01"},
        )
        assert after_expiry.status_code == 201
        assert after_expiry.json()["id"] != first_body["id"]
        assert after_expiry.json()["code"] != first_body["code"]


def test_create_expedient_concurrent_creations_yield_unique_ids_and_codes(
    test_settings: Settings,
) -> None:
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )

        def _create_one(_idx: int) -> tuple[int, dict[str, object]]:
            resp = client.post(
                "/api/v1/expedients",
                headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
                json={"procedureCode": "DF-01"},
            )
            return resp.status_code, resp.json()

        with ThreadPoolExecutor(max_workers=6) as executor:
            results = list(executor.map(_create_one, range(10)))

        assert all(status_code == 201 for status_code, _ in results)
        ids = {body["id"] for _, body in results}
        codes = {body["code"] for _, body in results}
        assert len(ids) == 10
        assert len(codes) == 10


def test_create_expedient_atomic_rollback_on_audit_failure_leaves_zero_orphans(
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        idem_key = str(uuid.uuid4())

        original_audit = expedients_service_module.audit_expedient_created

        def _boom(*_args: object, **_kwargs: object) -> None:
            raise RuntimeError("Simulated RN-020 audit persistence failure")

        monkeypatch.setattr(expedients_service_module, "audit_expedient_created", _boom)

        failed = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": idem_key},
            json={"procedureCode": "DF-01"},
        )
        assert failed.status_code == 503
        assert failed.json()["code"] == "UNAVAILABLE"

        # Atomic rollback: zero expedient, zero workflow event, zero idempotency row committed
        with application.state.db.read_session() as session:
            assert session.scalars(select(Expedient)).all() == []
            assert session.scalars(select(WorkflowEvent)).all() == []
            assert session.scalars(select(IdempotencyRequest)).all() == []

        # Restore audit helper: same Idempotency-Key can now succeed cleanly
        monkeypatch.setattr(expedients_service_module, "audit_expedient_created", original_audit)
        recovered = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": idem_key},
            json={"procedureCode": "DF-01"},
        )
        assert recovered.status_code == 201
        assert recovered.json()["state"] == "BORRADOR"


def test_etag_if_match_and_optimistic_cas_concurrency_controls(
    test_settings: Settings,
) -> None:
    # A04 ETag / If-Match parser unit guarantees
    assert format_etag(1) == '"v1"'
    assert format_etag(42) == '"v42"'
    assert parse_if_match('"v7"') == 7

    with pytest.raises(VersionRequiredError):
        parse_if_match(None)
    with pytest.raises(VersionRequiredError):
        parse_if_match("   ")
    for malformed in ('W/"v1"', "v1", '"v0"', '"1"', "*", '"v-1"'):
        with pytest.raises(ValidationDomainError):
            parse_if_match(malformed)

    assert_matching_version(expected_version=3, current_version=3)
    with pytest.raises(StaleVersionError):
        assert_matching_version(expected_version=2, current_version=3)

    # CAS version update against real SQLite expedient row + ETag reflection in GET
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        created = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        )
        assert created.status_code == 201
        exp_id = created.json()["id"]

        with application.state.db.transaction_scope() as session:
            ok = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=exp_id,
                expected_version=1,
                updated_at=format_utc_iso(),
            )
            assert ok is True

            # Stale CAS with version 1 MUST be rejected
            stale = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=exp_id,
                expected_version=1,
                updated_at=format_utc_iso(),
            )
            assert stale is False

        detail = client.get(f"/api/v1/expedients/{exp_id}", headers=sol_headers)
        assert detail.status_code == 200
        assert detail.json()["version"] == 2
        assert detail.headers["etag"] == '"v2"'


def test_deferred_e01_e08_and_out_of_scope_routes_remain_unexposed(
    test_settings: Settings,
) -> None:
    _seed_world(test_settings)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        admin_headers = _login_headers(
            client,
            "administrador.sintetico",
            SYNTHETIC_CREDS.administrador_password,
        )
        created = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        )
        assert created.status_code == 201
        exp_id = created.json()["id"]

        # E01 (PATCH /api/v1/expedients/{id}) remains deferred -> 405
        r_e01 = client.patch(
            f"/api/v1/expedients/{exp_id}",
            headers={**sol_headers, "If-Match": '"v1"'},
            json={"procedureCode": "DF-02"},
        )
        assert r_e01.status_code == 405
        assert r_e01.json()["code"] == "BAD_REQUEST"

        # E08 (PATCH /api/v1/expedients/{id}/assignment) deferred to IMP-027 -> 404
        r_e08 = client.patch(
            f"/api/v1/expedients/{exp_id}/assignment",
            headers={**admin_headers, "If-Match": '"v1"'},
            json={"assigneeId": "00000000-0000-4000-8000-000000000009", "reason": "Reasignación"},
        )
        assert r_e08.status_code == 404
        assert r_e08.json()["code"] == "NOT_FOUND"

        # Submit/process (IMP-013) and validations/review (IMP-017/019) remain 404
        for method, path in (
            ("POST", f"/api/v1/expedients/{exp_id}/submit"),
            ("POST", f"/api/v1/expedients/{exp_id}/process"),
            ("GET", f"/api/v1/expedients/{exp_id}/validations"),
            ("POST", f"/api/v1/expedients/{exp_id}/review"),
        ):
            r_future = client.request(method, path, headers=sol_headers)
            assert r_future.status_code == 404
            assert r_future.json()["code"] == "NOT_FOUND"
