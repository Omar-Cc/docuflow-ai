"""Tests for IMP-011 authorization matrix, non-disclosure 404, revision visibility, and states."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import PublicState
from app.core.time import format_utc_iso
from app.db.models import AuditLog, DocumentRevision, Expedient, RevisionDocument
from app.db.session import DatabaseManager
from app.main import create_app
from tests.document_fixtures import (
    ADMIN_1_ID,
    EVAL_2_ID,
    EVAL_2_PASSWORD,
    SOL_1_ID,
    SOL_2_PASSWORD,
    SYNTHETIC_CREDS,
    build_synthetic_pdf,
    create_draft,
    login_headers,
    seed_custody_world,
)


def test_unauthenticated_401_and_role_forbidden_403_and_technical_token_rejection(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    pdf_bytes = build_synthetic_pdf(pages=1)

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        eval_headers = login_headers(
            client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password
        )
        admin_headers = login_headers(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")
        uploaded = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        )
        assert uploaded.status_code == 201
        doc_id = uploaded.json()["id"]

        # Unauthenticated -> 401 on all 3 endpoints
        assert client.post(f"/api/v1/expedients/{exp_id}/documents").status_code == 401
        assert client.get(f"/api/v1/expedients/{exp_id}/documents").status_code == 401
        assert client.get(f"/api/v1/documents/{doc_id}/content").status_code == 401

        # EVALUADOR and ADMINISTRADOR cannot upload documents -> 403 FORBIDDEN
        for headers in (eval_headers, admin_headers):
            r = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **headers,
                    "If-Match": uploaded.headers["etag"],
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R02"},
                files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
            )
            assert r.status_code == 403
            assert r.json()["code"] == "FORBIDDEN"

        # Technical tokens cannot call human document routes -> 403 FORBIDDEN
        tech_headers = {
            "Authorization": f"Bearer {test_settings.uipath_api_token.get_secret_value()}"  # type: ignore[union-attr]
        }
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/documents", headers=tech_headers).status_code
            == 403
        )
        assert (
            client.get(f"/api/v1/documents/{doc_id}/content", headers=tech_headers).status_code
            == 403
        )


def test_cross_owner_admin_out_of_scope_and_unsubmitted_draft_isolation_return_404(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    pdf_v1 = build_synthetic_pdf(pages=1, text_prefix="Submitted Revision 1")
    pdf_v2 = build_synthetic_pdf(pages=1, text_prefix="Unsubmitted Draft in Observado")

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol1_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        sol2_headers = login_headers(client, "solicitante2.sintetico", SOL_2_PASSWORD)
        eval1_headers = login_headers(
            client, "evaluador.sintetico", SYNTHETIC_CREDS.evaluador_password
        )
        eval2_headers = login_headers(client, "evaluador2.sintetico", EVAL_2_PASSWORD)
        admin_headers = login_headers(
            client, "administrador.sintetico", SYNTHETIC_CREDS.administrador_password
        )

        exp_id, etag = create_draft(client, sol1_headers, "DF-01")
        r_v1 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol1_headers, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("v1.pdf", pdf_v1, "application/pdf")},
        )
        assert r_v1.status_code == 201
        d1_id = r_v1.json()["id"]

        # 1. Foreign SOLICITANTE (sol2) -> 404 uniform on upload, list, and content
        assert (
            client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol2_headers,
                    "If-Match": r_v1.headers["etag"],
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": ("hack.pdf", pdf_v1, "application/pdf")},
            ).status_code
            == 404
        )
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/documents", headers=sol2_headers).status_code
            == 404
        )
        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=sol2_headers).status_code
            == 404
        )

        # 2. Unassigned ADMINISTRADOR has NO universal document access -> 404 uniform
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/documents", headers=admin_headers).status_code
            == 404
        )
        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=admin_headers).status_code
            == 404
        )

        # 3. Unassigned EVALUADOR (eval2) -> 404 uniform
        assert (
            client.get(f"/api/v1/expedients/{exp_id}/documents", headers=eval2_headers).status_code
            == 404
        )
        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=eval2_headers).status_code
            == 404
        )

        # 4. Assigned EVALUADOR (eval1) while expedient is unsubmitted BORRADOR:
        #    sees empty submitted snapshot and CANNOT download unsubmitted draft -> 404
        eval_list_draft = client.get(
            f"/api/v1/expedients/{exp_id}/documents", headers=eval1_headers
        )
        assert eval_list_draft.status_code == 200
        assert eval_list_draft.json()["items"] == []
        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=eval1_headers).status_code
            == 404
        )

        # 5. Pin d1 in submitted Revision 1 and move expedient to OBSERVADO so sol1 uploads v2
        rev1_id = str(uuid.uuid4())
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                session.add(
                    DocumentRevision(
                        id=rev1_id,
                        expedient_id=exp_id,
                        revision_no=1,
                        submitted_by=SOL_1_ID,
                        submitted_at=format_utc_iso(),
                    )
                )
                session.flush()
                session.add(
                    RevisionDocument(
                        revision_id=rev1_id,
                        expedient_id=exp_id,
                        doc_type="DOC-R01",
                        document_id=d1_id,
                    )
                )
                exp = session.get(Expedient, exp_id)
                assert exp is not None
                exp.current_revision_no = 1
                exp.state = PublicState.OBSERVADO.value
        finally:
            manager.dispose()

        # Sol1 uploads replacement v2 in OBSERVADO -> allowed (201)
        r_v2 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol1_headers,
                "If-Match": r_v1.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("v2.pdf", pdf_v2, "application/pdf")},
        )
        assert r_v2.status_code == 201
        d2_id = r_v2.json()["id"]

        # Sol1 in OBSERVADO sees v2 as active in default view, and rev1 view returns d1
        sol_default = client.get(f"/api/v1/expedients/{exp_id}/documents", headers=sol1_headers)
        assert [item["id"] for item in sol_default.json()["items"]] == [d2_id]
        sol_rev1 = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"revisionId": rev1_id},
            headers=sol1_headers,
        )
        assert [item["id"] for item in sol_rev1.json()["items"]] == [d1_id]

        # Assigned evaluator sees ONLY submitted d1 (both default & includeVersions=true)
        # and can download d1 (200), while unsubmitted d2 stays hidden (404)
        eval_default = client.get(f"/api/v1/expedients/{exp_id}/documents", headers=eval1_headers)
        assert [item["id"] for item in eval_default.json()["items"]] == [d1_id]
        eval_hist = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"includeVersions": "true"},
            headers=eval1_headers,
        )
        assert [item["id"] for item in eval_hist.json()["items"]] == [d1_id]
        dl_eval_d1 = client.get(f"/api/v1/documents/{d1_id}/content", headers=eval1_headers)
        assert dl_eval_d1.status_code == 200
        assert dl_eval_d1.content == pdf_v1
        assert (
            client.get(f"/api/v1/documents/{d2_id}/content", headers=eval1_headers).status_code
            == 404
        )

        # 6. Reassign expedient to ADMINISTRADOR -> admin now accesses submitted d1 (200)
        #    while deassigned eval1 immediately loses access (404)
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                exp = session.get(Expedient, exp_id)
                assert exp is not None
                exp.assignee_id = ADMIN_1_ID
        finally:
            manager.dispose()

        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=eval1_headers).status_code
            == 404
        )
        dl_admin_d1 = client.get(f"/api/v1/documents/{d1_id}/content", headers=admin_headers)
        assert dl_admin_d1.status_code == 200
        assert dl_admin_d1.content == pdf_v1
        assert (
            client.get(f"/api/v1/documents/{d2_id}/content", headers=admin_headers).status_code
            == 404
        )

        # Verify no destructive DELETE or public static routes exist
        assert client.delete(f"/api/v1/documents/{d1_id}", headers=sol1_headers).status_code == 404
        assert (
            client.delete(f"/api/v1/documents/{d1_id}/content", headers=sol1_headers).status_code
            == 405
        )
        assert client.get("/documents/blobs/test.pdf").status_code == 404

    # Verify denied accesses were audited cleanly
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            denied = session.scalars(
                select(AuditLog).where(AuditLog.action == "AUTHZ_ACCESS_DENIED")
            ).all()
            assert len(denied) >= 5
    finally:
        manager.dispose()


@pytest.mark.parametrize(
    "blocked_state",
    [
        PublicState.PRESENTADO,
        PublicState.EN_PROCESAMIENTO_IA,
        PublicState.EN_EVALUACION,
        PublicState.APROBADO,
        PublicState.RECHAZADO,
        PublicState.PENDIENTE_REGISTRO,
        PublicState.REGISTRO_EN_PROCESO,
        PublicState.ERROR_RPA,
        PublicState.REGISTRADO,
    ],
)
def test_non_mutable_expedient_states_reject_uploads_with_409_conflict(
    test_settings: Settings,
    blocked_state: PublicState,
) -> None:
    seed_custody_world(test_settings)
    pdf_bytes = build_synthetic_pdf(pages=1)

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")

        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                exp = session.get(Expedient, exp_id)
                assert exp is not None
                exp.state = blocked_state.value
        finally:
            manager.dispose()

        resp = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("blocked.pdf", pdf_bytes, "application/pdf")},
        )
        assert resp.status_code == 409
        assert resp.json()["code"] == "CONFLICT"

    # Also verify unassigned evaluator ID constant isn't unused / keeps clean isolation
    assert EVAL_2_ID != ADMIN_1_ID
