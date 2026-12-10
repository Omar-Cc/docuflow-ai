"""Read-only procedure catalog route strictly matching OpenAPI v1.0.0.

Implemented operation (IMP-010):
- GET /api/v1/procedures (`operationId: listProcedures`)

Explicitly NOT implemented per scope and contract:
- No dynamic CRUD on procedure types or requirements.
"""

from fastapi import APIRouter, Depends, status

from app.modules.identity.dependencies import get_current_human
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.procedures.dependencies import get_procedure_service
from app.modules.procedures.schemas import ProcedureResponse
from app.modules.procedures.service import ProcedureService

router = APIRouter(prefix="/api/v1/procedures", tags=["Dominio"])


@router.get(
    "",
    operation_id="listProcedures",
    response_model=list[ProcedureResponse],
    status_code=status.HTTP_200_OK,
    summary="Consultar catálogo",
)
def list_procedures(
    _actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    procedure_service: ProcedureService = Depends(get_procedure_service),  # noqa: B008
) -> list[ProcedureResponse]:
    """Return active frozen procedure types (DF-01, DF-02) and their required document classes."""
    return procedure_service.list_procedures()
