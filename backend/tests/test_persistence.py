"""Tests for SQLite FK enforcement, composite FKs, UQ, CHECK constraints, and atomic rollback."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.time import format_utc_iso
from app.db.models import (
    AutomationJob,
    Document,
    DocumentRevision,
    Expedient,
    Notification,
    NotificationAttempt,
    Outbox,
    ProcedureRequirement,
    ProcedureType,
    Review,
    RevisionDocument,
    User,
    ValidationRun,
    WorkflowEvent,
)
from app.db.session import DatabaseManager


def _seed_base_graph(session: Session) -> dict[str, Any]:
    now = format_utc_iso()
    owner_id = str(uuid.uuid4())
    evaluator_id = str(uuid.uuid4())
    exp_id = str(uuid.uuid4())
    rev_id = str(uuid.uuid4())
    run_id = str(uuid.uuid4())

    session.add_all(
        [
            User(
                id=owner_id,
                login_normalized="solicitante.sintetico",
                password_hash="synthetic-argon2id-placeholder",  # noqa: S106
                display_name="Solicitante Sintético",
                email="solicitante@example.test",
                role="SOLICITANTE",
                is_active=1,
                version=1,
                created_at=now,
            ),
            User(
                id=evaluator_id,
                login_normalized="evaluador.sintetico",
                password_hash="synthetic-argon2id-placeholder",  # noqa: S106
                display_name="Evaluador Sintético",
                email="evaluador@example.test",
                role="EVALUADOR",
                is_active=1,
                version=1,
                created_at=now,
            ),
        ]
    )
    session.flush()

    session.add_all(
        [
            ProcedureType(
                code="DF-01",
                name="Reembolso",
                active=1,
                default_evaluator_id=evaluator_id,
            ),
            ProcedureType(
                code="DF-02",
                name="Adquisición",
                active=1,
                default_evaluator_id=evaluator_id,
            ),
        ]
    )
    session.flush()

    session.add_all(
        [
            ProcedureRequirement(procedure_code="DF-01", doc_type="DOC-R01", required=1),
            ProcedureRequirement(procedure_code="DF-01", doc_type="DOC-R02", required=1),
            ProcedureRequirement(procedure_code="DF-01", doc_type="DOC-R03", required=1),
            ProcedureRequirement(procedure_code="DF-02", doc_type="DOC-C01", required=1),
            ProcedureRequirement(procedure_code="DF-02", doc_type="DOC-C02", required=1),
        ]
    )
    session.flush()

    session.add(
        Expedient(
            id=exp_id,
            code="EXP-SINT-0001",
            procedure_code="DF-01",
            owner_id=owner_id,
            assignee_id=evaluator_id,
            state="EN_EVALUACION",
            version=1,
            current_revision_no=None,
            effective_input_seq=0,
            created_at=now,
            updated_at=now,
        )
    )
    session.flush()

    session.add(
        DocumentRevision(
            id=rev_id,
            expedient_id=exp_id,
            revision_no=1,
            submitted_by=owner_id,
            submitted_at=now,
        )
    )
    session.flush()

    # Update parent pointer inside the same transaction (data-model.md)
    exp = session.get(Expedient, exp_id)
    assert exp is not None
    exp.current_revision_no = 1
    session.flush()

    session.add(
        ValidationRun(
            id=run_id,
            revision_id=rev_id,
            input_seq=0,
            evaluated_at=now,
            rules_version="1.0.0",
            requested_amount_minor=35000,
            document_total_minor=35000,
            paid_amount_minor=35000,
        )
    )
    session.flush()

    return {
        "now": now,
        "owner_id": owner_id,
        "evaluator_id": evaluator_id,
        "exp_id": exp_id,
        "rev_id": rev_id,
        "run_id": run_id,
    }


def test_foreign_key_enforcement_and_restrict_delete(db_manager: DatabaseManager) -> None:
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Expedient(
                    id=str(uuid.uuid4()),
                    code="EXP-ORPHAN-0001",
                    procedure_code="DF-01",
                    owner_id=str(uuid.uuid4()),
                    state="BORRADOR",
                    version=1,
                    effective_input_seq=0,
                    created_at=format_utc_iso(),
                    updated_at=format_utc_iso(),
                )
            )
            session.flush()

    with db_manager.transaction_scope() as session:
        ids = _seed_base_graph(session)

    # Deleting a referenced user must fail via ON DELETE RESTRICT
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            owner = session.get(User, ids["owner_id"])
            assert owner is not None
            session.delete(owner)
            session.flush()


def test_document_composite_fk_and_media_type_page_checks(db_manager: DatabaseManager) -> None:
    with db_manager.transaction_scope() as session:
        ids = _seed_base_graph(session)

    # Reject DOC-C01 (DF-02 slot) uploaded to DF-01 expedient via composite FK
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Document(
                    id=str(uuid.uuid4()),
                    expedient_id=ids["exp_id"],
                    procedure_code="DF-01",
                    doc_type="DOC-C01",
                    version_no=1,
                    storage_key="blobs/bad-slot-01",
                    original_name="cotizacion.pdf",
                    sha256="a" * 64,
                    media_type="application/pdf",
                    size_bytes=1024,
                    pages=1,
                    uploaded_by=ids["owner_id"],
                    uploaded_at=ids["now"],
                )
            )
            session.flush()

    # Reject PDF with pages=11 or pages=None
    for bad_pages in (None, 0, 11):
        with pytest.raises(IntegrityError):
            with db_manager.transaction_scope() as session:
                session.add(
                    Document(
                        id=str(uuid.uuid4()),
                        expedient_id=ids["exp_id"],
                        procedure_code="DF-01",
                        doc_type="DOC-R01",
                        version_no=1,
                        storage_key=f"blobs/bad-pdf-{bad_pages}",
                        original_name="solicitud.pdf",
                        sha256="b" * 64,
                        media_type="application/pdf",
                        size_bytes=2048,
                        pages=bad_pages,
                        uploaded_by=ids["owner_id"],
                        uploaded_at=ids["now"],
                    )
                )
                session.flush()

    # Reject JPEG with non-null pages
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Document(
                    id=str(uuid.uuid4()),
                    expedient_id=ids["exp_id"],
                    procedure_code="DF-01",
                    doc_type="DOC-R02",
                    version_no=1,
                    storage_key="blobs/bad-jpg-pages",
                    original_name="boleta.jpg",
                    sha256="c" * 64,
                    media_type="image/jpeg",
                    size_bytes=2048,
                    pages=1,
                    uploaded_by=ids["owner_id"],
                    uploaded_at=ids["now"],
                )
            )
            session.flush()

    # Accept valid PDF (10 pages) and valid PNG (pages=None) + link in revision_documents
    pdf_id = str(uuid.uuid4())
    png_id = str(uuid.uuid4())
    with db_manager.transaction_scope() as session:
        session.add_all(
            [
                Document(
                    id=pdf_id,
                    expedient_id=ids["exp_id"],
                    procedure_code="DF-01",
                    doc_type="DOC-R01",
                    version_no=1,
                    storage_key="blobs/valid-pdf-10pp",
                    original_name="solicitud.pdf",
                    sha256="d" * 64,
                    media_type="application/pdf",
                    size_bytes=10_000_000,
                    pages=10,
                    uploaded_by=ids["owner_id"],
                    uploaded_at=ids["now"],
                ),
                Document(
                    id=png_id,
                    expedient_id=ids["exp_id"],
                    procedure_code="DF-01",
                    doc_type="DOC-R02",
                    version_no=1,
                    storage_key="blobs/valid-png",
                    original_name="comprobante.png",
                    sha256="e" * 64,
                    media_type="image/png",
                    size_bytes=1,
                    pages=None,
                    uploaded_by=ids["owner_id"],
                    uploaded_at=ids["now"],
                ),
            ]
        )
        session.flush()
        session.add(
            RevisionDocument(
                revision_id=ids["rev_id"],
                expedient_id=ids["exp_id"],
                doc_type="DOC-R01",
                document_id=pdf_id,
            )
        )
        session.flush()

    # Duplicate storage_key rejected by UQ
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Document(
                    id=str(uuid.uuid4()),
                    expedient_id=ids["exp_id"],
                    procedure_code="DF-01",
                    doc_type="DOC-R01",
                    version_no=2,
                    storage_key="blobs/valid-pdf-10pp",
                    original_name="solicitud_v2.pdf",
                    sha256="f" * 64,
                    media_type="application/pdf",
                    size_bytes=100,
                    pages=1,
                    uploaded_by=ids["owner_id"],
                    uploaded_at=ids["now"],
                )
            )
            session.flush()


def test_validation_run_monetary_typeof_and_range_checks(db_manager: DatabaseManager) -> None:
    with db_manager.transaction_scope() as session:
        ids = _seed_base_graph(session)

    # Raw float or string violating SQLite typeof(col)='integer' must be rejected
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.execute(
                text(
                    "INSERT INTO validation_runs "
                    "(id, revision_id, input_seq, evaluated_at, rules_version, "
                    "requested_amount_minor) "
                    "VALUES (:id, :rev, 1, :at, '1.0.0', 12.5)"
                ),
                {"id": str(uuid.uuid4()), "rev": ids["rev_id"], "at": ids["now"]},
            )

    # Exceeding column technical range ±99_999_999_999_999 must be rejected by DB CHECK
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                ValidationRun(
                    id=str(uuid.uuid4()),
                    revision_id=ids["rev_id"],
                    input_seq=2,
                    evaluated_at=ids["now"],
                    rules_version="1.0.0",
                    requested_amount_minor=100_000_000_000_000,
                )
            )
            session.flush()


def test_review_rpa_notification_outbox_conditional_checks(db_manager: DatabaseManager) -> None:
    with db_manager.transaction_scope() as session:
        ids = _seed_base_graph(session)

    # OBSERVE with blank reason rejected
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Review(
                    id=str(uuid.uuid4()),
                    revision_id=ids["rev_id"],
                    expedient_id=ids["exp_id"],
                    validation_run_id=ids["run_id"],
                    decision="OBSERVE",
                    reason="   ",
                    reviewer_id=ids["evaluator_id"],
                    decided_at=ids["now"],
                )
            )
            session.flush()

    # Valid APPROVE + AutomationJob SUCCEEDED without external_code -> rejected
    review_id = str(uuid.uuid4())
    with db_manager.transaction_scope() as session:
        session.add(
            Review(
                id=review_id,
                revision_id=ids["rev_id"],
                expedient_id=ids["exp_id"],
                validation_run_id=ids["run_id"],
                decision="APPROVE",
                reason=None,
                reviewer_id=ids["evaluator_id"],
                decided_at=ids["now"],
            )
        )
        session.flush()

    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                AutomationJob(
                    id=str(uuid.uuid4()),
                    review_id=review_id,
                    expedient_id=ids["exp_id"],
                    revision_id=ids["rev_id"],
                    review_decision="APPROVE",
                    status="SUCCEEDED",
                    external_code=None,
                    payload_snapshot="{}",
                    created_at=ids["now"],
                    version=1,
                )
            )
            session.flush()

    # Notifications + Outbox conditional checks
    event_id = str(uuid.uuid4())
    notif_id = str(uuid.uuid4())
    with db_manager.transaction_scope() as session:
        session.add(
            WorkflowEvent(
                id=event_id,
                expedient_id=ids["exp_id"],
                revision_id=ids["rev_id"],
                event_type="RpaRegistered",
                schema_version=1,
                aggregate_version=2,
                correlation_id=str(uuid.uuid4()),
                payload="{}",
                occurred_at=ids["now"],
            )
        )
        session.flush()

    # ACCEPTED without provider_message_id -> rejected
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Notification(
                    id=notif_id,
                    event_id=event_id,
                    workflow="WF-03",
                    recipient="solicitante@example.test",
                    status="ACCEPTED",
                    provider_idempotency_key=f"docuflow/notification/{event_id}",
                    provider_message_id=None,
                    created_at=ids["now"],
                    version=1,
                )
            )
            session.flush()

    # FAILED with missing recipient is allowed; Outbox LEASED without lease_until is rejected
    with db_manager.transaction_scope() as session:
        session.add(
            Notification(
                id=notif_id,
                event_id=event_id,
                workflow="WF-03",
                recipient=None,
                status="FAILED",
                provider_idempotency_key=f"docuflow/notification/{event_id}",
                provider_message_id=None,
                created_at=ids["now"],
                version=1,
            )
        )
        session.flush()

    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                Outbox(
                    event_id=event_id,
                    state="LEASED",
                    available_at=ids["now"],
                    lease_until=None,
                    dispatch_count=0,
                )
            )
            session.flush()

    # NotificationAttempt FAILED with provider_message_id present -> rejected
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            session.add(
                NotificationAttempt(
                    id=str(uuid.uuid4()),
                    notification_id=notif_id,
                    attempt_no=1,
                    started_at=ids["now"],
                    deadline_at=ids["now"],
                    finished_at=ids["now"],
                    outcome="FAILED",
                    provider_message_id="should-be-null",
                    reason_code="PROVIDER_4XX",
                )
            )
            session.flush()


def test_transactional_rollback_reverts_partial_approval_and_rpa_job(
    db_manager: DatabaseManager,
) -> None:
    with db_manager.transaction_scope() as session:
        ids = _seed_base_graph(session)

    # Simulate an atomic approval + RPA job creation where the RPA job violates a CHECK
    with pytest.raises(IntegrityError):
        with db_manager.transaction_scope() as session:
            exp = session.get(Expedient, ids["exp_id"])
            assert exp is not None
            exp.state = "PENDIENTE_REGISTRO"
            exp.version = 3
            review_id = str(uuid.uuid4())
            session.add(
                Review(
                    id=review_id,
                    revision_id=ids["rev_id"],
                    expedient_id=ids["exp_id"],
                    validation_run_id=ids["run_id"],
                    decision="APPROVE",
                    reason=None,
                    reviewer_id=ids["evaluator_id"],
                    decided_at=ids["now"],
                )
            )
            session.flush()
            # Force failure on RPA job insertion (SUCCEEDED without external_code)
            session.add(
                AutomationJob(
                    id=str(uuid.uuid4()),
                    review_id=review_id,
                    expedient_id=ids["exp_id"],
                    revision_id=ids["rev_id"],
                    review_decision="APPROVE",
                    status="SUCCEEDED",
                    external_code="",
                    payload_snapshot="{}",
                    created_at=ids["now"],
                    version=1,
                )
            )
            session.flush()

    # Verify complete rollback: expedient still EN_EVALUACION v1, 0 reviews, 0 automation_jobs
    with db_manager.read_session() as session:
        exp = session.get(Expedient, ids["exp_id"])
        assert exp is not None
        assert exp.state == "EN_EVALUACION"
        assert exp.version == 1
        assert session.scalars(select(Review)).all() == []
        assert session.scalars(select(AutomationJob)).all() == []
        assert session.execute(text("PRAGMA foreign_key_check")).fetchall() == []
