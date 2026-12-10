"""Tests for typed Pydantic Settings validation and secret isolation (environment-contract.md)."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.constants import AppEnvironment


def test_default_local_settings_are_valid_and_isolated() -> None:
    settings = Settings(_env_file=None)
    assert settings.app_env == AppEnvironment.LOCAL
    assert settings.app_debug is False
    assert settings.app_timezone == "America/Lima"
    assert settings.jwt_algorithm == "HS256"
    assert settings.jwt_expire_minutes == 15
    assert settings.gemini_model == "gemini-3.1-flash-lite"
    assert settings.gemini_timeout_seconds == 45
    assert settings.ia_attempt_seconds == 120
    assert settings.ia_lease_seconds == 150
    assert settings.ia_max_auto_retries == 2
    assert settings.rpa_action_timeout_seconds == 30
    assert settings.rpa_attempt_seconds == 120
    assert settings.rpa_lease_seconds == 180
    assert settings.rpa_result_timeout_seconds == 10
    assert settings.n8n_http_timeout_seconds == 10
    assert settings.outbox_lease_seconds == 30
    assert settings.notification_result_wait_seconds == 120
    assert settings.notification_max_dispatches == 3


def test_backend_excludes_resend_and_ci_secrets() -> None:
    forbidden_fields = {
        "resend_api_key",
        "email_from",
        "email_provider",
        "ghcr_token",
        "github_token",
        "n8n_encryption_key",
        "gf_security_admin_password",
    }
    assert forbidden_fields.isdisjoint(set(Settings.model_fields))


def test_accepts_windows_and_docker_storage_paths(tmp_path: Path) -> None:
    win_settings = Settings(
        app_env=AppEnvironment.TEST,
        database_path=tmp_path / "win_db" / "docuflow.db",
        document_storage_path=tmp_path / "win_docs",
    )
    assert win_settings.database_path.name == "docuflow.db"

    docker_settings = Settings(
        app_env=AppEnvironment.CI,
        database_path=Path("/data/db/docuflow.db"),
        document_storage_path=Path("/data/documents"),
    )
    assert docker_settings.database_path.as_posix().endswith("/data/db/docuflow.db")
    assert docker_settings.document_storage_path.as_posix().endswith("/data/documents")


@pytest.mark.parametrize(
    "bad_path",
    [
        Path("C:/Windows/System32/docuflow.db"),
        Path("/etc/docuflow.db"),
        Path("/usr/local/docuflow.db"),
    ],
)
def test_rejects_system_directories_for_database_path(bad_path: Path, tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        Settings(
            database_path=bad_path,
            document_storage_path=tmp_path / "docs",
        )


def test_rejects_colliding_db_and_document_storage_paths(tmp_path: Path) -> None:
    shared = tmp_path / "same_location"
    with pytest.raises(ValidationError):
        Settings(database_path=shared, document_storage_path=shared)


def test_rejects_non_lima_timezone() -> None:
    with pytest.raises(ValidationError):
        Settings(app_timezone="UTC")
    with pytest.raises(ValidationError):
        Settings(app_timezone="Invalid/Zone")


def test_strict_boolean_for_app_debug() -> None:
    assert Settings(app_debug="true").app_debug is True
    assert Settings(app_debug="false").app_debug is False
    with pytest.raises(ValidationError):
        Settings(app_debug="yes")
    with pytest.raises(ValidationError):
        Settings(app_debug="1")


def test_validates_origins_and_blocks_wildcards_or_credentials() -> None:
    parsed = Settings(api_allowed_origins="http://127.0.0.1:5173, https://app.example.test:8443")
    assert parsed.api_allowed_origins == [
        "http://127.0.0.1:5173",
        "https://app.example.test:8443",
    ]
    with pytest.raises(ValidationError):
        Settings(api_allowed_origins="*")
    with pytest.raises(ValidationError):
        Settings(api_allowed_origins="http://user:pass@127.0.0.1:5173")
    with pytest.raises(ValidationError):
        Settings(api_allowed_origins="http://127.0.0.1:5173/api")


def test_validates_n8n_webhook_url_without_credentials() -> None:
    with pytest.raises(ValidationError):
        Settings(n8n_webhook_url="http://user:secret@127.0.0.1:5678/webhook")
    with pytest.raises(ValidationError):
        Settings(n8n_webhook_url="ftp://127.0.0.1:5678/webhook")


def test_validates_a07_temporal_invariants() -> None:
    with pytest.raises(ValidationError):
        Settings(gemini_timeout_seconds=60, ia_attempt_seconds=50, ia_lease_seconds=150)
    with pytest.raises(ValidationError):
        Settings(ia_attempt_seconds=120, ia_lease_seconds=120)
    with pytest.raises(ValidationError):
        Settings(rpa_action_timeout_seconds=40, rpa_attempt_seconds=30, rpa_lease_seconds=180)
    with pytest.raises(ValidationError):
        Settings(rpa_attempt_seconds=180, rpa_lease_seconds=180)
    with pytest.raises(ValidationError):
        Settings(n8n_http_timeout_seconds=30, outbox_lease_seconds=30)
    with pytest.raises(ValidationError):
        Settings(
            n8n_http_timeout_seconds=30,
            outbox_lease_seconds=40,
            notification_result_wait_seconds=20,
        )


def test_validates_jwt_baseline_and_distinct_technical_tokens() -> None:
    with pytest.raises(ValidationError):
        Settings(jwt_expire_minutes=30)
    with pytest.raises(ValidationError):
        Settings(jwt_secret_key="too-short-secret")  # noqa: S106
    with pytest.raises(ValidationError):
        Settings(
            uipath_api_token="same-synthetic-token",  # noqa: S106
            n8n_api_token="same-synthetic-token",  # noqa: S106
        )


def test_secrets_not_exposed_in_repr_or_str(test_settings: Settings) -> None:
    rendered = f"{test_settings!r} {test_settings!s}"
    assert "synthetic-test-jwt-secret-key" not in rendered
    assert "synthetic-uipath-token" not in rendered
    assert "synthetic-n8n-webhook-token" not in rendered
    assert "synthetic-n8n-callback-token" not in rendered
