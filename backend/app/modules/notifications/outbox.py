"""Durable outbox enqueue helper and n8n webhook dispatcher (IMP-024 / D07 / D16).

Architectural invariants:
- NEVER sends email directly from FastAPI; dispatches ONLY to `settings.n8n_webhook_url`
  authenticated with `N8N_WEBHOOK_TOKEN` (distinct from `N8N_API_TOKEN` callback token).
- Zero SQLite transactions held open during outbound HTTP calls to n8n.
- Missing recipient email records `Notification(status=FAILED, recipient=None)` +
  `Outbox(state=HELD, last_error_code=MISSING_RECIPIENT)` without rolling back the
  enclosing administrative decision or RPA registration (`RN-019`).
- Retries (10s, 60s up to 3 dispatches) apply ONLY after confirmed pre-effect failure;
  ambiguous responses or timeouts transition to `UNCERTAIN` + `HELD` (no blind resend).
- If n8n's callback already resolved the attempt before the webhook HTTP ack returns,
  the callback resolution is preserved and only the outbox lease is closed.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import httpx
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.config import Settings
from app.core.constants import (
    AuditActorKind,
    NotificationOutcome,
    NotificationStatus,
    NotificationWorkflow,
    OutboxState,
)
from app.core.logging import get_logger
from app.core.metrics import BackendMetricHooks
from app.core.time import format_utc_iso, utc_now
from app.db.models import (
    Expedient,
    Notification,
    NotificationAttempt,
    Outbox,
    User,
    WorkflowEvent,
)
from app.db.session import DatabaseManager
from app.modules.identity.technical import build_n8n_webhook_auth_headers
from app.modules.notifications.repository import NotificationRepository

logger = get_logger(__name__)

OUTBOX_DISPATCHER_PRINCIPAL = "internal-outbox-dispatcher"
_OUTBOX_RETRY_DELAYS_SECONDS: tuple[int, ...] = (10, 60)


def enqueue_notification_in_tx(
    session: Session,
    *,
    event: WorkflowEvent,
    expedient: Expedient,
    workflow: NotificationWorkflow,
    occurred_at: str,
) -> Notification:
    """Insert durable `Notification` + `Outbox` inside the caller's atomic transaction."""
    owner = session.get(User, expedient.owner_id)
    raw_email = owner.email.strip() if (owner is not None and isinstance(owner.email, str)) else ""
    provider_key = f"docuflow/notification/{event.id}"
    notif_id = str(uuid.uuid4())

    if not raw_email:
        notification = Notification(
            id=notif_id,
            event_id=event.id,
            workflow=workflow.value,
            recipient=None,
            status=NotificationStatus.FAILED.value,
            active_attempt_id=None,
            provider_idempotency_key=provider_key,
            provider_message_id=None,
            created_at=occurred_at,
            resolved_at=occurred_at,
            version=1,
        )
        session.add(notification)
        session.flush()
        session.add(
            Outbox(
                event_id=event.id,
                state=OutboxState.HELD.value,
                available_at=occurred_at,
                lease_until=None,
                dispatch_count=0,
                last_error_code="MISSING_RECIPIENT",
            )
        )
        session.flush()
        record_audit_event(
            session,
            actor_kind=AuditActorKind.INTERNAL,
            service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
            action="NOTIFICATION_BLOCKED_MISSING_RECIPIENT",
            outcome="FAILED",
            expedient_id=expedient.id,
            subject_id=notif_id,
            correlation_id=event.correlation_id,
            occurred_at=occurred_at,
            details={"workflow": workflow.value, "eventId": event.id},
        )
        return notification

    notification = Notification(
        id=notif_id,
        event_id=event.id,
        workflow=workflow.value,
        recipient=raw_email,
        status=NotificationStatus.PENDING.value,
        active_attempt_id=None,
        provider_idempotency_key=provider_key,
        provider_message_id=None,
        created_at=occurred_at,
        resolved_at=None,
        version=1,
    )
    session.add(notification)
    session.flush()
    session.add(
        Outbox(
            event_id=event.id,
            state=OutboxState.READY.value,
            available_at=occurred_at,
            lease_until=None,
            dispatch_count=0,
            last_error_code=None,
        )
    )
    session.flush()
    return notification


@dataclass(frozen=True)
class ClaimedOutboxDispatch:
    event_id: str
    notification_id: str
    attempt_id: str
    expedient_id: str
    correlation_id: str
    workflow: str
    dispatch_count: int
    webhook_payload: dict[str, Any]


class NotificationOutboxDispatcher:
    """Durable background dispatcher sending outbox rows to n8n webhook outside SQLite."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        metrics: BackendMetricHooks | None = None,
        http_client: httpx.Client | None = None,
        poll_interval_seconds: float = 2.0,
    ) -> None:
        self._settings = settings
        self._db_manager = db_manager
        self._metrics = metrics
        self._injected_http_client = http_client
        self._poll_interval_seconds = poll_interval_seconds
        self._wake_event: asyncio.Event | None = None
        self._stop_event: asyncio.Event | None = None
        self._task: asyncio.Task[None] | None = None

    def notify(self) -> None:
        if self._wake_event is not None:
            self._wake_event.set()

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._wake_event = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._run_loop(), name="docuflow-outbox-dispatcher")

    async def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
        if self._wake_event is not None:
            self._wake_event.set()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, timeout=5.0)
            except TimeoutError:
                self._task.cancel()
            except asyncio.CancelledError:
                logger.debug("Outbox dispatcher task cancelled during shutdown")
            self._task = None

    async def _run_loop(self) -> None:
        assert self._wake_event is not None and self._stop_event is not None
        while not self._stop_event.is_set():
            try:
                await asyncio.to_thread(self.recover_expired_leases_and_deadlines)
                dispatched = await asyncio.to_thread(self.dispatch_next)
                if dispatched:
                    continue
            except Exception as exc:
                logger.error(
                    "Unhandled error in notification outbox loop",
                    extra={"event": "outbox_loop_error", "error_type": type(exc).__name__},
                )
            self._wake_event.clear()
            try:
                await asyncio.wait_for(
                    self._wake_event.wait(),
                    timeout=self._poll_interval_seconds,
                )
            except TimeoutError:
                continue

    def _is_migrated(self) -> bool:
        try:
            inspector = sa_inspect(self._db_manager.engine)
            return inspector.has_table("outbox") and inspector.has_table("notifications")
        except Exception:
            return False

    def recover_expired_leases_and_deadlines(self) -> int:
        """Close expired outbox leases and callback wait deadlines (120s -> UNCERTAIN)."""
        if not self._is_migrated():
            return 0
        now_iso = format_utc_iso(utc_now())
        recovered = 0

        with self._db_manager.transaction_scope() as session:
            # 1. Expired outbox leases (30s): never blindly re-dispatch after HTTP may have sent
            for outbox in NotificationRepository.list_expired_leased_outbox(
                session, now_iso=now_iso
            ):
                notif = NotificationRepository.get_by_event_id(session, outbox.event_id)
                if notif is None:
                    continue
                if notif.status == NotificationStatus.ACCEPTED.value:
                    outbox.state = OutboxState.DISPATCHED.value
                    outbox.lease_until = None
                elif notif.status in {
                    NotificationStatus.FAILED.value,
                    NotificationStatus.UNCERTAIN.value,
                }:
                    outbox.state = OutboxState.HELD.value
                    outbox.lease_until = None
                else:
                    # Unknown whether n8n accepted before crash -> mark UNCERTAIN + HELD
                    if notif.active_attempt_id:
                        att = NotificationRepository.get_attempt_by_id(
                            session, notif.active_attempt_id
                        )
                        if att is not None and att.finished_at is None:
                            att.finished_at = now_iso
                            att.outcome = NotificationOutcome.UNCERTAIN.value
                            att.reason_code = "OUTBOX_LEASE_EXPIRED"
                    notif.status = NotificationStatus.UNCERTAIN.value
                    notif.active_attempt_id = None
                    notif.version += 1
                    outbox.state = OutboxState.HELD.value
                    outbox.lease_until = None
                    outbox.last_error_code = "OUTBOX_LEASE_EXPIRED"
                    event = session.get(WorkflowEvent, outbox.event_id)
                    record_audit_event(
                        session,
                        actor_kind=AuditActorKind.INTERNAL,
                        service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
                        action="NOTIFICATION_LEASE_EXPIRED",
                        outcome="UNCERTAIN",
                        expedient_id=event.expedient_id if event else None,
                        subject_id=notif.id,
                        correlation_id=event.correlation_id if event else str(uuid.uuid4()),
                        occurred_at=now_iso,
                        details={"eventId": outbox.event_id, "workflow": notif.workflow},
                    )
                recovered += 1

            # 2. Expired callback wait deadlines (120s): mark UNCERTAIN + HELD (never auto-resend)
            for notif, att in NotificationRepository.list_expired_open_attempts(
                session, now_iso=now_iso
            ):
                att.finished_at = now_iso
                att.outcome = NotificationOutcome.UNCERTAIN.value
                att.reason_code = "CALLBACK_TIMEOUT"
                notif.status = NotificationStatus.UNCERTAIN.value
                notif.active_attempt_id = None
                notif.version += 1
                outbox = NotificationRepository.get_outbox(session, notif.event_id)
                if outbox is not None:
                    outbox.state = OutboxState.HELD.value
                    outbox.lease_until = None
                    outbox.last_error_code = "CALLBACK_TIMEOUT"
                event = session.get(WorkflowEvent, notif.event_id)
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
                    action="NOTIFICATION_CALLBACK_TIMEOUT",
                    outcome="UNCERTAIN",
                    expedient_id=event.expedient_id if event else None,
                    subject_id=notif.id,
                    correlation_id=event.correlation_id if event else str(uuid.uuid4()),
                    occurred_at=now_iso,
                    details={
                        "eventId": notif.event_id,
                        "attemptId": att.id,
                        "workflow": notif.workflow,
                    },
                )
                recovered += 1

        return recovered

    def _claim_next_outbox(self) -> ClaimedOutboxDispatch | None:
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        lease_until_iso = format_utc_iso(
            now_dt + timedelta(seconds=self._settings.outbox_lease_seconds)
        )
        deadline_iso = format_utc_iso(
            now_dt + timedelta(seconds=self._settings.notification_result_wait_seconds)
        )

        with self._db_manager.transaction_scope() as session:
            outbox = NotificationRepository.find_next_ready_outbox(session, now_iso=now_iso)
            if outbox is None:
                return None

            notif = NotificationRepository.get_by_event_id(session, outbox.event_id)
            event = session.get(WorkflowEvent, outbox.event_id)
            if notif is None or event is None or not notif.recipient:
                outbox.state = OutboxState.HELD.value
                outbox.last_error_code = "INVALID_OUTBOX_STATE"
                return None

            expedient = session.get(Expedient, event.expedient_id)
            if expedient is None:
                outbox.state = OutboxState.HELD.value
                outbox.last_error_code = "MISSING_EXPEDIENT"
                return None

            leased = NotificationRepository.cas_lease_outbox(
                session,
                event_id=outbox.event_id,
                lease_until_iso=lease_until_iso,
                expected_dispatch_count=outbox.dispatch_count,
            )
            if not leased:
                return None

            new_dispatch_count = outbox.dispatch_count + 1
            attempt_no = NotificationRepository.get_next_attempt_no(
                session, notification_id=notif.id
            )
            attempt_id = str(uuid.uuid4())
            session.add(
                NotificationAttempt(
                    id=attempt_id,
                    notification_id=notif.id,
                    attempt_no=attempt_no,
                    started_at=now_iso,
                    deadline_at=deadline_iso,
                    finished_at=None,
                    outcome=None,
                    provider_message_id=None,
                    reason_code=None,
                )
            )
            session.flush()

            notif.status = NotificationStatus.DISPATCHING.value
            notif.active_attempt_id = attempt_id
            notif.version += 1
            session.flush()

            try:
                ev_payload = json.loads(event.payload)
            except Exception:
                ev_payload = {}

            webhook_payload: dict[str, Any] = {
                "eventId": event.id,
                "notificationId": notif.id,
                "attemptId": attempt_id,
                "correlationId": event.correlation_id,
                "schemaVersion": 1,
                "workflow": notif.workflow,
                "providerIdempotencyKey": notif.provider_idempotency_key,
                "recipient": notif.recipient,
                "expedientCode": expedient.code,
            }
            if notif.workflow in {
                NotificationWorkflow.WF_01.value,
                NotificationWorkflow.WF_02.value,
            }:
                webhook_payload["reason"] = str(ev_payload.get("reason", ""))
            else:
                webhook_payload["externalCode"] = str(ev_payload.get("externalCode", ""))

            return ClaimedOutboxDispatch(
                event_id=event.id,
                notification_id=notif.id,
                attempt_id=attempt_id,
                expedient_id=expedient.id,
                correlation_id=event.correlation_id,
                workflow=notif.workflow,
                dispatch_count=new_dispatch_count,
                webhook_payload=webhook_payload,
            )

    def _record_dispatch_outcome(
        self,
        claimed: ClaimedOutboxDispatch,
        *,
        outcome_kind: str,  # "ACKED" | "PRE_EFFECT_FAILURE" | "UNCERTAIN"
        error_code: str | None = None,
    ) -> None:
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self._db_manager.transaction_scope() as session:
            notif = NotificationRepository.get_by_id(session, claimed.notification_id)
            outbox = NotificationRepository.get_outbox(session, claimed.event_id)
            att = NotificationRepository.get_attempt_by_id(session, claimed.attempt_id)
            if notif is None or outbox is None or att is None:
                return

            # If callback already resolved this attempt before webhook ack returned, preserve it!
            already_resolved = (
                att.finished_at is not None
                or notif.active_attempt_id != claimed.attempt_id
                or notif.status
                in {
                    NotificationStatus.ACCEPTED.value,
                    NotificationStatus.FAILED.value,
                    NotificationStatus.UNCERTAIN.value,
                }
            )
            if already_resolved:
                outbox.lease_until = None
                if notif.status == NotificationStatus.ACCEPTED.value:
                    outbox.state = OutboxState.DISPATCHED.value
                else:
                    outbox.state = OutboxState.HELD.value
                return

            if outcome_kind == "ACKED":
                outbox.state = OutboxState.DISPATCHED.value
                outbox.lease_until = None
                outbox.last_error_code = None
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
                    action="NOTIFICATION_DISPATCHED_TO_N8N",
                    outcome="DISPATCHED",
                    expedient_id=claimed.expedient_id,
                    subject_id=claimed.notification_id,
                    correlation_id=claimed.correlation_id,
                    occurred_at=now_iso,
                    details={
                        "workflow": claimed.workflow,
                        "attemptId": claimed.attempt_id,
                        "dispatchCount": claimed.dispatch_count,
                    },
                )
            elif outcome_kind == "PRE_EFFECT_FAILURE":
                reason = error_code or "N8N_PRE_EFFECT_FAILURE"
                att.finished_at = now_iso
                att.outcome = NotificationOutcome.FAILED.value
                att.reason_code = reason
                notif.active_attempt_id = None
                notif.version += 1
                outbox.lease_until = None
                outbox.last_error_code = reason

                if claimed.dispatch_count < self._settings.notification_max_dispatches:
                    delay_idx = min(
                        claimed.dispatch_count - 1, len(_OUTBOX_RETRY_DELAYS_SECONDS) - 1
                    )
                    delay_sec = _OUTBOX_RETRY_DELAYS_SECONDS[delay_idx]
                    outbox.state = OutboxState.READY.value
                    outbox.available_at = format_utc_iso(now_dt + timedelta(seconds=delay_sec))
                    notif.status = NotificationStatus.PENDING.value
                    audit_out = "REQUEUED"
                else:
                    outbox.state = OutboxState.HELD.value
                    notif.status = NotificationStatus.FAILED.value
                    notif.resolved_at = now_iso
                    audit_out = "FAILED"

                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
                    action="NOTIFICATION_DISPATCH_FAILED",
                    outcome=audit_out,
                    expedient_id=claimed.expedient_id,
                    subject_id=claimed.notification_id,
                    correlation_id=claimed.correlation_id,
                    occurred_at=now_iso,
                    details={
                        "workflow": claimed.workflow,
                        "attemptId": claimed.attempt_id,
                        "reasonCode": reason,
                        "dispatchCount": claimed.dispatch_count,
                    },
                )
            else:
                reason = error_code or "N8N_AMBIGUOUS_DISPATCH"
                att.finished_at = now_iso
                att.outcome = NotificationOutcome.UNCERTAIN.value
                att.reason_code = reason
                notif.status = NotificationStatus.UNCERTAIN.value
                notif.active_attempt_id = None
                notif.version += 1
                outbox.state = OutboxState.HELD.value
                outbox.lease_until = None
                outbox.last_error_code = reason
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal=OUTBOX_DISPATCHER_PRINCIPAL,
                    action="NOTIFICATION_DISPATCH_UNCERTAIN",
                    outcome="UNCERTAIN",
                    expedient_id=claimed.expedient_id,
                    subject_id=claimed.notification_id,
                    correlation_id=claimed.correlation_id,
                    occurred_at=now_iso,
                    details={
                        "workflow": claimed.workflow,
                        "attemptId": claimed.attempt_id,
                        "reasonCode": reason,
                    },
                )

    def dispatch_next(self) -> bool:
        """Claim and dispatch at most one READY outbox row outside SQLite. Returns True if run."""
        if not self._is_migrated():
            return False
        claimed = self._claim_next_outbox()
        if claimed is None:
            return False

        try:
            auth_headers = build_n8n_webhook_auth_headers(self._settings)
        except RuntimeError:
            self._record_dispatch_outcome(
                claimed,
                outcome_kind="PRE_EFFECT_FAILURE",
                error_code="N8N_WEBHOOK_TOKEN_UNCONFIGURED",
            )
            return True

        headers = {
            **auth_headers,
            "Content-Type": "application/json",
            "X-Correlation-Id": claimed.correlation_id,
        }

        try:
            if self._injected_http_client is not None:
                resp = self._injected_http_client.post(
                    self._settings.n8n_webhook_url,
                    headers=headers,
                    json=claimed.webhook_payload,
                    timeout=self._settings.n8n_http_timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self._settings.n8n_http_timeout_seconds) as client:
                    resp = client.post(
                        self._settings.n8n_webhook_url,
                        headers=headers,
                        json=claimed.webhook_payload,
                    )

            if resp.status_code in {200, 202}:
                self._record_dispatch_outcome(claimed, outcome_kind="ACKED")
            elif resp.status_code in {401, 403, 502, 503}:
                self._record_dispatch_outcome(
                    claimed,
                    outcome_kind="PRE_EFFECT_FAILURE",
                    error_code=f"N8N_HTTP_{resp.status_code}",
                )
            else:
                # 409 conflict or ambiguous 500/504 -> UNCERTAIN + HELD (never blind resend)
                self._record_dispatch_outcome(
                    claimed,
                    outcome_kind="UNCERTAIN",
                    error_code=f"N8N_HTTP_{resp.status_code}",
                )
        except httpx.ConnectError:
            self._record_dispatch_outcome(
                claimed,
                outcome_kind="PRE_EFFECT_FAILURE",
                error_code="N8N_CONNECT_ERROR",
            )
        except httpx.TimeoutException:
            # Timeout after sending may have been received by n8n -> UNCERTAIN
            self._record_dispatch_outcome(
                claimed,
                outcome_kind="UNCERTAIN",
                error_code="N8N_HTTP_TIMEOUT",
            )
        except Exception as exc:
            self._record_dispatch_outcome(
                claimed,
                outcome_kind="UNCERTAIN",
                error_code=f"N8N_ERROR_{type(exc).__name__}",
            )

        return True
