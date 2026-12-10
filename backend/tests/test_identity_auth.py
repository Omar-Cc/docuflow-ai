"""Tests for DocuIdentity login, Argon2id hashing, OpenAPI contract, rate limit, and seed."""

import hashlib
import json
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.db.models import AuditLog, ProcedureRequirement, ProcedureType, User
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.identity.passwords import ARGON2ID_PREFIX, Argon2Parameters, PasswordService
from app.modules.identity.seed import (
    ENV_ADMINISTRADOR_PASSWORD,
    ENV_EVALUADOR_PASSWORD,
    ENV_SOLICITANTE_PASSWORD,
    SeedCredentials,
    seed_initial_users,
)
from app.modules.identity.seed import (
    main as seed_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)


def _seed_test_db(db_path: Path) -> None:
    manager = DatabaseManager(db_path)
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS)
    finally:
        manager.dispose()


def test_seed_is_idempotent_uses_argon2id_and_preserves_existing_users(
    db_manager: DatabaseManager,
) -> None:
    first_report = seed_initial_users(db_manager, credentials=SYNTHETIC_CREDS)
    assert first_report.created_count == 3
    assert first_report.skipped_count == 0
    assert "Synthetic!" not in repr(SYNTHETIC_CREDS)

    with db_manager.read_session() as session:
        users = session.scalars(select(User).order_by(User.id)).all()
        assert len(users) == 3
        by_role = {u.role: u for u in users}
        assert set(by_role.keys()) == {"SOLICITANTE", "EVALUADOR", "ADMINISTRADOR"}
        for user in users:
            assert user.password_hash.startswith(ARGON2ID_PREFIX)
            assert user.is_active == 1
            assert user.version == 1
            assert "Synthetic!" not in user.password_hash

        # Catalog DF-01/DF-02 must NOT be seeded in IMP-008
        assert session.scalars(select(ProcedureType)).all() == []
        assert session.scalars(select(ProcedureRequirement)).all() == []

        # RN-020 audit rows created for each seeded account
        audits = session.scalars(
            select(AuditLog).where(AuditLog.action == "USER_SEED_CREATED")
        ).all()
        assert len(audits) == 3

        original_sol_hash = by_role["SOLICITANTE"].password_hash

    # Mutate an existing user (demote + deactivate) and re-run seed with different passwords
    with db_manager.transaction_scope() as session:
        admin = session.scalar(
            select(User).where(User.login_normalized == "administrador.sintetico")
        )
        assert admin is not None
        admin.role = HumanRole.EVALUADOR.value
        admin.is_active = 0
        admin.version = 2

    alt_creds = SeedCredentials(
        solicitante_password="Different!Password#9999",  # noqa: S106
        evaluador_password="Different!Evaluador#9999",  # noqa: S106
        administrador_password="Different!Admin#9999",  # noqa: S106
    )
    second_report = seed_initial_users(db_manager, credentials=alt_creds)
    assert second_report.created_count == 0
    assert second_report.skipped_count == 3

    with db_manager.read_session() as session:
        users_after = session.scalars(select(User)).all()
        assert len(users_after) == 3
        sol_after = session.scalar(
            select(User).where(User.login_normalized == "solicitante.sintetico")
        )
        admin_after = session.scalar(
            select(User).where(User.login_normalized == "administrador.sintetico")
        )
        assert sol_after is not None
        assert admin_after is not None
        assert sol_after.password_hash == original_sol_hash
        assert admin_after.role == HumanRole.EVALUADOR.value
        assert admin_after.is_active == 0
        assert admin_after.version == 2


def test_seed_cli_validates_env_and_never_prints_secrets(
    migrated_db_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(ENV_SOLICITANTE_PASSWORD, raising=False)
    monkeypatch.delenv(ENV_EVALUADOR_PASSWORD, raising=False)
    monkeypatch.delenv(ENV_ADMINISTRADOR_PASSWORD, raising=False)

    rc_missing = seed_cli_main(["--db-path", str(migrated_db_path)])
    assert rc_missing == 2
    captured_err = capsys.readouterr().err
    assert ENV_SOLICITANTE_PASSWORD in captured_err

    monkeypatch.setenv(ENV_SOLICITANTE_PASSWORD, SYNTHETIC_CREDS.solicitante_password)
    monkeypatch.setenv(ENV_EVALUADOR_PASSWORD, SYNTHETIC_CREDS.evaluador_password)
    monkeypatch.setenv(ENV_ADMINISTRADOR_PASSWORD, SYNTHETIC_CREDS.administrador_password)

    rc_ok = seed_cli_main(["--db-path", str(migrated_db_path)])
    assert rc_ok == 0
    stdout = capsys.readouterr().out
    parsed = json.loads(stdout)
    assert parsed["created"] == 3
    assert parsed["skipped"] == 0
    assert SYNTHETIC_CREDS.solicitante_password not in stdout
    assert SYNTHETIC_CREDS.evaluador_password not in stdout
    assert SYNTHETIC_CREDS.administrador_password not in stdout
    assert ARGON2ID_PREFIX not in stdout


@pytest.mark.parametrize(
    ("login_input", "password", "expected_role", "expected_name"),
    [
        (
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
            "SOLICITANTE",
            "Solicitante sintético",
        ),
        (
            "  EVALUADOR.SINTETICO ",
            SYNTHETIC_CREDS.evaluador_password,
            "EVALUADOR",
            "Evaluador sintético",
        ),
        (
            "administrador.sintetico",
            SYNTHETIC_CREDS.administrador_password,
            "ADMINISTRADOR",
            "Administrador sintético",
        ),
    ],
)
def test_login_succeeds_for_all_three_roles_matching_openapi_v1(
    test_settings: Settings,
    login_input: str,
    password: str,
    expected_role: str,
    expected_name: str,
) -> None:
    _seed_test_db(test_settings.database_path)
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    login_result_schema = spec["components"]["schemas"]["LoginResult"]
    actor_schema = spec["components"]["schemas"]["Actor"]

    application = create_app(test_settings)
    with TestClient(application) as test_client:
        correlation_id = str(uuid.uuid4())
        response = test_client.post(
            "/api/v1/auth/login",
            json={"login": login_input, "password": password},
            headers={"X-Correlation-Id": correlation_id},
        )

    assert response.status_code == 200
    assert response.headers["x-correlation-id"] == correlation_id
    body = response.json()

    assert set(body.keys()) == set(login_result_schema["required"])
    assert body["tokenType"] == login_result_schema["properties"]["tokenType"]["const"]
    assert (
        body["expiresInSeconds"] == login_result_schema["properties"]["expiresInSeconds"]["const"]
    )
    assert isinstance(body["accessToken"], str) and body["accessToken"].count(".") == 2

    actor = body["actor"]
    assert set(actor.keys()) == set(actor_schema["required"])
    uuid.UUID(actor["id"])
    assert actor["displayName"] == expected_name
    assert actor["role"] == expected_role

    # Never expose password_hash, email, or raw password
    assert "password_hash" not in response.text
    assert "email" not in response.text
    assert password not in response.text
    assert ARGON2ID_PREFIX not in response.text


def test_login_invalid_credentials_uniform_response_no_user_enumeration(
    test_settings: Settings,
) -> None:
    _seed_test_db(test_settings.database_path)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.transaction_scope() as session:
            evaluador = session.scalar(
                select(User).where(User.login_normalized == "evaluador.sintetico")
            )
            assert evaluador is not None
            evaluador.is_active = 0
    finally:
        manager.dispose()

    application = create_app(test_settings)
    with TestClient(application) as test_client:
        r_wrong_pw = test_client.post(
            "/api/v1/auth/login",
            json={"login": "solicitante.sintetico", "password": "wrong-password-12345"},
        )
        r_nonexistent = test_client.post(
            "/api/v1/auth/login",
            json={"login": "no.existe.sintetico", "password": "wrong-password-12345"},
        )
        r_inactive = test_client.post(
            "/api/v1/auth/login",
            json={"login": "evaluador.sintetico", "password": SYNTHETIC_CREDS.evaluador_password},
        )

    for resp in (r_wrong_pw, r_nonexistent, r_inactive):
        assert resp.status_code == 401
        assert resp.headers.get("www-authenticate") == "Bearer"
        body = resp.json()
        assert set(body.keys()) == {"code", "message", "correlationId"}
        assert body["code"] == "UNAUTHENTICATED"
        assert body["message"] == "Identidad ausente, inválida o inactiva"
        uuid.UUID(body["correlationId"])

    # Internally, audit_logs differentiates exact failure reasons without exposing them externally
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            failed_audits = session.scalars(
                select(AuditLog)
                .where(AuditLog.action == "AUTH_LOGIN_FAILED")
                .order_by(AuditLog.occurred_at)
            ).all()
            reasons = {json.loads(row.details)["reason"] for row in failed_audits}
            assert reasons == {"INVALID_PASSWORD", "USER_NOT_FOUND", "USER_INACTIVE"}
    finally:
        manager.dispose()


def test_argon2id_rejects_fast_hashes_and_rehashes_outdated_parameters(
    test_settings: Settings,
) -> None:
    service = PasswordService()
    plain = "Synthetic!RehashTest#2026"
    h1 = service.hash_password(plain)
    h2 = service.hash_password(plain)
    assert h1.startswith(ARGON2ID_PREFIX)
    assert h2.startswith(ARGON2ID_PREFIX)
    assert h1 != h2  # distinct random salts
    assert service.verify_password(h1, plain) is True
    assert service.verify_password(h1, "wrong-password") is False

    # Fast hash (SHA-256) and plaintext must NEVER verify
    sha256_hash = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    assert service.verify_password(sha256_hash, plain) is False
    assert service.verify_password(plain, plain) is False

    # Outdated lower Argon2id parameters trigger transparent rehash on successful login
    older_service = PasswordService(
        Argon2Parameters(time_cost=1, memory_cost_kib=16_384, parallelism=1)
    )
    outdated_hash = older_service.hash_password(SYNTHETIC_CREDS.solicitante_password)
    assert service.needs_rehash(outdated_hash) is True

    _seed_test_db(test_settings.database_path)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.transaction_scope() as session:
            sol = session.scalar(
                select(User).where(User.login_normalized == "solicitante.sintetico")
            )
            assert sol is not None
            sol.password_hash = outdated_hash
    finally:
        manager.dispose()

    application = create_app(test_settings)
    with TestClient(application) as test_client:
        res = test_client.post(
            "/api/v1/auth/login",
            json={
                "login": "solicitante.sintetico",
                "password": SYNTHETIC_CREDS.solicitante_password,
            },
        )
        assert res.status_code == 200

    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            sol_after = session.scalar(
                select(User).where(User.login_normalized == "solicitante.sintetico")
            )
            assert sol_after is not None
            assert sol_after.password_hash != outdated_hash
            assert sol_after.password_hash.startswith("$argon2id$v=19$m=32768,t=2,p=1$")
            assert service.needs_rehash(sol_after.password_hash) is False

            login_audit = session.scalar(
                select(AuditLog).where(AuditLog.action == "AUTH_LOGIN_SUCCEEDED")
            )
            assert login_audit is not None
            assert json.loads(login_audit.details)["rehashed"] is True
    finally:
        manager.dispose()


def test_login_rejects_extra_fields_and_invalid_methods(test_settings: Settings) -> None:
    _seed_test_db(test_settings.database_path)
    application = create_app(test_settings)
    with TestClient(application) as test_client:
        r_extra = test_client.post(
            "/api/v1/auth/login",
            json={
                "login": "solicitante.sintetico",
                "password": SYNTHETIC_CREDS.solicitante_password,
                "role": "ADMINISTRADOR",
            },
        )
        assert r_extra.status_code == 422
        body = r_extra.json()
        assert body["code"] == "INVALID_INPUT"
        assert SYNTHETIC_CREDS.solicitante_password not in r_extra.text

        r_blank = test_client.post(
            "/api/v1/auth/login",
            json={"login": "   ", "password": "some-password"},
        )
        assert r_blank.status_code == 422
        assert r_blank.json()["code"] == "INVALID_INPUT"

        r_get_login = test_client.get("/api/v1/auth/login")
        assert r_get_login.status_code == 405
        assert r_get_login.json()["code"] == "BAD_REQUEST"

        # Logout endpoint MUST NOT exist per D03
        r_logout = test_client.post("/api/v1/auth/logout")
        assert r_logout.status_code == 404
        assert r_logout.json()["code"] == "NOT_FOUND"


def test_login_rate_limits_repeated_failures_with_429(test_settings: Settings) -> None:
    _seed_test_db(test_settings.database_path)
    application = create_app(test_settings)
    with TestClient(application) as test_client:
        for _ in range(10):
            resp = test_client.post(
                "/api/v1/auth/login",
                json={"login": "solicitante.sintetico", "password": "bad-password-attempt"},
            )
            assert resp.status_code == 401

        r_limited = test_client.post(
            "/api/v1/auth/login",
            json={
                "login": "solicitante.sintetico",
                "password": SYNTHETIC_CREDS.solicitante_password,
            },
        )
        assert r_limited.status_code == 429
        body = r_limited.json()
        assert set(body.keys()) == {"code", "message", "correlationId"}
        assert body["code"] == "RATE_LIMITED"


def test_auth_fails_closed_when_jwt_secret_key_unconfigured(test_settings: Settings) -> None:
    _seed_test_db(test_settings.database_path)
    unconfigured = test_settings.model_copy(update={"jwt_secret_key": None})
    application = create_app(unconfigured)
    with TestClient(application) as test_client:
        r_login = test_client.post(
            "/api/v1/auth/login",
            json={
                "login": "solicitante.sintetico",
                "password": SYNTHETIC_CREDS.solicitante_password,
            },
        )
        assert r_login.status_code == 503
        assert r_login.json()["code"] == "UNAVAILABLE"

        r_me = test_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer synthetic.jwt.token"},
        )
        assert r_me.status_code == 503
        assert r_me.json()["code"] == "UNAVAILABLE"
