"""SQLAlchemy 2 ORM models for all 22 frozen tables of DocuFlow AI (contract v1.0.0).

Source of truth: docs/domain/data-model.md (manifest-v1.0.0.json).
Every table preserves:
- Exact table and column names, types, nullability, PKs, composite FKs (RESTRICT),
  unique constraints, conditional CHECK constraints (including SQLite typeof guards
  and IS NOT NULL guards), and indexes (including partial indexes).
"""

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.elements import conv

from app.core.constants import (
    MAX_DOCUMENT_SIZE_BYTES,
    MAX_PDF_PAGES,
    MIN_DOCUMENT_SIZE_BYTES,
    MIN_PDF_PAGES,
    MONETARY_COLUMN_MINOR_MAX,
    MONETARY_COLUMN_MINOR_MIN,
)
from app.db.base import Base


def _monetary_check(col: str) -> str:
    return (
        f"({col} IS NULL OR (typeof({col}) = 'integer' "
        f"AND {col} BETWEEN {MONETARY_COLUMN_MINOR_MIN} AND {MONETARY_COLUMN_MINOR_MAX}))"
    )


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("login_normalized", name="uq_users_login_normalized"),
        CheckConstraint(
            "role IN ('SOLICITANTE', 'EVALUADOR', 'ADMINISTRADOR')",
            name="role_valid",
        ),
        CheckConstraint("is_active IN (0, 1)", name="is_active_bool"),
        CheckConstraint("version >= 1", name="version_ge_1"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    login_normalized: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class ProcedureType(Base):
    __tablename__ = "procedure_types"
    __table_args__ = (
        CheckConstraint("code IN ('DF-01', 'DF-02')", name="code_valid"),
        CheckConstraint("active IN (0, 1)", name="active_bool"),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[int] = mapped_column(Integer, nullable=False)
    default_evaluator_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey(
            "users.id",
            name=conv("fk_proc_types_eval"),
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=True,
    )


class ProcedureRequirement(Base):
    __tablename__ = "procedure_requirements"
    __table_args__ = (
        CheckConstraint(
            "doc_type IN ('DOC-R01', 'DOC-R02', 'DOC-R03', 'DOC-C01', 'DOC-C02')",
            name=conv("ck_proc_req_doc_type"),
        ),
        CheckConstraint("required IN (0, 1)", name=conv("ck_proc_req_required")),
    )

    procedure_code: Mapped[str] = mapped_column(
        Text,
        ForeignKey(
            "procedure_types.code",
            name=conv("fk_proc_req_proc_code"),
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        primary_key=True,
    )
    doc_type: Mapped[str] = mapped_column(Text, primary_key=True)
    required: Mapped[int] = mapped_column(Integer, nullable=False)


class Expedient(Base):
    __tablename__ = "expedients"
    __table_args__ = (
        UniqueConstraint("code", name="uq_expedients_code"),
        UniqueConstraint("id", "procedure_code", name="uq_expedients_id_procedure_code"),
        ForeignKeyConstraint(
            ["id", "current_revision_no"],
            ["document_revisions.expedient_id", "document_revisions.revision_no"],
            name="fk_expedients_current_revision",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "state IN ("
            "'BORRADOR', 'PRESENTADO', 'EN_PROCESAMIENTO_IA', 'EN_EVALUACION', "
            "'OBSERVADO', 'APROBADO', 'RECHAZADO', 'PENDIENTE_REGISTRO', "
            "'REGISTRO_EN_PROCESO', 'ERROR_RPA', 'REGISTRADO'"
            ")",
            name="state_valid",
        ),
        CheckConstraint("version >= 1", name="version_ge_1"),
        CheckConstraint(
            "current_revision_no IS NULL OR current_revision_no >= 1",
            name="current_revision_no_ge_1",
        ),
        CheckConstraint("effective_input_seq >= 0", name="effective_input_seq_ge_0"),
        Index("ix_expedients_owner_state_updated", "owner_id", "state", "updated_at"),
        Index("ix_expedients_assignee_state_updated", "assignee_id", "state", "updated_at"),
        Index("ix_expedients_procedure_state", "procedure_code", "state"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    procedure_code: Mapped[str] = mapped_column(
        Text,
        ForeignKey(
            "procedure_types.code",
            name=conv("fk_expedients_proc_code"),
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    )
    owner_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    assignee_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=True,
    )
    state: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    current_revision_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    effective_input_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint(
            "expedient_id",
            "doc_type",
            "version_no",
            name="uq_documents_expedient_doc_type_version",
        ),
        UniqueConstraint(
            "id",
            "expedient_id",
            "doc_type",
            name="uq_documents_id_expedient_doc_type",
        ),
        UniqueConstraint("storage_key", name="uq_documents_storage_key"),
        ForeignKeyConstraint(
            ["expedient_id", "procedure_code"],
            ["expedients.id", "expedients.procedure_code"],
            name="fk_documents_expedient_procedure",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["procedure_code", "doc_type"],
            ["procedure_requirements.procedure_code", "procedure_requirements.doc_type"],
            name="fk_documents_procedure_requirement",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("version_no >= 1", name="version_no_ge_1"),
        CheckConstraint(
            "media_type IN ('application/pdf', 'image/jpeg', 'image/png')",
            name="media_type_valid",
        ),
        CheckConstraint(
            f"size_bytes BETWEEN {MIN_DOCUMENT_SIZE_BYTES} AND {MAX_DOCUMENT_SIZE_BYTES}",
            name="size_bytes_range",
        ),
        CheckConstraint(
            f"(media_type = 'application/pdf' AND pages IS NOT NULL "
            f"AND typeof(pages) = 'integer' AND pages BETWEEN {MIN_PDF_PAGES} AND {MAX_PDF_PAGES}) "
            f"OR (media_type IN ('image/jpeg', 'image/png') AND pages IS NULL)",
            name="pages_media_type_valid",
        ),
        Index("ix_documents_sha256", "sha256"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    expedient_id: Mapped[str] = mapped_column(Text, nullable=False)
    procedure_code: Mapped[str] = mapped_column(Text, nullable=False)
    doc_type: Mapped[str] = mapped_column(Text, nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    original_name: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    media_type: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    uploaded_at: Mapped[str] = mapped_column(Text, nullable=False)


class DocumentRevision(Base):
    __tablename__ = "document_revisions"
    __table_args__ = (
        UniqueConstraint("expedient_id", "revision_no", name="uq_doc_revisions_exp_revno"),
        UniqueConstraint("id", "expedient_id", name="uq_doc_revisions_id_expedient"),
        CheckConstraint("revision_no >= 1", name="revision_no_ge_1"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    expedient_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("expedients.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    revision_no: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_by: Mapped[str] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    submitted_at: Mapped[str] = mapped_column(Text, nullable=False)


class RevisionDocument(Base):
    __tablename__ = "revision_documents"
    __table_args__ = (
        UniqueConstraint("revision_id", "document_id", name="uq_revision_documents_rev_doc"),
        ForeignKeyConstraint(
            ["revision_id", "expedient_id"],
            ["document_revisions.id", "document_revisions.expedient_id"],
            name="fk_revision_documents_revision",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["document_id", "expedient_id", "doc_type"],
            ["documents.id", "documents.expedient_id", "documents.doc_type"],
            name="fk_revision_documents_document",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )

    revision_id: Mapped[str] = mapped_column(Text, primary_key=True)
    expedient_id: Mapped[str] = mapped_column(Text, nullable=False)
    doc_type: Mapped[str] = mapped_column(Text, primary_key=True)
    document_id: Mapped[str] = mapped_column(Text, nullable=False)


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (
        UniqueConstraint("revision_id", name="uq_processing_jobs_revision_id"),
        UniqueConstraint("id", "revision_id", name="uq_processing_jobs_id_revision"),
        ForeignKeyConstraint(
            ["id", "active_attempt_id"],
            ["processing_attempts.job_id", "processing_attempts.id"],
            name="fk_processing_jobs_active_attempt",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["id", "published_attempt_id"],
            ["processing_attempts.job_id", "processing_attempts.id"],
            name="fk_processing_jobs_published_attempt",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED')",
            name="status_valid",
        ),
        CheckConstraint("version >= 1", name="version_ge_1"),
        Index("ix_processing_jobs_status_available", "status", "available_at"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    revision_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("document_revisions.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    active_attempt_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_attempt_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    available_at: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class ProcessingAttempt(Base):
    __tablename__ = "processing_attempts"
    __table_args__ = (
        UniqueConstraint("job_id", "attempt_no", name="uq_processing_attempts_job_no"),
        UniqueConstraint("job_id", "id", name="uq_processing_attempts_job_id"),
        UniqueConstraint("id", "revision_id", name="uq_processing_attempts_id_revision"),
        ForeignKeyConstraint(
            ["job_id", "revision_id"],
            ["processing_jobs.id", "processing_jobs.revision_id"],
            name="fk_processing_attempts_job",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("attempt_no >= 1", name="attempt_no_ge_1"),
        Index(
            "ix_processing_attempts_open_lease",
            "lease_until",
            sqlite_where=text("finished_at IS NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    job_id: Mapped[str] = mapped_column(Text, nullable=False)
    revision_id: Mapped[str] = mapped_column(Text, nullable=False)
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    lease_until: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_code: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExtractionResult(Base):
    __tablename__ = "extraction_results"
    __table_args__ = (
        UniqueConstraint("attempt_id", "document_id", name="uq_extraction_results_att_doc"),
        UniqueConstraint("id", "revision_id", name="uq_extraction_results_id_revision"),
        ForeignKeyConstraint(
            ["revision_id", "document_id"],
            ["revision_documents.revision_id", "revision_documents.document_id"],
            name="fk_extraction_results_rev_doc",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["attempt_id", "revision_id"],
            ["processing_attempts.id", "processing_attempts.revision_id"],
            name="fk_extraction_results_attempt",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        Index(
            "ix_extraction_results_commercial_key",
            "commercial_key",
            sqlite_where=text("commercial_key IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    revision_id: Mapped[str] = mapped_column(Text, nullable=False)
    document_id: Mapped[str] = mapped_column(Text, nullable=False)
    attempt_id: Mapped[str] = mapped_column(Text, nullable=False)
    schema_version: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_version: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    original_data: Mapped[str] = mapped_column(Text, nullable=False)
    commercial_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class ExtractionCorrection(Base):
    __tablename__ = "extraction_corrections"
    __table_args__ = (
        UniqueConstraint(
            "revision_id",
            "input_seq",
            "field_pointer",
            name="uq_extraction_corrections_rev_seq_ptr",
        ),
        ForeignKeyConstraint(
            ["extraction_id", "revision_id"],
            ["extraction_results.id", "extraction_results.revision_id"],
            name="fk_extraction_corrections_extraction",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("input_seq >= 1", name="input_seq_ge_1"),
        CheckConstraint("length(trim(reason)) > 0", name="reason_non_empty"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    extraction_id: Mapped[str] = mapped_column(Text, nullable=False)
    revision_id: Mapped[str] = mapped_column(Text, nullable=False)
    input_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    field_pointer: Mapped[str] = mapped_column(Text, nullable=False)
    previous_value: Mapped[str] = mapped_column(Text, nullable=False)
    new_value: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class ValidationRun(Base):
    __tablename__ = "validation_runs"
    __table_args__ = (
        UniqueConstraint("id", "revision_id", name="uq_validation_runs_id_revision"),
        CheckConstraint("input_seq >= 0", name="input_seq_ge_0"),
        CheckConstraint(_monetary_check("requested_amount_minor"), name="requested_amount_valid"),
        CheckConstraint(_monetary_check("document_total_minor"), name="document_total_valid"),
        CheckConstraint(_monetary_check("paid_amount_minor"), name="paid_amount_valid"),
        Index(
            "ix_validation_runs_rev_seq_eval",
            "revision_id",
            "input_seq",
            "evaluated_at",
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    revision_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("document_revisions.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    input_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    evaluated_at: Mapped[str] = mapped_column(Text, nullable=False)
    rules_version: Mapped[str] = mapped_column(Text, nullable=False)
    requested_amount_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    document_total_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    paid_amount_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)


class ValidationResult(Base):
    __tablename__ = "validation_results"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('PASS', 'FAIL', 'PENDING', 'NOT_APPLICABLE')",
            name="outcome_valid",
        ),
        CheckConstraint(
            "severity IN ('BLOCK', 'WARN', 'INFO', 'ERR', 'PEND')",
            name="severity_valid",
        ),
    )

    run_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("validation_runs.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        primary_key=True,
    )
    rule_id: Mapped[str] = mapped_column(Text, primary_key=True)
    subject_key: Mapped[str] = mapped_column(Text, primary_key=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("revision_id", name="uq_reviews_revision_id"),
        UniqueConstraint(
            "id",
            "expedient_id",
            "revision_id",
            "decision",
            name="uq_reviews_id_exp_rev_decision",
        ),
        ForeignKeyConstraint(
            ["revision_id", "expedient_id"],
            ["document_revisions.id", "document_revisions.expedient_id"],
            name="fk_reviews_revision_expedient",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["validation_run_id", "revision_id"],
            ["validation_runs.id", "validation_runs.revision_id"],
            name="fk_reviews_validation_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "decision IN ('APPROVE', 'OBSERVE', 'REJECT')",
            name="decision_valid",
        ),
        CheckConstraint(
            "(decision = 'APPROVE') OR "
            "(decision IN ('OBSERVE', 'REJECT') "
            "AND reason IS NOT NULL AND length(trim(reason)) > 0)",
            name="reason_required_for_observe_reject",
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    revision_id: Mapped[str] = mapped_column(Text, nullable=False)
    expedient_id: Mapped[str] = mapped_column(Text, nullable=False)
    validation_run_id: Mapped[str] = mapped_column(Text, nullable=False)
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    decided_at: Mapped[str] = mapped_column(Text, nullable=False)


class AutomationJob(Base):
    __tablename__ = "automation_jobs"
    __table_args__ = (
        UniqueConstraint("review_id", name="uq_automation_jobs_review_id"),
        UniqueConstraint("expedient_id", name="uq_automation_jobs_expedient_id"),
        Index(
            "uq_automation_jobs_external_code",
            "external_code",
            unique=True,
            sqlite_where=text("external_code IS NOT NULL"),
        ),
        ForeignKeyConstraint(
            ["review_id", "expedient_id", "revision_id", "review_decision"],
            ["reviews.id", "reviews.expedient_id", "reviews.revision_id", "reviews.decision"],
            name="fk_automation_jobs_review",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["id", "active_attempt_id"],
            ["automation_attempts.job_id", "automation_attempts.id"],
            name="fk_automation_jobs_active_attempt",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("review_decision = 'APPROVE'", name="review_decision_approve"),
        CheckConstraint(
            "status IN ('PENDING', 'RUNNING', 'SUCCEEDED', 'FAILED', 'UNCERTAIN')",
            name="status_valid",
        ),
        CheckConstraint(
            "(status != 'SUCCEEDED') OR "
            "(external_code IS NOT NULL AND length(trim(external_code)) > 0)",
            name="succeeded_requires_external_code",
        ),
        CheckConstraint("version >= 1", name="version_ge_1"),
        Index("ix_automation_jobs_status_created", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    review_id: Mapped[str] = mapped_column(Text, nullable=False)
    expedient_id: Mapped[str] = mapped_column(Text, nullable=False)
    revision_id: Mapped[str] = mapped_column(Text, nullable=False)
    review_decision: Mapped[str] = mapped_column(Text, nullable=False, default="APPROVE")
    status: Mapped[str] = mapped_column(Text, nullable=False)
    active_attempt_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class AutomationAttempt(Base):
    __tablename__ = "automation_attempts"
    __table_args__ = (
        UniqueConstraint("job_id", "attempt_no", name="uq_automation_attempts_job_no"),
        UniqueConstraint("job_id", "id", name="uq_automation_attempts_job_id"),
        CheckConstraint("attempt_no >= 1", name="attempt_no_ge_1"),
        CheckConstraint("mode IN ('REGISTER', 'RECONCILE')", name="mode_valid"),
        CheckConstraint(
            "outcome IS NULL OR outcome IN ('REGISTERED', 'FAILED', 'UNCERTAIN')",
            name="outcome_valid",
        ),
        Index(
            "ix_automation_attempts_open_lease",
            "lease_until",
            sqlite_where=text("finished_at IS NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    job_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("automation_jobs.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    principal: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    lease_until: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmation: Mapped[str | None] = mapped_column(Text, nullable=True)


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"
    __table_args__ = (
        UniqueConstraint(
            "expedient_id",
            "aggregate_version",
            "event_type",
            name="uq_workflow_events_exp_ver_type",
        ),
        ForeignKeyConstraint(
            ["revision_id", "expedient_id"],
            ["document_revisions.id", "document_revisions.expedient_id"],
            name="fk_workflow_events_revision_expedient",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "event_type IN ("
            "'ExpedientCreated', 'ExpedientSubmitted', 'IaProcessingStarted', "
            "'IaProcessingCompleted', 'ReviewDecided', 'RpaTaskQueued', "
            "'RpaClaimed', 'RpaFailed', 'RpaUncertain', 'RpaRetryRequested', 'RpaRegistered'"
            ")",
            name="event_type_valid",
        ),
        CheckConstraint("schema_version >= 1", name="schema_version_ge_1"),
        CheckConstraint("aggregate_version >= 1", name="aggregate_version_ge_1"),
        Index(
            "ix_workflow_events_exp_ver_occ",
            "expedient_id",
            "aggregate_version",
            "occurred_at",
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    expedient_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("expedients.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    revision_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    aggregate_version: Mapped[int] = mapped_column(Integer, nullable=False)
    correlation_id: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[str] = mapped_column(Text, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("event_id", name="uq_notifications_event_id"),
        UniqueConstraint(
            "provider_idempotency_key",
            name="uq_notifications_provider_idempotency_key",
        ),
        ForeignKeyConstraint(
            ["id", "active_attempt_id"],
            ["notification_attempts.notification_id", "notification_attempts.id"],
            name="fk_notifications_active_attempt",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("workflow IN ('WF-01', 'WF-02', 'WF-03')", name="workflow_valid"),
        CheckConstraint(
            "status IN ('PENDING', 'DISPATCHING', 'ACCEPTED', 'FAILED', 'UNCERTAIN')",
            name="status_valid",
        ),
        CheckConstraint(
            "(status = 'FAILED') OR (recipient IS NOT NULL AND length(trim(recipient)) > 0)",
            name="recipient_required_unless_failed",
        ),
        CheckConstraint(
            "(status != 'ACCEPTED') OR "
            "(provider_message_id IS NOT NULL AND length(trim(provider_message_id)) > 0)",
            name="accepted_requires_provider_message_id",
        ),
        CheckConstraint("version >= 1", name="version_ge_1"),
        Index("ix_notifications_status_created", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    event_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("workflow_events.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    workflow: Mapped[str] = mapped_column(Text, nullable=False)
    recipient: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    active_attempt_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_at: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class NotificationAttempt(Base):
    __tablename__ = "notification_attempts"
    __table_args__ = (
        UniqueConstraint("notification_id", "attempt_no", name="uq_notification_attempts_notif_no"),
        UniqueConstraint("notification_id", "id", name="uq_notification_attempts_notif_id"),
        CheckConstraint("attempt_no >= 1", name="attempt_no_ge_1"),
        CheckConstraint(
            "(outcome IS NULL) OR "
            "(outcome = 'ACCEPTED' AND provider_message_id IS NOT NULL "
            "AND length(trim(provider_message_id)) > 0) OR "
            "(outcome IN ('FAILED', 'UNCERTAIN') AND reason_code IS NOT NULL "
            "AND length(trim(reason_code)) > 0 AND provider_message_id IS NULL)",
            name="outcome_evidence_consistent",
        ),
        Index(
            "ix_notification_attempts_open_deadline",
            "deadline_at",
            sqlite_where=text("finished_at IS NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    notification_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("notifications.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    deadline_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)


class Outbox(Base):
    __tablename__ = "outbox"
    __table_args__ = (
        CheckConstraint(
            "state IN ('READY', 'LEASED', 'DISPATCHED', 'HELD')",
            name="state_valid",
        ),
        CheckConstraint("dispatch_count >= 0", name="dispatch_count_ge_0"),
        CheckConstraint(
            "(state != 'LEASED') OR (lease_until IS NOT NULL AND length(trim(lease_until)) > 0)",
            name="leased_requires_lease_until",
        ),
        Index("ix_outbox_state_available", "state", "available_at"),
    )

    event_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("notifications.event_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(Text, nullable=False)
    available_at: Mapped[str] = mapped_column(Text, nullable=False)
    lease_until: Mapped[str | None] = mapped_column(Text, nullable=True)
    dispatch_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error_code: Mapped[str | None] = mapped_column(Text, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "actor_kind IN ('HUMAN', 'TECHNICAL', 'INTERNAL')",
            name="actor_kind_valid",
        ),
        CheckConstraint(
            "(actor_kind = 'HUMAN' AND actor_user_id IS NOT NULL AND service_principal IS NULL) "
            "OR (actor_kind IN ('TECHNICAL', 'INTERNAL') "
            "AND service_principal IS NOT NULL AND length(trim(service_principal)) > 0 "
            "AND actor_user_id IS NULL)",
            name="actor_identity_consistent",
        ),
        CheckConstraint("length(trim(action)) > 0", name="action_non_empty"),
        CheckConstraint("length(trim(outcome)) > 0", name="outcome_non_empty"),
        Index("ix_audit_logs_expedient_occurred", "expedient_id", "occurred_at"),
        Index("ix_audit_logs_correlation_id", "correlation_id"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    expedient_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("expedients.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=True,
    )
    actor_user_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=True,
    )
    service_principal: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_kind: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    subject_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    correlation_id: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[str] = mapped_column(Text, nullable=False)


class IdempotencyRequest(Base):
    __tablename__ = "idempotency_requests"
    __table_args__ = (
        CheckConstraint("status_code BETWEEN 100 AND 599", name="status_code_http_range"),
        Index("ix_idempotency_requests_expires_at", "expires_at"),
    )

    principal_key: Mapped[str] = mapped_column(Text, primary_key=True)
    operation_key: Mapped[str] = mapped_column(Text, primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(Text, primary_key=True)
    request_hash: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    resource_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[str] = mapped_column(Text, nullable=False)
