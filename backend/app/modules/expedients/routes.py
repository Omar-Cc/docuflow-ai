"""Contractual expedient routes strictly matching OpenAPI v1.0.0 for IMP-010.

Implemented operations (IMP-010):
- POST /api/v1/expedients (`operationId: createExpedient`)
- GET /api/v1/expedients (`operationId: listExpedients`)
- GET /api/v1/expedients/{id} (`operationId: getExpedient`)
- GET /api/v1/expedients/{id}/history (`operationId: getExpedientHistory`)

Explicitly NOT implemented per contract and scope:
- E01 (`PATCH /api/v1/expedients/{id}`) remains deferred (`DEFERRED_RF005_COVERED`).
- E08 (`PATCH /api/v1/expedients/{id}/assignment`) deferred to IMP-027.
- Document upload/list (`IMP-011`), submit/process (`IMP-013`), validations/review (`IMP-017/019`).
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, status
from fastapi.responses import JSONResponse

from app.core.constants import ProcedureCode, PublicState
from app.modules.expedients.dependencies import get_expedient_service
from app.modules.expedients.schemas import (
    AssignmentStateFilter,
    CreateExpedientRequest,
)
from app.modules.expedients.service import ExpedientService
from app.modules.identity.dependencies import get_current_human, require_human_roles
from app.modules.identity.policies import EXPEDIENT_CREATE_ROLES
from app.modules.identity.schemas import AuthenticatedHuman

router = APIRouter(prefix="/api/v1/expedients", tags=["Dominio"])


@router.post(
    "",
    operation_id="createExpedient",
    status_code=status.HTTP_201_CREATED,
    summary="Crear borrador",
)
def create_expedient(
    payload: CreateExpedientRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_CREATE_ROLES)),  # noqa: B008
    expedient_service: ExpedientService = Depends(get_expedient_service),  # noqa: B008
) -> JSONResponse:
    """Create a BORRADOR expedient with server-generated code, D04 assignment, and ETag."""
    response, status_code, etag = expedient_service.create_expedient(
        actor=actor,
        payload=payload,
        idempotency_key_raw=idempotency_key,
    )
    return JSONResponse(
        status_code=status_code,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "",
    operation_id="listExpedients",
    status_code=status.HTTP_200_OK,
    summary="Listar expedientes autorizados",
)
def list_expedients(
    request: Request,
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    procedureCode: Annotated[ProcedureCode | None, Query()] = None,  # noqa: N803
    state: Annotated[PublicState | None, Query()] = None,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    assignmentState: Annotated[AssignmentStateFilter | None, Query()] = None,  # noqa: N803
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    expedient_service: ExpedientService = Depends(get_expedient_service),  # noqa: B008
) -> JSONResponse:
    """Return authorized expedients or admin-only UNASSIGNED queue with signed cursor."""
    content = expedient_service.list_expedients(
        actor=actor,
        cursor=cursor,
        limit=limit,
        procedure_code=procedureCode,
        state=state,
        q=q,
        assignment_state=assignmentState,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=content)


@router.get(
    "/{id}",
    operation_id="getExpedient",
    status_code=status.HTTP_200_OK,
    summary="Consultar expediente",
)
def get_expedient(
    id: uuid.UUID,
    request: Request,
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    expedient_service: ExpedientService = Depends(get_expedient_service),  # noqa: B008
) -> JSONResponse:
    """Return authorized expedient detail and strong ETag (supports RF-005 draft recovery)."""
    response, etag = expedient_service.get_expedient(
        actor=actor,
        expedient_id=id,
        request_path=request.url.path,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "/{id}/history",
    operation_id="getExpedientHistory",
    status_code=status.HTTP_200_OK,
    summary="Consultar historial autorizado",
)
def get_expedient_history(
    id: uuid.UUID,
    request: Request,
    cursor: str | None = Query(default=None, min_length=1, max_length=512),
    limit: int = Query(default=25, ge=1, le=100),
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    expedient_service: ExpedientService = Depends(get_expedient_service),  # noqa: B008
) -> JSONResponse:
    """Return authorized, ordered, role-filtered transition history for an expedient."""
    page = expedient_service.get_expedient_history(
        actor=actor,
        expedient_id=id,
        cursor=cursor,
        limit=limit,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())
