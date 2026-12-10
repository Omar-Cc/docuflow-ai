"""Contractual Admin routes strictly matching OpenAPI v1.0.0 (E07, E08, E09 / IMP-027).

Implemented operations:
- GET /api/v1/users (`listUsers`, E07)
- POST /api/v1/users (`createUser`, E07, 201 + ETag)
- PATCH /api/v1/users/{id} (`updateUser`, E07, 200 + ETag)
- PATCH /api/v1/expedients/{id}/assignment (`assignExpedient`, E08, 200 + ETag)
- GET /api/v1/audit (`listAudit`, E09)
"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import JSONResponse

from app.core.constants import HumanRole
from app.modules.admin.dependencies import get_admin_service
from app.modules.admin.schemas import (
    AssignmentRequest,
    UserCreateRequest,
    UserUpdateRequest,
)
from app.modules.admin.service import AdminService
from app.modules.identity.dependencies import require_human_roles
from app.modules.identity.policies import ADMIN_ONLY_ROLES
from app.modules.identity.schemas import AuthenticatedHuman

router = APIRouter(prefix="/api/v1", tags=["Administración"])


@router.get(
    "/users",
    operation_id="listUsers",
    status_code=status.HTTP_200_OK,
    summary="Listar cuentas",
)
def list_users(
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    role: Annotated[HumanRole | None, Query()] = None,
    isActive: Annotated[bool | None, Query()] = None,  # noqa: N803
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    admin_service: AdminService = Depends(get_admin_service),  # noqa: B008
) -> JSONResponse:
    page = admin_service.list_users(
        actor=actor,
        cursor=cursor,
        limit=limit,
        role=role,
        is_active=isActive,
        q=q,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())


@router.post(
    "/users",
    operation_id="createUser",
    status_code=status.HTTP_201_CREATED,
    summary="Crear una cuenta",
)
def create_user(
    payload: UserCreateRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    admin_service: AdminService = Depends(get_admin_service),  # noqa: B008
) -> JSONResponse:
    view, status_code, etag = admin_service.create_user(
        actor=actor,
        payload=payload,
        idempotency_key_raw=idempotency_key,
    )
    return JSONResponse(
        status_code=status_code,
        content=view.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.patch(
    "/users/{id}",
    operation_id="updateUser",
    status_code=status.HTTP_200_OK,
    summary="Actualizar una cuenta",
)
def update_user(
    id: uuid.UUID,
    payload: UserUpdateRequest,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    admin_service: AdminService = Depends(get_admin_service),  # noqa: B008
) -> JSONResponse:
    view, status_code, etag = admin_service.update_user(
        actor=actor,
        user_id=id,
        payload=payload,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
    )
    return JSONResponse(
        status_code=status_code,
        content=view.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.patch(
    "/expedients/{id}/assignment",
    operation_id="assignExpedient",
    status_code=status.HTTP_200_OK,
    summary="Asignar o reasignar un expediente",
)
def assign_expedient(
    id: uuid.UUID,
    payload: AssignmentRequest,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    admin_service: AdminService = Depends(get_admin_service),  # noqa: B008
) -> JSONResponse:
    result, status_code, etag = admin_service.assign_expedient(
        actor=actor,
        expedient_id=id,
        payload=payload,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
    )
    return JSONResponse(
        status_code=status_code,
        content=result.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "/audit",
    operation_id="listAudit",
    status_code=status.HTTP_200_OK,
    summary="Consultar auditoría administrativa",
)
def list_audit(
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    correlationId: Annotated[uuid.UUID | None, Query()] = None,  # noqa: N803
    action: Annotated[str | None, Query(min_length=1, max_length=500)] = None,
    from_dt: Annotated[datetime | None, Query(alias="from")] = None,
    to_dt: Annotated[datetime | None, Query(alias="to")] = None,
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    admin_service: AdminService = Depends(get_admin_service),  # noqa: B008
) -> JSONResponse:
    page = admin_service.list_audit(
        actor=actor,
        cursor=cursor,
        limit=limit,
        correlation_id=correlationId,
        action=action,
        from_dt=from_dt,
        to_dt=to_dt,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())
