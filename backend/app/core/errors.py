"""Sanitized error model and FastAPI exception handlers conforming to OpenAPI v1.0.0."""

from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_correlation_id, get_logger

logger = get_logger(__name__)

_HTTP_STATUS_TO_CODE: dict[int, tuple[str, str]] = {
    status.HTTP_400_BAD_REQUEST: ("BAD_REQUEST", "Solicitud malformada"),
    status.HTTP_401_UNAUTHORIZED: ("UNAUTHENTICATED", "Identidad ausente, inválida o inactiva"),
    status.HTTP_403_FORBIDDEN: ("FORBIDDEN", "Operación fuera del permiso"),
    status.HTTP_404_NOT_FOUND: ("NOT_FOUND", "Recurso no disponible"),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("BAD_REQUEST", "Método HTTP no permitido"),
    status.HTTP_409_CONFLICT: ("CONFLICT", "Conflicto de estado, intento o idempotencia"),
    status.HTTP_412_PRECONDITION_FAILED: ("STALE_VERSION", "Versión obsoleta"),
    status.HTTP_413_CONTENT_TOO_LARGE: ("FILE_TOO_LARGE", "Archivo supera el máximo"),
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: ("UNSUPPORTED_MEDIA", "Tipo de archivo no admisible"),
    status.HTTP_422_UNPROCESSABLE_CONTENT: ("INVALID_INPUT", "Invariante o campo inválido"),
    status.HTTP_428_PRECONDITION_REQUIRED: ("VERSION_REQUIRED", "Precondición If-Match requerida"),
    status.HTTP_429_TOO_MANY_REQUESTS: ("RATE_LIMITED", "Límite temporal de solicitudes"),
    status.HTTP_503_SERVICE_UNAVAILABLE: ("UNAVAILABLE", "Servicio temporalmente indisponible"),
}


class ErrorField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1, max_length=500)
    code: str = Field(min_length=1, max_length=500)


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=500)
    message: str = Field(min_length=1, max_length=500)
    correlationId: str
    fields: list[ErrorField] | None = None


@dataclass(frozen=True)
class FieldIssue:
    field: str
    code: str


class AppError(Exception):
    """Base sanitized domain/application error mapped to OpenAPI Error response."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        fields: list[FieldIssue] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.fields = fields
        self.headers = headers


class UnauthenticatedError(AppError):
    """Raised when credentials or JWT are missing, invalid, expired, or inactive (401)."""

    def __init__(
        self,
        *,
        message: str = "Identidad ausente, inválida o inactiva",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHENTICATED",
            message=message,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(AppError):
    """Raised when a principal lacks role/capability or uses the wrong principal type (403)."""

    def __init__(
        self,
        *,
        message: str = "Operación fuera del permiso",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message=message,
        )


class NotFoundError(AppError):
    """Raised when a resource is missing or outside the actor's non-disclosure scope (404)."""

    def __init__(
        self,
        *,
        message: str = "Recurso no disponible",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=message,
        )


class BadRequestError(AppError):
    """Raised when a request is structurally malformed or invalid (400)."""

    def __init__(
        self,
        *,
        message: str = "Solicitud malformada",
        fields: list[FieldIssue] | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="BAD_REQUEST",
            message=message,
            fields=fields,
        )


class ConflictError(AppError):
    """Raised on state, attempt, or idempotency payload conflict (409)."""

    def __init__(
        self,
        *,
        message: str = "Conflicto de estado, intento o idempotencia",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT",
            message=message,
        )


class StaleVersionError(AppError):
    """Raised when If-Match version does not match current resource version (412)."""

    def __init__(
        self,
        *,
        message: str = "Versión obsoleta",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            code="STALE_VERSION",
            message=message,
        )


class FileTooLargeError(AppError):
    """Raised when an uploaded file or multipart payload exceeds the ratified byte cap (413)."""

    def __init__(
        self,
        *,
        message: str = "Archivo supera el máximo",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            code="FILE_TOO_LARGE",
            message=message,
        )


class UnsupportedMediaError(AppError):
    """Raised when the real or declared media type/extension is not admissible (415)."""

    def __init__(
        self,
        *,
        message: str = "Tipo de archivo no admisible",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            code="UNSUPPORTED_MEDIA",
            message=message,
        )


class VersionRequiredError(AppError):
    """Raised when a versioned mutation omits the required If-Match precondition (428)."""

    def __init__(
        self,
        *,
        message: str = "Precondición If-Match requerida",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            code="VERSION_REQUIRED",
            message=message,
        )


class RateLimitedError(AppError):
    """Raised when temporary attempt limits are exceeded (429)."""

    def __init__(
        self,
        *,
        message: str = "Límite temporal de solicitudes",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMITED",
            message=message,
        )


class MonetaryOverflowError(AppError):
    """Raised when a monetary subtotal, total, or sum exceeds signed 64-bit INTEGER bounds."""

    def __init__(self, *, field: str | None = None) -> None:
        fields = [FieldIssue(field=field, code="MONETARY_OVERFLOW")] if field else None
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="MONETARY_OVERFLOW",
            message="Importe fuera del rango de almacenamiento.",
            fields=fields,
        )


class ValidationDomainError(AppError):
    """Raised when a domain invariant or input format validation fails (HTTP 422)."""

    def __init__(
        self,
        *,
        message: str = "Invariante o campo inválido",
        field: str | None = None,
        field_code: str = "INVALID_VALUE",
    ) -> None:
        fields = [FieldIssue(field=field, code=field_code)] if field else None
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="INVALID_INPUT",
            message=message,
            fields=fields,
        )


class ServiceUnavailableError(AppError):
    """Raised when an essential local dependency (e.g. SQLite) is unavailable (HTTP 503)."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="UNAVAILABLE",
            message="Servicio temporalmente indisponible",
        )


def build_error_payload(
    *,
    code: str,
    message: str,
    correlation_id: str,
    fields: list[FieldIssue] | None = None,
) -> dict[str, Any]:
    """Build a strictly OpenAPI-compliant sanitized Error payload."""
    model = ErrorResponse(
        code=code[:500],
        message=message[:500],
        correlationId=correlation_id,
        fields=(
            [ErrorField(field=item.field[:500], code=item.code[:500]) for item in fields]
            if fields
            else None
        ),
    )
    return model.model_dump(exclude_none=True)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global sanitized exception handlers on the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        correlation_id = get_correlation_id()
        payload = build_error_payload(
            code=exc.code,
            message=exc.message,
            correlation_id=correlation_id,
            fields=exc.fields,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=payload,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        correlation_id = get_correlation_id()
        issues: list[FieldIssue] = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", ()) if part != "body") or "request"
            err_type = str(err.get("type", "invalid_value")).upper().replace(".", "_")
            issues.append(FieldIssue(field=loc, code=err_type))
        payload = build_error_payload(
            code="INVALID_INPUT",
            message="Invariante o campo inválido",
            correlation_id=correlation_id,
            fields=issues or None,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        correlation_id = get_correlation_id()
        code, default_message = _HTTP_STATUS_TO_CODE.get(
            exc.status_code,
            ("UNAVAILABLE", "Servicio temporalmente indisponible"),
        )
        # Never leak raw exception detail from arbitrary framework HTTPException
        payload = build_error_payload(
            code=code,
            message=default_message,
            correlation_id=correlation_id,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=payload,
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def handle_unhandled_exception(_request: Request, exc: Exception) -> JSONResponse:
        correlation_id = get_correlation_id()
        logger.error(
            "Unhandled server exception",
            extra={
                "event": "unhandled_exception",
                "error_type": type(exc).__name__,
                "correlation_id": correlation_id,
            },
        )
        payload = build_error_payload(
            code="UNAVAILABLE",
            message="Servicio temporalmente indisponible",
            correlation_id=correlation_id,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload,
        )
