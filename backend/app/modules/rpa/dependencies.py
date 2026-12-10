"""FastAPI dependency resolvers for RpaService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.rpa.service import RpaService


def get_rpa_service(request: Request) -> RpaService:
    service: RpaService | None = getattr(request.app.state, "rpa_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
