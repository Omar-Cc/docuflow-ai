"""Independent RPA HTTP contract verification over real TCP loopback (no UiPath required).

Spins up an isolated Uvicorn HTTP server on an ephemeral 127.0.0.1 port backed by a temporary
SQLite database and temporary document storage, then exercises the frozen RPA contract v1.0.0
exclusively through an independent `httpx.Client` over real HTTP/TCP:
- Technical authentication (`UiPathBearer` 200/204 vs missing/invalid 401 vs cross-principal 403).
- `POST /api/v1/rpa/jobs/claim` (REGISTER, idempotency replay while active, 204 when empty,
  409 on replay after finish, RECONCILE after uncertain/expired lease).
- `POST /api/v1/rpa/jobs/{id}/result` (FAILED, UNCERTAIN, REGISTERED, exact replay 200,
  contradictory 409, expired lease 409, wrong attemptId 409, mismatched portalExpedientCode 422,
  duplicate externalCode 409, malformed payloads 422).
- `POST /api/v1/rpa/jobs/{id}/retry` (admin-only 202 + ETag, non-admin 403, stale If-Match 412).
- `GET /api/v1/rpa/jobs` (E06 board) and `GET /api/v1/audit` (E09 traceability).
"""

from __future__ import annotations

import socket
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import timedelta
from typing import Any

import httpx
import uvicorn

from app.core.config import Settings
from app.core.constants import PublicState
from app.core.time import format_utc_iso, utc_now
from app.db.models import AutomationAttempt, WorkflowEvent
from app.main import create_app
from tests.document_fixtures import (
    SYNTHETIC_CREDS,
    build_synthetic_pdf,
    seed_custody_world,
)
from tests.test_ai_workflow_api import StubDocumentAiPort


def _find_free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextmanager
def _running_loopback_server(app: Any):
    port = _find_free_loopback_port()
    config = uvicorn.Config(
        app=app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 15.0
    ready = False
    while time.monotonic() < deadline:
        try:
            resp = httpx.get(f"{base_url}/health", timeout=1.0)
            if resp.status_code == 200:
                ready = True
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.1)

    if not ready:
        server.should_exit = True
        thread.join(timeout=5.0)
        raise RuntimeError("Isolated loopback Uvicorn server failed to start in time.")

    try:
        yield base_url
    finally:
        server.should_exit = True
        thread.join(timeout=10.0)


def _http_login(http: httpx.Client, login: str, password: str) -> dict[str, str]:
    resp = http.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['accessToken']}"}


def _create_and_approve_df01_over_http(
    http: httpx.Client,
    app: Any,
    sol_h: dict[str, str],
    eval_h: dict[str, str],
    *,
    with_duplicate_review: bool = False,
) -> tuple[str, str, str]:
    draft = http.post(
        "/api/v1/expedients",
        headers={**sol_h, "Idempotency-Key": str(uuid.uuid4())},
        json={"procedureCode": "DF-01"},
    )
    assert draft.status_code == 201
    exp_id = draft.json()["id"]
    exp_code = draft.json()["code"]
    etag = draft.headers["etag"]

    for doc_type in ("DOC-R01", "DOC-R02", "DOC-R03"):
        pdf = build_synthetic_pdf(text_prefix=f"Independent RPA HTTP {doc_type} {uuid.uuid4()}")
        up = http.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": doc_type},
            files={"file": (f"{doc_type}.pdf", pdf, "application/pdf")},
        )
        assert up.status_code == 201
        etag = up.headers["etag"]

    sub = http.post(
        f"/api/v1/expedients/{exp_id}/submit",
        headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
    )
    assert sub.status_code == 202
    rev_id = sub.json()["revisionId"]

    assert app.state.ai_worker.process_next_job() is True
    detail = http.get(f"/api/v1/expedients/{exp_id}", headers=sol_h)
    assert detail.json()["state"] == PublicState.EN_EVALUACION.value

    review_body: dict[str, Any] = {
        "revisionId": rev_id,
        "inputSeq": 1,
        "decision": "APPROVE",
    }
    if with_duplicate_review:
        review_body["duplicateReview"] = {
            "ruleId": "RN-R06",
            "note": "Verificado por evaluador en prueba independiente HTTP",
        }

    approve = http.post(
        f"/api/v1/expedients/{exp_id}/review",
        headers={
            **eval_h,
            "If-Match": detail.headers["etag"],
            "Idempotency-Key": str(uuid.uuid4()),
        },
        json=review_body,
    )
    assert approve.status_code == 200
    assert approve.json()["state"] == PublicState.PENDIENTE_REGISTRO.value
    return exp_id, exp_code, approve.json()["rpaJobId"]


def test_independent_rpa_http_contract_over_real_tcp_loopback(test_settings: Settings) -> None:
    """Exercise the entire UiPath RPA HTTP contract over real TCP without installing UiPath."""
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    mock_n8n = httpx.Client(
        transport=httpx.MockTransport(lambda _req: httpx.Response(202, json={"accepted": True}))
    )
    app = create_app(test_settings, ai_port=stub, outbox_http_client=mock_n8n)

    uipath_h = {"Authorization": "Bearer synthetic-uipath-token-0001"}
    n8n_cb_h = {"Authorization": "Bearer synthetic-n8n-callback-token-0001"}
    n8n_wh_h = {"Authorization": "Bearer synthetic-n8n-webhook-token-0001"}

    try:
        with _running_loopback_server(app) as base_url:
            with httpx.Client(base_url=base_url, timeout=10.0) as http:
                sol_h = _http_login(
                    http, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
                )
                eval_h = _http_login(
                    http, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password
                )
                admin_h = _http_login(
                    http, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
                )

                # 1. Authentication matrix over real TCP HTTP
                assert (
                    http.post(
                        "/api/v1/rpa/jobs/claim",
                        headers={"Idempotency-Key": str(uuid.uuid4())},
                    ).status_code
                    == 401
                )
                assert (
                    http.post(
                        "/api/v1/rpa/jobs/claim",
                        headers={
                            "Authorization": "Bearer bogus-token",
                            "Idempotency-Key": str(uuid.uuid4()),
                        },
                    ).status_code
                    == 401
                )
                for forbidden_h in (n8n_cb_h, n8n_wh_h, admin_h, eval_h, sol_h):
                    assert (
                        http.post(
                            "/api/v1/rpa/jobs/claim",
                            headers={**forbidden_h, "Idempotency-Key": str(uuid.uuid4())},
                        ).status_code
                        == 403
                    )

                # Empty queue -> 204 No Content
                assert (
                    http.post(
                        "/api/v1/rpa/jobs/claim",
                        headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
                    ).status_code
                    == 204
                )

                # 2. Approve two expedients to verify duplicate externalCode protection as well
                exp1_id, exp1_code, job1_id = _create_and_approve_df01_over_http(
                    http, app, sol_h, eval_h
                )
                exp2_id, exp2_code, job2_id = _create_and_approve_df01_over_http(
                    http, app, sol_h, eval_h, with_duplicate_review=True
                )

                # 3. Claim #1 (REGISTER) + active idempotency replay
                claim1_key = str(uuid.uuid4())
                c1_resp = http.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**uipath_h, "Idempotency-Key": claim1_key},
                )
                assert c1_resp.status_code == 200
                c1 = c1_resp.json()
                assert c1["jobId"] == job1_id
                assert c1["mode"] == "REGISTER"
                assert c1["snapshot"]["expedientCode"] == exp1_code
                assert c1["snapshot"]["procedureCode"] == "DF-01"
                assert c1["snapshot"]["currency"] == "PEN"
                assert c1["snapshot"]["approvedAmountMinor"] == 35000
                assert c1["leaseUntil"].endswith("Z")

                # Active replay with same Idempotency-Key returns identical claim
                c1_replay = http.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**uipath_h, "Idempotency-Key": claim1_key},
                )
                assert c1_replay.status_code == 200
                assert c1_replay.json() == c1

                # 4. Invalid callbacks rejected before completing attempt 1
                # Missing confirmation for REGISTERED -> 422
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={"attemptId": c1["attemptId"], "outcome": "REGISTERED"},
                    ).status_code
                    == 422
                )
                # Missing reasonCode for FAILED -> 422
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={"attemptId": c1["attemptId"], "outcome": "FAILED"},
                    ).status_code
                    == 422
                )
                # Unknown attemptId -> 409
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={
                            "attemptId": str(uuid.uuid4()),
                            "outcome": "FAILED",
                            "reasonCode": "INVALID_ATTEMPT",
                        },
                    ).status_code
                    == 409
                )
                # Wrong portalExpedientCode -> 422
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={
                            "attemptId": c1["attemptId"],
                            "outcome": "REGISTERED",
                            "confirmation": {
                                "portalExpedientCode": "EXP-2026-WRONG",
                                "externalCode": "LEG-HTTP-001",
                                "confirmedAt": format_utc_iso(utc_now()),
                            },
                        },
                    ).status_code
                    == 422
                )

                # 5. Report FAILED -> ERROR_RPA; old claim Idempotency-Key now returns 409
                f1 = http.post(
                    f"/api/v1/rpa/jobs/{job1_id}/result",
                    headers=uipath_h,
                    json={
                        "attemptId": c1["attemptId"],
                        "outcome": "FAILED",
                        "reasonCode": "LEGACY_FORM_VALIDATION",
                    },
                )
                assert f1.status_code == 200
                assert f1.json()["status"] == "FAILED"
                assert (
                    http.post(
                        "/api/v1/rpa/jobs/claim",
                        headers={**uipath_h, "Idempotency-Key": claim1_key},
                    ).status_code
                    == 409
                )

                # 6. Admin retry with ETag/If-Match enforcement
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/retry",
                        headers={
                            **eval_h,
                            "If-Match": f'"v{f1.json()["version"]}"',
                            "Idempotency-Key": str(uuid.uuid4()),
                        },
                        json={"reason": "No autorizado"},
                    ).status_code
                    == 403
                )
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/retry",
                        headers={
                            **admin_h,
                            "If-Match": '"v999"',
                            "Idempotency-Key": str(uuid.uuid4()),
                        },
                        json={"reason": "ETag obsoleto"},
                    ).status_code
                    == 412
                )
                retry1 = http.post(
                    f"/api/v1/rpa/jobs/{job1_id}/retry",
                    headers={
                        **admin_h,
                        "If-Match": f'"v{f1.json()["version"]}"',
                        "Idempotency-Key": str(uuid.uuid4()),
                    },
                    json={"reason": "Reintento controlado sobre HTTP"},
                )
                assert retry1.status_code == 202
                assert retry1.json()["status"] == "PENDING"

                # 7. Claim job2 (FIFO) and register it with LEG-HTTP-SHARED-001
                c_job2 = http.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
                ).json()
                # Note: FIFO order is by AutomationJob.created_at asc -> job1 was created first!
                assert c_job2["jobId"] == job1_id
                assert c_job2["mode"] == "REGISTER"

                # Expire job1 attempt2 lease -> stale callback rejected 409 -> recover -> UNCERTAIN
                with app.state.db.transaction_scope() as session:
                    att2 = session.get(AutomationAttempt, c_job2["attemptId"])
                    assert att2 is not None
                    att2.lease_until = format_utc_iso(utc_now() - timedelta(seconds=15))

                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={
                            "attemptId": c_job2["attemptId"],
                            "outcome": "REGISTERED",
                            "confirmation": {
                                "portalExpedientCode": exp1_code,
                                "externalCode": "LEG-EXPIRED-999",
                                "confirmedAt": format_utc_iso(utc_now()),
                            },
                        },
                    ).status_code
                    == 409
                )

                # GET /api/v1/rpa/jobs triggers lease recovery automatically and exposes UNCERTAIN
                board = http.get(
                    "/api/v1/rpa/jobs",
                    params={"expedientCode": exp1_code},
                    headers=admin_h,
                )
                assert board.status_code == 200
                job1_row = board.json()["items"][0]
                assert job1_row["status"] == "UNCERTAIN"

                # Retry UNCERTAIN job1 -> next claim for job1 MUST be RECONCILE
                retry2 = http.post(
                    f"/api/v1/rpa/jobs/{job1_id}/retry",
                    headers={
                        **admin_h,
                        "If-Match": f'"v{job1_row["version"]}"',
                        "Idempotency-Key": str(uuid.uuid4()),
                    },
                    json={"reason": "Conciliar tras lease expirado"},
                )
                assert retry2.status_code == 202

                c_reconcile = http.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
                ).json()
                assert c_reconcile["jobId"] == job1_id
                assert c_reconcile["mode"] == "RECONCILE"

                reg1_payload = {
                    "attemptId": c_reconcile["attemptId"],
                    "outcome": "REGISTERED",
                    "confirmation": {
                        "portalExpedientCode": exp1_code,
                        "externalCode": "LEG-HTTP-UNIQUE-001",
                        "confirmedAt": format_utc_iso(utc_now()),
                        "evidenceRef": "http-smoke-001",
                    },
                }
                reg1 = http.post(
                    f"/api/v1/rpa/jobs/{job1_id}/result",
                    headers=uipath_h,
                    json=reg1_payload,
                )
                assert reg1.status_code == 200
                assert reg1.json()["status"] == "SUCCEEDED"
                assert reg1.json()["externalCode"] == "LEG-HTTP-UNIQUE-001"
                assert (
                    http.get(f"/api/v1/expedients/{exp1_id}", headers=sol_h).json()["state"]
                    == PublicState.REGISTRADO.value
                )

                # Exact replay -> 200; contradictory -> 409
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json=reg1_payload,
                    ).status_code
                    == 200
                )
                assert (
                    http.post(
                        f"/api/v1/rpa/jobs/{job1_id}/result",
                        headers=uipath_h,
                        json={
                            "attemptId": c_reconcile["attemptId"],
                            "outcome": "FAILED",
                            "reasonCode": "CONTRADICTION",
                        },
                    ).status_code
                    == 409
                )

                # 8. Claim job2 -> duplicate externalCode -> 409 -> unique code -> 200
                c2_actual = http.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
                ).json()
                assert c2_actual["jobId"] == job2_id

                dup_ext = http.post(
                    f"/api/v1/rpa/jobs/{job2_id}/result",
                    headers=uipath_h,
                    json={
                        "attemptId": c2_actual["attemptId"],
                        "outcome": "REGISTERED",
                        "confirmation": {
                            "portalExpedientCode": exp2_code,
                            "externalCode": "LEG-HTTP-UNIQUE-001",  # already used by job1!
                            "confirmedAt": format_utc_iso(utc_now()),
                        },
                    },
                )
                assert dup_ext.status_code == 409

                reg2 = http.post(
                    f"/api/v1/rpa/jobs/{job2_id}/result",
                    headers=uipath_h,
                    json={
                        "attemptId": c2_actual["attemptId"],
                        "outcome": "REGISTERED",
                        "confirmation": {
                            "portalExpedientCode": exp2_code,
                            "externalCode": "LEG-HTTP-UNIQUE-002",
                            "confirmedAt": format_utc_iso(utc_now()),
                        },
                    },
                )
                assert reg2.status_code == 200
                assert (
                    http.get(f"/api/v1/expedients/{exp2_id}", headers=sol_h).json()["state"]
                    == PublicState.REGISTRADO.value
                )

                # Queue now empty -> 204
                assert (
                    http.post(
                        "/api/v1/rpa/jobs/claim",
                        headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
                    ).status_code
                    == 204
                )

                # E09 audit confirms rejected callbacks & registrations were recorded
                audit_rej = http.get(
                    "/api/v1/audit",
                    params={"action": "RPA_RESULT_REJECTED"},
                    headers=admin_h,
                )
                assert audit_rej.status_code == 200
                assert len(audit_rej.json()["items"]) >= 4

                # Verify WorkflowEvent aggregate_version monotonicity (no off-by-one collisions)
                history_resp = http.get(f"/api/v1/expedients/{exp1_id}/history", headers=sol_h)
                assert history_resp.status_code == 200
                assert len(history_resp.json()["items"]) >= 8
                with app.state.db.read_session() as session:
                    agg_versions = [
                        row.aggregate_version
                        for row in session.query(WorkflowEvent)
                        .filter(WorkflowEvent.expedient_id == exp1_id)
                        .order_by(WorkflowEvent.aggregate_version.asc())
                        .all()
                    ]
                assert agg_versions == sorted(set(agg_versions)), agg_versions
    finally:
        mock_n8n.close()
