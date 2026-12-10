"""Reusable FastAPI authentication & authorization dependencies for IMP-008 and future units."""

from collections.abc import Callable

from fastapi import Depends, Request

from app.core.constants import HumanRole
from app.core.errors import (
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthenticatedError,
)
from app.core.logging import get_logger
from app.db.models import Expedient
from app.db.session import DatabaseManager
from app.modules.identity.audit import audit_access_denied
from app.modules.identity.policies import (
    DocumentAccessTarget,
    ExpedientAccessTarget,
    ExpedientAction,
    authorize_document_access,
    authorize_expedient_access,
    require_roles,
)
from app.modules.identity.schemas import (
    AuthenticatedHuman,
    TechnicalPrincipal,
    TechnicalPrincipalKind,
)
from app.modules.identity.service import AuthService

logger = get_logger(__name__)


def get_db_manager(request: Request) -> DatabaseManager:
    """Resolve the active DatabaseManager from FastAPI app state."""
    db_manager: DatabaseManager | None = getattr(request.app.state, "db", None)
    if db_manager is None:
        raise ServiceUnavailableError()
    return db_manager


def get_auth_service(request: Request) -> AuthService:
    """Resolve the active AuthService from FastAPI app state."""
    auth_service: AuthService | None = getattr(request.app.state, "auth_service", None)
    if auth_service is None:
        raise ServiceUnavailableError()
    return auth_service


def get_current_human(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> AuthenticatedHuman:
    """FastAPI dependency enforcing `HumanBearer` JWT and live SQLite user/role lookup."""
    return auth_service.authenticate_human_bearer(
        request.headers.get("authorization"),
        request_path=request.url.path,
    )


def require_human_roles(
    *allowed_roles: HumanRole,
) -> Callable[..., AuthenticatedHuman]:
    """FastAPI dependency factory enforcing live RBAC against `allowed_roles`."""
    allowed_set = frozenset(allowed_roles)

    def _dependency(
        request: Request,
        actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
        db_manager: DatabaseManager = Depends(get_db_manager),  # noqa: B008
    ) -> AuthenticatedHuman:
        decision = require_roles(actor, allowed_set)
        if not decision.allowed:
            with db_manager.transaction_scope() as session:
                audit_access_denied(
                    session,
                    actor_user_id=actor.id,
                    actor_role=actor.role,
                    reason=decision.reason,
                    http_status=decision.http_status or 403,
                    request_path=request.url.path,
                )
            logger.info(
                "Role authorization denied",
                extra={
                    "event": "authz_role_denied",
                    "user_id": actor.id,
                    "role": actor.role.value,
                    "reason": decision.reason,
                    "path": request.url.path,
                },
            )
            if decision.http_status == 401:
                raise UnauthenticatedError()
            raise ForbiddenError()
        return actor

    return _dependency


def get_uipath_principal(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> TechnicalPrincipal:
    """FastAPI dependency enforcing `UiPathBearer` (`UIPATH_API_TOKEN` exclusively)."""
    return auth_service.authenticate_technical_bearer(
        request.headers.get("authorization"),
        expected_kind=TechnicalPrincipalKind.UIPATH,
        request_path=request.url.path,
    )


def get_n8n_principal(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> TechnicalPrincipal:
    """FastAPI dependency enforcing `N8nBearer` (`N8N_API_TOKEN` exclusively)."""
    return auth_service.authenticate_technical_bearer(
        request.headers.get("authorization"),
        expected_kind=TechnicalPrincipalKind.N8N,
        request_path=request.url.path,
    )


def authorize_expedient_or_raise(
    *,
    db_manager: DatabaseManager,
    actor: AuthenticatedHuman,
    resource: ExpedientAccessTarget | None,
    action: ExpedientAction,
    request_path: str,
    requested_resource_id: str | None = None,
) -> None:
    """Enforce expedient RBAC/ownership/assignment policy, auditing sanitized denials."""
    decision = authorize_expedient_access(actor, resource, action)
    if decision.allowed:
        return

    status_code = decision.http_status or 403
    subject_id = resource.id if resource is not None else requested_resource_id
    fk_expedient_id = resource.id if isinstance(resource, Expedient) else None

    with db_manager.transaction_scope() as session:
        audit_access_denied(
            session,
            actor_user_id=actor.id,
            actor_role=actor.role,
            reason=f"{action.value}:{decision.reason}",
            http_status=status_code,
            request_path=request_path,
            resource_type="expedient",
            expedient_id=fk_expedient_id,
            subject_id=subject_id,
        )
    logger.info(
        "Resource authorization denied",
        extra={
            "event": "authz_resource_denied",
            "user_id": actor.id,
            "role": actor.role.value,
            "action": action.value,
            "reason": decision.reason,
            "http_status": status_code,
            "path": request_path,
        },
    )
    if status_code == 401:
        raise UnauthenticatedError()
    if status_code == 404:
        raise NotFoundError()
    raise ForbiddenError()


def authorize_document_or_raise(
    *,
    db_manager: DatabaseManager,
    actor: AuthenticatedHuman,
    expedient: ExpedientAccessTarget | None,
    document: DocumentAccessTarget | None,
    request_path: str,
    requested_document_id: str | None = None,
) -> None:
    """Enforce document-level access policy, auditing sanitized denials (ready for IMP-011)."""
    decision = authorize_document_access(actor, expedient, document)
    if decision.allowed:
        return

    status_code = decision.http_status or 404
    subject_id = document.id if document is not None else requested_document_id
    fk_expedient_id = expedient.id if isinstance(expedient, Expedient) else None

    with db_manager.transaction_scope() as session:
        audit_access_denied(
            session,
            actor_user_id=actor.id,
            actor_role=actor.role,
            reason=f"DOCUMENT_ACCESS:{decision.reason}",
            http_status=status_code,
            request_path=request_path,
            resource_type="document",
            expedient_id=fk_expedient_id,
            subject_id=subject_id,
        )
    if status_code == 401:
        raise UnauthenticatedError()
    if status_code == 404:
        raise NotFoundError()
    raise ForbiddenError()
