"""Independent SQLite persistence for the Legacy Administrative Portal (IMP-021).

Guarantees:
- Completely isolated SQLite database (never accesses DocuFlow AI database).
- Enforces strict uniqueness on `expedient_code` (D05 / RN-016 / RN-018) and `external_code`.
- Generates deterministic, monotonic external confirmation codes (`LEG-YYYY-NNNNNN`).
- Persists UTC ISO-8601 `confirmed_at` timestamps compatible with DocuFlow RPA contract v1.0.0.
"""

from __future__ import annotations

import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterator

ALLOWED_PROCEDURES = frozenset({"DF-01", "DF-02"})
ALLOWED_CURRENCIES = frozenset({"PEN"})
EXPEDIENT_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9\-_]{2,63}$")
UUID_LIKE_RE = re.compile(r"^[A-Za-z0-9\-]{8,64}$")


@dataclass(frozen=True)
class LegacyRecord:
    id: int
    external_code: str
    expedient_code: str
    procedure_code: str
    approved_amount: str | None
    currency: str
    approved_at: str
    review_id: str
    revision_id: str
    job_id: str
    confirmed_at: str


@dataclass(frozen=True)
class RegisterOutcome:
    status: str  # REGISTERED | DUPLICATE | VALIDATION_ERROR
    record: LegacyRecord | None
    message: str
    errors: tuple[str, ...] = ()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_amount(raw: str | None) -> tuple[str | None, str | None]:
    """Validate optional/numeric monetary amount in PEN; returns (normalized, error)."""
    if raw is None:
        return None, None
    cleaned = raw.strip().replace(",", "")
    if not cleaned:
        return None, None
    try:
        dec = Decimal(cleaned)
    except InvalidOperation:
        return None, "El monto aprobado debe ser numérico válido (ejemplo: 350.00)."
    if not dec.is_finite() or dec < Decimal("0") or dec > Decimal("999999999999.99"):
        return None, "El monto aprobado está fuera del rango permitido."
    return f"{dec.quantize(Decimal('0.01'))}", None


class LegacyDatabase:
    """Thread-safe SQLite store for independent legacy portal records."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS legacy_registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    external_code TEXT NOT NULL UNIQUE,
                    expedient_code TEXT NOT NULL UNIQUE,
                    procedure_code TEXT NOT NULL CHECK (procedure_code IN ('DF-01', 'DF-02')),
                    approved_amount TEXT NULL,
                    currency TEXT NOT NULL DEFAULT 'PEN',
                    approved_at TEXT NOT NULL,
                    review_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    confirmed_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_legacy_expedient_code
                ON legacy_registrations (expedient_code);
                """
            )
            conn.commit()

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> LegacyRecord:
        return LegacyRecord(
            id=int(row["id"]),
            external_code=str(row["external_code"]),
            expedient_code=str(row["expedient_code"]),
            procedure_code=str(row["procedure_code"]),
            approved_amount=row["approved_amount"],
            currency=str(row["currency"]),
            approved_at=str(row["approved_at"]),
            review_id=str(row["review_id"]),
            revision_id=str(row["revision_id"]),
            job_id=str(row["job_id"]),
            confirmed_at=str(row["confirmed_at"]),
        )

    def check_health(self) -> bool:
        try:
            with self._connect() as conn:
                row = conn.execute("SELECT 1 AS ok;").fetchone()
                return row is not None and int(row["ok"]) == 1
        except sqlite3.Error:
            return False

    def find_by_expedient_code(self, expedient_code: str) -> LegacyRecord | None:
        cleaned = expedient_code.strip().upper()
        if not cleaned:
            return None
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, external_code, expedient_code, procedure_code,
                       approved_amount, currency, approved_at,
                       review_id, revision_id, job_id, confirmed_at
                FROM legacy_registrations
                WHERE UPPER(expedient_code) = ?
                LIMIT 1;
                """,
                (cleaned,),
            ).fetchone()
            return self._row_to_record(row) if row is not None else None

    def list_records(self, limit: int = 100) -> list[LegacyRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, external_code, expedient_code, procedure_code,
                       approved_amount, currency, approved_at,
                       review_id, revision_id, job_id, confirmed_at
                FROM legacy_registrations
                ORDER BY id DESC
                LIMIT ?;
                """,
                (limit,),
            ).fetchall()
            return [self._row_to_record(r) for r in rows]

    def count_records(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM legacy_registrations;").fetchone()
            return int(row["total"]) if row is not None else 0

    def register_expedient(
        self,
        *,
        expedient_code: str,
        procedure_code: str,
        approved_amount: str | None,
        currency: str,
        approved_at: str,
        review_id: str,
        revision_id: str,
        job_id: str,
    ) -> RegisterOutcome:
        exp_code = expedient_code.strip().upper()
        proc_code = procedure_code.strip().upper()
        curr = (currency or "PEN").strip().upper()
        app_at = approved_at.strip()
        rev_id = review_id.strip()
        revis_id = revision_id.strip()
        j_id = job_id.strip()

        errors: list[str] = []
        if not exp_code or not EXPEDIENT_CODE_RE.match(exp_code):
            errors.append(
                "Código de expediente inválido (use formato alfanumérico, ej. EXP-2026-000001)."
            )
        if proc_code not in ALLOWED_PROCEDURES:
            errors.append("El tipo de trámite debe ser DF-01 o DF-02.")
        if curr not in ALLOWED_CURRENCIES:
            errors.append("La moneda autorizada es PEN.")
        if not app_at:
            errors.append("La fecha/hora de aprobación (approvedAt) es obligatoria.")
        if not rev_id or not UUID_LIKE_RE.match(rev_id):
            errors.append("reviewId es obligatorio.")
        if not revis_id or not UUID_LIKE_RE.match(revis_id):
            errors.append("revisionId es obligatorio.")
        if not j_id or not UUID_LIKE_RE.match(j_id):
            errors.append("jobId es obligatorio.")

        norm_amount, amount_err = normalize_amount(approved_amount)
        if amount_err:
            errors.append(amount_err)

        if errors:
            return RegisterOutcome(
                status="VALIDATION_ERROR",
                record=None,
                message="Error de validación en los campos del formulario.",
                errors=tuple(errors),
            )

        with self._lock, self._connect() as conn:
            existing = conn.execute(
                """
                SELECT id, external_code, expedient_code, procedure_code,
                       approved_amount, currency, approved_at,
                       review_id, revision_id, job_id, confirmed_at
                FROM legacy_registrations
                WHERE UPPER(expedient_code) = ?
                LIMIT 1;
                """,
                (exp_code,),
            ).fetchone()
            if existing is not None:
                rec = self._row_to_record(existing)
                return RegisterOutcome(
                    status="DUPLICATE",
                    record=rec,
                    message=(
                        f"Registro duplicado prevenido: el expediente {rec.expedient_code} "
                        f"ya existe con código externo {rec.external_code}."
                    ),
                )

            confirmed_at = utc_now_iso()
            year = datetime.now(timezone.utc).year
            next_row = conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM legacy_registrations;"
            ).fetchone()
            next_seq = int(next_row["next_id"]) if next_row is not None else 1
            external_code = f"LEG-{year}-{next_seq:06d}"

            try:
                cur = conn.execute(
                    """
                    INSERT INTO legacy_registrations (
                        external_code, expedient_code, procedure_code,
                        approved_amount, currency, approved_at,
                        review_id, revision_id, job_id, confirmed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        external_code,
                        exp_code,
                        proc_code,
                        norm_amount,
                        curr,
                        app_at,
                        rev_id,
                        revis_id,
                        j_id,
                        confirmed_at,
                    ),
                )
                conn.commit()
                rec_row = conn.execute(
                    """
                    SELECT id, external_code, expedient_code, procedure_code,
                           approved_amount, currency, approved_at,
                           review_id, revision_id, job_id, confirmed_at
                    FROM legacy_registrations
                    WHERE id = ?;
                    """,
                    (cur.lastrowid,),
                ).fetchone()
                rec = self._row_to_record(rec_row)
                return RegisterOutcome(
                    status="REGISTERED",
                    record=rec,
                    message=(
                        f"Expediente {rec.expedient_code} registrado exitosamente en SIGA-Doc. "
                        f"Código externo de confirmación: {rec.external_code}."
                    ),
                )
            except sqlite3.IntegrityError:
                existing_after = conn.execute(
                    """
                    SELECT id, external_code, expedient_code, procedure_code,
                           approved_amount, currency, approved_at,
                           review_id, revision_id, job_id, confirmed_at
                    FROM legacy_registrations
                    WHERE UPPER(expedient_code) = ?
                    LIMIT 1;
                    """,
                    (exp_code,),
                ).fetchone()
                rec = self._row_to_record(existing_after) if existing_after is not None else None
                return RegisterOutcome(
                    status="DUPLICATE",
                    record=rec,
                    message=(
                        f"Registro duplicado prevenido por restricción de unicidad para {exp_code}."
                    ),
                )


def default_db_path() -> Path:
    return Path(os.environ.get("LEGACY_DB_PATH", "/data/legacy_portal.db"))
