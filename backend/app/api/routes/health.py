"""GET /health endpoint strictly conforming to OpenAPI v1.0.0 (outside /api/v1)."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from app.core.errors import ServiceUnavailableError
from app.db.session import DatabaseManager

router = APIRouter(tags=["Operación"])


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"


@router.get(
    "/health",
    operation_id="getHealth",
    response_model=HealthResponse,
    summary="Estado mínimo del servicio",
)
def get_health(request: Request) -> HealthResponse:
    """Minimal liveness check without credentials, paths, versions, or provider details."""
    db_manager: DatabaseManager | None = getattr(request.app.state, "db", None)
    if db_manager is None or not db_manager.check_health():
        raise ServiceUnavailableError()
    return HealthResponse(status="ok")
