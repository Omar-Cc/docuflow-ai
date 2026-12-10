"""FastAPI dependency resolvers for NotificationService."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.notifications.service import NotificationService


def get_notification_service(request: Request) -> NotificationService:
    service: NotificationService | None = getattr(request.app.state, "notification_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
