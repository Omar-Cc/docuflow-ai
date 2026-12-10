"""FastAPI dependency resolvers for AdminService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.admin.service import AdminService


def get_admin_service(request: Request) -> AdminService:
    service: AdminService | None = getattr(request.app.state, "admin_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
