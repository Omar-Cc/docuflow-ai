"""FastAPI application entrypoint for DocuFlow AI backend (IMP-005+ / IMP-008 / IMP-010 / 011)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import RequestContextMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.metrics import router as metrics_router
from app.core.config import Settings, load_settings
from app.core.constants import CONTRACT_VERSION, AppEnvironment
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.metrics import BackendMetricHooks
from app.core.pagination import CursorCodec
from app.db.session import DatabaseManager
from app.modules.admin.routes import router as admin_router
from app.modules.admin.service import AdminService
from app.modules.ai.gemini_adapter import GeminiDocumentAiAdapter
from app.modules.ai.ports import DocumentAiPort
from app.modules.ai.routes import router as ai_router
from app.modules.ai.service import AiWorkflowService
from app.modules.ai.worker import AiProcessingWorker
from app.modules.dashboard.routes import router as dashboard_router
from app.modules.dashboard.service import DashboardService
from app.modules.documents.routes import router as documents_router
from app.modules.documents.service import DocumentCustodyService
from app.modules.documents.storage import DocumentStorage
from app.modules.expedients.routes import router as expedients_router
from app.modules.expedients.service import ExpedientService
from app.modules.identity.jwt_service import JwtService
from app.modules.identity.passwords import PasswordService
from app.modules.identity.rate_limit import LoginRateLimiter
from app.modules.identity.routes import router as auth_router
from app.modules.identity.service import AuthService
from app.modules.identity.technical import TechnicalAuthenticator
from app.modules.notifications.outbox import NotificationOutboxDispatcher
from app.modules.notifications.routes import router as notifications_router
from app.modules.notifications.service import NotificationService
from app.modules.procedures.routes import router as procedures_router
from app.modules.procedures.seed import seed_catalog_if_migrated
from app.modules.procedures.service import ProcedureService
from app.modules.reviews.routes import router as reviews_router
from app.modules.reviews.service import ReviewService
from app.modules.rpa.routes import router as rpa_router
from app.modules.rpa.service import RpaService

logger = get_logger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    ai_port: DocumentAiPort | None = None,
    outbox_http_client: httpx.Client | None = None,
) -> FastAPI:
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
        password_service = PasswordService()
        jwt_service = JwtService(resolved_settings)
        technical_authenticator = TechnicalAuthenticator(resolved_settings, jwt_service)
        rate_limiter = LoginRateLimiter()
        cursor_codec = CursorCodec(resolved_settings)
        auth_service = AuthService(
            settings=resolved_settings,
            db_manager=db_manager,
            password_service=password_service,
            jwt_service=jwt_service,
            technical_authenticator=technical_authenticator,
            rate_limiter=rate_limiter,
        )
        procedure_service = ProcedureService(db_manager=db_manager)
        expedient_service = ExpedientService(
            settings=resolved_settings,
            db_manager=db_manager,
            cursor_codec=cursor_codec,
        )
        document_storage = DocumentStorage(resolved_settings.document_storage_path)
        document_service = DocumentCustodyService(
            settings=resolved_settings,
            db_manager=db_manager,
            storage=document_storage,
            cursor_codec=cursor_codec,
        )
        resolved_ai_port: DocumentAiPort = ai_port or GeminiDocumentAiAdapter(resolved_settings)
        ai_worker = AiProcessingWorker(
            settings=resolved_settings,
            db_manager=db_manager,
            storage=document_storage,
            ai_port=resolved_ai_port,
            metrics=metrics,
        )
        ai_workflow_service = AiWorkflowService(
            settings=resolved_settings,
            db_manager=db_manager,
            cursor_codec=cursor_codec,
            worker=ai_worker,
        )
        outbox_dispatcher = NotificationOutboxDispatcher(
            settings=resolved_settings,
            db_manager=db_manager,
            metrics=metrics,
            http_client=outbox_http_client,
        )
        notification_service = NotificationService(
            db_manager=db_manager,
            cursor_codec=cursor_codec,
            metrics=metrics,
        )
        review_service = ReviewService(
            db_manager=db_manager,
            outbox_dispatcher=outbox_dispatcher,
            metrics=metrics,
        )
        rpa_service = RpaService(
            settings=resolved_settings,
            db_manager=db_manager,
            cursor_codec=cursor_codec,
            outbox_dispatcher=outbox_dispatcher,
            metrics=metrics,
        )
        admin_service = AdminService(
            settings=resolved_settings,
            db_manager=db_manager,
            password_service=password_service,
            cursor_codec=cursor_codec,
        )
        dashboard_service = DashboardService(db_manager=db_manager)

        # Idempotently ensure the frozen DF-01 / DF-02 procedure catalog exists once migrated.
        seed_catalog_if_migrated(db_manager)
        # Ensure custody storage directories and safely reconcile any crash-leftover orphans.
        document_storage.ensure_directories()
        document_service.reconcile_orphans(min_age_seconds=0.0)
        # Recover any expired leases left open after an abrupt restart (D01 / D05 / D07 / A07).
        ai_worker.recover_expired_leases()
        rpa_service.recover_expired_leases()
        outbox_dispatcher.recover_expired_leases_and_deadlines()
        if resolved_settings.app_env != AppEnvironment.TEST:
            ai_worker.start()
            outbox_dispatcher.start()

        application.state.db = db_manager
        application.state.password_service = password_service
        application.state.jwt_service = jwt_service
        application.state.technical_authenticator = technical_authenticator
        application.state.rate_limiter = rate_limiter
        application.state.cursor_codec = cursor_codec
        application.state.auth_service = auth_service
        application.state.procedure_service = procedure_service
        application.state.expedient_service = expedient_service
        application.state.document_storage = document_storage
        application.state.document_service = document_service
        application.state.ai_worker = ai_worker
        application.state.ai_workflow_service = ai_workflow_service
        application.state.outbox_dispatcher = outbox_dispatcher
        application.state.notification_service = notification_service
        application.state.review_service = review_service
        application.state.rpa_service = rpa_service
        application.state.admin_service = admin_service
        application.state.dashboard_service = dashboard_service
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
            await ai_worker.stop()
            await outbox_dispatcher.stop()
            db_manager.dispose()
            application.state.db = None
            application.state.auth_service = None
            application.state.procedure_service = None
            application.state.expedient_service = None
            application.state.document_service = None
            application.state.document_storage = None
            application.state.ai_worker = None
            application.state.ai_workflow_service = None
            application.state.outbox_dispatcher = None
            application.state.notification_service = None
            application.state.review_service = None
            application.state.rpa_service = None
            application.state.admin_service = None
            application.state.dashboard_service = None
            application.state.cursor_codec = None
            application.state.password_service = None
            application.state.jwt_service = None
            application.state.technical_authenticator = None
            application.state.rate_limiter = None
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
    application.state.auth_service = None
    application.state.procedure_service = None
    application.state.expedient_service = None
    application.state.document_storage = None
    application.state.document_service = None
    application.state.ai_worker = None
    application.state.ai_workflow_service = None
    application.state.outbox_dispatcher = None
    application.state.notification_service = None
    application.state.review_service = None
    application.state.rpa_service = None
    application.state.admin_service = None
    application.state.dashboard_service = None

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
        expose_headers=[
            "ETag",
            "X-Correlation-Id",
            "Content-Disposition",
        ],
    )
    application.add_middleware(RequestContextMiddleware, metrics=metrics)

    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(metrics_router)
    application.include_router(auth_router)
    application.include_router(procedures_router)
    application.include_router(expedients_router)
    application.include_router(documents_router)
    application.include_router(ai_router)
    application.include_router(reviews_router)
    application.include_router(rpa_router)
    application.include_router(notifications_router)
    application.include_router(admin_router)
    application.include_router(dashboard_router)
    return application


def get_asgi_app() -> FastAPI:
    """Lazy factory alias for Uvicorn (`uvicorn app.main:get_asgi_app --factory`)."""
    return create_app()


app = create_app()
