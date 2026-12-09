"""Prometheus metric hooks prepared for IMP-029 without exposing /metrics yet.

Only low-cardinality technical labels are permitted (no PII, no expedient IDs,
no secrets, per docs/domain/authorization-matrix.md and D11).
"""

from dataclasses import dataclass, field

from prometheus_client import CollectorRegistry, Counter, Histogram


@dataclass
class BackendMetricHooks:
    """Isolated metric registry and hooks ready to be wired in IMP-029."""

    registry: CollectorRegistry = field(default_factory=CollectorRegistry)
    http_requests_total: Counter = field(init=False)
    http_request_duration_seconds: Histogram = field(init=False)
    db_transactions_total: Counter = field(init=False)
    audit_events_total: Counter = field(init=False)

    def __post_init__(self) -> None:
        self.http_requests_total = Counter(
            "docuflow_http_requests_total",
            "Total HTTP requests processed by backend.",
            labelnames=("method", "route", "status_class"),
            registry=self.registry,
        )
        self.http_request_duration_seconds = Histogram(
            "docuflow_http_request_duration_seconds",
            "HTTP request latency in seconds.",
            labelnames=("method", "route"),
            registry=self.registry,
        )
        self.db_transactions_total = Counter(
            "docuflow_db_transactions_total",
            "Total SQLite transactions by outcome.",
            labelnames=("outcome",),
            registry=self.registry,
        )
        self.audit_events_total = Counter(
            "docuflow_audit_events_total",
            "Total transactional audit events recorded.",
            labelnames=("actor_kind", "outcome"),
            registry=self.registry,
        )

    def observe_http_request(
        self,
        *,
        method: str,
        route: str,
        status_code: int,
        duration_seconds: float,
    ) -> None:
        status_class = f"{status_code // 100}xx"
        self.http_requests_total.labels(
            method=method.upper(),
            route=route,
            status_class=status_class,
        ).inc()
        self.http_request_duration_seconds.labels(
            method=method.upper(),
            route=route,
        ).observe(max(duration_seconds, 0.0))

    def record_transaction(self, *, committed: bool) -> None:
        outcome = "committed" if committed else "rolled_back"
        self.db_transactions_total.labels(outcome=outcome).inc()

    def record_audit_event(self, *, actor_kind: str, outcome: str) -> None:
        self.audit_events_total.labels(actor_kind=actor_kind, outcome=outcome).inc()
