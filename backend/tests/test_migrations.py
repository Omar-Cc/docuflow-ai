"""Tests for Alembic initial migration from zero, 22 tables, D08 PRAGMAs, and zero drift."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, text

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import create_sqlite_engine
from tests.conftest import build_alembic_config, run_alembic_upgrade_head

EXPECTED_22_TABLES = frozenset(
    {
        "users",
        "procedure_types",
        "procedure_requirements",
        "expedients",
        "documents",
        "document_revisions",
        "revision_documents",
        "processing_jobs",
        "processing_attempts",
        "extraction_results",
        "extraction_corrections",
        "validation_runs",
        "validation_results",
        "reviews",
        "automation_jobs",
        "automation_attempts",
        "workflow_events",
        "notifications",
        "notification_attempts",
        "outbox",
        "audit_logs",
        "idempotency_requests",
    }
)


def test_alembic_upgrade_from_empty_db_creates_exact_22_tables(isolated_db_path: Path) -> None:
    assert not isolated_db_path.exists()
    run_alembic_upgrade_head(isolated_db_path)
    assert isolated_db_path.exists()

    engine = create_sqlite_engine(isolated_db_path)
    try:
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names()) - {"alembic_version"}
        assert len(actual_tables) == 22
        assert actual_tables == EXPECTED_22_TABLES

        with engine.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
            journal_mode = str(conn.execute(text("PRAGMA journal_mode")).scalar_one()).lower()
            assert journal_mode == "delete"
            assert conn.execute(text("PRAGMA foreign_key_check")).fetchall() == []
    finally:
        engine.dispose()


def test_metadata_matches_migrated_schema_with_zero_drift(migrated_db_path: Path) -> None:
    engine = create_sqlite_engine(migrated_db_path)
    try:
        with engine.connect() as conn:
            mc = MigrationContext.configure(
                conn,
                opts={"compare_type": True, "render_as_batch": True},
            )
            diffs = compare_metadata(mc, Base.metadata)
            assert diffs == [], f"Unexpected Alembic metadata drift: {diffs}"
    finally:
        engine.dispose()


def test_alembic_downgrade_and_reupgrade_on_temp_db(isolated_db_path: Path) -> None:
    cfg = build_alembic_config(isolated_db_path)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")

    engine = create_sqlite_engine(isolated_db_path)
    try:
        remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert remaining == set()
    finally:
        engine.dispose()

    command.upgrade(cfg, "head")
    engine2 = create_sqlite_engine(isolated_db_path)
    try:
        restored = set(inspect(engine2).get_table_names()) - {"alembic_version"}
        assert restored == EXPECTED_22_TABLES
    finally:
        engine2.dispose()
