"""Contractual Notification routes strictly matching OpenAPI v1.0.0 (IMP-024 / E05).

Implemented operations:
- POST /api/v1/notifications/{id}/result (`reportNotificationResult`, N8nBearer, 200)
- GET /api/v1/expedients/{id}/notifications (`listExpedientNotifications`, E05, HumanBearer, 200)
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import JSONResponse

from app.core.constants import NotificationStatus, NotificationWorkflow
from app.modules.identity.dependencies import get_current_human, get_n8n_principal
from app.modules.identity.schemas import AuthenticatedHuman, TechnicalPrincipal
from app.modules.notifications.dependencies import get_notification_service
from app.modules.notifications.schemas import NotificationResultRequest
from app.modules.notifications.service import NotificationService

router = APIRouter(prefix="/api/v1", tags=["Notificaciones"])


@router.post(
    "/notifications/{id}/result",
    operation_id="reportNotificationResult",
    status_code=status.HTTP_200_OK,
    summary="Reportar resultado de envío por Resend",
)
def report_notification_result(
    id: uuid.UUID,
    payload: NotificationResultRequest,
    principal: TechnicalPrincipal = Depends(get_n8n_principal),  # noqa: B008
    notification_service: NotificationService = Depends(get_notification_service),  # noqa: B008
) -> JSONResponse:
    result = notification_service.report_notification_result(
        principal=principal,
        notification_id=id,
        payload=payload,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=result.to_contract_dict())


@router.get(
    "/expedients/{id}/notifications",
    operation_id="listExpedientNotifications",
    status_code=status.HTTP_200_OK,
    summary="Consultar historial de notificaciones",
)
def list_expedient_notifications(
    id: uuid.UUID,
    request: Request,
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    workflow: Annotated[NotificationWorkflow | None, Query()] = None,
    status_param: Annotated[NotificationStatus | None, Query(alias="status")] = None,
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    notification_service: NotificationService = Depends(get_notification_service),  # noqa: B008
) -> JSONResponse:
    page = notification_service.list_expedient_notifications(
        actor=actor,
        expedient_id=id,
        cursor=cursor,
        limit=limit,
        workflow=workflow,
        status_filter=status_param,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())
