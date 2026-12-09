"""Shared Pytest fixtures for isolated, Alembic-migrated SQLite tests (synthetic data only)."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.constants import AppEnvironment
from app.core.metrics import BackendMetricHooks
from app.db.session import DatabaseManager
from app.main import create_app

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def build_alembic_config(db_path: Path) -> AlembicConfig:
    """Create an Alembic Config bound to an isolated temporary SQLite database."""
    cfg = AlembicConfig(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.resolve().as_posix()}")
    return cfg


def run_alembic_upgrade_head(db_path: Path) -> None:
    """Apply all Alembic migrations from scratch onto `db_path` (never `create_all`)."""
    cfg = build_alembic_config(db_path)
    command.upgrade(cfg, "head")


@pytest.fixture()
def isolated_db_path(tmp_path: Path) -> Path:
    """Return a clean, non-existent temporary SQLite path for a single test."""
    return tmp_path / "db" / "test_docuflow.db"


@pytest.fixture()
def migrated_db_path(isolated_db_path: Path) -> Path:
    """Return a temporary SQLite database migrated to Alembic head from zero."""
    run_alembic_upgrade_head(isolated_db_path)
    return isolated_db_path


@pytest.fixture()
def test_settings(migrated_db_path: Path, tmp_path: Path) -> Settings:
    """Synthetic test Settings isolated from host environment and real secrets."""
    return Settings(
        app_name="DocuFlow AI Test",
        app_env=AppEnvironment.TEST,
        app_debug=False,
        app_timezone="America/Lima",
        database_path=migrated_db_path,
        document_storage_path=tmp_path / "documents",
        api_allowed_origins=["http://127.0.0.1:5173"],
        jwt_secret_key="synthetic-test-jwt-secret-key-at-least-32-bytes-0001",  # noqa: S106
        jwt_algorithm="HS256",
        jwt_expire_minutes=15,
        uipath_api_token="synthetic-uipath-token-0001",  # noqa: S106
        n8n_webhook_token="synthetic-n8n-webhook-token-0001",  # noqa: S106
        n8n_api_token="synthetic-n8n-callback-token-0001",  # noqa: S106
    )


@pytest.fixture()
def metric_hooks() -> BackendMetricHooks:
    return BackendMetricHooks()


@pytest.fixture()
def db_manager(
    migrated_db_path: Path,
    metric_hooks: BackendMetricHooks,
) -> Generator[DatabaseManager, None, None]:
    """Isolated DatabaseManager bound to an Alembic-migrated temporary SQLite DB."""
    manager = DatabaseManager(migrated_db_path, metrics=metric_hooks)
    try:
        yield manager
    finally:
        manager.dispose()


@pytest.fixture()
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """FastAPI TestClient running full lifespan against an isolated SQLite DB."""
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as test_client:
        yield test_client
