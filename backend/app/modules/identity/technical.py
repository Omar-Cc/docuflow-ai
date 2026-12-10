"""Isolated technical identity authentication (UiPathBearer, N8nBearer, outbound N8N_WEBHOOK_TOKEN).

Security invariants (D05, D07, D16, authorization-matrix.md):
- `UIPATH_API_TOKEN`: inbound UiPath -> backend (claim/result ONLY).
- `N8N_API_TOKEN`: inbound n8n -> backend callback ONLY.
- `N8N_WEBHOOK_TOKEN`: outbound backend -> n8n webhook dispatch ONLY (never valid inbound).
- `RESEND_API_KEY`: strictly excluded from backend runtime.
- Constant-time comparisons (`hmac.compare_digest`) for all opaque secret tokens.
- Cross-principal attempts (UiPath token on n8n route, n8n token on UiPath route,
  human JWT on technical route, technical token on human route) fail with HTTP 403 FORBIDDEN.
- Unknown/invalid/malformed credentials fail with HTTP 401 UNAUTHENTICATED.
"""

import hmac

from pydantic import SecretStr

from app.core.config import Settings
from app.modules.identity.jwt_service import (
    JwtNotConfiguredError,
    JwtService,
    JwtValidationError,
)
from app.modules.identity.schemas import TechnicalPrincipal, TechnicalPrincipalKind

UIPATH_PRINCIPAL_ID = "uipath-attended"
N8N_PRINCIPAL_ID = "n8n-notifications"


class TechnicalAuthError(Exception):
    """Sanitized technical authentication rejection carrying HTTP status and internal reason."""

    def __init__(self, *, http_status: int, reason_code: str) -> None:
        super().__init__(reason_code)
        self.http_status = http_status
        self.reason_code = reason_code


def extract_bearer_token(authorization_header: str | None) -> str | None:
    """Strictly parse `Authorization: Bearer <token>` without leaking token values."""
    if not authorization_header:
        return None
    parts = authorization_header.strip().split(" ")
    if len(parts) != 2:
        return None
    scheme, token = parts[0], parts[1].strip()
    if scheme.lower() != "bearer" or not token or any(ch.isspace() for ch in token):
        return None
    return token


def constant_time_secret_matches(candidate: str, configured: SecretStr | None) -> bool:
    """Compare an incoming opaque token against a configured SecretStr in constant time."""
    if configured is None or not candidate:
        return False
    expected = configured.get_secret_value()
    if not expected:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


class TechnicalAuthenticator:
    """Authenticates isolated technical principals and enforces cross-identity boundaries."""

    def __init__(self, settings: Settings, jwt_service: JwtService) -> None:
        self._settings = settings
        self._jwt_service = jwt_service

    def identify_configured_technical_token(self, token: str) -> str | None:
        """Return a sanitized label if `token` matches any configured technical credential."""
        if constant_time_secret_matches(token, self._settings.uipath_api_token):
            return "UIPATH_API_TOKEN"
        if constant_time_secret_matches(token, self._settings.n8n_api_token):
            return "N8N_API_TOKEN"
        if constant_time_secret_matches(token, self._settings.n8n_webhook_token):
            return "N8N_WEBHOOK_TOKEN"
        return None

    def _is_valid_human_jwt(self, token: str) -> bool:
        try:
            self._jwt_service.decode_access_token(token)
            return True
        except (JwtValidationError, JwtNotConfiguredError):
            return False

    def authenticate_uipath(self, authorization_header: str | None) -> TechnicalPrincipal:
        """Authenticate an inbound `UiPathBearer` request strictly against `UIPATH_API_TOKEN`."""
        token = extract_bearer_token(authorization_header)
        if token is None:
            raise TechnicalAuthError(http_status=401, reason_code="MISSING_OR_MALFORMED_BEARER")

        if self._settings.uipath_api_token is None:
            raise TechnicalAuthError(http_status=503, reason_code="UIPATH_TOKEN_NOT_CONFIGURED")

        if constant_time_secret_matches(token, self._settings.uipath_api_token):
            return TechnicalPrincipal(
                kind=TechnicalPrincipalKind.UIPATH,
                principal_id=UIPATH_PRINCIPAL_ID,
            )

        if constant_time_secret_matches(token, self._settings.n8n_api_token):
            raise TechnicalAuthError(http_status=403, reason_code="N8N_TOKEN_ON_UIPATH_ROUTE")
        if constant_time_secret_matches(token, self._settings.n8n_webhook_token):
            raise TechnicalAuthError(
                http_status=403,
                reason_code="N8N_WEBHOOK_TOKEN_ON_UIPATH_ROUTE",
            )
        if self._is_valid_human_jwt(token):
            raise TechnicalAuthError(http_status=403, reason_code="HUMAN_JWT_ON_UIPATH_ROUTE")

        raise TechnicalAuthError(http_status=401, reason_code="INVALID_UIPATH_TOKEN")

    def authenticate_n8n_callback(self, authorization_header: str | None) -> TechnicalPrincipal:
        """Authenticate an inbound `N8nBearer` callback strictly against `N8N_API_TOKEN`."""
        token = extract_bearer_token(authorization_header)
        if token is None:
            raise TechnicalAuthError(http_status=401, reason_code="MISSING_OR_MALFORMED_BEARER")

        if self._settings.n8n_api_token is None:
            raise TechnicalAuthError(http_status=503, reason_code="N8N_API_TOKEN_NOT_CONFIGURED")

        if constant_time_secret_matches(token, self._settings.n8n_api_token):
            return TechnicalPrincipal(
                kind=TechnicalPrincipalKind.N8N,
                principal_id=N8N_PRINCIPAL_ID,
            )

        if constant_time_secret_matches(token, self._settings.uipath_api_token):
            raise TechnicalAuthError(http_status=403, reason_code="UIPATH_TOKEN_ON_N8N_ROUTE")
        if constant_time_secret_matches(token, self._settings.n8n_webhook_token):
            raise TechnicalAuthError(
                http_status=403,
                reason_code="N8N_WEBHOOK_TOKEN_ON_N8N_CALLBACK",
            )
        if self._is_valid_human_jwt(token):
            raise TechnicalAuthError(http_status=403, reason_code="HUMAN_JWT_ON_N8N_ROUTE")

        raise TechnicalAuthError(http_status=401, reason_code="INVALID_N8N_API_TOKEN")


def build_n8n_webhook_auth_headers(settings: Settings) -> dict[str, str]:
    """Build outbound Authorization header for backend -> n8n dispatch (IMP-024+).

    Uses `N8N_WEBHOOK_TOKEN` exclusively; never reuses `N8N_API_TOKEN` or `UIPATH_API_TOKEN`.
    """
    if settings.n8n_webhook_token is None:
        raise RuntimeError("N8N_WEBHOOK_TOKEN no configurado para despacho saliente hacia n8n.")
    token_value = settings.n8n_webhook_token.get_secret_value()
    if not token_value:
        raise RuntimeError("N8N_WEBHOOK_TOKEN vacío.")
    return {"Authorization": f"Bearer {token_value}"}
