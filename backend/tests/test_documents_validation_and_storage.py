"""Tests for RN-004 document validation, hostile files, path security, rollback, and orphans."""

import hashlib
import os
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.constants import MAX_DOCUMENT_SIZE_BYTES, AllowedMediaType
from app.db.models import AuditLog, Document, Expedient, IdempotencyRequest
from app.db.session import DatabaseManager
from app.main import create_app
from app.modules.documents import service as documents_service_module
from app.modules.documents.storage import DocumentStorage, StorageError, StorageSecurityError
from tests.document_fixtures import (
    SYNTHETIC_CREDS,
    build_encrypted_pdf,
    build_synthetic_image,
    build_synthetic_pdf,
    create_draft,
    login_headers,
    seed_custody_world,
)


def _list_blob_files(storage_root: Path) -> list[Path]:
    blobs_dir = storage_root / "blobs"
    if not blobs_dir.exists():
        return []
    return [p for p in blobs_dir.rglob("*") if p.is_file()]


def _list_tmp_files(storage_root: Path) -> list[Path]:
    tmp_dir = storage_root / ".tmp"
    if not tmp_dir.exists():
        return []
    return [p for p in tmp_dir.iterdir() if p.is_file()]


def test_fake_mime_and_deceptive_extensions_rejected_with_415_and_no_artifacts(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    valid_pdf = build_synthetic_pdf(pages=1)
    valid_png = build_synthetic_image(fmt="PNG")
    valid_jpg = build_synthetic_image(fmt="JPEG")
    plain_text = b"not actually a pdf file at all"
    html_payload = b"<html><body><script>alert(1)</script></body></html>"

    cases = [
        ("fake-text.pdf", plain_text, "application/pdf"),
        ("fake-html.pdf", html_payload, "application/pdf"),
        ("png-claimed-pdf.pdf", valid_png, "application/pdf"),
        ("png-wrong-mime.png", valid_png, "application/pdf"),
        ("png-as-pdf-ext.pdf", valid_png, "image/png"),
        ("jpg-as-png-ext.png", valid_jpg, "image/jpeg"),
        ("pdf-as-exe.exe", valid_pdf, "application/pdf"),
        ("pdf-as-html.html", valid_pdf, "application/octet-stream"),
    ]

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")

        for filename, content, content_type in cases:
            resp = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": (filename, content, content_type)},
            )
            assert resp.status_code == 415, f"Case {filename} returned {resp.status_code}"
            body = resp.json()
            assert body["code"] == "UNSUPPORTED_MEDIA"
            uuid.UUID(body["correlationId"])

        # Non-multipart content-type also rejected with 415
        r_json = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            json={"docType": "DOC-R01"},
        )
        assert r_json.status_code == 415
        assert r_json.json()["code"] == "UNSUPPORTED_MEDIA"

    # Zero persisted documents, zero blobs, zero leftover temp files, version unchanged
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            assert session.scalars(select(Document)).all() == []
            exp = session.get(Expedient, exp_id)
            assert exp is not None and exp.version == 1
    finally:
        manager.dispose()
    assert _list_blob_files(test_settings.document_storage_path) == []
    assert _list_tmp_files(test_settings.document_storage_path) == []


def test_empty_corrupt_encrypted_and_malformed_uploads_rejected_with_no_db_rows(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    corrupt_pdf = b"%PDF-1.7\n1 0 obj\n<< /broken >>\n%%EOF"
    valid_png = build_synthetic_image(fmt="PNG", size=(100, 100))
    truncated_png = valid_png[: len(valid_png) // 2]
    valid_jpg = build_synthetic_image(fmt="JPEG", size=(100, 100))
    truncated_jpg = valid_jpg[: len(valid_jpg) // 2]
    user_encrypted_pdf = build_encrypted_pdf(user_pw="u1234", owner_pw="o1234")
    owner_only_encrypted_pdf = build_encrypted_pdf(user_pw="", owner_pw="owner-lock")

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")

        invalid_cases = [
            ("empty.pdf", b"", "application/pdf", "EMPTY_FILE"),
            ("corrupt.pdf", corrupt_pdf, "application/pdf", "CORRUPT_PDF"),
            ("truncated.png", truncated_png, "image/png", "CORRUPT_IMAGE"),
            ("truncated.jpg", truncated_jpg, "image/jpeg", "CORRUPT_IMAGE"),
            ("locked-user.pdf", user_encrypted_pdf, "application/pdf", "ENCRYPTED_PDF"),
            ("locked-owner.pdf", owner_only_encrypted_pdf, "application/pdf", "ENCRYPTED_PDF"),
        ]

        for filename, content, content_type, expected_field_code in invalid_cases:
            resp = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": (filename, content, content_type)},
            )
            assert resp.status_code == 422, f"{filename} expected 422 got {resp.status_code}"
            body = resp.json()
            assert body["code"] == "INVALID_INPUT"
            assert body["fields"] == [{"field": "file", "code": expected_field_code}]

        # Extra forbidden form field (`additionalProperties: false`) -> 422
        r_extra = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01", "ownerId": "00000000-0000-4000-8000-000000000099"},
            files={"file": ("ok.pdf", build_synthetic_pdf(pages=1), "application/pdf")},
        )
        assert r_extra.status_code == 422
        assert r_extra.json()["code"] == "INVALID_INPUT"

        # Missing docType -> 422
        r_no_doctype = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            files={"file": ("ok.pdf", build_synthetic_pdf(pages=1), "application/pdf")},
        )
        assert r_no_doctype.status_code == 422

        # Malformed multipart body (broken boundary) -> 400 BAD_REQUEST
        r_malformed = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
                "Content-Type": "multipart/form-data; boundary=broken-boundary",
            },
            content=b'--broken-boundary\r\nContent-Disposition: form-data; name="docType"\r\n',
        )
        assert r_malformed.status_code == 400
        assert r_malformed.json()["code"] == "BAD_REQUEST"

    assert _list_blob_files(test_settings.document_storage_path) == []
    assert _list_tmp_files(test_settings.document_storage_path) == []


def test_exact_byte_and_page_boundaries_and_overflow_rejections(
    test_settings: Settings,
) -> None:
    seed_custody_world(test_settings)
    exact_10mb_pdf = build_synthetic_pdf(pages=1, exact_size_bytes=MAX_DOCUMENT_SIZE_BYTES)
    oversize_10mb_plus_1 = exact_10mb_pdf + b"X"
    exact_10_pages_pdf = build_synthetic_pdf(pages=10)
    eleven_pages_pdf = build_synthetic_pdf(pages=11)
    # 7000x7000 PNG = 49,000,000 pixels > 40,000,000 cap (tiny compressed file, huge decoded RAM)
    pixel_bomb_png = build_synthetic_image(fmt="PNG", size=(7000, 7000), color=(255, 255, 255))

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")

        # 1. Exact 10,000,000 bytes -> 201 Created
        r_exact_bytes = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("exact-10mb.pdf", exact_10mb_pdf, "application/pdf")},
        )
        assert r_exact_bytes.status_code == 201
        assert r_exact_bytes.json()["sizeBytes"] == MAX_DOCUMENT_SIZE_BYTES
        assert r_exact_bytes.json()["sha256"] == hashlib.sha256(exact_10mb_pdf).hexdigest()
        etag = r_exact_bytes.headers["etag"]

        # 2. 10,000,001 bytes -> 413 FILE_TOO_LARGE
        r_over_bytes = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R02"},
            files={"file": ("over-10mb.pdf", oversize_10mb_plus_1, "application/pdf")},
        )
        assert r_over_bytes.status_code == 413
        assert r_over_bytes.json()["code"] == "FILE_TOO_LARGE"

        # 3. Exact 10 pages -> 201 Created
        r_exact_pages = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R02"},
            files={"file": ("ten-pages.pdf", exact_10_pages_pdf, "application/pdf")},
        )
        assert r_exact_pages.status_code == 201
        assert r_exact_pages.json()["pages"] == 10
        etag = r_exact_pages.headers["etag"]

        # 4. 11 pages -> 422 INVALID_INPUT (PDF_TOO_MANY_PAGES)
        r_eleven_pages = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R03"},
            files={"file": ("eleven-pages.pdf", eleven_pages_pdf, "application/pdf")},
        )
        assert r_eleven_pages.status_code == 422
        assert r_eleven_pages.json()["fields"] == [{"field": "file", "code": "PDF_TOO_MANY_PAGES"}]

        # 5. Disproportionate pixel-bomb PNG -> 422 IMAGE_DIMENSIONS_EXCEEDED
        r_bomb = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R03"},
            files={"file": ("bomb.png", pixel_bomb_png, "image/png")},
        )
        assert r_bomb.status_code == 422
        assert r_bomb.json()["fields"] == [{"field": "file", "code": "IMAGE_DIMENSIONS_EXCEEDED"}]

    assert len(_list_blob_files(test_settings.document_storage_path)) == 2
    assert _list_tmp_files(test_settings.document_storage_path) == []


def test_hostile_filenames_and_storage_path_traversal_and_symlink_guards(
    test_settings: Settings,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_custody_world(test_settings)
    valid_pdf = build_synthetic_pdf(pages=1)
    hostile_names = [
        "../../etc/passwd.pdf",
        "..\\..\\Windows\\System32\\evil.pdf",
        "recibo\r\nX-Injected: pwned.pdf",
        "null\x00byte.pdf",
        f"{'a' * 350}.pdf",
    ]

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")
        doc_ids: list[str] = []

        for hostile in hostile_names:
            resp = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": (hostile, valid_pdf, "application/pdf")},
            )
            assert resp.status_code == 201
            doc_ids.append(resp.json()["id"])
            etag = resp.headers["etag"]

        listing = client.get(
            f"/api/v1/expedients/{exp_id}/documents",
            params={"includeVersions": "true"},
            headers=sol_headers,
        )
        assert listing.status_code == 200
        for item in listing.json()["items"]:
            name = item["originalName"]
            assert ".." not in name
            assert "/" not in name
            assert "\\" not in name
            assert "\r" not in name
            assert "\n" not in name
            assert "\x00" not in name
            assert 1 <= len(name) <= 255

        # Verify Content-Disposition has zero header injection
        for doc_id in doc_ids:
            dl = client.get(f"/api/v1/documents/{doc_id}/content", headers=sol_headers)
            assert dl.status_code == 200
            assert "x-injected" not in {k.lower() for k in dl.headers}
            assert "\r" not in dl.headers["content-disposition"]
            assert "\n" not in dl.headers["content-disposition"]

    # Verify DB storage_key is strictly server-generated UUID path distinct from document.id
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            docs = session.scalars(select(Document)).all()
            assert len(docs) == len(hostile_names)
            for doc in docs:
                assert doc.id not in doc.storage_key
                assert doc.storage_key.startswith("blobs/")
                assert "passwd" not in doc.storage_key
                assert "evil" not in doc.storage_key
    finally:
        manager.dispose()

    # Direct storage security tests: path traversal, absolute path, null byte, symlink escape
    storage = DocumentStorage(test_settings.document_storage_path)
    storage.ensure_directories()
    for bad_key in (
        "../outside.pdf",
        "blobs/../../etc/passwd",
        "/etc/passwd",
        "C:\\Windows\\win.ini",
        "blobs/aa/bb/file\x00.pdf",
        "blobs/aa/bb/not-a-uuid.pdf",
    ):
        with pytest.raises(StorageSecurityError):
            storage.resolve_blob_path(bad_key)

    # Symlink escape check: deterministic guard test + OS-native symlink check when permitted
    outside_secret = tmp_path / "outside_secret.pdf"
    outside_secret.write_bytes(valid_pdf)
    fake_key = storage.generate_storage_key(AllowedMediaType.PDF)
    symlink_target = storage.root_path / Path(fake_key)
    symlink_target.parent.mkdir(parents=True, exist_ok=True)
    symlink_target.write_bytes(valid_pdf)

    original_is_symlink = Path.is_symlink

    def _pretend_symlink(path_self: Path) -> bool:
        if path_self == symlink_target:
            return True
        return original_is_symlink(path_self)

    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", _pretend_symlink)
        with pytest.raises(StorageSecurityError):
            storage.resolve_blob_path(fake_key)
    symlink_target.unlink(missing_ok=True)

    try:
        os.symlink(str(outside_secret), str(symlink_target))
    except OSError:
        # Windows without Developer Mode blocks unprivileged symlinks; guard already verified above.
        pass
    else:
        with pytest.raises(StorageSecurityError):
            storage.resolve_blob_path(fake_key)
        symlink_target.unlink(missing_ok=True)


def test_storage_failure_db_rollback_compensation_and_safe_orphan_reconciliation(
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_custody_world(test_settings)
    valid_pdf = build_synthetic_pdf(pages=1, text_prefix="Compensation Test")
    valid_png = build_synthetic_image(fmt="PNG")

    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as client:
        sol_headers = login_headers(
            client, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        exp_id, etag = create_draft(client, sol_headers, "DF-01")

        # 1. Storage failure during promotion -> 503, zero DB rows, zero temp leftovers
        def _boom_promote(*_args: object, **_kwargs: object) -> str:
            raise StorageError("Simulated disk full")

        with monkeypatch.context() as mp:
            mp.setattr(application.state.document_storage, "promote_temp_to_blob", _boom_promote)
            r_storage_err = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": ("disk-full.pdf", valid_pdf, "application/pdf")},
            )
            assert r_storage_err.status_code == 503
            assert r_storage_err.json()["code"] == "UNAVAILABLE"
            assert str(test_settings.document_storage_path) not in r_storage_err.text

        assert _list_blob_files(test_settings.document_storage_path) == []
        assert _list_tmp_files(test_settings.document_storage_path) == []

        # 2. Failure inside SQLite commit AFTER promotion (audit RN-020 crash) ->
        #    full DB rollback + immediate blob compensation (0 blobs, 0 rows, version still 1)
        def _boom_audit(*_args: object, **_kwargs: object) -> None:
            raise RuntimeError("Simulated RN-020 audit write crash")

        with monkeypatch.context() as mp:
            mp.setattr(documents_service_module, "audit_document_uploaded", _boom_audit)
            r_db_crash = client.post(
                f"/api/v1/expedients/{exp_id}/documents",
                headers={
                    **sol_headers,
                    "If-Match": etag,
                    "Idempotency-Key": str(uuid.uuid4()),
                },
                data={"docType": "DOC-R01"},
                files={"file": ("rollback.pdf", valid_pdf, "application/pdf")},
            )
            assert r_db_crash.status_code == 503
            assert r_db_crash.json()["code"] == "UNAVAILABLE"

        manager = DatabaseManager(test_settings.database_path)
        try:
            with manager.read_session() as session:
                assert session.scalars(select(Document)).all() == []
                upload_idem_rows = session.scalars(
                    select(IdempotencyRequest).where(
                        IdempotencyRequest.operation_key.like("%/documents")
                    )
                ).all()
                assert upload_idem_rows == []
                exp = session.get(Expedient, exp_id)
                assert exp is not None and exp.version == 1
        finally:
            manager.dispose()
        assert _list_blob_files(test_settings.document_storage_path) == []
        assert _list_tmp_files(test_settings.document_storage_path) == []

        # 3. Upload a real referenced original that MUST survive orphan cleanup
        r_good = client.post(
            f"/api/v1/expedients/{exp_id}/documents",
            headers={
                **sol_headers,
                "If-Match": etag,
                "Idempotency-Key": str(uuid.uuid4()),
            },
            data={"docType": "DOC-R01"},
            files={"file": ("real-original.png", valid_png, "image/png")},
        )
        assert r_good.status_code == 201
        good_doc_id = r_good.json()["id"]
        good_sha = r_good.json()["sha256"]

    # 4. Simulate a crash-orphaned blob + stale temp file alongside the real referenced blob
    storage = DocumentStorage(test_settings.document_storage_path)
    orphan_key = storage.generate_storage_key(AllowedMediaType.PDF)
    orphan_path = storage.root_path / Path(orphan_key)
    orphan_path.parent.mkdir(parents=True, exist_ok=True)
    orphan_path.write_bytes(valid_pdf)
    stale_tmp = storage.tmp_dir / f"upload-{uuid.uuid4()}.part"
    stale_tmp.write_bytes(b"partial-crash-data")
    old_ts = time.time() - 600
    os.utime(orphan_path, (old_ts, old_ts))
    os.utime(stale_tmp, (old_ts, old_ts))

    assert len(_list_blob_files(test_settings.document_storage_path)) == 2
    assert len(_list_tmp_files(test_settings.document_storage_path)) == 1

    # Restart app: startup lifespan reconciliation must purge orphans and preserve referenced blob
    restarted_app = create_app(test_settings)
    with TestClient(restarted_app, raise_server_exceptions=False) as client2:
        assert not orphan_path.exists()
        assert not stale_tmp.exists()
        assert len(_list_blob_files(test_settings.document_storage_path)) == 1
        assert _list_tmp_files(test_settings.document_storage_path) == []

        sol_headers2 = login_headers(
            client2, "solicitante.sintetico", SYNTHETIC_CREDS.solicitante_password
        )
        dl = client2.get(f"/api/v1/documents/{good_doc_id}/content", headers=sol_headers2)
        assert dl.status_code == 200
        assert dl.content == valid_png
        assert hashlib.sha256(dl.content).hexdigest() == good_sha

    # Verify reconciliation audit event recorded
    manager = DatabaseManager(test_settings.database_path)
    try:
        with manager.read_session() as session:
            reconcile_audits = session.scalars(
                select(AuditLog).where(AuditLog.action == "DOCUMENT_ORPHANS_RECONCILED")
            ).all()
            assert len(reconcile_audits) >= 1
    finally:
        manager.dispose()
