"""Tests for D04/A03 assignment, RBAC visibility, filters, cursor pagination, and history."""

import json
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import HumanRole
from app.db.models import AuditLog, Expedient, ProcedureType, User, WorkflowEvent
from app.db.session import DatabaseManager
from app.main import create_app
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

SOL_1_ID = "00000000-0000-4000-8000-000000000008"
EVAL_1_ID = "00000000-0000-4000-8000-000000000009"
ADMIN_1_ID = "00000000-0000-4000-8000-000000000010"
SOL_2_ID = "00000000-0000-4000-8000-000000000018"
EVAL_2_ID = "00000000-0000-4000-8000-000000000019"
SOL_2_PWD = "Synthetic!Solicitante2#2026"  # noqa: S105
EVAL_2_PWD = "Synthetic!Evaluador2#2026"  # noqa: S105


def _seed_multi_actor_world(
    settings: Settings,
    *,
    df01_evaluator_id: str | None = EVAL_1_ID,
    df02_evaluator_id: str | None = None,
) -> None:
    manager = DatabaseManager(settings.database_path)
    pw = PasswordService()
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS, password_service=pw)
        with manager.transaction_scope() as session:
            UserRepository.create_user(
                session,
                user_id=SOL_2_ID,
                login="solicitante2.sintetico",
                password_hash=pw.hash_password(SOL_2_PWD),
                display_name="Solicitante Dos Sintético",
                email="solicitante2@example.test",
                role=HumanRole.SOLICITANTE,
            )
            UserRepository.create_user(
                session,
                user_id=EVAL_2_ID,
                login="evaluador2.sintetico",
                password_hash=pw.hash_password(EVAL_2_PWD),
                display_name="Evaluador Dos Sintético",
                email="evaluador2@example.test",
                role=HumanRole.EVALUADOR,
            )
        seed_procedure_catalog(manager, auto_select_default_evaluator=False)
        with manager.transaction_scope() as session:
            df01 = session.get(ProcedureType, "DF-01")
            df02 = session.get(ProcedureType, "DF-02")
            assert df01 is not None and df02 is not None
            df01.default_evaluator_id = df01_evaluator_id
            df02.default_evaluator_id = df02_evaluator_id
    finally:
        manager.dispose()


def _login_headers(client: TestClient, login: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['accessToken']}"}


def test_initial_assignment_active_inactive_ineligible_and_absent_evaluator(
    test_settings: Settings,
) -> None:
    _seed_multi_actor_world(
        test_settings,
        df01_evaluator_id=EVAL_1_ID,
        df02_evaluator_id=None,
    )
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )

        # 1. Active EVALUADOR configured on DF-01 -> assigned
        r_active = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        )
        assert r_active.status_code == 201
        assert r_active.json()["assigneeId"] == EVAL_1_ID
        assert r_active.json()["state"] == "BORRADOR"

        # 2. No evaluator configured on DF-02 -> unassigned, state remains BORRADOR (D04)
        r_none = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        )
        assert r_none.status_code == 201
        assert r_none.json()["assigneeId"] is None
        assert r_none.json()["state"] == "BORRADOR"

        # 3. Active ADMINISTRADOR configured on DF-02 -> eligible evaluator (D04/A03)
        with application.state.db.transaction_scope() as session:
            df02 = session.get(ProcedureType, "DF-02")
            assert df02 is not None
            df02.default_evaluator_id = ADMIN_1_ID

        r_admin_eval = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        )
        assert r_admin_eval.status_code == 201
        assert r_admin_eval.json()["assigneeId"] == ADMIN_1_ID

        # 4. Configured evaluator deactivated -> unassigned with traceable audit reason
        with application.state.db.transaction_scope() as session:
            eval1 = session.get(User, EVAL_1_ID)
            assert eval1 is not None
            eval1.is_active = 0

        r_inactive = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        )
        assert r_inactive.status_code == 201
        assert r_inactive.json()["assigneeId"] is None
        assert r_inactive.json()["state"] == "BORRADOR"

        # 5. Configured user with ineligible role (SOLICITANTE) -> unassigned with audit reason
        with application.state.db.transaction_scope() as session:
            df01 = session.get(ProcedureType, "DF-01")
            assert df01 is not None
            df01.default_evaluator_id = SOL_2_ID

        r_ineligible = client.post(
            "/api/v1/expedients",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        )
        assert r_ineligible.status_code == 201
        assert r_ineligible.json()["assigneeId"] is None
        assert r_ineligible.json()["state"] == "BORRADOR"

        # Inspect RN-020 assignment traceability in audit_logs
        with application.state.db.read_session() as session:
            reasons_by_exp: dict[str, tuple[str, str]] = {}
            for exp_id in (
                r_active.json()["id"],
                r_none.json()["id"],
                r_admin_eval.json()["id"],
                r_inactive.json()["id"],
                r_ineligible.json()["id"],
            ):
                audit = session.scalar(
                    select(AuditLog).where(
                        AuditLog.expedient_id == exp_id,
                        AuditLog.action == "EXPEDIENT_CREATED",
                    )
                )
                assert audit is not None
                details = json.loads(audit.details)
                reasons_by_exp[exp_id] = (
                    details["assignment_status"],
                    details["assignment_reason"],
                )

            assert reasons_by_exp[r_active.json()["id"]] == (
                "ASSIGNED",
                "ASSIGNED_DEFAULT_EVALUATOR",
            )
            assert reasons_by_exp[r_none.json()["id"]] == (
                "UNASSIGNED",
                "NO_DEFAULT_EVALUATOR_CONFIGURED",
            )
            assert reasons_by_exp[r_admin_eval.json()["id"]] == (
                "ASSIGNED",
                "ASSIGNED_DEFAULT_EVALUATOR",
            )
            assert reasons_by_exp[r_inactive.json()["id"]] == (
                "UNASSIGNED",
                "CONFIGURED_EVALUATOR_INACTIVE",
            )
            assert reasons_by_exp[r_ineligible.json()["id"]] == (
                "UNASSIGNED",
                "CONFIGURED_EVALUATOR_INELIGIBLE",
            )


def test_rbac_create_visibility_direct_access_and_admin_unassigned_queue(
    test_settings: Settings,
) -> None:
    _seed_multi_actor_world(
        test_settings,
        df01_evaluator_id=EVAL_1_ID,
        df02_evaluator_id=None,
    )
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    queue_item_required = set(spec["components"]["schemas"]["AssignmentQueueItem"]["required"])

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol1_h = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        sol2_h = _login_headers(client, "solicitante2.sintetico", SOL_2_PWD)
        eval1_h = _login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        eval2_h = _login_headers(client, "evaluador2.sintetico", EVAL_2_PWD)
        admin_h = _login_headers(
            client,
            "administrador.sintetico",
            SYNTHETIC_CREDS.administrador_password,
        )

        # Only SOLICITANTE may create expedients
        for forbidden_h in (eval1_h, admin_h):
            r_forb = client.post(
                "/api/v1/expedients",
                headers={**forbidden_h, "Idempotency-Key": str(uuid.uuid4())},
                json={"procedureCode": "DF-01"},
            )
            assert r_forb.status_code == 403
            assert r_forb.json()["code"] == "FORBIDDEN"

        # Create expedients across owners and assignment conditions
        exp_sol1_eval1 = client.post(
            "/api/v1/expedients",
            headers={**sol1_h, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        ).json()
        exp_sol1_unassigned = client.post(
            "/api/v1/expedients",
            headers={**sol1_h, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        ).json()
        exp_sol2_eval1 = client.post(
            "/api/v1/expedients",
            headers={**sol2_h, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        ).json()

        # Reconfigure DF-02 default evaluator to ADMIN_1 to create an admin-assigned expedient
        with application.state.db.transaction_scope() as session:
            df02 = session.get(ProcedureType, "DF-02")
            assert df02 is not None
            df02.default_evaluator_id = ADMIN_1_ID

        exp_sol2_admin = client.post(
            "/api/v1/expedients",
            headers={**sol2_h, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-02"},
        ).json()

        # Visibility on ordinary GET /api/v1/expedients
        sol1_ids = {
            i["id"] for i in client.get("/api/v1/expedients", headers=sol1_h).json()["items"]
        }
        assert sol1_ids == {exp_sol1_eval1["id"], exp_sol1_unassigned["id"]}

        # Searching another owner's exact code returns empty (visibility applied BEFORE q)
        sol1_leak_probe = client.get(
            "/api/v1/expedients",
            headers=sol1_h,
            params={"q": exp_sol2_eval1["code"]},
        )
        assert sol1_leak_probe.status_code == 200
        assert sol1_leak_probe.json()["items"] == []

        eval1_ids = {
            i["id"] for i in client.get("/api/v1/expedients", headers=eval1_h).json()["items"]
        }
        assert eval1_ids == {exp_sol1_eval1["id"], exp_sol2_eval1["id"]}

        eval2_ids = {
            i["id"] for i in client.get("/api/v1/expedients", headers=eval2_h).json()["items"]
        }
        assert eval2_ids == set()

        admin_ordinary_ids = {
            i["id"] for i in client.get("/api/v1/expedients", headers=admin_h).json()["items"]
        }
        assert admin_ordinary_ids == {exp_sol2_admin["id"]}

        # Admin UNASSIGNED queue returns minimal projection ONLY for unassigned expedients
        admin_queue = client.get(
            "/api/v1/expedients",
            headers=admin_h,
            params={"assignmentState": "UNASSIGNED"},
        )
        assert admin_queue.status_code == 200
        queue_body = admin_queue.json()
        assert len(queue_body["items"]) == 1
        queue_item = queue_body["items"][0]
        assert set(queue_item.keys()) == queue_item_required
        assert queue_item["id"] == exp_sol1_unassigned["id"]
        assert "assigneeId" not in queue_item
        assert "revisionId" not in queue_item

        # Non-admins attempting UNASSIGNED queue -> 403 FORBIDDEN
        for non_admin_h in (sol1_h, eval1_h):
            r_q_forb = client.get(
                "/api/v1/expedients",
                headers=non_admin_h,
                params={"assignmentState": "UNASSIGNED"},
            )
            assert r_q_forb.status_code == 403
            assert r_q_forb.json()["code"] == "FORBIDDEN"

        # Direct access by ID: uniform 404 for foreign / unassigned / nonexistent expedients
        nonexistent_id = str(uuid.uuid4())
        for actor_h, denied_id in (
            (sol1_h, exp_sol2_eval1["id"]),
            (sol1_h, nonexistent_id),
            (eval1_h, exp_sol1_unassigned["id"]),
            (eval2_h, exp_sol1_eval1["id"]),
            (admin_h, exp_sol1_eval1["id"]),
            (admin_h, exp_sol1_unassigned["id"]),
        ):
            r_det = client.get(f"/api/v1/expedients/{denied_id}", headers=actor_h)
            assert r_det.status_code == 404
            assert r_det.json()["code"] == "NOT_FOUND"

            r_hist = client.get(f"/api/v1/expedients/{denied_id}/history", headers=actor_h)
            assert r_hist.status_code == 404
            assert r_hist.json()["code"] == "NOT_FOUND"

        # Authorized direct access succeeds for owner, assigned evaluator, and assigned admin
        assert (
            client.get(f"/api/v1/expedients/{exp_sol1_eval1['id']}", headers=eval1_h).status_code
            == 200
        )
        assert (
            client.get(f"/api/v1/expedients/{exp_sol2_admin['id']}", headers=admin_h).status_code
            == 200
        )


def test_list_filters_keyset_pagination_and_signed_cursor_bindings(
    test_settings: Settings,
) -> None:
    _seed_multi_actor_world(test_settings, df01_evaluator_id=EVAL_1_ID, df02_evaluator_id=EVAL_1_ID)
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol1_h = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        eval1_h = _login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)

        created_ids: list[str] = []
        created_codes: list[str] = []
        for idx in range(5):
            proc = "DF-01" if idx % 2 == 0 else "DF-02"
            resp = client.post(
                "/api/v1/expedients",
                headers={**sol1_h, "Idempotency-Key": str(uuid.uuid4())},
                json={"procedureCode": proc},
            )
            assert resp.status_code == 201
            created_ids.append(resp.json()["id"])
            created_codes.append(resp.json()["code"])

        # Adjust updated_at deterministically to verify (updated_at DESC, id DESC) ordering
        with application.state.db.transaction_scope() as session:
            for idx, exp_id in enumerate(created_ids):
                exp = session.get(Expedient, exp_id)
                assert exp is not None
                exp.updated_at = f"2026-12-09T17:00:0{idx}Z"

        # Page through all 5 items with limit=2 (3 pages: 2 + 2 + 1)
        collected: list[str] = []
        cursor: str | None = None
        first_page_cursor: str | None = None
        pages = 0
        while True:
            params: dict[str, object] = {"limit": 2}
            if cursor is not None:
                params["cursor"] = cursor
            resp = client.get("/api/v1/expedients", headers=sol1_h, params=params)
            assert resp.status_code == 200
            data = resp.json()
            pages += 1
            collected.extend(item["id"] for item in data["items"])
            cursor = data["nextCursor"]
            if first_page_cursor is None:
                first_page_cursor = cursor
            if cursor is None:
                break

        assert pages == 3
        assert collected == list(reversed(created_ids))
        assert first_page_cursor is not None

        # Signed cursor security checks:
        # 1. Tampered cursor -> 422
        tampered = first_page_cursor[:-2] + ("AA" if not first_page_cursor.endswith("AA") else "BB")
        assert (
            client.get(
                "/api/v1/expedients", headers=sol1_h, params={"cursor": tampered}
            ).status_code
            == 422
        )
        # 2. Cross-actor cursor reuse -> 422
        assert (
            client.get(
                "/api/v1/expedients",
                headers=eval1_h,
                params={"cursor": first_page_cursor},
            ).status_code
            == 422
        )
        # 3. Filter mismatch with cursor -> 422
        assert (
            client.get(
                "/api/v1/expedients",
                headers=sol1_h,
                params={"cursor": first_page_cursor, "procedureCode": "DF-01"},
            ).status_code
            == 422
        )

        # Filters: procedureCode, state, q (case-insensitive + LIKE wildcard escaped)
        df01_list = client.get(
            "/api/v1/expedients",
            headers=sol1_h,
            params={"procedureCode": "DF-01", "state": "BORRADOR"},
        )
        assert df01_list.status_code == 200
        assert len(df01_list.json()["items"]) == 3
        assert all(i["procedureCode"] == "DF-01" for i in df01_list.json()["items"])

        q_match = client.get(
            "/api/v1/expedients",
            headers=sol1_h,
            params={"q": created_codes[2].lower()},
        )
        assert q_match.status_code == 200
        assert [i["code"] for i in q_match.json()["items"]] == [created_codes[2]]

        q_wildcard = client.get("/api/v1/expedients", headers=sol1_h, params={"q": "%"})
        assert q_wildcard.status_code == 200
        assert q_wildcard.json()["items"] == []


def test_history_initial_event_ordering_pagination_and_role_filtering(
    test_settings: Settings,
) -> None:
    _seed_multi_actor_world(test_settings, df01_evaluator_id=EVAL_1_ID)
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    history_required = set(spec["components"]["schemas"]["HistoryItem"]["required"])

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol1_h = _login_headers(
            client,
            "solicitante.sintetico",
            SYNTHETIC_CREDS.solicitante_password,
        )
        eval1_h = _login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)

        created = client.post(
            "/api/v1/expedients",
            headers={**sol1_h, "Idempotency-Key": str(uuid.uuid4())},
            json={"procedureCode": "DF-01"},
        ).json()
        exp_id = created["id"]

        # Initial history contains ExpedientCreated matching OpenAPI HistoryPage/HistoryItem
        init_hist = client.get(f"/api/v1/expedients/{exp_id}/history", headers=sol1_h)
        assert init_hist.status_code == 200
        body = init_hist.json()
        assert body["nextCursor"] is None
        assert len(body["items"]) == 1
        item0 = body["items"][0]
        assert set(item0.keys()) == history_required
        assert "reason" not in item0
        assert item0["actorKind"] == "HUMAN"
        assert item0["eventType"] == "ExpedientCreated"
        assert item0["fromState"] is None
        assert item0["toState"] == "BORRADOR"
        assert item0["revisionId"] is None

        # Append synthetic events to verify ordering, cursor pagination, and role filtering
        with application.state.db.transaction_scope() as session:
            session.add_all(
                [
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=exp_id,
                        revision_id=None,
                        event_type="RpaTaskQueued",
                        schema_version=1,
                        aggregate_version=2,
                        correlation_id="00000000-0000-4000-8000-000000002002",
                        payload=json.dumps(
                            {
                                "actorKind": "INTERNAL",
                                "fromState": "APROBADO",
                                "toState": "PENDIENTE_REGISTRO",
                            }
                        ),
                        occurred_at="2026-12-09T17:01:00Z",
                    ),
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=exp_id,
                        revision_id=None,
                        event_type="ReviewDecided",
                        schema_version=1,
                        aggregate_version=3,
                        correlation_id="00000000-0000-4000-8000-000000002003",
                        payload=json.dumps(
                            {
                                "actorKind": "HUMAN",
                                "fromState": "EN_EVALUACION",
                                "toState": "OBSERVADO",
                                "reason": "Falta constancia de pago legible.",
                            }
                        ),
                        occurred_at="2026-12-09T17:02:00Z",
                    ),
                ]
            )

        # SOLICITANTE sees ExpedientCreated + ReviewDecided (RpaTaskQueued filtered out)
        sol_hist = client.get(f"/api/v1/expedients/{exp_id}/history", headers=sol1_h)
        assert sol_hist.status_code == 200
        sol_items = sol_hist.json()["items"]
        assert [i["eventType"] for i in sol_items] == ["ExpedientCreated", "ReviewDecided"]
        assert sol_items[1]["reason"] == "Falta constancia de pago legible."

        # Assigned EVALUADOR sees all 3 events in chronological order with cursor pagination
        p1 = client.get(
            f"/api/v1/expedients/{exp_id}/history",
            headers=eval1_h,
            params={"limit": 2},
        )
        assert p1.status_code == 200
        assert [i["eventType"] for i in p1.json()["items"]] == [
            "ExpedientCreated",
            "RpaTaskQueued",
        ]
        assert p1.json()["items"][1]["actorKind"] == "SYSTEM"
        next_cur = p1.json()["nextCursor"]
        assert next_cur is not None

        p2 = client.get(
            f"/api/v1/expedients/{exp_id}/history",
            headers=eval1_h,
            params={"limit": 2, "cursor": next_cur},
        )
        assert p2.status_code == 200
        assert [i["eventType"] for i in p2.json()["items"]] == ["ReviewDecided"]
        assert p2.json()["nextCursor"] is None
