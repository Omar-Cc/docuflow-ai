"""FastAPI application entrypoint for DocuFlow AI backend (IMP-005 foundation)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import RequestContextMiddleware
from app.api.routes.health import router as health_router
from app.core.config import Settings, load_settings
from app.core.constants import CONTRACT_VERSION
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.metrics import BackendMetricHooks
from app.db.session import DatabaseManager

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the modular monolith FastAPI application."""
    resolved_settings = settings or load_settings()
    configure_logging(debug=resolved_settings.app_debug)
    metrics = BackendMetricHooks()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        db_manager = DatabaseManager(
            resolved_settings.database_path,
            echo=False,
            metrics=metrics,
        )
        application.state.db = db_manager
        logger.info(
            "DocuFlow AI backend started",
            extra={
                "event": "app_startup",
                "app_env": resolved_settings.app_env.value,
                "contract_version": CONTRACT_VERSION,
            },
        )
        try:
            yield
        finally:
            db_manager.dispose()
            application.state.db = None
            logger.info(
                "DocuFlow AI backend stopped",
                extra={"event": "app_shutdown"},
            )

    application = FastAPI(
        title=resolved_settings.app_name,
        version=CONTRACT_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    application.state.settings = resolved_settings
    application.state.metrics = metrics
    application.state.db = None

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.api_allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "If-Match",
            "Idempotency-Key",
            "X-Correlation-Id",
        ],
    )
    application.add_middleware(RequestContextMiddleware, metrics=metrics)

    register_exception_handlers(application)
    application.include_router(health_router)
    return application


def get_asgi_app() -> FastAPI:
    """Lazy factory alias for Uvicorn (`uvicorn app.main:get_asgi_app --factory`)."""
    return create_app()


app = create_app()
