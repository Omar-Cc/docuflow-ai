"""SQLAlchemy repository for `expedients`, `workflow_events`, revisions, and CAS updates."""

import re
from typing import Any

from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.db.models import AutomationJob, DocumentRevision, Expedient, WorkflowEvent

_LIKE_ESCAPE_CHAR = "\\"


def _escape_like_pattern(raw: str) -> str:
    return (
        raw.replace(_LIKE_ESCAPE_CHAR, _LIKE_ESCAPE_CHAR * 2)
        .replace("%", f"{_LIKE_ESCAPE_CHAR}%")
        .replace("_", f"{_LIKE_ESCAPE_CHAR}_")
    )


class ExpedientRepository:
    """Persistence operations on `expedients` and related read projections."""

    @staticmethod
    def get_by_id(session: Session, expedient_id: str) -> Expedient | None:
        return session.get(Expedient, expedient_id)

    @staticmethod
    def generate_next_public_code(
        session: Session,
        *,
        year: int,
        offset: int = 0,
    ) -> str:
        """Compute the next sequential server-owned public code (`EXP-{YYYY}-{SEQ:06d}`)."""
        prefix = f"EXP-{year}-"
        pattern = re.compile(rf"^EXP-{year}-(\d+)$")
        stmt = select(Expedient.code).where(Expedient.code.like(f"{prefix}%"))
        max_seq = 0
        for code in session.scalars(stmt).all():
            match = pattern.fullmatch(code)
            if match is not None:
                seq_val = int(match.group(1))
                if seq_val > max_seq:
                    max_seq = seq_val
        next_seq = max_seq + 1 + offset
        return f"{prefix}{next_seq:06d}"

    @staticmethod
    def create(session: Session, expedient: Expedient) -> Expedient:
        session.add(expedient)
        session.flush()
        return expedient

    @staticmethod
    def add_workflow_event(session: Session, event: WorkflowEvent) -> WorkflowEvent:
        session.add(event)
        session.flush()
        return event

    @staticmethod
    def get_current_revision_ids(
        session: Session,
        expedients: list[Expedient],
    ) -> dict[str, str]:
        """Resolve `{expedient_id: revision_id}` for expedients having a submitted revision."""
        targets = [
            (exp.id, exp.current_revision_no)
            for exp in expedients
            if exp.current_revision_no is not None
        ]
        if not targets:
            return {}

        exp_ids = [exp_id for exp_id, _ in targets]
        expected = dict(targets)
        stmt = select(
            DocumentRevision.id,
            DocumentRevision.expedient_id,
            DocumentRevision.revision_no,
        ).where(DocumentRevision.expedient_id.in_(exp_ids))

        resolved: dict[str, str] = {}
        for rev_id, exp_id, rev_no in session.execute(stmt).all():
            if expected.get(exp_id) == rev_no:
                resolved[exp_id] = rev_id
        return resolved

    @staticmethod
    def get_automation_jobs(
        session: Session,
        expedient_ids: list[str],
    ) -> dict[str, AutomationJob]:
        """Load automation jobs keyed by `expedient_id` (used only for authorized admins)."""
        if not expedient_ids:
            return {}
        stmt = select(AutomationJob).where(AutomationJob.expedient_id.in_(expedient_ids))
        return {job.expedient_id: job for job in session.scalars(stmt).all()}

    @staticmethod
    def list_authorized(
        session: Session,
        *,
        visibility_filter: ColumnElement[bool],
        procedure_code: str | None = None,
        state: str | None = None,
        q: str | None = None,
        cursor_updated_at: str | None = None,
        cursor_id: str | None = None,
        limit: int = 25,
    ) -> list[Expedient]:
        """Query authorized expedients applying visibility BEFORE filters and keyset paging."""
        # Security invariant: visibility predicate is ALWAYS applied first.
        stmt = select(Expedient).where(visibility_filter)

        if procedure_code is not None:
            stmt = stmt.where(Expedient.procedure_code == procedure_code)
        if state is not None:
            stmt = stmt.where(Expedient.state == state)
        if q is not None:
            escaped = _escape_like_pattern(q.lower())
            stmt = stmt.where(
                func.lower(Expedient.code).like(f"%{escaped}%", escape=_LIKE_ESCAPE_CHAR)
            )

        if cursor_updated_at is not None and cursor_id is not None:
            stmt = stmt.where(
                or_(
                    Expedient.updated_at < cursor_updated_at,
                    and_(
                        Expedient.updated_at == cursor_updated_at,
                        Expedient.id < cursor_id,
                    ),
                )
            )

        stmt = stmt.order_by(Expedient.updated_at.desc(), Expedient.id.desc()).limit(limit + 1)
        return list(session.scalars(stmt).all())

    @staticmethod
    def list_history_events(
        session: Session,
        *,
        expedient_id: str,
        cursor_version: int | None = None,
        cursor_occurred_at: str | None = None,
        cursor_event_id: str | None = None,
        limit: int = 25,
    ) -> list[WorkflowEvent]:
        """Query workflow events ordered by `(aggregate_version ASC, occurred_at ASC, id ASC)`."""
        stmt = select(WorkflowEvent).where(WorkflowEvent.expedient_id == expedient_id)

        if (
            cursor_version is not None
            and cursor_occurred_at is not None
            and cursor_event_id is not None
        ):
            stmt = stmt.where(
                or_(
                    WorkflowEvent.aggregate_version > cursor_version,
                    and_(
                        WorkflowEvent.aggregate_version == cursor_version,
                        WorkflowEvent.occurred_at > cursor_occurred_at,
                    ),
                    and_(
                        WorkflowEvent.aggregate_version == cursor_version,
                        WorkflowEvent.occurred_at == cursor_occurred_at,
                        WorkflowEvent.id > cursor_event_id,
                    ),
                )
            )

        stmt = stmt.order_by(
            WorkflowEvent.aggregate_version.asc(),
            WorkflowEvent.occurred_at.asc(),
            WorkflowEvent.id.asc(),
        ).limit(limit + 1)
        return list(session.scalars(stmt).all())

    @staticmethod
    def bump_version_cas(
        session: Session,
        *,
        expedient_id: str,
        expected_version: int,
        updated_at: str,
        extra_values: dict[str, Any] | None = None,
    ) -> bool:
        """Atomically increment expedient version via CAS (`WHERE version = expected`)."""
        values: dict[str, Any] = {
            "version": expected_version + 1,
            "updated_at": updated_at,
        }
        if extra_values:
            values.update(extra_values)

        stmt = (
            update(Expedient)
            .where(
                Expedient.id == expedient_id,
                Expedient.version == expected_version,
            )
            .values(**values)
        )
        result = session.execute(stmt)
        session.flush()
        return int(result.rowcount or 0) == 1
