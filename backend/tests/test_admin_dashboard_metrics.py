"""Tests for Block C (IMP-027 Admin E07/E08/E09, IMP-028 Dashboard, IMP-029 Prometheus)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.routes.metrics import _is_monitoring_network_client
from app.core.config import Settings
from app.main import create_app
from tests.document_fixtures import (
    EVAL_2_ID,
    EVAL_2_PASSWORD,
    SOL_1_ID,
    SYNTHETIC_CREDS,
    create_draft,
    login_headers,
    seed_custody_world,
)
from tests.test_ai_workflow_api import StubDocumentAiPort
from tests.test_reviews_and_corrections import _prepare_df01_in_evaluation

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_all_31_frozen_openapi_v1_operations_are_registered(test_settings: Settings) -> None:
    """Verify exact 31/31 route + HTTP method parity against frozen docs/contracts/openapi.yaml."""
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    expected_ops: set[tuple[str, str]] = set()
    for path, item in spec["paths"].items():
        for method in ("get", "post", "patch", "put", "delete"):
            if method in item:
                expected_ops.add((method.upper(), path))

    app = create_app(test_settings)
    registered_ops: set[tuple[str, str]] = set()
    generated_openapi = app.openapi()
    for path, item in generated_openapi["paths"].items():
        for method in ("get", "post", "patch", "put", "delete"):
            if method in item:
                registered_ops.add((method.upper(), path))

    assert len(expected_ops) == 31
    missing = expected_ops - registered_ops
    extra = registered_ops - expected_ops
    assert not missing, f"Missing OpenAPI operations: {sorted(missing)}"
    assert not extra, f"Extra non-contract operations: {sorted(extra)}"


def test_admin_users_e07_assignment_e08_and_audit_e09(test_settings: Settings) -> None:
    seed_custody_world(test_settings)
    app = create_app(test_settings)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        eval2_h = login_headers(client, "evaluador2.sintetico", EVAL_2_PASSWORD)
        admin_h = login_headers(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )

        # Non-admin denied on E07 and E09
        assert client.get("/api/v1/users", headers=eval_h).status_code == 403
        assert client.get("/api/v1/audit", headers=eval_h).status_code == 403

        # Create user with idempotency replay & no password/hash in response
        create_key = str(uuid.uuid4())
        new_pwd = "Synthetic!NewEval#2026"  # noqa: S105
        u1 = client.post(
            "/api/v1/users",
            headers={**admin_h, "Idempotency-Key": create_key},
            json={
                "login": "Nuevo.Evaluador",
                "displayName": "Nuevo Evaluador Sintético",
                "email": "nuevo.eval@example.test",
                "role": "EVALUADOR",
                "initialPassword": new_pwd,
            },
        )
        assert u1.status_code == 201
        assert u1.headers["etag"] == '"v1"'
        u1_body = u1.json()
        assert u1_body["login"] == "nuevo.evaluador"
        assert "password" not in u1.text.lower()
        assert new_pwd not in u1.text

        # Exact replay returns identical 201 payload
        u1_replay = client.post(
            "/api/v1/users",
            headers={**admin_h, "Idempotency-Key": create_key},
            json={
                "login": "Nuevo.Evaluador",
                "displayName": "Nuevo Evaluador Sintético",
                "email": "nuevo.eval@example.test",
                "role": "EVALUADOR",
                "initialPassword": new_pwd,
            },
        )
        assert u1_replay.status_code == 201
        assert u1_replay.json() == u1_body

        # New user can log in immediately
        new_eval_h = login_headers(client, "nuevo.evaluador", new_pwd)
        assert client.get("/api/v1/auth/me", headers=new_eval_h).status_code == 200

        # Update user: clear email=null and deactivate -> immediate 401 on next request!
        upd = client.patch(
            f"/api/v1/users/{u1_body['id']}",
            headers={
                **admin_h,
                "If-Match": '"v1"',
                "Idempotency-Key": str(uuid.uuid4()),
            },
            json={"email": None, "isActive": False},
        )
        assert upd.status_code == 200
        assert upd.json()["email"] is None
        assert upd.json()["isActive"] is False
        assert upd.headers["etag"] == '"v2"'
        assert client.get("/api/v1/auth/me", headers=new_eval_h).status_code == 401

        # E08 Assignment: ineligible solicitante or inactive user -> 422
        exp_id, etag = create_draft(client, sol_h, "DF-01")
        bad_assign = client.patch(
            f"/api/v1/expedients/{exp_id}/assignment",
            headers={**admin_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"assigneeId": SOL_1_ID, "reason": "Intento inválido"},
        )
        assert bad_assign.status_code == 422

        # Reassign from eval1 -> eval2; eval1 immediately loses access (404), eval2 gains access
        reassign = client.patch(
            f"/api/v1/expedients/{exp_id}/assignment",
            headers={**admin_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"assigneeId": EVAL_2_ID, "reason": "Balanceo operativo"},
        )
        assert reassign.status_code == 200
        assert reassign.json()["assigneeId"] == EVAL_2_ID
        assert client.get(f"/api/v1/expedients/{exp_id}", headers=eval_h).status_code == 404
        assert client.get(f"/api/v1/expedients/{exp_id}", headers=eval2_h).status_code == 200

        # E09 Audit: redacted projection (no raw details/password) & filter by action
        audit_resp = client.get(
            "/api/v1/audit",
            params={"action": "ASSIGN_EXPEDIENT"},
            headers=admin_h,
        )
        assert audit_resp.status_code == 200
        audit_items = audit_resp.json()["items"]
        assert len(audit_items) >= 1
        assert set(audit_items[0].keys()) == {
            "id",
            "action",
            "actorKind",
            "actorUserId",
            "subjectId",
            "expedientId",
            "outcome",
            "correlationId",
            "occurredAt",
        }
        assert audit_items[0]["expedientId"] == exp_id

        # Invalid time range from >= to -> 422
        bad_range = client.get(
            "/api/v1/audit",
            params={"from": "2026-12-10T00:00:00Z", "to": "2026-12-09T00:00:00Z"},
            headers=admin_h,
        )
        assert bad_range.status_code == 422


def test_dashboard_summary_role_scoping_and_prometheus_metrics_reconciliation(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        eval2_h = login_headers(client, "evaluador2.sintetico", EVAL_2_PASSWORD)
        admin_h = login_headers(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )

        # Solicitante forbidden on dashboard
        assert client.get("/api/v1/dashboard/summary", headers=sol_h).status_code == 403

        # Create 1 DF-01 (evaluated -> OBSERVADO) and 1 DF-02 draft (assigned to eval2)
        exp1_id, rev1_id, etag1 = _prepare_df01_in_evaluation(client, app, sol_h)
        obs = client.post(
            f"/api/v1/expedients/{exp1_id}/review",
            headers={**eval_h, "If-Match": etag1, "Idempotency-Key": str(uuid.uuid4())},
            json={
                "revisionId": rev1_id,
                "inputSeq": 1,
                "decision": "OBSERVE",
                "reason": "Observación sintética",
            },
        )
        assert obs.status_code == 200

        exp2_id, etag2 = create_draft(client, sol_h, "DF-02")
        client.patch(
            f"/api/v1/expedients/{exp2_id}/assignment",
            headers={**admin_h, "If-Match": etag2, "Idempotency-Key": str(uuid.uuid4())},
            json={"assigneeId": EVAL_2_ID, "reason": "Asignación DF-02"},
        )

        # Global admin sees both; eval1 sees only exp1 (OBSERVADO); eval2 sees only exp2 (BORRADOR)
        g_sum = client.get("/api/v1/dashboard/summary", headers=admin_h).json()
        assert g_sum == {
            "total": 2,
            "registered": 0,
            "observed": 1,
            "pending": 1,
            "scope": "GLOBAL",
        }

        df01_sum = client.get(
            "/api/v1/dashboard/summary",
            params={"procedureCode": "DF-01"},
            headers=admin_h,
        ).json()
        assert df01_sum["total"] == 1
        assert df01_sum["observed"] == 1

        e1_sum = client.get("/api/v1/dashboard/summary", headers=eval_h).json()
        assert e1_sum == {
            "total": 1,
            "registered": 0,
            "observed": 1,
            "pending": 0,
            "scope": "ASSIGNED",
        }

        e2_sum = client.get("/api/v1/dashboard/summary", headers=eval2_h).json()
        assert e2_sum == {
            "total": 1,
            "registered": 0,
            "observed": 0,
            "pending": 1,
            "scope": "ASSIGNED",
        }

        # GET /metrics exposes Prometheus text with SQLite-reconciled gauges and NO PII/IDs
        metrics_resp = client.get("/metrics")
        assert metrics_resp.status_code == 200
        assert metrics_resp.headers["content-type"].startswith("text/plain")
        body = metrics_resp.text
        assert "docuflow_http_requests_total" in body
        assert "docuflow_http_request_duration_seconds" in body
        assert 'docuflow_ai_jobs_total{procedure_code="DF-01",status="SUCCEEDED"} 1.0' in body
        assert 'docuflow_ai_tokens_total{kind="prompt"}' in body
        assert "docuflow_validation_results_total" in body
        assert 'docuflow_expedients_by_state{procedure_code="DF-01",state="OBSERVADO"} 1.0' in body
        assert 'docuflow_expedients_by_state{procedure_code="DF-02",state="BORRADOR"} 1.0' in body
        assert 'docuflow_processing_jobs_by_status{status="SUCCEEDED"} 1.0' in body
        assert 'docuflow_notifications_by_status{status="PENDING",workflow="WF-01"} 1.0' in body
        assert 'docuflow_outbox_by_state{state="READY"} 1.0' in body

        # Zero high-cardinality / PII / IDs leaked in Prometheus labels
        assert exp1_id not in body
        assert exp2_id not in body
        assert "solicitante.sintetico" not in body
        assert "@example.test" not in body

        # Network isolation check: private/loopback allowed, public IP rejected
        assert _is_monitoring_network_client("127.0.0.1") is True
        assert _is_monitoring_network_client("172.18.0.5") is True
        assert _is_monitoring_network_client("203.0.113.10") is False
