"""Typed and validated backend configuration conforming to environment-contract.md.

Security guarantees:
- Never auto-loads `.env` from parent directories or other worktrees.
- Never declares, consumes, or requires `RESEND_API_KEY` (exclusive to n8n runtime, D16)
  or GitHub/GHCR CI credentials.
- Stores all credentials as `SecretStr` so `repr()`/`str()` never leak secrets.
- Supports Windows local development paths and Docker `/data/...` paths while blocking
  accidental writes into operating system directories.
"""

from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.constants import AppEnvironment
from app.core.time import LIMA_TIMEZONE_NAME

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_LOCAL_DB_PATH = _BACKEND_ROOT / "data" / "db" / "docuflow.db"
_DEFAULT_LOCAL_STORAGE_PATH = _BACKEND_ROOT / "data" / "documents"

_FORBIDDEN_SYSTEM_PREFIXES: tuple[str, ...] = (
    "/etc",
    "/usr",
    "/bin",
    "/sbin",
    "/proc",
    "/sys",
    "/boot",
    "/dev",
    "c:\\windows",
    "c:\\program files",
    "c:\\program files (x86)",
    "c:\\programdata",
)


def _validate_safe_storage_path(raw: Path, *, field_name: str) -> Path:
    text = str(raw).strip()
    if not text:
        raise ValueError(f"{field_name} no puede estar vacío.")

    normalized_lower = text.replace("/", "\\").lower()
    posix_lower = text.replace("\\", "/").lower()
    for prefix in _FORBIDDEN_SYSTEM_PREFIXES:
        if prefix.startswith("/"):
            if posix_lower == prefix or posix_lower.startswith(f"{prefix}/"):
                raise ValueError(
                    f"{field_name} no puede apuntar a un directorio del sistema: {prefix}"
                )
        elif normalized_lower == prefix or normalized_lower.startswith(f"{prefix}\\"):
            raise ValueError(f"{field_name} no puede apuntar a un directorio del sistema: {prefix}")
    return raw


def _validate_origin_url(origin: str) -> str:
    cleaned = origin.strip()
    if not cleaned:
        raise ValueError("Origen permitido vacío.")
    if "*" in cleaned:
        raise ValueError("No se permiten comodines en API_ALLOWED_ORIGINS.")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Origen inválido (requiere http/https y host): {cleaned}")
    if parsed.username or parsed.password:
        raise ValueError("API_ALLOWED_ORIGINS no puede incluir credenciales embebidas.")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError(f"Origen debe contener solo esquema, host y puerto: {cleaned}")
    return f"{parsed.scheme}://{parsed.netloc}"


class Settings(BaseSettings):
    """Authoritative backend settings bound to docs/contracts/environment-contract.md."""

    model_config = SettingsConfigDict(
        env_file=None,
        case_sensitive=False,
        extra="ignore",
    )

    # 1. Application & Persistence (D06, D08)
    app_name: str = Field(default="DocuFlow AI", min_length=1, max_length=120)
    app_env: AppEnvironment = Field(default=AppEnvironment.LOCAL)
    app_debug: bool = Field(default=False)
    app_timezone: str = Field(default=LIMA_TIMEZONE_NAME)
    database_path: Path = Field(default=_DEFAULT_LOCAL_DB_PATH)
    document_storage_path: Path = Field(default=_DEFAULT_LOCAL_STORAGE_PATH)
    api_allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://localhost:3000",
        ]
    )

    # 2. JWT Authentication (D03 — active enforcement in IMP-008)
    jwt_secret_key: SecretStr | None = Field(default=None)
    jwt_algorithm: Literal["HS256"] = Field(default="HS256")
    jwt_expire_minutes: int = Field(default=15, ge=1, le=15)

    # 3. AI / Google Gemini (D09, A07, A10 — active calls only in IMP-014+)
    gemini_api_key: SecretStr | None = Field(default=None)
    gemini_model: str = Field(default="gemini-3.1-flash-lite", min_length=1)
    gemini_timeout_seconds: int = Field(default=45, gt=0)
    ia_attempt_seconds: int = Field(default=120, gt=0)
    ia_lease_seconds: int = Field(default=150, gt=0)
    ia_max_auto_retries: int = Field(default=2, ge=0)

    # 4. RPA / UiPath Attended (D05, A07)
    uipath_api_token: SecretStr | None = Field(default=None)
    rpa_action_timeout_seconds: int = Field(default=30, gt=0)
    rpa_attempt_seconds: int = Field(default=120, gt=0)
    rpa_lease_seconds: int = Field(default=180, gt=0)
    rpa_result_timeout_seconds: int = Field(default=10, gt=0)

    # 5. Notifications / n8n Webhook & Callback (D07, D16, A07 — NO RESEND_API_KEY)
    n8n_webhook_url: str = Field(default="http://127.0.0.1:5678/webhook/docuflow-notifications")
    n8n_webhook_token: SecretStr | None = Field(default=None)
    n8n_api_token: SecretStr | None = Field(default=None)
    n8n_http_timeout_seconds: int = Field(default=10, gt=0)
    outbox_lease_seconds: int = Field(default=30, gt=0)
    notification_result_wait_seconds: int = Field(default=120, gt=0)
    notification_max_dispatches: int = Field(default=3, gt=0)

    @field_validator("app_debug", mode="before")
    @classmethod
    def _validate_strict_bool(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered == "true":
                return True
            if lowered == "false":
                return False
        raise ValueError("APP_DEBUG debe ser estrictamente 'true' o 'false'.")

    @field_validator("app_name", "gemini_model", mode="before")
    @classmethod
    def _strip_required_str(cls, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                raise ValueError("El valor configurado no puede estar vacío.")
            return stripped
        return value

    @field_validator("app_timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Zona horaria IANA inválida: {cleaned}") from exc
        if cleaned != LIMA_TIMEZONE_NAME:
            raise ValueError("APP_TIMEZONE debe ser 'America/Lima' conforme a D06.")
        return cleaned

    @field_validator("jwt_expire_minutes")
    @classmethod
    def _validate_jwt_expire_minutes(cls, value: int) -> int:
        if value != 15:
            raise ValueError("JWT_EXPIRE_MINUTES debe ser exactamente 15 en la baseline D03.")
        return value

    @field_validator("database_path")
    @classmethod
    def _validate_database_path(cls, value: Path) -> Path:
        return _validate_safe_storage_path(value, field_name="DATABASE_PATH")

    @field_validator("document_storage_path")
    @classmethod
    def _validate_storage_path(cls, value: Path) -> Path:
        return _validate_safe_storage_path(value, field_name="DOCUMENT_STORAGE_PATH")

    @field_validator("api_allowed_origins", mode="before")
    @classmethod
    def _parse_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            raw_items = [item.strip() for item in value.split(",") if item.strip()]
        elif isinstance(value, (list, tuple)):
            raw_items = [str(item).strip() for item in value if str(item).strip()]
        else:
            raise ValueError("API_ALLOWED_ORIGINS debe ser una lista o cadena separada por comas.")
        if not raw_items:
            raise ValueError("API_ALLOWED_ORIGINS no puede estar vacío.")
        return [_validate_origin_url(item) for item in raw_items]

    @field_validator("n8n_webhook_url")
    @classmethod
    def _validate_n8n_webhook_url(cls, value: str) -> str:
        cleaned = value.strip()
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("N8N_WEBHOOK_URL debe ser una URL http/https válida con host.")
        if parsed.username or parsed.password:
            raise ValueError("N8N_WEBHOOK_URL no debe incluir credenciales embebidas.")
        return cleaned

    @field_validator(
        "jwt_secret_key",
        "gemini_api_key",
        "uipath_api_token",
        "n8n_webhook_token",
        "n8n_api_token",
        mode="before",
    )
    @classmethod
    def _empty_secret_to_none(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _validate_cross_field_invariants(self) -> "Settings":
        # A07 IA temporal budgets
        if self.ia_attempt_seconds < self.gemini_timeout_seconds:
            raise ValueError("IA_ATTEMPT_SECONDS debe ser >= GEMINI_TIMEOUT_SECONDS.")
        if self.ia_lease_seconds <= self.ia_attempt_seconds:
            raise ValueError("IA_LEASE_SECONDS debe ser > IA_ATTEMPT_SECONDS.")

        # A07 RPA temporal budgets
        if self.rpa_attempt_seconds < self.rpa_action_timeout_seconds:
            raise ValueError("RPA_ATTEMPT_SECONDS debe ser >= RPA_ACTION_TIMEOUT_SECONDS.")
        if self.rpa_lease_seconds <= self.rpa_attempt_seconds:
            raise ValueError("RPA_LEASE_SECONDS debe ser > RPA_ATTEMPT_SECONDS.")

        # A07 Notification / Outbox temporal budgets
        if self.outbox_lease_seconds <= self.n8n_http_timeout_seconds:
            raise ValueError("OUTBOX_LEASE_SECONDS debe ser > N8N_HTTP_TIMEOUT_SECONDS.")
        if self.notification_result_wait_seconds < self.n8n_http_timeout_seconds:
            raise ValueError(
                "NOTIFICATION_RESULT_WAIT_SECONDS debe ser >= N8N_HTTP_TIMEOUT_SECONDS."
            )

        # JWT secret entropy check when provided (D03 HS256 >= 256 bits / 32 bytes)
        if self.jwt_secret_key is not None:
            secret_bytes = self.jwt_secret_key.get_secret_value().encode("utf-8")
            if len(secret_bytes) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY debe tener al menos 32 bytes (256 bits) para HS256."
                )

        # Technical credentials must be strictly distinct when configured (D05/D07/D16)
        configured_tokens: list[tuple[str, str]] = []
        for name, secret in (
            ("UIPATH_API_TOKEN", self.uipath_api_token),
            ("N8N_WEBHOOK_TOKEN", self.n8n_webhook_token),
            ("N8N_API_TOKEN", self.n8n_api_token),
        ):
            if secret is not None:
                configured_tokens.append((name, secret.get_secret_value()))
        seen_values: dict[str, str] = {}
        for name, token_value in configured_tokens:
            if token_value in seen_values:
                raise ValueError(f"{name} debe ser distinto de {seen_values[token_value]}.")
            seen_values[token_value] = name

        # Storage isolation: database and documents path must not collide
        if self.database_path.resolve() == self.document_storage_path.resolve():
            raise ValueError("DATABASE_PATH y DOCUMENT_STORAGE_PATH no pueden ser idénticos.")

        return self

    @property
    def sqlalchemy_database_url(self) -> str:
        """Build SQLAlchemy SQLite URL from resolved database_path."""
        resolved = self.database_path.resolve()
        return f"sqlite:///{resolved.as_posix()}"


def load_settings() -> Settings:
    """Create a validated Settings instance from process environment variables."""
    return Settings()
