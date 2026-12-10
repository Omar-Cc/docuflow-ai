"""GET /metrics route exposing Prometheus text metrics with network isolation (IMP-029)."""

from __future__ import annotations

import ipaddress

from fastapi import APIRouter, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST

from app.core.errors import ForbiddenError, ServiceUnavailableError
from app.core.metrics import BackendMetricHooks
from app.db.session import DatabaseManager

router = APIRouter(tags=["Operación"])

_ALLOWED_CLIENT_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})
_PRIVATE_MONITORING_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
)


def _is_monitoring_network_client(host: str | None) -> bool:
    """Allow loopback, testclient, and RFC 1918 / ULA private monitoring networks only."""
    if not host:
        return False
    cleaned = host.strip().lower()
    if cleaned in _ALLOWED_CLIENT_HOSTS:
        return True
    try:
        addr = ipaddress.ip_address(cleaned)
        return any(addr in net for net in _PRIVATE_MONITORING_NETWORKS)
    except ValueError:
        return False


@router.get(
    "/metrics",
    operation_id="getMetrics",
    summary="Métricas Prometheus",
)
def get_metrics(request: Request) -> Response:
    """Expose Prometheus text exposition after reconciling SQLite state gauges."""
    client_host = request.client.host if request.client is not None else None
    if not _is_monitoring_network_client(client_host):
        raise ForbiddenError(message="Acceso a métricas restringido a red de monitoreo.")

    metrics: BackendMetricHooks | None = getattr(request.app.state, "metrics", None)
    db_manager: DatabaseManager | None = getattr(request.app.state, "db", None)
    if metrics is None or db_manager is None or not db_manager.check_health():
        raise ServiceUnavailableError()

    with db_manager.read_session() as session:
        metrics.reconcile_gauges_from_session(session)

    return Response(
        content=metrics.render_prometheus_text(),
        media_type=CONTENT_TYPE_LATEST,
    )
