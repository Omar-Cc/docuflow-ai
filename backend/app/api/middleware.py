"""Pure ASGI middleware for correlation IDs, sanitized request logs, and metric hooks."""

import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import get_logger, reset_correlation_id, set_correlation_id
from app.core.metrics import BackendMetricHooks

logger = get_logger(__name__)


class RequestContextMiddleware:
    """Bind a UUID correlation ID per request, emit sanitized access logs and metrics."""

    def __init__(self, app: ASGIApp, *, metrics: BackendMetricHooks) -> None:
        self.app = app
        self.metrics = metrics

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming_correlation: str | None = None
        for raw_name, raw_value in scope.get("headers", ()):
            if raw_name.lower() == b"x-correlation-id":
                incoming_correlation = raw_value.decode("latin-1", errors="ignore")
                break

        correlation_id = set_correlation_id(incoming_correlation)
        started_at = time.perf_counter()
        status_code = 500
        method = str(scope.get("method", "UNKNOWN"))
        raw_path = str(scope.get("path", "/"))

        async def send_with_correlation(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                headers = list(message.get("headers", ()))
                headers.append((b"x-correlation-id", correlation_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_correlation)
        finally:
            duration = time.perf_counter() - started_at
            route = scope.get("route")
            route_label = getattr(route, "path", None) or "unmatched"
            self.metrics.observe_http_request(
                method=method,
                route=route_label,
                status_code=status_code,
                duration_seconds=duration,
            )
            logger.info(
                "HTTP request completed",
                extra={
                    "event": "http_request",
                    "method": method,
                    "path": raw_path,
                    "route": route_label,
                    "status_code": status_code,
                    "duration_ms": round(duration * 1000, 2),
                    "correlation_id": correlation_id,
                },
            )
            reset_correlation_id()
