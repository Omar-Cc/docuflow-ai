"""Tests for Block B IMP-019: human corrections, revalidation, decisions, and subsanacion."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.constants import DocumentType, PublicState
from app.db.models import AutomationJob, Notification, Outbox, WorkflowEvent
from app.main import create_app
from tests.document_fixtures import (
    EVAL_2_PASSWORD,
    SYNTHETIC_CREDS,
    build_synthetic_pdf,
    create_draft,
    login_headers,
    seed_custody_world,
)
from tests.test_ai_workflow_api import StubDocumentAiPort


def _upload(
    client: TestClient,
    headers: dict[str, str],
    exp_id: str,
    etag: str,
    doc_type: str,
) -> str:
    pdf = build_synthetic_pdf(text_prefix=f"Synthetic {doc_type} v {uuid.uuid4()}")
    resp = client.post(
        f"/api/v1/expedients/{exp_id}/documents",
        headers={**headers, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        data={"docType": doc_type},
        files={"file": (f"{doc_type}.pdf", pdf, "application/pdf")},
    )
    assert resp.status_code == 201
    return resp.headers["etag"]


def _prepare_df01_in_evaluation(
    client: TestClient,
    app: Any,
    sol_h: dict[str, str],
) -> tuple[str, str, str]:
    exp_id, etag = create_draft(client, sol_h, "DF-01")
    etag = _upload(client, sol_h, exp_id, etag, "DOC-R01")
    etag = _upload(client, sol_h, exp_id, etag, "DOC-R02")
    etag = _upload(client, sol_h, exp_id, etag, "DOC-R03")
    sub = client.post(
        f"/api/v1/expedients/{exp_id}/submit",
        headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
    )
    assert sub.status_code == 202
    rev_id = sub.json()["revisionId"]
    assert app.state.ai_worker.process_next_job() is True
    detail = client.get(f"/api/v1/expedients/{exp_id}", headers=sol_h)
    assert detail.json()["state"] == PublicState.EN_EVALUACION.value
    return exp_id, rev_id, detail.headers["etag"]


def test_correction_preserves_original_revalidates_and_unblocks_atomic_approval(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    # Start with invalid 10-digit RUC in DOC-R02 -> RN-R08 FAIL -> approval blocked (RN-011)
    stub = StubDocumentAiPort(
        override_data={
            DocumentType.DOC_R02: {
                "issuerName": "Proveedor Sintético S.A.C.",
                "issuerRuc": "2012345678",  # 10 digits -> FAIL
                "issueDate": "2026-12-08",
                "receiptType": "FACTURA",
                "series": "F001",
                "number": "0001",
                "currency": "PEN",
                "totalAmount": "350.00",
            }
        }
    )
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        eval2_h = login_headers(client, "evaluador2.sintetico", EVAL_2_PASSWORD)

        exp_id, rev_id, etag = _prepare_df01_in_evaluation(client, app, sol_h)

        # Approval MUST be blocked while RN-R08 is FAIL (RN-011)
        blocked = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"revisionId": rev_id, "inputSeq": 1, "decision": "APPROVE"},
        )
        assert blocked.status_code == 422
        assert blocked.json()["fields"][0]["code"] == "BLOCKING_VALIDATION_FAILED"

        # Find DOC-R02 extraction ID
        exts = client.get(f"/api/v1/expedients/{exp_id}/extractions", headers=eval_h).json()[
            "items"
        ]
        r02_ext = next(it for it in exts if it["documentType"] == "DOC-R02")
        r02_id = r02_ext["id"]

        # RBAC on PATCH /extractions/{id}: solicitante -> 403, unassigned evaluator -> 404
        assert (
            client.patch(
                f"/api/v1/extractions/{r02_id}",
                headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
                json={
                    "revisionId": rev_id,
                    "changes": [{"field": "/issuerRuc", "value": "20123456789"}],
                    "reason": "No autorizado",
                },
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/extractions/{r02_id}",
                headers={**eval2_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
                json={
                    "revisionId": rev_id,
                    "changes": [{"field": "/issuerRuc", "value": "20123456789"}],
                    "reason": "No asignado",
                },
            ).status_code
            == 404
        )

        # Assigned evaluator corrects RUC to 11 digits with idempotency replay
        corr_key = str(uuid.uuid4())
        corr1 = client.patch(
            f"/api/v1/extractions/{r02_id}",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": corr_key},
            json={
                "revisionId": rev_id,
                "changes": [{"field": "/issuerRuc", "value": "20123456789"}],
                "reason": "RUC verificado contra comprobante original",
            },
        )
        assert corr1.status_code == 200
        assert corr1.json()["inputSeq"] == 2
        etag = corr1.headers["etag"]

        # Exact replay returns identical payload
        corr_replay = client.patch(
            f"/api/v1/extractions/{r02_id}",
            headers={
                **eval_h,
                "If-Match": f'"v{corr1.json()["version"] - 1}"',
                "Idempotency-Key": corr_key,
            },
            json={
                "revisionId": rev_id,
                "changes": [{"field": "/issuerRuc", "value": "20123456789"}],
                "reason": "RUC verificado contra comprobante original",
            },
        )
        assert corr_replay.status_code == 200
        assert corr_replay.json() == corr1.json()

        # Verify original is IMMUTABLE and effective reflects correction
        exts_after = client.get(f"/api/v1/expedients/{exp_id}/extractions", headers=eval_h).json()[
            "items"
        ]
        r02_after = next(it for it in exts_after if it["id"] == r02_id)
        assert r02_after["original"]["issuerRuc"] == "2012345678"
        assert r02_after["effective"]["issuerRuc"] == "20123456789"

        # Stale inputSeq (1 instead of 2) rejected with 409
        stale_seq = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"revisionId": rev_id, "inputSeq": 1, "decision": "APPROVE"},
        )
        assert stale_seq.status_code == 409

        # Now APPROVE succeeds atomically: EN_EVALUACION -> APROBADO -> PENDIENTE_REGISTRO
        approve = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"revisionId": rev_id, "inputSeq": 2, "decision": "APPROVE"},
        )
        assert approve.status_code == 200
        app_body = approve.json()
        assert app_body["state"] == "PENDIENTE_REGISTRO"
        assert app_body["rpaJobId"] is not None
        assert app_body["version"] == corr1.json()["version"] + 2

        # Verify AutomationJob and consecutive WorkflowEvents persisted atomically
        with app.state.db.read_session() as session:
            job = session.get(AutomationJob, app_body["rpaJobId"])
            assert job is not None
            assert job.status == "PENDING"
            events = (
                session.query(WorkflowEvent)
                .filter(WorkflowEvent.expedient_id == exp_id)
                .order_by(WorkflowEvent.aggregate_version.asc())
                .all()
            )
            types = [e.event_type for e in events]
            assert "ReviewDecided" in types
            assert "RpaTaskQueued" in types
            rev_ev = next(e for e in events if e.event_type == "ReviewDecided")
            rpa_ev = next(e for e in events if e.event_type == "RpaTaskQueued")
            assert rpa_ev.aggregate_version == rev_ev.aggregate_version + 1


def test_observe_triggers_wf01_and_allows_owner_subsanacion_revision_2(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        exp_id, rev1_id, etag = _prepare_df01_in_evaluation(client, app, sol_h)

        # OBSERVE without reason -> 422 (RN-013)
        bad_obs = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={"revisionId": rev1_id, "inputSeq": 1, "decision": "OBSERVE", "reason": "   "},
        )
        assert bad_obs.status_code == 422

        # OBSERVE with reason -> OBSERVADO + WF-01 notification + READY outbox
        obs = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={
                "revisionId": rev1_id,
                "inputSeq": 1,
                "decision": "OBSERVE",
                "reason": "Adjuntar comprobante legible",
            },
        )
        assert obs.status_code == 200
        assert obs.json()["state"] == "OBSERVADO"
        assert obs.json()["rpaJobId"] is None
        etag = obs.headers["etag"]

        with app.state.db.read_session() as session:
            notif = session.query(Notification).first()
            assert notif is not None
            assert notif.workflow == "WF-01"
            assert notif.status == "PENDING"
            outbox = session.get(Outbox, notif.event_id)
            assert outbox is not None and outbox.state == "READY"

        # Owner uploads replacement version of DOC-R02 (RN-006) and resubmits -> revisionNo = 2
        etag = _upload(client, sol_h, exp_id, etag, "DOC-R02")
        sub2 = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={**sol_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert sub2.status_code == 202
        assert sub2.json()["revisionNo"] == 2
        assert sub2.json()["revisionId"] != rev1_id

        # Revision 1 documents remain preserved & queryable (RN-006)
        rev1_docs = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"revisionId": rev1_id},
            headers=sol_h,
        )
        assert rev1_docs.status_code == 200
        assert len(rev1_docs.json()["items"]) == 3


def test_reject_is_terminal_and_enqueues_wf02(test_settings: Settings) -> None:
    seed_custody_world(test_settings)
    stub = StubDocumentAiPort()
    app = create_app(test_settings, ai_port=stub)

    with TestClient(app, raise_server_exceptions=False) as client:
        sol_h = login_headers(client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password)
        eval_h = login_headers(client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password)
        exp_id, rev_id, etag = _prepare_df01_in_evaluation(client, app, sol_h)

        rej = client.post(
            f"/api/v1/expedients/{exp_id}/review",
            headers={**eval_h, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            json={
                "revisionId": rev_id,
                "inputSeq": 1,
                "decision": "REJECT",
                "reason": "Gasto no elegible por política interna",
            },
        )
        assert rej.status_code == 200
        assert rej.json()["state"] == "RECHAZADO"
        assert rej.json()["rpaJobId"] is None

        # Cannot resubmit after RECHAZADO
        sub_after = client.post(
            f"/api/v1/expedients/{exp_id}/submit",
            headers={
                **sol_h,
                "If-Match": rej.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
        )
        assert sub_after.status_code == 409

        with app.state.db.read_session() as session:
            notif = session.query(Notification).first()
            assert notif is not None and notif.workflow == "WF-02"
