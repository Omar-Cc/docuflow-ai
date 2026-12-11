"""Notification callback and E05 history service (IMP-024 / D07 / D16 / RN-019)."""

from __future__ import annotations

import uuid

from app.audit.service import record_audit_event
from app.core.constants import (
    AuditActorKind,
    NotificationOutcome,
    NotificationStatus,
    NotificationWorkflow,
    OutboxState,
)
from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.core.logging import get_correlation_id
from app.core.metrics import BackendMetricHooks
from app.core.pagination import CursorCodec
from app.core.time import format_utc_iso, utc_now
from app.db.models import WorkflowEvent
from app.db.session import DatabaseManager
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.dependencies import authorize_expedient_or_raise
from app.modules.identity.policies import ExpedientAction
from app.modules.identity.schemas import AuthenticatedHuman, TechnicalPrincipal
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.schemas import (
    NotificationListItemResponse,
    NotificationPageResponse,
    NotificationResultRequest,
    NotificationResultResponse,
)

_OP_LIST_NOTIFICATIONS = "listExpedientNotifications"


class NotificationService:
    """Handles authenticated n8n callbacks and authorized E05 notification queries."""

    def __init__(
        self,
        *,
        db_manager: DatabaseManager,
        cursor_codec: CursorCodec,
        metrics: BackendMetricHooks | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.cursor_codec = cursor_codec
        self.metrics = metrics

    def report_notification_result(
        self,
        *,
        principal: TechnicalPrincipal,
        notification_id: uuid.UUID,
        payload: NotificationResultRequest,
        correlation_id: str | None = None,
    ) -> NotificationResultResponse:
        """Apply n8n/Resend callback result without ever mutating expedient administrative state."""
        notif_id_str = str(notification_id)
        event_id_str = str(payload.eventId)
        attempt_id_str = str(payload.attemptId)
        now_iso = format_utc_iso(utc_now())
        deferred_error: Exception | None = None
        response: NotificationResultResponse | None = None

        with self.db_manager.transaction_scope() as session:
            notif = NotificationRepository.get_by_id(session, notif_id_str)
            if notif is None:
                raise NotFoundError()

            event = session.get(WorkflowEvent, notif.event_id)
            resolved_corr = (
                event.correlation_id if event else (correlation_id or get_correlation_id())
            )
            expedient_id = event.expedient_id if event else None

            if notif.event_id != event_id_str:
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.TECHNICAL,
                    service_principal=principal.principal_id,
                    action="NOTIFICATION_CALLBACK_REJECTED",
                    outcome="CONFLICT",
                    expedient_id=expedient_id,
                    subject_id=notif.id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={"reason": "EVENT_ID_MISMATCH"},
                )
                deferred_error = ConflictError()
            else:
                attempt = NotificationRepository.get_attempt_by_id(session, attempt_id_str)
                if attempt is None or attempt.notification_id != notif.id:
                    record_audit_event(
                        session,
                        actor_kind=AuditActorKind.TECHNICAL,
                        service_principal=principal.principal_id,
                        action="NOTIFICATION_CALLBACK_REJECTED",
                        outcome="CONFLICT",
                        expedient_id=expedient_id,
                        subject_id=notif.id,
                        correlation_id=resolved_corr,
                        occurred_at=now_iso,
                        details={"reason": "ATTEMPT_NOT_FOUND_OR_MISMATCH"},
                    )
                    deferred_error = ConflictError()
                else:
                    latest_attempt = NotificationRepository.get_latest_attempt(
                        session, notification_id=notif.id
                    )
                    is_latest_attempt = (
                        latest_attempt is not None and latest_attempt.id == attempt.id
                    )

                    # 1. Exact idempotent replay of an already-finished attempt
                    if attempt.finished_at is not None:
                        same_outcome = (
                            attempt.outcome == payload.status.value
                            and attempt.provider_message_id == payload.providerMessageId
                            and attempt.reason_code == payload.reasonCode
                        )
                        if same_outcome and is_latest_attempt:
                            return NotificationResultResponse(
                                notificationId=notif.id,
                                eventId=notif.event_id,
                                attemptId=attempt.id,
                                status=payload.status,
                                providerMessageId=attempt.provider_message_id,
                                reasonCode=attempt.reason_code,
                            )
                        # Late authentic callback resolving UNCERTAIN on latest unreplaced attempt
                        can_resolve_uncertain = (
                            notif.status == NotificationStatus.UNCERTAIN.value
                            and attempt.outcome == NotificationOutcome.UNCERTAIN.value
                            and is_latest_attempt
                            and payload.status
                            in {NotificationOutcome.ACCEPTED, NotificationOutcome.FAILED}
                        )
                        if not can_resolve_uncertain:
                            record_audit_event(
                                session,
                                actor_kind=AuditActorKind.TECHNICAL,
                                service_principal=principal.principal_id,
                                action="NOTIFICATION_CALLBACK_REJECTED",
                                outcome="CONFLICT",
                                expedient_id=expedient_id,
                                subject_id=notif.id,
                                correlation_id=resolved_corr,
                                occurred_at=now_iso,
                                details={
                                    "reason": "ATTEMPT_ALREADY_RESOLVED_DIFFERENTLY",
                                    "attemptId": attempt.id,
                                },
                            )
                            deferred_error = ConflictError()
                    elif (
                        notif.status == NotificationStatus.ACCEPTED.value
                        or notif.active_attempt_id != attempt.id
                    ):
                        # Open attempt must be active and notification cannot already be ACCEPTED
                        record_audit_event(
                            session,
                            actor_kind=AuditActorKind.TECHNICAL,
                            service_principal=principal.principal_id,
                            action="NOTIFICATION_CALLBACK_REJECTED",
                            outcome="CONFLICT",
                            expedient_id=expedient_id,
                            subject_id=notif.id,
                            correlation_id=resolved_corr,
                            occurred_at=now_iso,
                            details={
                                "reason": "STALE_OR_NON_ACTIVE_ATTEMPT",
                                "attemptId": attempt.id,
                            },
                        )
                        deferred_error = ConflictError()

                    if deferred_error is None:
                        # Apply validated result atomically (never mutating expedient per RN-019!)
                        attempt.finished_at = now_iso
                        attempt.outcome = payload.status.value
                        attempt.provider_message_id = payload.providerMessageId
                        attempt.reason_code = payload.reasonCode

                        notif.status = payload.status.value
                        notif.active_attempt_id = None
                        notif.version += 1
                        if payload.status == NotificationOutcome.ACCEPTED:
                            notif.provider_message_id = payload.providerMessageId
                            notif.resolved_at = now_iso
                        elif payload.status == NotificationOutcome.FAILED:
                            notif.resolved_at = now_iso

                        outbox = NotificationRepository.get_outbox(session, notif.event_id)
                        if outbox is not None:
                            outbox.lease_until = None
                            if payload.status == NotificationOutcome.ACCEPTED:
                                outbox.state = OutboxState.DISPATCHED.value
                                outbox.last_error_code = None
                            else:
                                outbox.state = OutboxState.HELD.value
                                outbox.last_error_code = payload.reasonCode

                        record_audit_event(
                            session,
                            actor_kind=AuditActorKind.TECHNICAL,
                            service_principal=principal.principal_id,
                            action="NOTIFICATION_RESULT_RECORDED",
                            outcome=payload.status.value,
                            expedient_id=expedient_id,
                            subject_id=notif.id,
                            correlation_id=resolved_corr,
                            occurred_at=now_iso,
                            details={
                                "workflow": notif.workflow,
                                "eventId": notif.event_id,
                                "attemptId": attempt.id,
                                "providerMessageId": payload.providerMessageId,
                                "reasonCode": payload.reasonCode,
                            },
                        )

                        if self.metrics is not None and hasattr(
                            self.metrics, "record_notification_result"
                        ):
                            self.metrics.record_notification_result(
                                workflow=notif.workflow,
                                outcome=payload.status.value.lower(),
                            )

                        response = NotificationResultResponse(
                            notificationId=notif.id,
                            eventId=notif.event_id,
                            attemptId=attempt.id,
                            status=payload.status,
                            providerMessageId=payload.providerMessageId,
                            reasonCode=payload.reasonCode,
                        )

        if deferred_error is not None:
            raise deferred_error
        assert response is not None
        return response

    def list_expedient_notifications(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        cursor: str | None,
        limit: int,
        workflow: NotificationWorkflow | None,
        status_filter: NotificationStatus | None,
        request_path: str,
    ) -> NotificationPageResponse:
        """Return E05 sanitized notification history omitting contacts, body, and provider IDs."""
        expedient_id_str = str(expedient_id)
        with self.db_manager.read_session() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.VIEW_DETAIL,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )
        assert expedient is not None

        scope = {
            "expedientId": expedient.id,
            "workflow": workflow.value if workflow else None,
            "status": status_filter.value if status_filter else None,
        }
        cursor_created_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_NOTIFICATIONS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_created_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            rows = NotificationRepository.list_expedient_notifications_paged(
                session,
                expedient_id=expedient.id,
                workflow=workflow.value if workflow else None,
                status=status_filter.value if status_filter else None,
                cursor_created_at=cursor_created_at,
                cursor_id=cursor_id,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            next_cursor: str | None = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = self.cursor_codec.encode(
                    operation=_OP_LIST_NOTIFICATIONS,
                    actor_id=actor.id,
                    actor_role=actor.role.value,
                    scope=scope,
                    keyset=[last.created_at, last.id],
                )

            items: list[NotificationListItemResponse] = []
            for n in page_rows:
                latest_att = NotificationRepository.get_latest_attempt(
                    session, notification_id=n.id
                )
                candidates = [n.created_at]
                if n.resolved_at:
                    candidates.append(n.resolved_at)
                if latest_att is not None:
                    candidates.append(latest_att.started_at)
                    if latest_att.finished_at:
                        candidates.append(latest_att.finished_at)
                items.append(
                    NotificationListItemResponse(
                        id=n.id,
                        workflow=NotificationWorkflow(n.workflow),
                        status=NotificationStatus(n.status),
                        createdAt=n.created_at,
                        updatedAt=max(candidates),
                    )
                )

        return NotificationPageResponse(items=items, nextCursor=next_cursor)
