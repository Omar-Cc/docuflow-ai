"""Core DocuIdentity authentication service coordinating passwords, JWT, DB, and RN-020 audit."""

from app.core.config import Settings
from app.core.constants import HumanRole
from app.core.errors import (
    ForbiddenError,
    RateLimitedError,
    ServiceUnavailableError,
    UnauthenticatedError,
)
from app.core.logging import get_logger
from app.db.session import DatabaseManager
from app.modules.identity.audit import (
    audit_login_failed,
    audit_login_succeeded,
    audit_technical_auth_failed,
    audit_token_rejected,
)
from app.modules.identity.jwt_service import (
    JwtNotConfiguredError,
    JwtService,
    JwtValidationError,
)
from app.modules.identity.passwords import PasswordService
from app.modules.identity.rate_limit import LoginRateLimiter
from app.modules.identity.repository import UserRepository, normalize_login
from app.modules.identity.schemas import (
    ActorResponse,
    AuthenticatedHuman,
    LoginRequest,
    LoginResponse,
    TechnicalPrincipal,
    TechnicalPrincipalKind,
)
from app.modules.identity.technical import (
    TechnicalAuthenticator,
    TechnicalAuthError,
    extract_bearer_token,
)

logger = get_logger(__name__)


class AuthService:
    """Orchestrates human login, live JWT bearer verification, and technical authentication."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        password_service: PasswordService,
        jwt_service: JwtService,
        technical_authenticator: TechnicalAuthenticator,
        rate_limiter: LoginRateLimiter,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.password_service = password_service
        self.jwt_service = jwt_service
        self.technical_authenticator = technical_authenticator
        self.rate_limiter = rate_limiter

    def login(self, payload: LoginRequest, *, client_key: str) -> LoginResponse:
        """Authenticate a human user with Argon2id, issue a 900s HS256 JWT, and audit via RN-020."""
        if self.settings.jwt_secret_key is None:
            logger.error(
                "Authentication unavailable: JWT_SECRET_KEY not configured",
                extra={"event": "auth_not_configured"},
            )
            raise ServiceUnavailableError()

        normalized_login = normalize_login(payload.login)
        if not normalized_login:
            raise UnauthenticatedError()

        if self.rate_limiter.is_limited(
            client_key=client_key,
            login_normalized=normalized_login,
        ):
            with self.db_manager.transaction_scope() as session:
                audit_login_failed(
                    session,
                    reason="RATE_LIMITED",
                    login_normalized=normalized_login,
                )
            logger.warning(
                "Login rate limit reached",
                extra={
                    "event": "auth_login_rate_limited",
                    "login_normalized": normalized_login,
                },
            )
            raise RateLimitedError()

        failure_reason: str | None = None
        failure_user_id: str | None = None
        response_payload: LoginResponse | None = None
        rehashed = False
        succeeded_user_id: str | None = None
        succeeded_role: HumanRole | None = None

        with self.db_manager.transaction_scope() as session:
            user = UserRepository.get_by_login(session, normalized_login)

            if user is None:
                self.password_service.verify_dummy(payload.password)
                audit_login_failed(
                    session,
                    reason="USER_NOT_FOUND",
                    login_normalized=normalized_login,
                )
                failure_reason = "USER_NOT_FOUND"
            elif user.is_active != 1:
                self.password_service.verify_dummy(payload.password)
                audit_login_failed(
                    session,
                    reason="USER_INACTIVE",
                    login_normalized=normalized_login,
                    subject_user_id=user.id,
                )
                failure_reason = "USER_INACTIVE"
                failure_user_id = user.id
            elif not self.password_service.verify_password(user.password_hash, payload.password):
                audit_login_failed(
                    session,
                    reason="INVALID_PASSWORD",
                    login_normalized=normalized_login,
                    subject_user_id=user.id,
                )
                failure_reason = "INVALID_PASSWORD"
                failure_user_id = user.id
            else:
                if self.password_service.needs_rehash(user.password_hash):
                    upgraded_hash = self.password_service.hash_password(payload.password)
                    UserRepository.update_password_hash(session, user, upgraded_hash)
                    rehashed = True

                role = HumanRole(user.role)
                try:
                    access_token = self.jwt_service.issue_access_token(
                        user_id=user.id,
                        role=role,
                    )
                except JwtNotConfiguredError as exc:
                    raise ServiceUnavailableError() from exc

                audit_login_succeeded(
                    session,
                    user_id=user.id,
                    role=role,
                    rehashed=rehashed,
                )
                succeeded_user_id = user.id
                succeeded_role = role
                response_payload = LoginResponse(
                    accessToken=access_token,
                    tokenType="Bearer",
                    expiresInSeconds=900,
                    actor=ActorResponse(
                        id=user.id,
                        displayName=user.display_name,
                        role=role,
                    ),
                )

        if failure_reason is not None:
            self.rate_limiter.record_failure(
                client_key=client_key,
                login_normalized=normalized_login,
            )
            log_extra: dict[str, object] = {
                "event": "auth_login_failed",
                "reason": failure_reason,
            }
            if failure_user_id is not None:
                log_extra["user_id"] = failure_user_id
            logger.info("Login rejected", extra=log_extra)
            raise UnauthenticatedError()

        if response_payload is None or succeeded_user_id is None or succeeded_role is None:
            raise ServiceUnavailableError()

        self.rate_limiter.reset_account(
            client_key=client_key,
            login_normalized=normalized_login,
        )
        logger.info(
            "Login succeeded",
            extra={
                "event": "auth_login_succeeded",
                "user_id": succeeded_user_id,
                "role": succeeded_role.value,
                "rehashed": rehashed,
            },
        )
        return response_payload

    def authenticate_human_bearer(
        self,
        authorization_header: str | None,
        *,
        request_path: str,
    ) -> AuthenticatedHuman:
        """Validate HumanBearer JWT and hydrate live user status and role from SQLite (D03)."""
        token = extract_bearer_token(authorization_header)
        if token is None:
            self._record_token_rejection(
                reason="MISSING_OR_MALFORMED_BEARER",
                request_path=request_path,
                http_status=401,
            )
            raise UnauthenticatedError()

        matched_technical = self.technical_authenticator.identify_configured_technical_token(token)
        if matched_technical is not None:
            self._record_token_rejection(
                reason=f"TECHNICAL_TOKEN_ON_HUMAN_ROUTE:{matched_technical}",
                request_path=request_path,
                http_status=403,
            )
            raise ForbiddenError()

        try:
            claims = self.jwt_service.decode_access_token(token)
        except JwtNotConfiguredError as exc:
            logger.error(
                "Authentication unavailable: JWT_SECRET_KEY not configured",
                extra={"event": "auth_not_configured"},
            )
            raise ServiceUnavailableError() from exc
        except JwtValidationError as exc:
            self._record_token_rejection(
                reason=exc.reason_code,
                request_path=request_path,
                http_status=401,
            )
            raise UnauthenticatedError() from exc

        with self.db_manager.read_session() as session:
            user = UserRepository.get_by_id(session, claims.sub)

        if user is None:
            self._record_token_rejection(
                reason="USER_NOT_FOUND",
                request_path=request_path,
                http_status=401,
                subject_user_id=claims.sub,
            )
            raise UnauthenticatedError()

        if user.is_active != 1:
            self._record_token_rejection(
                reason="USER_INACTIVE",
                request_path=request_path,
                http_status=401,
                subject_user_id=user.id,
            )
            raise UnauthenticatedError()

        # Live role from SQLite overrides any stale role claim inside the JWT (ADR D03).
        live_role = HumanRole(user.role)
        return AuthenticatedHuman(
            id=user.id,
            login_normalized=user.login_normalized,
            display_name=user.display_name,
            email=user.email,
            role=live_role,
            is_active=True,
            version=user.version,
        )

    def authenticate_technical_bearer(
        self,
        authorization_header: str | None,
        *,
        expected_kind: TechnicalPrincipalKind,
        request_path: str,
    ) -> TechnicalPrincipal:
        """Validate an inbound UiPathBearer or N8nBearer credential with sanitized audit."""
        try:
            if expected_kind == TechnicalPrincipalKind.UIPATH:
                return self.technical_authenticator.authenticate_uipath(authorization_header)
            if expected_kind == TechnicalPrincipalKind.N8N:
                return self.technical_authenticator.authenticate_n8n_callback(authorization_header)
        except TechnicalAuthError as exc:
            self._record_technical_rejection(
                expected_scheme=expected_kind.value,
                reason=exc.reason_code,
                request_path=request_path,
                http_status=exc.http_status,
            )
            if exc.http_status == 403:
                raise ForbiddenError() from exc
            if exc.http_status == 503:
                raise ServiceUnavailableError() from exc
            raise UnauthenticatedError() from exc

        raise ForbiddenError()

    def _record_token_rejection(
        self,
        *,
        reason: str,
        request_path: str,
        http_status: int,
        subject_user_id: str | None = None,
    ) -> None:
        with self.db_manager.transaction_scope() as session:
            audit_token_rejected(
                session,
                reason=reason,
                request_path=request_path,
                http_status=http_status,
                subject_user_id=subject_user_id,
            )
        logger.info(
            "Bearer token rejected",
            extra={
                "event": "auth_token_rejected",
                "reason": reason,
                "http_status": http_status,
                "path": request_path,
            },
        )

    def _record_technical_rejection(
        self,
        *,
        expected_scheme: str,
        reason: str,
        request_path: str,
        http_status: int,
    ) -> None:
        with self.db_manager.transaction_scope() as session:
            audit_technical_auth_failed(
                session,
                expected_scheme=expected_scheme,
                reason=reason,
                request_path=request_path,
                http_status=http_status,
            )
        logger.info(
            "Technical bearer rejected",
            extra={
                "event": "technical_auth_failed",
                "expected_scheme": expected_scheme,
                "reason": reason,
                "http_status": http_status,
                "path": request_path,
            },
        )
