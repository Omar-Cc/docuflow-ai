"""FastAPI dependency resolvers for AI workflow service and worker."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.ai.service import AiWorkflowService


def get_ai_workflow_service(request: Request) -> AiWorkflowService:
    service: AiWorkflowService | None = getattr(request.app.state, "ai_workflow_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
