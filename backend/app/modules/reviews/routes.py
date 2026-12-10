"""Contractual Review & Extraction Correction routes strictly matching OpenAPI v1.0.0 (IMP-019).

Implemented operations:
- PATCH /api/v1/extractions/{id} (`correctExtraction`, 200 + ETag)
- POST /api/v1/expedients/{id}/review (`decideExpedient`, 200 + ETag)
"""

import uuid

from fastapi import APIRouter, Depends, Header, Request, status
from fastapi.responses import JSONResponse

from app.modules.identity.dependencies import require_human_roles
from app.modules.identity.policies import EXPEDIENT_REVIEW_ROLES
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.reviews.dependencies import get_review_service
from app.modules.reviews.schemas import CorrectionRequest, ReviewRequest
from app.modules.reviews.service import ReviewService

router = APIRouter(prefix="/api/v1", tags=["Dominio"])


@router.patch(
    "/extractions/{id}",
    operation_id="correctExtraction",
    status_code=status.HTTP_200_OK,
    summary="Corregir datos extraídos",
)
def correct_extraction(
    id: uuid.UUID,
    payload: CorrectionRequest,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_REVIEW_ROLES)),  # noqa: B008
    review_service: ReviewService = Depends(get_review_service),  # noqa: B008
) -> JSONResponse:
    response, status_code, etag = review_service.correct_extraction(
        actor=actor,
        extraction_id=id,
        payload=payload,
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
    "/expedients/{id}/review",
    operation_id="decideExpedient",
    status_code=status.HTTP_200_OK,
    summary="Emitir decisión humana",
)
def decide_expedient(
    id: uuid.UUID,
    payload: ReviewRequest,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_REVIEW_ROLES)),  # noqa: B008
    review_service: ReviewService = Depends(get_review_service),  # noqa: B008
) -> JSONResponse:
    response, status_code, etag = review_service.decide_expedient(
        actor=actor,
        expedient_id=id,
        payload=payload,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
        request_path=request.url.path,
    )
    return JSONResponse(
        status_code=status_code,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )
