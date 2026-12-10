"""Tests for Block B IMP-022 (RPA queue/reconcile/retry/E06) & IMP-024 (Outbox/n8n/E05)."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.constants import PublicState
from app.core.time import format_utc_iso, utc_now
from app.db.models import AutomationAttempt, Notification, Outbox, User
from app.main import create_app
from tests.document_fixtures import (
    SOL_1_ID,
    SYNTHETIC_CREDS,
    login_headers,
    seed_custody_world,
)
from tests.test_ai_workflow_api import StubDocumentAiPort
from tests.test_reviews_and_corrections import _prepare_df01_in_evaluation


def _approve_df01(
    client: TestClient,
    app: Any,
    sol_h: dict[str, str],
    eval_h: dict[str, str],
) -> tuple[str, str, str]:
    exp_id, rev_id, etag = _prepare_df01_in_evaluation(client, app, sol_h)
    resp = client.post(
        f"/api/v1/expedients/{exp_id}/review",
        headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        json={"revisionId": rev_id, "inputSeq": 1, "decision": "APPROVE"},
    )
    assert resp.status_code == 200
    exp_code = client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h).json()["code"]
    return exp_id, exp_code, resp.json()["rpaJobId"]


def test_rpa_full_lifecycle_failed_expired_reconcile_registered_and_wf03(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()

    captured_webhooks: list[dict[str, Any]] = []

    def _mock_n8n_handler(request: httpx.Request) -> httpx.Response:
        captured_webhooks.append(
            {
                "url": str(request.url),
                "auth": request.headers.get("authorization"),
                "json": request.read().decode("utf-8"),
            }
        )
        return httpx.Response(202, json={"accepted": True})

    mock_http = httpx.Client(transport=httpx.MockTransport(_mock_n8n_handler))
    app = create_app(test_settings, ai_port=stub, outbox_http_client=mock_http)

    uipath_h = {"Authorization": "Bearer synthetic-uipath-token-0001"}
    n8n_h = {"Authorization": "Bearer synthetic-n8n-callback-token-0001"}

    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            sol_h = login_headers(
                client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
            )
            eval_h = login_headers(
                client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password
            )
            admin_h = login_headers(
                client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
            )

            # Empty queue -> 204
            empty = client.post(
                "/api/v1/rpa/jobs/claim",
                headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
            )
            assert empty.status_code == 204

            # Cross-principal security: n8n token and human JWT forbidden on UiPath route
            assert (
                client.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**n8n_h, "Idempotency-Key": str(uuid.uuid4())},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/rpa/jobs/claim",
                    headers={**admin_h, "Idempotency-Key": str(uuid.uuid4())},
                ).status_code
                == 403
            )

            exp_id, exp_code, job_id = _approve_df01(client, app, sol_h, eval_h)

            # Claim 1 (REGISTER) + idempotency replay while active
            claim1_key = str(uuid.uuid4())
            c1 = client.post(
                "/api/v1/rpa/jobs/claim",
                headers={**uipath_h, "Idempotency-Key": claim1_key},
            )
            assert c1.status_code == 200
            c1_body = c1.json()
            assert c1_body["jobId"] == job_id
            assert c1_body["mode"] == "REGISTER"
            assert c1_body["snapshot"]["expedientCode"] == exp_code
            assert c1_body["snapshot"]["approvedAmountMinor"] == 35000

            c1_replay = client.post(
                "/api/v1/rpa/jobs/claim",
                headers={**uipath_h, "Idempotency-Key": claim1_key},
            )
            assert c1_replay.status_code == 200
            assert c1_replay.json() == c1_body

            # Report FAILED -> ERROR_RPA (preserves APROBADO history)
            fail_res = client.post(
                f"/api/v1/rpa/jobs/{job_id}/result",
                headers=uipath_h,
                json={
                    "attemptId": c1_body["attemptId"],
                    "outcome": "FAILED",
                    "reasonCode": "PORTAL_FORM_UNAVAILABLE",
                },
            )
            assert fail_res.status_code == 200
            assert fail_res.json()["status"] == "FAILED"
            assert (
                client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h).json()["state"]
                == PublicState.ERROR_RPA.value
            )

            # Admin E06 board lists the job; evaluator gets 403
            assert client.get("/api/v1/rpa/jobs", headers=eval_h).status_code == 403
            board = client.get("/api/v1/rpa/jobs", headers=admin_h)
            assert board.status_code == 200
            assert len(board.json()["items"]) == 1
            job_ver = board.json()["items"][0]["version"]

            # Admin retries job -> PENDING
            retry1 = client.post(
                f"/api/v1/rpa/jobs/{job_id}/retry",
                headers={
                    **admin_h,
                    "If-Match": f'"v{job_ver}"',
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                json={"reason": "Portal restablecido"},
            )
            assert retry1.status_code == 202
            assert retry1.json()["status"] == "PENDING"

            # Claim 2 -> expire lease -> stale REGISTERED callback rejected with 409!
            c2 = client.post(
                "/api/v1/rpa/jobs/claim",
                headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
            ).json()
            assert c2["mode"] == "REGISTER"

            expired_iso = format_utc_iso(utc_now() - timedelta(seconds=10))
            with app.state.db.transaction_scope() as session:
                att2 = session.get(AutomationAttempt, c2["attemptId"])
                assert att2 is not None
                att2.lease_until = expired_iso

            stale_cb = client.post(
                f"/api/v1/rpa/jobs/{job_id}/result",
                headers=uipath_h,
                json={
                    "attemptId": c2["attemptId"],
                    "outcome": "REGISTERED",
                    "confirmation": {
                        "portalExpedientCode": exp_code,
                        "externalCode": "LEG-LATE-001",
                        "confirmedAt": format_utc_iso(utc_now()),
                    },
                },
            )
            assert stale_cb.status_code == 409

            # Lease recovery marks UNCERTAIN + ERROR_RPA; retry forces RECONCILE mode!
            assert app.state.rpa_service.recover_expired_leases() == 1
            board2 = client.get("/api/v1/rpa/jobs", headers=admin_h).json()["items"][0]
            assert board2["status"] == "UNCERTAIN"

            retry2 = client.post(
                f"/api/v1/rpa/jobs/{job_id}/retry",
                headers={
                    **admin_h,
                    "If-Match": f'"v{board2["version"]}"',
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                json={"reason": "Conciliar registro tras expiración de lease"},
            )
            assert retry2.status_code == 202

            c3 = client.post(
                "/api/v1/rpa/jobs/claim",
                headers={**uipath_h, "Idempotency-Key": str(uuid.uuid4())},
            ).json()
            assert c3["mode"] == "RECONCILE"

            # Mismatched portalExpedientCode -> 422
            bad_code = client.post(
                f"/api/v1/rpa/jobs/{job_id}/result",
                headers=uipath_h,
                json={
                    "attemptId": c3["attemptId"],
                    "outcome": "REGISTERED",
                    "confirmation": {
                        "portalExpedientCode": "EXP-WRONG-999",
                        "externalCode": "LEG-OK-001",
                        "confirmedAt": format_utc_iso(utc_now()),
                    },
                },
            )
            assert bad_code.status_code == 422

            # Confirmed REGISTERED -> REGISTRADO + exact replay 200 + contradictory 409 + WF-03
            reg_payload = {
                "attemptId": c3["attemptId"],
                "outcome": "REGISTERED",
                "confirmation": {
                    "portalExpedientCode": exp_code,
                    "externalCode": "LEG-SINT-0001",
                    "confirmedAt": format_utc_iso(utc_now()),
                    "evidenceRef": "portal-confirm-001",
                },
            }
            reg = client.post(
                f"/api/v1/rpa/jobs/{job_id}/result",
                headers=uipath_h,
                json=reg_payload,
            )
            assert reg.status_code == 200
            assert reg.json()["status"] == "SUCCEEDED"
            assert reg.json()["externalCode"] == "LEG-SINT-0001"
            assert (
                client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h).json()["state"]
                == PublicState.REGISTRADO.value
            )

            # Exact replay -> 200; contradictory -> 409
            assert (
                client.post(
                    f"/api/v1/rpa/jobs/{job_id}/result",
                    headers=uipath_h,
                    json=reg_payload,
                ).status_code
                == 200
            )
            assert (
                client.post(
                    f"/api/v1/rpa/jobs/{job_id}/result",
                    headers=uipath_h,
                    json={
                        "attemptId": c3["attemptId"],
                        "outcome": "FAILED",
                        "reasonCode": "LATE_CONFLICT",
                    },
                ).status_code
                == 409
            )

            # Outbox dispatches WF-03 to n8n using N8N_WEBHOOK_TOKEN (never N8N_API_TOKEN)
            assert app.state.outbox_dispatcher.dispatch_next() is True
            assert len(captured_webhooks) == 1
            assert captured_webhooks[0]["auth"] == "Bearer synthetic-n8n-webhook-token-0001"

            import json as _json

            wh_body = _json.loads(captured_webhooks[0]["json"])
            assert wh_body["workflow"] == "WF-03"
            assert wh_body["externalCode"] == "LEG-SINT-0001"
            assert wh_body["expedientCode"] == exp_code

            # n8n callback reports FAILED (independent of REGISTRADO state per RN-019!)
            # First test wrong principal (UiPath token on n8n route -> 403)
            notif_id = wh_body["notificationId"]
            assert (
                client.post(
                    f"/api/v1/notifications/{notif_id}/result",
                    headers=uipath_h,
                    json={
                        "eventId": wh_body["eventId"],
                        "attemptId": wh_body["attemptId"],
                        "occurredAt": format_utc_iso(utc_now()),
                        "status": "ACCEPTED",
                        "providerMessageId": "re_msg_001",
                    },
                ).status_code
                == 403
            )

            # Report UNCERTAIN, then late authentic callback resolves UNCERTAIN -> ACCEPTED
            unc_cb = client.post(
                f"/api/v1/notifications/{notif_id}/result",
                headers=n8n_h,
                json={
                    "eventId": wh_body["eventId"],
                    "attemptId": wh_body["attemptId"],
                    "occurredAt": format_utc_iso(utc_now()),
                    "status": "UNCERTAIN",
                    "reasonCode": "RESEND_TIMEOUT",
                },
            )
            assert unc_cb.status_code == 200
            assert unc_cb.json()["status"] == "UNCERTAIN"
            # Expedient MUST remain REGISTRADO!
            assert (
                client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h).json()["state"]
                == PublicState.REGISTRADO.value
            )

            acc_cb = client.post(
                f"/api/v1/notifications/{notif_id}/result",
                headers=n8n_h,
                json={
                    "eventId": wh_body["eventId"],
                    "attemptId": wh_body["attemptId"],
                    "occurredAt": format_utc_iso(utc_now()),
                    "status": "ACCEPTED",
                    "providerMessageId": "re_synthetic_msg_999",
                },
            )
            assert acc_cb.status_code == 200
            assert acc_cb.json()["providerMessageId"] == "re_synthetic_msg_999"

            # E05 notification history omits email, body, providerMessageId
            hist = client.get(f"/api/v1/expedients/{exp_id}/notifications", headers=sol_h)
            assert hist.status_code == 200
            items = hist.json()["items"]
            assert len(items) == 1
            assert set(items[0].keys()) == {"id", "workflow", "status", "createdAt", "updatedAt"}
            assert items[0]["workflow"] == "WF-03"
            assert items[0]["status"] == "ACCEPTED"
    finally:
        mock_http.close()


def test_missing_recipient_email_holds_notification_without_blocking_decision(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        exp_id, rev_id, etag = _prepare_df01_in_evaluation(client, app, sol_h)

        # Clear owner's email before decision
        with app.state.db.transaction_scope() as session:
            owner = session.get(User, SOL_1_ID)
            assert owner is not None
            owner.email = None

        obs = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={
                "revisionId": rev_id,
                "inputSeq": 1,
                "decision": "OBSERVE",
                "reason": "Falta firma en solicitud",
            },
        )
        assert obs.status_code == 200
        assert obs.json()["state"] == "OBSERVADO"

        with app.state.db.read_session() as session:
            notif = session.query(Notification).first()
            assert notif is not None
            assert notif.status == "FAILED"
            assert notif.recipient is None
            outbox = session.get(Outbox, notif.event_id)
            assert outbox is not None
            assert outbox.state == "HELD"
            assert outbox.last_error_code == "MISSING_RECIPIENT"
