"""FastAPI dependency resolver for ProcedureService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.procedures.service import ProcedureService


def get_procedure_service(request: Request) -> ProcedureService:
    """Resolve the active ProcedureService from FastAPI app state."""
    service: ProcedureService | None = getattr(request.app.state, "procedure_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
