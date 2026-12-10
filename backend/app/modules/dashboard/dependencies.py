"""FastAPI dependency resolvers for DashboardService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.dashboard.service import DashboardService


def get_dashboard_service(request: Request) -> DashboardService:
    service: DashboardService | None = getattr(request.app.state, "dashboard_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
