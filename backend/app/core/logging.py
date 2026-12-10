"""Structured JSON logging with correlation ID propagation and secret redaction."""

import json
import logging
import re
import uuid
from contextvars import ContextVar
from typing import Any

from app.core.time import format_utc_iso

_correlation_id_ctx: ContextVar[str | None] = ContextVar("docuflow_correlation_id", default=None)

REDACTED_VALUE = "[REDACTED]"

SENSITIVE_KEY_MARKERS: tuple[str, ...] = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
    "jwt",
    "credential",
    "private_key",
    "document_content",
    "file_bytes",
    "raw_content",
    "base64",
    "resend",
    "gemini_api",
    "uipath_api",
    "n8n_api",
    "n8n_webhook_token",
)

_SENSITIVE_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    re.compile(r"\$argon2(?:id|i|d)\$[^\s\"',;]+"),
    re.compile(r"\b(?:AIza[0-9A-Za-z\-_]{20,}|re_[0-9A-Za-z_]{16,}|ghp_[0-9A-Za-z]{20,})\b"),
    re.compile(
        r"(password|secret|token|api_key|authorization)\s*[:=]\s*[^\s,;]+",
        re.IGNORECASE,
    ),
)

_STANDARD_LOG_ATTRS = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    }
)


def set_correlation_id(correlation_id: str | None) -> str:
    """Bind a valid UUID correlation_id to the current async/thread context."""
    resolved = normalize_correlation_id(correlation_id)
    _correlation_id_ctx.set(resolved)
    return resolved


def get_correlation_id() -> str:
    """Return active correlation_id or generate a fresh UUIDv4."""
    current = _correlation_id_ctx.get()
    if current:
        return current
    generated = str(uuid.uuid4())
    _correlation_id_ctx.set(generated)
    return generated


def reset_correlation_id() -> None:
    """Clear correlation_id from the current context."""
    _correlation_id_ctx.set(None)


def normalize_correlation_id(candidate: str | None) -> str:
    """Accept an incoming UUID string or return a newly generated UUIDv4."""
    if candidate:
        try:
            return str(uuid.UUID(candidate.strip()))
        except ValueError:
            pass
    return str(uuid.uuid4())


def is_sensitive_key(key: str) -> bool:
    """Return True if a field/key name may hold credentials, tokens, or raw document content."""
    lowered = key.lower().replace("-", "_")
    return any(marker in lowered for marker in SENSITIVE_KEY_MARKERS)


def sanitize_string(value: str) -> str:
    """Redact credential-like patterns from arbitrary log/audit text."""
    sanitized = value
    for pattern in _SENSITIVE_VALUE_PATTERNS:
        sanitized = pattern.sub(REDACTED_VALUE, sanitized)
    return sanitized


def sanitize_data(value: Any, *, _depth: int = 0) -> Any:
    """Recursively redact sensitive keys, bytes payloads, and credential patterns."""
    if _depth > 8:
        return "[TRUNCATED]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, (bytes, bytearray, memoryview)):
        return REDACTED_VALUE
    if isinstance(value, str):
        return sanitize_string(value)
    if isinstance(value, dict):
        sanitized_dict: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if is_sensitive_key(key_str):
                sanitized_dict[key_str] = REDACTED_VALUE
            else:
                sanitized_dict[key_str] = sanitize_data(v, _depth=_depth + 1)
        return sanitized_dict
    if isinstance(value, (list, tuple, set)):
        return [sanitize_data(item, _depth=_depth + 1) for item in value]
    return sanitize_string(str(value))


class JsonStructuredFormatter(logging.Formatter):
    """Structured JSON log formatter with mandatory correlation_id and redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": format_utc_iso(),
            "level": record.levelname,
            "logger": record.name,
            "message": sanitize_string(record.getMessage()),
            "correlation_id": getattr(record, "correlation_id", None) or get_correlation_id(),
        }
        for key, value in record.__dict__.items():
            if key in _STANDARD_LOG_ATTRS or key.startswith("_") or key == "correlation_id":
                continue
            if is_sensitive_key(key):
                payload[key] = REDACTED_VALUE
            else:
                payload[key] = sanitize_data(value)

        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(*, debug: bool = False) -> None:
    """Configure structured JSON logging on the `docuflow` namespace logger."""
    root = logging.getLogger("docuflow")
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    root.propagate = False

    if not any(isinstance(h.formatter, JsonStructuredFormatter) for h in root.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonStructuredFormatter())
        root.handlers.clear()
        root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the `docuflow` structured logging hierarchy."""
    normalized = name if name.startswith("docuflow") else f"docuflow.{name}"
    return logging.getLogger(normalized)
