"""Tests for IMP-011 custody API: uploads, versioning RN-006, E02, A04/A05, concurrency, RN-020."""

import hashlib
import json
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.time import format_utc_iso, utc_now
from app.db.models import AuditLog, Document, Expedient, IdempotencyRequest
from app.db.session import DatabaseManager
from app.main import create_app
from tests.document_fixtures import (
    SYNTHETIC_CREDS,
    build_synthetic_image,
    build_synthetic_pdf,
    create_draft,
    login_headers,
    seed_custody_world,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_valid_pdf_jpg_png_uploads_df01_df02_catalog_validation_and_openapi_contract(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    doc_required = set(spec["components"]["schemas"]["Document"]["required"])
    doc_list_item_required = set(spec["components"]["schemas"]["DocumentListItem"]["required"])
    doc_page_required = set(spec["components"]["schemas"]["DocumentPage"]["required"])
    etag_pattern = re.compile(spec["components"]["headers"]["ETag"]["schema"]["pattern"])

    pdf_bytes = build_synthetic_pdf(pages=2, text_prefix="Solicitud DF-01")
    jpg_bytes = build_synthetic_image(fmt="JPEG", size=(120, 80), color=(200, 50, 50))
    png_bytes = build_synthetic_image(fmt="PNG", size=(100, 100), color=(40, 160, 80))

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        df01_id, etag1 = create_draft(client, sol_headers, "DF-01")
        df02_id, etag2 = create_draft(client, sol_headers, "DF-02")

        # DF-01: DOC-R01 (PDF), DOC-R02 (JPG), DOC-R03 (PNG)
        r_r01 = client.post(
            f"/api/v1/expedients/{df01_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("solicitud-reembolso.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_r01.status_code == 201
        assert etag_pattern.fullmatch(r_r01.headers["etag"])
        assert r_r01.headers["etag"] == '"v2"'
        b_r01 = r_r01.json()
        assert set(b_r01.keys()) == doc_required
        assert b_r01["docType"] == "DOC-R01"
        assert b_r01["version"] == 1
        assert b_r01["mediaType"] == "application/pdf"
        assert b_r01["sizeBytes"] == len(pdf_bytes)
        assert b_r01["sha256"] == hashlib.sha256(pdf_bytes).hexdigest()
        assert b_r01["pages"] == 2
        assert b_r01["expedientVersion"] == 2

        r_r02 = client.post(
            f"/api/v1/expedients/{df01_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_r01.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R02"},
            files={"file": ("comprobante.jpg", jpg_bytes, "image/jpeg")},
        )
        assert r_r02.status_code == 201
        assert r_r02.headers["etag"] == '"v3"'
        b_r02 = r_r02.json()
        assert set(b_r02.keys()) == doc_required
        assert b_r02["mediaType"] == "image/jpeg"
        assert b_r02["pages"] is None
        assert b_r02["expedientVersion"] == 3

        # Also verify Blob without filename extension ("blob") works cleanly for IMP-012 FormData
        r_r03 = client.post(
            f"/api/v1/expedients/{df01_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_r02.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R03"},
            files={"file": ("blob", png_bytes, "image/png")},
        )
        assert r_r03.status_code == 201
        assert r_r03.headers["etag"] == '"v4"'
        assert r_r03.json()["mediaType"] == "image/png"
        assert r_r03.json()["pages"] is None

        # Wrong docType for DF-01 (DOC-C01 belongs to DF-02) -> 422
        r_wrong_slot_df01 = client.post(
            f"/api/v1/expedients/{df01_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_r03.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-C01"},
            files={"file": ("cot.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_wrong_slot_df01.status_code == 422
        assert r_wrong_slot_df01.json()["fields"] == [
            {"field": "docType", "code": "INVALID_DOCUMENT_TYPE"}
        ]

        # DF-02: DOC-C01 (PDF) and DOC-C02 (PNG) valid; DOC-R01 rejected -> 422
        r_c01 = client.post(
            f"/api/v1/expedients/{df02_id}/documents",
            headers={**sol_headers, "If-Match": etag2, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-C01"},
            files={"file": ("solicitud-compra.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_c01.status_code == 201
        r_c02 = client.post(
            f"/api/v1/expedients/{df02_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_c01.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-C02"},
            files={"file": ("cotizacion.png", png_bytes, "image/png")},
        )
        assert r_c02.status_code == 201

        r_wrong_slot_df02 = client.post(
            f"/api/v1/expedients/{df02_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_c02.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("wrong.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_wrong_slot_df02.status_code == 422

        # Unknown docType -> 422
        r_unknown = client.post(
            f"/api/v1/expedients/{df02_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r_c02.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-Z99"},
            files={"file": ("unknown.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_unknown.status_code == 422

        # E02 DocumentPage contract validation + zero internal path leakage
        page_resp = client.get(f"/api/v1/expedients/{df01_id}/documents", headers=sol_headers)
        assert page_resp.status_code == 200
        page_body = page_resp.json()
        assert set(page_body.keys()) == doc_page_required
        assert page_body["expedientVersion"] == 4
        assert page_body["nextCursor"] is None
        assert len(page_body["items"]) == 3
        for item in page_body["items"]:
            assert set(item.keys()) == doc_list_item_required
            assert item["active"] is True
            assert "storageKey" not in item
            assert "storage_key" not in item
        assert str(test_settings.document_storage_path) not in page_resp.text

        # Content download checks (bytes, SHA-256, Cache-Control, Content-Type, nosniff)
        for doc_id, expected_bytes, expected_mime in (
            (b_r01["id"], pdf_bytes, "application/pdf"),
            (b_r02["id"], jpg_bytes, "image/jpeg"),
            (r_r03.json()["id"], png_bytes, "image/png"),
        ):
            dl = client.get(f"/api/v1/documents/{doc_id}/content", headers=sol_headers)
            assert dl.status_code == 200
            assert dl.headers["content-type"].startswith(expected_mime)
            assert dl.headers["cache-control"] == "private, no-store"
            assert dl.headers["x-content-type-options"] == "nosniff"
            assert dl.content == expected_bytes
            assert (
                hashlib.sha256(dl.content).hexdigest() == hashlib.sha256(expected_bytes).hexdigest()
            )


def test_versioning_rn006_preserves_originals_and_e02_history_filtering_and_pagination(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    v1_pdf = build_synthetic_pdf(pages=1, text_prefix="Version 1 Original")
    v2_pdf = build_synthetic_pdf(pages=2, text_prefix="Version 2 Replacement")
    v3_png = build_synthetic_image(fmt="PNG", size=(80, 60), color=(10, 20, 30))
    r02_jpg = build_synthetic_image(fmt="JPEG", size=(90, 70), color=(120, 80, 40))

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")
        corr_v1 = "00000000-0000-4000-8000-000000002011"
        corr_v2 = "00000000-0000-4000-8000-000000002012"

        r1 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
                "X-Correlation-Id": corr_v1,
            },
            data={"docType": "DOC-R01"},
            files={"file": ("v1.pdf", v1_pdf, "application/pdf")},
        )
        assert r1.status_code == 201 and r1.json()["version"] == 1
        d1_id = r1.json()["id"]

        r2 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r1.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
                "X-Correlation-Id": corr_v2,
            },
            data={"docType": "DOC-R01"},
            files={"file": ("v2.pdf", v2_pdf, "application/pdf")},
        )
        assert r2.status_code == 201 and r2.json()["version"] == 2
        d2_id = r2.json()["id"]
        assert d2_id != d1_id

        r3 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r2.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("v3.png", v3_png, "image/png")},
        )
        assert r3.status_code == 201 and r3.json()["version"] == 3
        d3_id = r3.json()["id"]

        r4 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": r3.headers["etag"],
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R02"},
            files={"file": ("r02.jpg", r02_jpg, "image/jpeg")},
        )
        assert r4.status_code == 201 and r4.json()["version"] == 1
        d4_id = r4.json()["id"]

        # Current view (includeVersions=false): only active latest per slot (d3 and d4)
        cur = client.get(f"/api/v1/expedients/{exp_id}/documents", headers=sol_headers)
        assert cur.status_code == 200
        cur_items = cur.json()["items"]
        assert {item["id"] for item in cur_items} == {d3_id, d4_id}
        assert all(item["active"] is True for item in cur_items)

        # Historical view (includeVersions=true) filtered by docType=DOC-R01 with limit=2 paging
        p1 = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"docType": "DOC-R01", "includeVersions": "true", "limit": 2},
            headers=sol_headers,
        )
        assert p1.status_code == 200
        assert len(p1.json()["items"]) == 2
        next_cursor = p1.json()["nextCursor"]
        assert next_cursor is not None

        # Tampered cursor or changed filter scope -> 422
        r_bad_cursor = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={
                "docType": "DOC-R02",
                "includeVersions": "true",
                "limit": 2,
                "cursor": next_cursor,
            },
            headers=sol_headers,
        )
        assert r_bad_cursor.status_code == 422

        # Valid page 2
        p2 = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={
                "docType": "DOC-R01",
                "includeVersions": "true",
                "limit": 2,
                "cursor": next_cursor,
            },
            headers=sol_headers,
        )
        assert p2.status_code == 200
        assert p2.json()["nextCursor"] is None

        all_r01 = p1.json()["items"] + p2.json()["items"]
        assert len(all_r01) == 3
        active_by_id = {item["id"]: item["active"] for item in all_r01}
        assert active_by_id == {d3_id: True, d2_id: False, d1_id: False}

        # Invalid combination revisionId + includeVersions=true -> 422
        r_combo = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"revisionId": str(uuid.uuid4()), "includeVersions": "true"},
            headers=sol_headers,
        )
        assert r_combo.status_code == 422

        # All historical originals remain preserved and retrievable byte-for-byte
        assert (
            client.get(f"/api/v1/documents/{d1_id}/content", headers=sol_headers).content == v1_pdf
        )
        assert (
            client.get(f"/api/v1/documents/{d2_id}/content", headers=sol_headers).content == v2_pdf
        )
        assert (
            client.get(f"/api/v1/documents/{d3_id}/content", headers=sol_headers).content == v3_png
        )
        assert (
            client.get(f"/api/v1/documents/{d4_id}/content", headers=sol_headers).content == r02_jpg
        )

    # Audit RN-020 verification: DOCUMENT_UPLOADED, DOCUMENT_VERSION_REPLACED, CONTENT_ACCESSED
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            audits = session.scalars(select(AuditLog).where(AuditLog.expedient_id == exp_id)).all()
            actions = [a.action for a in audits]
            assert "DOCUMENT_UPLOADED" in actions
            assert "DOCUMENT_VERSION_REPLACED" in actions
            assert "DOCUMENT_CONTENT_ACCESSED" in actions
            for entry in audits:
                assert "blobs/" not in entry.details
                assert str(test_settings.document_storage_path) not in entry.details
            v1_audit = next(
                a for a in audits if a.subject_id == d1_id and a.action == "DOCUMENT_UPLOADED"
            )
            v2_audit = next(
                a
                for a in audits
                if a.subject_id == d2_id and a.action == "DOCUMENT_VERSION_REPLACED"
            )
            assert v1_audit.correlation_id == corr_v1
            assert v2_audit.correlation_id == corr_v2
    finally:
        manager.dispose()


def test_etag_preconditions_idempotency_replay_conflict_and_expiry(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    pdf_a = build_synthetic_pdf(pages=1, text_prefix="Idempotency A")
    pdf_b = build_synthetic_pdf(pages=1, text_prefix="Idempotency B")

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag1 = create_draft(client, sol_headers, "DF-01")

        # 1. Missing If-Match -> 428 VERSION_REQUIRED
        r_428 = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_428.status_code == 428
        assert r_428.json()["code"] == "VERSION_REQUIRED"

        # 2. Malformed If-Match -> 422 INVALID_INPUT
        r_bad_etag = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": 'W/"v1"',
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_bad_etag.status_code == 422

        # 3. Missing Idempotency-Key -> 422 INVALID_INPUT
        r_no_key = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_no_key.status_code == 422

        # 4. Initial upload succeeds -> 201, ETag "v2"
        idem_key = str(uuid.uuid4())
        r_ok = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": idem_key},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_ok.status_code == 201
        assert r_ok.headers["etag"] == '"v2"'
        original_body = r_ok.json()

        # 5. Exact replay with SAME Idempotency-Key and original If-Match "v1" (now older than v2!)
        #    MUST replay 201 with identical response without creating a second version or blob (A05)
        r_replay = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": idem_key},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_replay.status_code == 201
        assert r_replay.headers["etag"] == '"v2"'
        assert r_replay.json() == original_body

        # 6. Same Idempotency-Key with DIFFERENT file bytes -> 409 CONFLICT
        r_conflict = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": idem_key},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_b, "application/pdf")},
        )
        assert r_conflict.status_code == 409
        assert r_conflict.json()["code"] == "CONFLICT"

        # 7. Stale If-Match "v1" with NEW Idempotency-Key -> 412 STALE_VERSION
        r_stale = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": str(uuid.uuid4())},
            data={"docType": "DOC-R01"},
            files={"file": ("b.pdf", pdf_b, "application/pdf")},
        )
        assert r_stale.status_code == 412
        assert r_stale.json()["code"] == "STALE_VERSION"

        # 8. Expire the 24h idempotency record and verify stale ETag now returns 412,
        #    while reusing the expired key with current ETag "v2" succeeds as version 2.
        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.transaction_scope() as session:
                row = session.scalar(
                    select(IdempotencyRequest).where(IdempotencyRequest.idempotency_key == idem_key)
                )
                assert row is not None
                row.expires_at = format_utc_iso(utc_now() - timedelta(hours=1))
        finally:
            manager.dispose()

        r_expired_stale = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": etag1, "Idempotency-Key": idem_key},
            data={"docType": "DOC-R01"},
            files={"file": ("a.pdf", pdf_a, "application/pdf")},
        )
        assert r_expired_stale.status_code == 412

        r_expired_fresh = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={**sol_headers, "If-Match": '"v2"', "Idempotency-Key": idem_key},
            data={"docType": "DOC-R01"},
            files={"file": ("b.pdf", pdf_b, "application/pdf")},
        )
        assert r_expired_fresh.status_code == 201
        assert r_expired_fresh.json()["version"] == 2
        assert r_expired_fresh.headers["etag"] == '"v3"'

    # Verify only 2 documents & 2 blobs exist (zero duplicates from replay/conflicts)
    blobs = [p for p in (test_settings.document_storage_path / "blobs").rglob("*") if p.is_file()]
    assert len(blobs) == 2


def test_concurrent_uploads_enforce_single_cas_winner_and_idempotent_deduplication(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    pdf_bytes = build_synthetic_pdf(pages=1, text_prefix="Concurrency Test")

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )

        # Scenario A: 2 concurrent uploads with DIFFERENT Idempotency-Keys and SAME If-Match "v1"
        exp_a, etag_a = create_draft(client, sol_headers, "DF-01")

        def _upload_distinct(idx: int) -> int:
            resp = client.post(
                f"/api/v1/expedients/{exp_a}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag_a,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": (f"race-{idx}.pdf", pdf_bytes, "application/pdf")},
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses_a = sorted(pool.map(_upload_distinct, [1, 2]))
        assert statuses_a == [201, 412]

        # Scenario B: 2 concurrent identical retries with SAME Idempotency-Key and SAME If-Match
        exp_b, etag_b = create_draft(client, sol_headers, "DF-01")
        shared_key = str(uuid.uuid4())

        def _upload_same(_idx: int) -> tuple[int, str]:
            resp = client.post(
                f"/api/v1/expedients/{exp_b}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag_b,
                    "Idempotency-Key": shared_key,
                },
                data={"docType": "DOC-R01"},
                files={"file": ("retry.pdf", pdf_bytes, "application/pdf")},
            )
            return resp.status_code, resp.json().get("id", "")

        with ThreadPoolExecutor(max_workers=2) as pool:
            results_b = list(pool.map(_upload_same, [1, 2]))
        assert all(status == 201 for status, _ in results_b)
        assert results_b[0][1] == results_b[1][1]

    # Verify DB and blob counts: exactly 1 document & 1 blob per expedient (zero orphans!)
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            docs_a = session.scalars(select(Document).where(Document.expedient_id == exp_a)).all()
            docs_b = session.scalars(select(Document).where(Document.expedient_id == exp_b)).all()
            assert len(docs_a) == 1
            assert len(docs_b) == 1
            assert session.get(Expedient, exp_a).version == 2  # type: ignore[union-attr]
            assert session.get(Expedient, exp_b).version == 2  # type: ignore[union-attr]
    finally:
        manager.dispose()

    blobs = [p for p in (test_settings.document_storage_path / "blobs").rglob("*") if p.is_file()]
    assert len(blobs) == 2
