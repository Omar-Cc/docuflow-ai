"""Prometheus metrics registry, hooks, and SQLite gauge reconciliation (IMP-029).

Strict cardinality & privacy policy (authorization-matrix.md, D11):
- ONLY low-cardinality technical/domain-enum labels are permitted.
- NEVER use expedient IDs/codes, user IDs, emails, document names, or content as labels.
- Gauges are reconciled directly from SQLite on every `/metrics` scrape so restart
  or crash recovery never causes state drift.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from sqlalchemy import func, select
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.core.constants import (
    AutomationJobStatus,
    NotificationStatus,
    NotificationWorkflow,
    OutboxState,
    ProcessingJobStatus,
    PublicState,
)


@dataclass
class BackendMetricHooks:
    """Isolated Prometheus CollectorRegistry with HTTP, DB, AI, Validation, RPA, Outbox metrics."""

    registry: CollectorRegistry = field(default_factory=CollectorRegistry)
    http_requests_total: Counter = field(init=False)
    http_request_duration_seconds: Histogram = field(init=False)
    db_transactions_total: Counter = field(init=False)
    audit_events_total: Counter = field(init=False)

    ai_jobs_total: Counter = field(init=False)
    ai_processing_duration_seconds: Histogram = field(init=False)
    ai_tokens_total: Counter = field(init=False)
    validation_results_total: Counter = field(init=False)
    rpa_jobs_total: Counter = field(init=False)
    notifications_total: Counter = field(init=False)

    expedients_by_state: Gauge = field(init=False)
    processing_jobs_by_status: Gauge = field(init=False)
    rpa_jobs_by_status: Gauge = field(init=False)
    notifications_by_status: Gauge = field(init=False)
    outbox_by_state: Gauge = field(init=False)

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

        # AI, Validation, RPA & Notification metrics (aligned with METRICS_CONTRACT.md)
        self.ai_jobs_total = Counter(
            "docuflow_ai_jobs_total",
            "Total AI processing attempts/jobs by status and procedure code.",
            labelnames=("status", "procedure_code"),
            registry=self.registry,
        )
        self.ai_processing_duration_seconds = Histogram(
            "docuflow_ai_processing_duration_seconds",
            "AI processing attempt duration in seconds.",
            labelnames=("procedure_code",),
            registry=self.registry,
        )
        self.ai_tokens_total = Counter(
            "docuflow_ai_tokens_total",
            "Total AI tokens reported by Gemini by kind (prompt, output, thought).",
            labelnames=("kind",),
            registry=self.registry,
        )
        self.validation_results_total = Counter(
            "docuflow_validation_results_total",
            "Total deterministic validation findings evaluated.",
            labelnames=("procedure_code", "rule_id", "outcome", "severity"),
            registry=self.registry,
        )
        self.rpa_jobs_total = Counter(
            "docuflow_rpa_jobs_total",
            "Total RPA attempt results recorded by status and mode.",
            labelnames=("status", "mode"),
            registry=self.registry,
        )
        self.notifications_total = Counter(
            "docuflow_notifications_total",
            "Total notification results recorded by workflow and status.",
            labelnames=("workflow", "status"),
            registry=self.registry,
        )

        # SQLite-reconciled Gauges (IMP-029)
        self.expedients_by_state = Gauge(
            "docuflow_expedients_by_state",
            "Current count of expedients in SQLite by public state and procedure code.",
            labelnames=("state", "procedure_code"),
            registry=self.registry,
        )
        self.processing_jobs_by_status = Gauge(
            "docuflow_processing_jobs_by_status",
            "Current count of AI processing jobs in SQLite by status.",
            labelnames=("status",),
            registry=self.registry,
        )
        self.rpa_jobs_by_status = Gauge(
            "docuflow_rpa_jobs_by_status",
            "Current count of RPA automation jobs in SQLite by status.",
            labelnames=("status",),
            registry=self.registry,
        )
        self.notifications_by_status = Gauge(
            "docuflow_notifications_by_status",
            "Current count of logical notifications in SQLite by workflow and status.",
            labelnames=("workflow", "status"),
            registry=self.registry,
        )
        self.outbox_by_state = Gauge(
            "docuflow_outbox_by_state",
            "Current count of outbox rows in SQLite by state.",
            labelnames=("state",),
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

    def record_ai_attempt(
        self,
        *,
        procedure_code: str,
        outcome: str,
        duration_seconds: float,
    ) -> None:
        self.ai_jobs_total.labels(
            status=outcome.upper(),
            procedure_code=procedure_code,
        ).inc()
        self.ai_processing_duration_seconds.labels(procedure_code=procedure_code).observe(
            max(duration_seconds, 0.0)
        )

    def record_ai_tokens(
        self,
        *,
        prompt_tokens: int | None = None,
        output_tokens: int | None = None,
        thought_tokens: int | None = None,
    ) -> None:
        if prompt_tokens and prompt_tokens > 0:
            self.ai_tokens_total.labels(kind="prompt").inc(prompt_tokens)
        if output_tokens and output_tokens > 0:
            self.ai_tokens_total.labels(kind="output").inc(output_tokens)
        if thought_tokens and thought_tokens > 0:
            self.ai_tokens_total.labels(kind="thought").inc(thought_tokens)

    def record_validation_findings(
        self,
        *,
        procedure_code: str,
        findings: Sequence[Any],
    ) -> None:
        for item in findings:
            rule_id = getattr(item, "rule_id", None)
            outcome = getattr(item, "outcome", None)
            severity = getattr(item, "severity", None)
            if rule_id and outcome and severity:
                self.validation_results_total.labels(
                    procedure_code=procedure_code,
                    rule_id=str(rule_id),
                    outcome=str(getattr(outcome, "value", outcome)),
                    severity=str(getattr(severity, "value", severity)),
                ).inc()

    def record_rpa_result(self, *, outcome: str, mode: str = "REGISTER") -> None:
        self.rpa_jobs_total.labels(status=outcome.upper(), mode=mode.upper()).inc()

    def record_notification_result(self, *, workflow: str, outcome: str) -> None:
        self.notifications_total.labels(workflow=workflow, status=outcome.upper()).inc()

    def reconcile_gauges_from_session(self, session: Session) -> None:
        """Reconcile all state gauges directly from live SQLite tables."""
        from app.core.constants import ProcedureCode
        from app.db.models import AutomationJob, Expedient, Notification, Outbox, ProcessingJob

        bind = session.get_bind()
        inspector = sa_inspect(bind)
        if not inspector.has_table("expedients"):
            return

        exp_counts = {
            (row[0], row[1]): int(row[2])
            for row in session.execute(
                select(
                    Expedient.state,
                    Expedient.procedure_code,
                    func.count(Expedient.id),
                ).group_by(Expedient.state, Expedient.procedure_code)
            ).all()
        }
        for st in PublicState:
            for pc in ProcedureCode:
                self.expedients_by_state.labels(
                    state=st.value,
                    procedure_code=pc.value,
                ).set(exp_counts.get((st.value, pc.value), 0))

        pj_counts = {
            row[0]: int(row[1])
            for row in session.execute(
                select(ProcessingJob.status, func.count(ProcessingJob.id)).group_by(
                    ProcessingJob.status
                )
            ).all()
        }
        for pst in ProcessingJobStatus:
            self.processing_jobs_by_status.labels(status=pst.value).set(pj_counts.get(pst.value, 0))

        rpa_counts = {
            row[0]: int(row[1])
            for row in session.execute(
                select(AutomationJob.status, func.count(AutomationJob.id)).group_by(
                    AutomationJob.status
                )
            ).all()
        }
        for rst in AutomationJobStatus:
            self.rpa_jobs_by_status.labels(status=rst.value).set(rpa_counts.get(rst.value, 0))

        notif_counts = {
            (row[0], row[1]): int(row[2])
            for row in session.execute(
                select(
                    Notification.workflow,
                    Notification.status,
                    func.count(Notification.id),
                ).group_by(Notification.workflow, Notification.status)
            ).all()
        }
        for wf in NotificationWorkflow:
            for nst in NotificationStatus:
                self.notifications_by_status.labels(
                    workflow=wf.value,
                    status=nst.value,
                ).set(notif_counts.get((wf.value, nst.value), 0))

        outbox_counts = {
            row[0]: int(row[1])
            for row in session.execute(
                select(Outbox.state, func.count(Outbox.event_id)).group_by(Outbox.state)
            ).all()
        }
        for ost in OutboxState:
            self.outbox_by_state.labels(state=ost.value).set(outbox_counts.get(ost.value, 0))

    def render_prometheus_text(self) -> bytes:
        return generate_latest(self.registry)
