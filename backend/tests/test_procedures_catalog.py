"""Tests for DF-01/DF-02 procedure catalog seeding, idempotency, OpenAPI schema, and RBAC."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.db.models import AuditLog, ProcedureRequirement, ProcedureType, User
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.identity.seed import SeedCredentials, seed_initial_users
from app.modules.procedures.seed import (
    main as catalog_seed_cli_main,
)
from app.modules.procedures.seed import (
    seed_procedure_catalog,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)


def _login_headers(client: TestClient, login: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    token = resp.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def test_catalog_seed_creates_two_procedures_five_requirements_and_is_idempotent(
    db_manager: DatabaseManager,
) -> None:
    seed_initial_users(db_manager, credentials=SYNTHETIC_CREDS)

    first = seed_procedure_catalog(db_manager, auto_select_default_evaluator=True)
    assert first.procedures_created == 2
    assert first.procedures_skipped == 0
    assert first.requirements_created == 5
    assert first.requirements_skipped == 0

    with db_manager.read_session() as session:
        procs = session.scalars(select(ProcedureType).order_by(ProcedureType.code)).all()
        assert [p.code for p in procs] == ["DF-01", "DF-02"]
        assert procs[0].name == "Reembolso de gastos"
        assert procs[1].name == "Solicitud de adquisición"
        assert all(p.active == 1 for p in procs)
        # Deterministic binding to seeded active EVALUADOR
        assert all(p.default_evaluator_id == "00000000-0000-4000-8000-000000000009" for p in procs)

        reqs = session.scalars(
            select(ProcedureRequirement).order_by(
                ProcedureRequirement.procedure_code,
                ProcedureRequirement.doc_type,
            )
        ).all()
        assert len(reqs) == 5
        by_proc: dict[str, list[str]] = {}
        for req in reqs:
            assert req.required == 1
            by_proc.setdefault(req.procedure_code, []).append(req.doc_type)
        assert by_proc == {
            "DF-01": ["DOC-R01", "DOC-R02", "DOC-R03"],
            "DF-02": ["DOC-C01", "DOC-C02"],
        }

        audits = session.scalars(
            select(AuditLog).where(AuditLog.action == "PROCEDURE_CATALOG_SEEDED")
        ).all()
        assert len(audits) == 1

    # Second run must be strictly idempotent and must not duplicate records or audit rows
    second = seed_procedure_catalog(db_manager, auto_select_default_evaluator=True)
    assert second.procedures_created == 0
    assert second.procedures_skipped == 2
    assert second.requirements_created == 0
    assert second.requirements_skipped == 5

    with db_manager.read_session() as session:
        assert len(session.scalars(select(ProcedureType)).all()) == 2
        assert len(session.scalars(select(ProcedureRequirement)).all()) == 5
        audits_after = session.scalars(
            select(AuditLog).where(AuditLog.action == "PROCEDURE_CATALOG_SEEDED")
        ).all()
        assert len(audits_after) == 1


def test_catalog_seed_preserves_existing_rows_and_validates_explicit_evaluator(
    db_manager: DatabaseManager,
) -> None:
    seed_initial_users(db_manager, credentials=SYNTHETIC_CREDS)

    # Reject SOLICITANTE as default evaluator
    with pytest.raises(ValueError, match="no existe, está inactivo o no es elegible"):
        seed_procedure_catalog(
            db_manager,
            default_evaluator_id="00000000-0000-4000-8000-000000000008",
        )

    # Reject unknown UUID
    with pytest.raises(ValueError, match="no existe, está inactivo o no es elegible"):
        seed_procedure_catalog(
            db_manager,
            default_evaluator_id="00000000-0000-4000-8000-000000009999",
        )

    # Allow ADMINISTRADOR as eligible evaluator (D04 / A03)
    report = seed_procedure_catalog(
        db_manager,
        default_evaluator_id="00000000-0000-4000-8000-000000000010",
    )
    assert report.procedures_created == 2
    for item in report.procedures:
        assert item.default_evaluator_id == "00000000-0000-4000-8000-000000000010"

    # Re-running with auto_select_default_evaluator must preserve configured ADMIN evaluator
    second = seed_procedure_catalog(db_manager, auto_select_default_evaluator=True)
    assert second.procedures_skipped == 2
    for item in second.procedures:
        assert item.default_evaluator_id == "00000000-0000-4000-8000-000000000010"


def test_catalog_seed_cli_supports_no_auto_evaluator_and_bind_missing(
    migrated_db_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    manager = DatabaseManager(migrated_db_path)
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS)
    finally:
        manager.dispose()

    exit_code = catalog_seed_cli_main(
        ["--db-path", str(migrated_db_path), "--no-auto-evaluator"],
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["proceduresCreated"] == 2
    assert payload["requirementsCreated"] == 5
    assert all(p["defaultEvaluatorId"] is None for p in payload["procedures"])

    # Bind missing evaluator explicitly
    exit_code_2 = catalog_seed_cli_main(
        ["--db-path", str(migrated_db_path), "--bind-missing-evaluator"],
    )
    assert exit_code_2 == 0
    payload_2 = json.loads(capsys.readouterr().out)
    assert all(
        p["defaultEvaluatorId"] == "00000000-0000-4000-8000-000000000009"
        for p in payload_2["procedures"]
    )

    # Invalid explicit evaluator returns exit code 2
    exit_code_err = catalog_seed_cli_main(
        [
            "--db-path",
            str(migrated_db_path),
            "--default-evaluator-id",
            "00000000-0000-4000-8000-000000000008",
        ]
    )
    assert exit_code_err == 2


def test_list_procedures_openapi_contract_and_all_human_roles(test_settings: Settings) -> None:
    manager = DatabaseManager(test_settings.database_path)
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS)
    finally:
        manager.dispose()

    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    proc_schema = spec["components"]["schemas"]["Procedure"]
    expected_keys = set(proc_schema["required"])

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        # Unauthenticated -> 401
        unauth = client.get("/api/v1/procedures")
        assert unauth.status_code == 401
        assert unauth.json()["code"] == "UNAUTHENTICATED"

        # Technical token -> 403
        tech_resp = client.get(
            "/api/v1/procedures",
            headers={"Authorization": "Bearer synthetic-uipath-token-0001"},
        )
        assert tech_resp.status_code == 403
        assert tech_resp.json()["code"] == "FORBIDDEN"

        # All three active human roles can read the catalog
        for login, password in (
            ("solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password),
            ("evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password),
            ("administrador.sintetico", SYNTHETIC_CREDS.administrador_password),
        ):
            headers = _login_headers(client, login, password)
            resp = client.get("/api/v1/procedures", headers=headers)
            assert resp.status_code == 200
            body = resp.json()
            assert isinstance(body, list)
            assert len(body) == 2
            for item in body:
                assert set(item.keys()) == expected_keys
            assert body[0] == {
                "code": "DF-01",
                "name": "Reembolso de gastos",
                "requiredDocuments": ["DOC-R01", "DOC-R02", "DOC-R03"],
            }
            assert body[1] == {
                "code": "DF-02",
                "name": "Solicitud de adquisición",
                "requiredDocuments": ["DOC-C01", "DOC-C02"],
            }

        # Read-only catalog: no dynamic CRUD methods permitted
        admin_headers = _login_headers(
            client,
            "administrador.sintetico",
            SYNTHETIC_CREDS.administrador_password,
        )
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            r_mut = client.request(
                method,
                "/api/v1/procedures",
                headers=admin_headers,
                json={"code": "DF-03", "name": "No permitido"},
            )
            assert r_mut.status_code == 405
            assert r_mut.json()["code"] == "BAD_REQUEST"


def test_list_procedures_excludes_inactive_procedure_type(test_settings: Settings) -> None:
    manager = DatabaseManager(test_settings.database_path)
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS)
        seed_procedure_catalog(manager, auto_select_default_evaluator=False)
        with manager.transaction_scope() as session:
            df02 = session.get(ProcedureType, "DF-02")
            assert df02 is not None
            df02.active = 0
            # Verify inactive user is ignored by auto-select
            ev = session.get(User, "00000000-0000-4000-8000-000000000009")
            assert ev is not None
            assert ev.role == HumanRole.EVALUADOR.value
    finally:
        manager.dispose()

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        resp = client.get("/api/v1/procedures", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert [item["code"] for item in body] == ["DF-01"]
