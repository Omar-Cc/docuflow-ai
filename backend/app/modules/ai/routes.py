"""Contractual Block A AI & Validation routes strictly matching OpenAPI v1.0.0.

Implemented operations:
- POST /api/v1/expedients/{id}/submit (`submitExpedient`, 202 + ETag)
- POST /api/v1/expedients/{id}/process (`requestProcessing`, 202 + ETag)
- GET /api/v1/expedients/{id}/processing (`getExpedientProcessing`, E03, 200)
- GET /api/v1/expedients/{id}/extractions (`listExpedientExtractions`, E04, 200)
- GET /api/v1/expedients/{id}/validations (`getValidations`, 200 + ETag)
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, status
from fastapi.responses import JSONResponse

from app.core.constants import DocumentType
from app.modules.ai.dependencies import get_ai_workflow_service
from app.modules.ai.service import AiWorkflowService
from app.modules.identity.dependencies import get_current_human, require_human_roles
from app.modules.identity.policies import (
    ADMIN_ONLY_ROLES,
    EXPEDIENT_REVIEW_ROLES,
    EXPEDIENT_SUBMIT_ROLES,
)
from app.modules.identity.schemas import AuthenticatedHuman

router = APIRouter(prefix="/api/v1/expedients", tags=["IA"])


@router.post(
    "/{id}/submit",
    operation_id="submitExpedient",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Presentar o volver a presentar",
)
def submit_expedient(
    id: uuid.UUID,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_SUBMIT_ROLES)),  # noqa: B008
    ai_service: AiWorkflowService = Depends(get_ai_workflow_service),  # noqa: B008
) -> JSONResponse:
    response, status_code, etag = ai_service.submit_expedient(
        actor=actor,
        expedient_id=id,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
        request_path=request.url.path,
    )
    return JSONResponse(
        status_code=status_code,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.post(
    "/{id}/process",
    operation_id="requestProcessing",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar procesamiento o reintento IA",
)
def request_processing(
    id: uuid.UUID,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    ai_service: AiWorkflowService = Depends(get_ai_workflow_service),  # noqa: B008
) -> JSONResponse:
    response, status_code, etag = ai_service.request_processing(
        actor=actor,
        expedient_id=id,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
        request_path=request.url.path,
    )
    return JSONResponse(
        status_code=status_code,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "/{id}/processing",
    operation_id="getExpedientProcessing",
    status_code=status.HTTP_200_OK,
    summary="Consultar progreso IA",
)
def get_expedient_processing(
    id: uuid.UUID,
    request: Request,
    revisionId: Annotated[uuid.UUID | None, Query()] = None,  # noqa: N803
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    ai_service: AiWorkflowService = Depends(get_ai_workflow_service),  # noqa: B008
) -> JSONResponse:
    view = ai_service.get_processing_view(
        actor=actor,
        expedient_id=id,
        revision_id=revisionId,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=view.to_contract_dict())


@router.get(
    "/{id}/extractions",
    operation_id="listExpedientExtractions",
    status_code=status.HTTP_200_OK,
    summary="Consultar extracciones y datos efectivos",
)
def list_expedient_extractions(
    id: uuid.UUID,
    request: Request,
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    revisionId: Annotated[uuid.UUID | None, Query()] = None,  # noqa: N803
    docType: Annotated[DocumentType | None, Query()] = None,  # noqa: N803
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_REVIEW_ROLES)),  # noqa: B008
    ai_service: AiWorkflowService = Depends(get_ai_workflow_service),  # noqa: B008
) -> JSONResponse:
    page = ai_service.list_expedient_extractions(
        actor=actor,
        expedient_id=id,
        cursor=cursor,
        limit=limit,
        revision_id=revisionId,
        doc_type=docType,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())


@router.get(
    "/{id}/validations",
    operation_id="getValidations",
    status_code=status.HTTP_200_OK,
    summary="Consultar hallazgos vigentes",
)
def get_validations(
    id: uuid.UUID,
    request: Request,
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    ai_service: AiWorkflowService = Depends(get_ai_workflow_service),  # noqa: B008
) -> JSONResponse:
    snapshot, etag = ai_service.get_validations(
        actor=actor,
        expedient_id=id,
        request_path=request.url.path,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=snapshot.to_contract_dict(),
        headers={"ETag": etag},
    )
