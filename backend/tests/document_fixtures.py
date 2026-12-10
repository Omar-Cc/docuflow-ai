"""Synthetic document builders and shared test helpers for IMP-011 (100% synthetic, zero PII)."""

import io
import uuid

import pymupdf
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.core.constants import HumanRole
from app.db.session import DatabaseManager
from app.modules.identity.passwords import PasswordService
from app.modules.identity.repository import UserRepository
from app.modules.identity.seed import SeedCredentials, seed_initial_users
from app.modules.procedures.seed import seed_procedure_catalog

SYNTHETIC_CREDS = SeedCredentials(
    solicitante_password="Synthetic!Solicitante#2026",  # noqa: S106
    evaluador_password="Synthetic!Evaluador#2026",  # noqa: S106
    administrador_password="Synthetic!Administrador#2026",  # noqa: S106
)

SOL_1_ID = "00000000-0000-4000-8000-000000000008"
EVAL_1_ID = "00000000-0000-4000-8000-000000000009"
ADMIN_1_ID = "00000000-0000-4000-8000-000000000010"

SOL_2_ID = "00000000-0000-4000-8000-000000000018"
SOL_2_PASSWORD = "Synthetic!Solicitante2#2026"  # noqa: S105

EVAL_2_ID = "00000000-0000-4000-8000-000000000019"
EVAL_2_PASSWORD = "Synthetic!Evaluador2#2026"  # noqa: S105


def seed_custody_world(settings: Settings) -> None:
    """Seed synthetic users (2 solicitantes, 2 evaluadores, 1 admin) and DF-01/DF-02 catalog."""
    manager = DatabaseManager(settings.database_path)
    pw = PasswordService()
    try:
        seed_initial_users(manager, credentials=SYNTHETIC_CREDS, password_service=pw)
        with manager.transaction_scope() as session:
            UserRepository.create_user(
                session,
                user_id=SOL_2_ID,
                login="solicitante2.sintetico",
                password_hash=pw.hash_password(SOL_2_PASSWORD),
                display_name="Solicitante Dos Sintético",
                email="solicitante2@example.test",
                role=HumanRole.SOLICITANTE,
            )
            UserRepository.create_user(
                session,
                user_id=EVAL_2_ID,
                login="evaluador2.sintetico",
                password_hash=pw.hash_password(EVAL_2_PASSWORD),
                display_name="Evaluador Dos Sintético",
                email="evaluador2@example.test",
                role=HumanRole.EVALUADOR,
            )
        seed_procedure_catalog(manager, auto_select_default_evaluator=True)
    finally:
        manager.dispose()


def login_headers(client: TestClient, login: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"login": login, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['accessToken']}"}


def create_draft(
    client: TestClient,
    headers: dict[str, str],
    procedure_code: str = "DF-01",
) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/expedients",
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
        json={"procedureCode": procedure_code},
    )
    assert resp.status_code == 201
    return resp.json()["id"], resp.headers["etag"]


def build_synthetic_pdf(
    *,
    pages: int = 1,
    text_prefix: str = "DocuFlow AI Synthetic Document",
    exact_size_bytes: int | None = None,
) -> bytes:
    """Generate a valid synthetic PDF in memory using PyMuPDF (optionally padded to exact size)."""
    doc = pymupdf.open()
    try:
        for i in range(1, pages + 1):
            page = doc.new_page(width=595, height=842)
            page.insert_text((72, 72), f"{text_prefix} — Page {i}/{pages}")
        raw = doc.tobytes()
    finally:
        doc.close()

    if exact_size_bytes is None:
        return raw

    if len(raw) > exact_size_bytes:
        raise ValueError(f"Base PDF ({len(raw)} bytes) already exceeds {exact_size_bytes}.")

    delta = exact_size_bytes - len(raw)
    if delta == 0:
        return raw
    if delta < 2:
        # Rebuild with slightly longer text or add space
        return raw + (b"\n" * delta)
    # Trailing PDF comment line preserves 100% PDF structural validity and exact byte length.
    padding = b"\n%" + (b"0" * (delta - 2))
    padded = raw + padding
    assert len(padded) == exact_size_bytes
    return padded


def build_encrypted_pdf(*, user_pw: str = "secret-user", owner_pw: str = "secret-owner") -> bytes:
    """Generate an AES-256 encrypted synthetic PDF using PyMuPDF."""
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 72), "Encrypted synthetic PDF")
        return doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=user_pw,
            owner_pw=owner_pw,
        )
    finally:
        doc.close()


def build_synthetic_image(
    *,
    fmt: str = "PNG",
    size: tuple[int, int] = (64, 48),
    color: tuple[int, int, int] = (32, 96, 160),
) -> bytes:
    """Generate a valid synthetic JPEG or PNG image using Pillow."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()
