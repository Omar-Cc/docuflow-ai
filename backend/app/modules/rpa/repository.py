"""SQLAlchemy repository for `automation_jobs` and `automation_attempts` (IMP-022)."""

from __future__ import annotations

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.constants import AutomationJobStatus, AutomationOutcome
from app.db.models import AutomationAttempt, AutomationJob, Expedient


class RpaRepository:
    """Persistence helpers for durable RPA queue, leases, attempts, and E06 board."""

    @staticmethod
    def get_job_by_id(session: Session, job_id: str) -> AutomationJob | None:
        return session.get(AutomationJob, job_id)

    @staticmethod
    def get_attempt_by_id(session: Session, attempt_id: str) -> AutomationAttempt | None:
        return session.get(AutomationAttempt, attempt_id)

    @staticmethod
    def find_next_pending_job(session: Session) -> AutomationJob | None:
        stmt = (
            select(AutomationJob)
            .where(AutomationJob.status == AutomationJobStatus.PENDING.value)
            .order_by(AutomationJob.created_at.asc(), AutomationJob.id.asc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def list_expired_running_jobs(
        session: Session,
        *,
        now_iso: str,
    ) -> list[tuple[AutomationJob, AutomationAttempt]]:
        stmt = (
            select(AutomationJob, AutomationAttempt)
            .join(
                AutomationAttempt,
                AutomationAttempt.id == AutomationJob.active_attempt_id,
            )
            .where(
                AutomationJob.status == AutomationJobStatus.RUNNING.value,
                AutomationAttempt.finished_at.is_(None),
                AutomationAttempt.lease_until <= now_iso,
            )
        )
        return [(job, att) for job, att in session.execute(stmt).all()]

    @staticmethod
    def get_next_attempt_no(session: Session, *, job_id: str) -> int:
        stmt = select(func.coalesce(func.max(AutomationAttempt.attempt_no), 0)).where(
            AutomationAttempt.job_id == job_id
        )
        return int(session.scalar(stmt) or 0) + 1

    @staticmethod
    def get_latest_attempt(session: Session, *, job_id: str) -> AutomationAttempt | None:
        stmt = (
            select(AutomationAttempt)
            .where(AutomationAttempt.job_id == job_id)
            .order_by(AutomationAttempt.attempt_no.desc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def has_uncertain_attempt(session: Session, *, job_id: str) -> bool:
        stmt = (
            select(AutomationAttempt.id)
            .where(
                AutomationAttempt.job_id == job_id,
                AutomationAttempt.outcome == AutomationOutcome.UNCERTAIN.value,
            )
            .limit(1)
        )
        return session.scalar(stmt) is not None

    @staticmethod
    def exists_external_code(
        session: Session,
        *,
        external_code: str,
        exclude_job_id: str,
    ) -> bool:
        stmt = (
            select(AutomationJob.id)
            .where(
                AutomationJob.external_code == external_code,
                AutomationJob.id != exclude_job_id,
            )
            .limit(1)
        )
        return session.scalar(stmt) is not None

    @staticmethod
    def cas_update_job(
        session: Session,
        *,
        job_id: str,
        expected_version: int,
        expected_status: str,
        values: dict[str, object],
    ) -> bool:
        updated = dict(values)
        updated["version"] = expected_version + 1
        stmt = (
            update(AutomationJob)
            .where(
                AutomationJob.id == job_id,
                AutomationJob.version == expected_version,
                AutomationJob.status == expected_status,
            )
            .values(**updated)
        )
        res = session.execute(stmt)
        session.flush()
        return int(res.rowcount or 0) == 1

    @staticmethod
    def list_jobs_paged(
        session: Session,
        *,
        status: str | None = None,
        expedient_code: str | None = None,
        cursor_created_at: str | None = None,
        cursor_id: str | None = None,
        limit: int = 25,
    ) -> list[tuple[AutomationJob, Expedient]]:
        stmt = select(AutomationJob, Expedient).join(
            Expedient, Expedient.id == AutomationJob.expedient_id
        )
        if status is not None:
            stmt = stmt.where(AutomationJob.status == status)
        if expedient_code is not None:
            stmt = stmt.where(func.lower(Expedient.code) == expedient_code.lower())
        if cursor_created_at is not None and cursor_id is not None:
            stmt = stmt.where(
                or_(
                    AutomationJob.created_at < cursor_created_at,
                    and_(
                        AutomationJob.created_at == cursor_created_at,
                        AutomationJob.id < cursor_id,
                    ),
                )
            )
        stmt = stmt.order_by(
            AutomationJob.created_at.desc(),
            AutomationJob.id.desc(),
        ).limit(limit + 1)
        return [(job, exp) for job, exp in session.execute(stmt).all()]
