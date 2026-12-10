"""DocuIdentity — Authentication, authorization, RBAC, ownership, and technical identities.

Implemented in IMP-008 strictly bound to:
- OpenAPI v1.0.0 (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`)
- ADR D03 (15-min JWT HS256, Argon2id, live user/role lookup, client-side logout)
- ADR D04 (evaluator assignment and eligibility)
- ADR D05 / D16 (isolated HumanBearer, UiPathBearer, N8nBearer; no RESEND_API_KEY)
- docs/domain/authorization-matrix.md & RN-003 / RN-020
"""

from app.modules.identity.dependencies import (
    authorize_expedient_or_raise,
    get_auth_service,
    get_current_human,
    get_n8n_principal,
    get_uipath_principal,
    require_human_roles,
)
from app.modules.identity.policies import (
    ADMIN_ONLY_ROLES,
    ALL_HUMAN_ROLES,
    DASHBOARD_ROLES,
    EXPEDIENT_CREATE_ROLES,
    EXPEDIENT_REVIEW_ROLES,
    EXPEDIENT_SUBMIT_ROLES,
    DocumentAccessTarget,
    ExpedientAccessTarget,
    ExpedientAction,
    authorize_document_access,
    authorize_expedient_access,
    build_expedient_visibility_filter,
    is_eligible_evaluator,
    require_roles,
)
from app.modules.identity.routes import router as auth_router
from app.modules.identity.schemas import (
    ActorResponse,
    AuthenticatedHuman,
    LoginRequest,
    LoginResponse,
    TechnicalPrincipal,
    TechnicalPrincipalKind,
)

__all__ = [
    "ADMIN_ONLY_ROLES",
    "ALL_HUMAN_ROLES",
    "ActorResponse",
    "AuthenticatedHuman",
    "DASHBOARD_ROLES",
    "DocumentAccessTarget",
    "EXPEDIENT_CREATE_ROLES",
    "EXPEDIENT_REVIEW_ROLES",
    "EXPEDIENT_SUBMIT_ROLES",
    "ExpedientAccessTarget",
    "ExpedientAction",
    "LoginRequest",
    "LoginResponse",
    "TechnicalPrincipal",
    "TechnicalPrincipalKind",
    "auth_router",
    "authorize_document_access",
    "authorize_expedient_access",
    "authorize_expedient_or_raise",
    "build_expedient_visibility_filter",
    "get_auth_service",
    "get_current_human",
    "get_n8n_principal",
    "get_uipath_principal",
    "is_eligible_evaluator",
    "require_human_roles",
    "require_roles",
]
