"""Contractual Dashboard route strictly matching OpenAPI v1.0.0 (IMP-028)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.core.constants import ProcedureCode
from app.modules.dashboard.dependencies import get_dashboard_service
from app.modules.dashboard.service import DashboardService
from app.modules.identity.dependencies import require_human_roles
from app.modules.identity.policies import DASHBOARD_ROLES
from app.modules.identity.schemas import AuthenticatedHuman

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    operation_id="getDashboardSummary",
    status_code=status.HTTP_200_OK,
    summary="Consultar indicadores administrativos",
)
def get_dashboard_summary(
    procedureCode: Annotated[ProcedureCode | None, Query()] = None,  # noqa: N803
    actor: AuthenticatedHuman = Depends(require_human_roles(*DASHBOARD_ROLES)),  # noqa: B008
    dashboard_service: DashboardService = Depends(get_dashboard_service),  # noqa: B008
) -> JSONResponse:
    summary = dashboard_service.get_summary(actor=actor, procedure_code=procedureCode)
    return JSONResponse(status_code=status.HTTP_200_OK, content=summary.to_contract_dict())
