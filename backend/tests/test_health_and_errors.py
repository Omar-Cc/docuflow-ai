"""Tests for GET /health OpenAPI v1.0.0 contract, sanitized errors, logs, and metrics."""

import json
import logging
import uuid
from pathlib import Path

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import MonetaryOverflowError
from app.core.logging import JsonStructuredFormatter
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_health_matches_openapi_v1_contract(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"status": "ok"}

    correlation_id = response.headers.get("x-correlation-id")
    assert correlation_id is not None
    uuid.UUID(correlation_id)

    # Cross-check against frozen OpenAPI v1.0.0 Health schema
    spec = json.loads(
        (REPO_ROOT / "docs" / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
    )
    health_schema = spec["components"]["schemas"]["Health"]
    assert list(response.json().keys()) == health_schema["required"]
    assert response.json()["status"] == health_schema["properties"]["status"]["const"]


def test_health_propagates_valid_correlation_id_header(client: TestClient) -> None:
    incoming = "00000000-0000-4000-8000-000000000099"
    response = client.get("/health", headers={"X-Correlation-Id": incoming})
    assert response.status_code == 200
    assert response.headers["x-correlation-id"] == incoming


def test_health_returns_sanitized_503_when_db_unavailable(test_settings: Settings) -> None:
    application = create_app(test_settings)
    with TestClient(application, raise_server_exceptions=False) as test_client:
        # Simulate unavailable database manager
        application.state.db = None
        response = test_client.get("/health")

    assert response.status_code == 503
    body = response.json()
    assert set(body.keys()) == {"code", "message", "correlationId"}
    assert body["code"] == "UNAVAILABLE"
    assert body["message"] == "Servicio temporalmente indisponible"
    uuid.UUID(body["correlationId"])
    assert str(test_settings.database_path) not in response.text


@pytest.mark.parametrize(
    "unimplemented_path",
    [
        "/api/v1/health",
        "/api/v1/auth/logout",
        "/api/v1/users",
        "/api/v1/audit",
        "/api/v1/rpa/jobs",
        "/metrics",
        "/docs",
        "/openapi.json",
    ],
)
def test_no_extra_or_premature_endpoints_exposed(
    client: TestClient,
    unimplemented_path: str,
) -> None:
    response = client.get(unimplemented_path)
    assert response.status_code == 404
    body = response.json()
    assert set(body.keys()) == {"code", "message", "correlationId"}
    assert body["code"] == "NOT_FOUND"
    uuid.UUID(body["correlationId"])


def test_sanitized_error_handlers_for_monetary_overflow_and_unhandled_exceptions(
    test_settings: Settings,
) -> None:
    application = create_app(test_settings)
    probe_router = APIRouter()

    @probe_router.get("/_test/overflow")
    def _raise_overflow() -> None:
        raise MonetaryOverflowError(field="totalAmount")

    @probe_router.get("/_test/crash")
    def _raise_crash() -> None:
        raise RuntimeError("secret-db-path=/data/db/docuflow.db token=Bearer abc123")

    application.include_router(probe_router)

    with TestClient(application, raise_server_exceptions=False) as test_client:
        r_overflow = test_client.get("/_test/overflow")
        assert r_overflow.status_code == 422
        body_overflow = r_overflow.json()
        assert body_overflow["code"] == "MONETARY_OVERFLOW"
        assert body_overflow["fields"] == [{"field": "totalAmount", "code": "MONETARY_OVERFLOW"}]
        uuid.UUID(body_overflow["correlationId"])

        r_crash = test_client.get("/_test/crash")
        assert r_crash.status_code == 503
        body_crash = r_crash.json()
        assert set(body_crash.keys()) == {"code", "message", "correlationId"}
        assert body_crash["code"] == "UNAVAILABLE"
        assert "secret-db-path" not in r_crash.text
        assert "abc123" not in r_crash.text


def test_structured_json_formatter_redacts_secrets_and_tokens() -> None:
    formatter = JsonStructuredFormatter()
    record = logging.LogRecord(
        name="docuflow.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=(
            "Auth failed with Bearer eyJhbGciOiJIUzI1NiJ9.aaa111111.bbb222222 "
            "and api_key=AIzaSy12345678901234567890123"
        ),
        args=(),
        exc_info=None,
    )
    record.password = "plain-secret-pwd"  # noqa: S105
    record.jwt_token = "eyJhbGciOiJIUzI1NiJ9.ccc111111.ddd222222"  # noqa: S105
    record.safe_field = "EXP-SINT-0001"

    formatted = formatter.format(record)
    parsed = json.loads(formatted)
    assert parsed["safe_field"] == "EXP-SINT-0001"
    assert parsed["password"] == "[REDACTED]"  # noqa: S105
    assert parsed["jwt_token"] == "[REDACTED]"  # noqa: S105
    assert "plain-secret-pwd" not in formatted
    assert "eyJhbGciOiJIUzI1NiJ9" not in formatted
    assert "AIzaSy12345678901234567890123" not in formatted


def test_http_metric_hooks_observe_health_request(test_settings: Settings) -> None:
    application = create_app(test_settings)
    with TestClient(application) as test_client:
        res = test_client.get("/health")
        assert res.status_code == 200
        count = application.state.metrics.http_requests_total.labels(
            method="GET",
            route="/health",
            status_class="2xx",
        )._value.get()
        assert count == 1.0
