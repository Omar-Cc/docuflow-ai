"""Contractual authentication routes strictly matching OpenAPI v1.0.0.

Implemented operations (IMP-008):
- POST /api/v1/auth/login (`operationId: login`)
- GET /api/v1/auth/me (`operationId: getMe`)

Explicitly NOT implemented per ADR D03 and IMP-008 scope:
- No server-side logout endpoint (client-side token/cache removal in IMP-009).
- No refresh tokens, public registration, password reset, or E07 user management.
"""

from fastapi import APIRouter, Depends, Request, status

from app.modules.identity.dependencies import get_auth_service, get_current_human
from app.modules.identity.schemas import (
    ActorResponse,
    AuthenticatedHuman,
    LoginRequest,
    LoginResponse,
)
from app.modules.identity.service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Identidad"])


@router.post(
    "/login",
    operation_id="login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
)
def login(
    payload: LoginRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> LoginResponse:
    """Verify Argon2id credentials & active account; emit 900s HS256 JWT."""
    client_host = request.client.host if request.client and request.client.host else "unknown"
    return auth_service.login(payload, client_key=client_host)


@router.get(
    "/me",
    operation_id="getMe",
    response_model=ActorResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar identidad autenticada",
)
def get_me(
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
) -> ActorResponse:
    """Return live authenticated human identity and current database role without credentials."""
    return actor.to_actor_response()
