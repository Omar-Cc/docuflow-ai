"""Contractual RPA routes strictly matching OpenAPI v1.0.0 (IMP-022 / E06).

Implemented operations:
- POST /api/v1/rpa/jobs/claim (`claimRpaJob`, UiPathBearer, 200 / 204)
- POST /api/v1/rpa/jobs/{id}/result (`reportRpaResult`, UiPathBearer, 200)
- POST /api/v1/rpa/jobs/{id}/retry (`retryRpaJob`, HumanBearer ADMIN, 202 + ETag)
- GET /api/v1/rpa/jobs (`listRpaJobs`, E06, HumanBearer ADMIN, 200)
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Response, status
from fastapi.responses import JSONResponse

from app.core.constants import AutomationJobStatus
from app.modules.identity.dependencies import get_uipath_principal, require_human_roles
from app.modules.identity.policies import ADMIN_ONLY_ROLES
from app.modules.identity.schemas import AuthenticatedHuman, TechnicalPrincipal
from app.modules.rpa.dependencies import get_rpa_service
from app.modules.rpa.schemas import RpaResultRequest, RpaRetryRequest
from app.modules.rpa.service import RpaService

router = APIRouter(prefix="/api/v1/rpa/jobs", tags=["RPA"])


@router.post(
    "/claim",
    operation_id="claimRpaJob",
    status_code=status.HTTP_200_OK,
    summary="Tomar tarea RPA",
)
def claim_rpa_job(
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    principal: TechnicalPrincipal = Depends(get_uipath_principal),  # noqa: B008
    rpa_service: RpaService = Depends(get_rpa_service),  # noqa: B008
) -> Response:
    claim = rpa_service.claim_job(
        principal=principal,
        idempotency_key_raw=idempotency_key,
    )
    if claim is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return JSONResponse(status_code=status.HTTP_200_OK, content=claim.to_contract_dict())


@router.post(
    "/{id}/result",
    operation_id="reportRpaResult",
    status_code=status.HTTP_200_OK,
    summary="Reportar resultado RPA",
)
def report_rpa_result(
    id: uuid.UUID,
    payload: RpaResultRequest,
    principal: TechnicalPrincipal = Depends(get_uipath_principal),  # noqa: B008
    rpa_service: RpaService = Depends(get_rpa_service),  # noqa: B008
) -> JSONResponse:
    job = rpa_service.report_result(
        principal=principal,
        job_id=id,
        payload=payload,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=job.to_contract_dict())


@router.post(
    "/{id}/retry",
    operation_id="retryRpaJob",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Reintentar tarea RPA fallida o incierta",
)
def retry_rpa_job(
    id: uuid.UUID,
    payload: RpaRetryRequest,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    rpa_service: RpaService = Depends(get_rpa_service),  # noqa: B008
) -> JSONResponse:
    job, status_code, etag = rpa_service.retry_job(
        actor=actor,
        job_id=id,
        payload=payload,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
    )
    return JSONResponse(
        status_code=status_code,
        content=job.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "",
    operation_id="listRpaJobs",
    status_code=status.HTTP_200_OK,
    summary="Consultar tablero operativo RPA",
)
def list_rpa_jobs(
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    status_param: Annotated[AutomationJobStatus | None, Query(alias="status")] = None,
    expedientCode: Annotated[str | None, Query(min_length=1, max_length=100)] = None,  # noqa: N803
    actor: AuthenticatedHuman = Depends(require_human_roles(*ADMIN_ONLY_ROLES)),  # noqa: B008
    rpa_service: RpaService = Depends(get_rpa_service),  # noqa: B008
) -> JSONResponse:
    page = rpa_service.list_jobs(
        actor=actor,
        cursor=cursor,
        limit=limit,
        status_filter=status_param,
        expedient_code=expedientCode,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())
