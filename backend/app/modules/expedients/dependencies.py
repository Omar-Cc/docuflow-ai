"""FastAPI dependency resolver for ExpedientService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.expedients.service import ExpedientService


def get_expedient_service(request: Request) -> ExpedientService:
    """Resolve the active ExpedientService from FastAPI app state."""
    service: ExpedientService | None = getattr(request.app.state, "expedient_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
