"""SQLAlchemy repository for notifications, attempts, and outbox rows (IMP-024)."""

from __future__ import annotations

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.constants import OutboxState
from app.db.models import Notification, NotificationAttempt, Outbox, WorkflowEvent


class NotificationRepository:
    """Persistence helpers for `notifications`, `notification_attempts`, and `outbox`."""

    @staticmethod
    def get_by_id(session: Session, notification_id: str) -> Notification | None:
        return session.get(Notification, notification_id)

    @staticmethod
    def get_by_event_id(session: Session, event_id: str) -> Notification | None:
        return session.scalar(select(Notification).where(Notification.event_id == event_id))

    @staticmethod
    def get_outbox(session: Session, event_id: str) -> Outbox | None:
        return session.get(Outbox, event_id)

    @staticmethod
    def get_attempt_by_id(session: Session, attempt_id: str) -> NotificationAttempt | None:
        return session.get(NotificationAttempt, attempt_id)

    @staticmethod
    def get_next_attempt_no(session: Session, *, notification_id: str) -> int:
        stmt = select(func.coalesce(func.max(NotificationAttempt.attempt_no), 0)).where(
            NotificationAttempt.notification_id == notification_id
        )
        return int(session.scalar(stmt) or 0) + 1

    @staticmethod
    def get_latest_attempt(
        session: Session,
        *,
        notification_id: str,
    ) -> NotificationAttempt | None:
        stmt = (
            select(NotificationAttempt)
            .where(NotificationAttempt.notification_id == notification_id)
            .order_by(NotificationAttempt.attempt_no.desc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def find_next_ready_outbox(session: Session, *, now_iso: str) -> Outbox | None:
        stmt = (
            select(Outbox)
            .where(
                Outbox.state == OutboxState.READY.value,
                Outbox.available_at <= now_iso,
            )
            .order_by(Outbox.available_at.asc(), Outbox.event_id.asc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def list_expired_leased_outbox(session: Session, *, now_iso: str) -> list[Outbox]:
        stmt = select(Outbox).where(
            Outbox.state == OutboxState.LEASED.value,
            Outbox.lease_until.is_not(None),
            Outbox.lease_until <= now_iso,
        )
        return list(session.scalars(stmt).all())

    @staticmethod
    def list_expired_open_attempts(
        session: Session,
        *,
        now_iso: str,
    ) -> list[tuple[Notification, NotificationAttempt]]:
        stmt = (
            select(Notification, NotificationAttempt)
            .join(
                NotificationAttempt,
                NotificationAttempt.id == Notification.active_attempt_id,
            )
            .where(
                NotificationAttempt.finished_at.is_(None),
                NotificationAttempt.deadline_at <= now_iso,
            )
        )
        return [(n, a) for n, a in session.execute(stmt).all()]

    @staticmethod
    def cas_lease_outbox(
        session: Session,
        *,
        event_id: str,
        lease_until_iso: str,
        expected_dispatch_count: int,
    ) -> bool:
        stmt = (
            update(Outbox)
            .where(
                Outbox.event_id == event_id,
                Outbox.state == OutboxState.READY.value,
                Outbox.dispatch_count == expected_dispatch_count,
            )
            .values(
                state=OutboxState.LEASED.value,
                lease_until=lease_until_iso,
                dispatch_count=expected_dispatch_count + 1,
            )
        )
        res = session.execute(stmt)
        session.flush()
        return int(res.rowcount or 0) == 1

    @staticmethod
    def list_expedient_notifications_paged(
        session: Session,
        *,
        expedient_id: str,
        workflow: str | None = None,
        status: str | None = None,
        cursor_created_at: str | None = None,
        cursor_id: str | None = None,
        limit: int = 25,
    ) -> list[Notification]:
        stmt = (
            select(Notification)
            .join(WorkflowEvent, WorkflowEvent.id == Notification.event_id)
            .where(WorkflowEvent.expedient_id == expedient_id)
        )
        if workflow is not None:
            stmt = stmt.where(Notification.workflow == workflow)
        if status is not None:
            stmt = stmt.where(Notification.status == status)
        if cursor_created_at is not None and cursor_id is not None:
            stmt = stmt.where(
                or_(
                    Notification.created_at < cursor_created_at,
                    and_(
                        Notification.created_at == cursor_created_at,
                        Notification.id < cursor_id,
                    ),
                )
            )
        stmt = stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(
            limit + 1
        )
        return list(session.scalars(stmt).all())
