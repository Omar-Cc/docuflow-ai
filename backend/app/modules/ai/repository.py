"""SQLAlchemy repository for AI processing, revisions, extractions, and validations."""

from __future__ import annotations

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.constants import ProcessingJobStatus
from app.db.models import (
    Document,
    DocumentRevision,
    ExtractionResult,
    ProcessingAttempt,
    ProcessingJob,
    RevisionDocument,
    ValidationResult,
    ValidationRun,
    WorkflowEvent,
)


class AiProcessingRepository:
    """Persistence helpers for revisions, durable processing jobs, attempts, extractions, runs."""

    @staticmethod
    def get_revision_by_id(session: Session, revision_id: str) -> DocumentRevision | None:
        return session.get(DocumentRevision, revision_id)

    @staticmethod
    def get_job_by_id(session: Session, job_id: str) -> ProcessingJob | None:
        return session.get(ProcessingJob, job_id)

    @staticmethod
    def get_job_by_revision(session: Session, revision_id: str) -> ProcessingJob | None:
        return session.scalar(select(ProcessingJob).where(ProcessingJob.revision_id == revision_id))

    @staticmethod
    def get_attempt_by_id(session: Session, attempt_id: str) -> ProcessingAttempt | None:
        return session.get(ProcessingAttempt, attempt_id)

    @staticmethod
    def get_next_attempt_no(session: Session, *, job_id: str) -> int:
        stmt = select(func.coalesce(func.max(ProcessingAttempt.attempt_no), 0)).where(
            ProcessingAttempt.job_id == job_id
        )
        return int(session.scalar(stmt) or 0) + 1

    @staticmethod
    def list_attempts_for_job(session: Session, *, job_id: str) -> list[ProcessingAttempt]:
        stmt = (
            select(ProcessingAttempt)
            .where(ProcessingAttempt.job_id == job_id)
            .order_by(ProcessingAttempt.attempt_no.asc())
        )
        return list(session.scalars(stmt).all())

    @staticmethod
    def find_next_claimable_job(
        session: Session,
        *,
        now_iso: str,
    ) -> ProcessingJob | None:
        stmt = (
            select(ProcessingJob)
            .where(
                ProcessingJob.status == ProcessingJobStatus.QUEUED.value,
                ProcessingJob.available_at <= now_iso,
            )
            .order_by(ProcessingJob.available_at.asc(), ProcessingJob.created_at.asc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def list_expired_running_jobs(
        session: Session,
        *,
        now_iso: str,
    ) -> list[tuple[ProcessingJob, ProcessingAttempt]]:
        stmt = (
            select(ProcessingJob, ProcessingAttempt)
            .join(
                ProcessingAttempt,
                ProcessingAttempt.id == ProcessingJob.active_attempt_id,
            )
            .where(
                ProcessingJob.status == ProcessingJobStatus.RUNNING.value,
                ProcessingAttempt.finished_at.is_(None),
                ProcessingAttempt.lease_until <= now_iso,
            )
        )
        return [(job, att) for job, att in session.execute(stmt).all()]

    @staticmethod
    def cas_update_job(
        session: Session,
        *,
        job_id: str,
        expected_version: int,
        expected_status: str,
        values: dict[str, object],
    ) -> bool:
        updated_values = dict(values)
        updated_values["version"] = expected_version + 1
        stmt = (
            update(ProcessingJob)
            .where(
                ProcessingJob.id == job_id,
                ProcessingJob.version == expected_version,
                ProcessingJob.status == expected_status,
            )
            .values(**updated_values)
        )
        result = session.execute(stmt)
        session.flush()
        return int(result.rowcount or 0) == 1

    @staticmethod
    def list_revision_documents(
        session: Session,
        *,
        revision_id: str,
    ) -> list[Document]:
        stmt = (
            select(Document)
            .join(RevisionDocument, RevisionDocument.document_id == Document.id)
            .where(RevisionDocument.revision_id == revision_id)
            .order_by(Document.doc_type.asc(), Document.id.asc())
        )
        return list(session.scalars(stmt).all())

    @staticmethod
    def get_latest_ia_event_time(
        session: Session,
        *,
        expedient_id: str,
        revision_id: str,
    ) -> str | None:
        stmt = select(func.max(WorkflowEvent.occurred_at)).where(
            WorkflowEvent.expedient_id == expedient_id,
            WorkflowEvent.revision_id == revision_id,
            WorkflowEvent.event_type.in_(
                (
                    "ExpedientSubmitted",
                    "IaProcessingStarted",
                    "IaProcessingCompleted",
                )
            ),
        )
        return session.scalar(stmt)

    @staticmethod
    def list_published_extractions_paged(
        session: Session,
        *,
        revision_id: str,
        published_attempt_id: str,
        doc_type: str | None = None,
        cursor_created_at: str | None = None,
        cursor_id: str | None = None,
        limit: int = 25,
    ) -> list[tuple[ExtractionResult, Document]]:
        stmt = (
            select(ExtractionResult, Document)
            .join(Document, Document.id == ExtractionResult.document_id)
            .where(
                ExtractionResult.revision_id == revision_id,
                ExtractionResult.attempt_id == published_attempt_id,
            )
        )
        if doc_type is not None:
            stmt = stmt.where(Document.doc_type == doc_type)
        if cursor_created_at is not None and cursor_id is not None:
            stmt = stmt.where(
                or_(
                    ExtractionResult.created_at < cursor_created_at,
                    and_(
                        ExtractionResult.created_at == cursor_created_at,
                        ExtractionResult.id < cursor_id,
                    ),
                )
            )
        stmt = stmt.order_by(
            ExtractionResult.created_at.desc(),
            ExtractionResult.id.desc(),
        ).limit(limit + 1)
        return [(ext, doc) for ext, doc in session.execute(stmt).all()]

    @staticmethod
    def get_latest_validation_run(
        session: Session,
        *,
        revision_id: str,
        input_seq: int,
    ) -> ValidationRun | None:
        stmt = (
            select(ValidationRun)
            .where(
                ValidationRun.revision_id == revision_id,
                ValidationRun.input_seq == input_seq,
            )
            .order_by(ValidationRun.evaluated_at.desc(), ValidationRun.id.desc())
            .limit(1)
        )
        return session.scalar(stmt)

    @staticmethod
    def list_validation_results(
        session: Session,
        *,
        run_id: str,
    ) -> list[ValidationResult]:
        stmt = (
            select(ValidationResult)
            .where(ValidationResult.run_id == run_id)
            .order_by(ValidationResult.rule_id.asc(), ValidationResult.subject_key.asc())
        )
        return list(session.scalars(stmt).all())
