"""Core AI workflow service: submit, process, progress, extractions, validations."""

from __future__ import annotations

import copy
import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    DocumentType,
    HumanRole,
    ProcessingJobStatus,
    PublicState,
    ValidationOutcome,
    ValidationSeverity,
    WorkflowEventType,
)
from app.core.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    StaleVersionError,
    ValidationDomainError,
)
from app.core.etag import assert_matching_version, format_etag, parse_if_match
from app.core.idempotency import (
    compute_request_hash,
    parse_idempotency_key,
    record_idempotency,
    resolve_idempotency,
)
from app.core.logging import get_correlation_id
from app.core.pagination import CursorCodec
from app.core.time import format_utc_iso, utc_now
from app.db.models import (
    Document,
    DocumentRevision,
    ExtractionCorrection,
    ProcessingJob,
    RevisionDocument,
    WorkflowEvent,
)
from app.db.session import DatabaseManager
from app.modules.ai.audit import audit_expedient_submitted, audit_processing_requested
from app.modules.ai.repository import AiProcessingRepository
from app.modules.ai.schemas import (
    ExtractionPageResponse,
    ExtractionViewResponse,
    FindingResponse,
    ProcessingResultResponse,
    ProcessingViewResponse,
    SubmitResultResponse,
    ValidationSnapshotResponse,
)
from app.modules.ai.worker import AiProcessingWorker
from app.modules.documents.repository import DocumentRepository
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.dependencies import authorize_expedient_or_raise
from app.modules.identity.policies import ExpedientAction
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.validation.json_pointer import set_pointer_value_immutable

_SUBMITTABLE_STATES = frozenset({PublicState.BORRADOR.value, PublicState.OBSERVADO.value})
_PROCESSABLE_STATES = frozenset(
    {PublicState.PRESENTADO.value, PublicState.EN_PROCESAMIENTO_IA.value}
)
_OP_LIST_EXTRACTIONS = "listExpedientExtractions"


def _submit_op_key(expedient_id: str) -> str:
    return f"POST:/api/v1/expedients/{expedient_id}/submit"


def _process_op_key(expedient_id: str) -> str:
    return f"POST:/api/v1/expedients/{expedient_id}/process"


def _apply_corrections_for_extraction(
    session: Session,
    *,
    revision_id: str,
    extraction_id: str,
    original_data: dict[str, Any],
) -> tuple[dict[str, Any], int]:
    stmt = (
        select(ExtractionCorrection)
        .where(
            ExtractionCorrection.revision_id == revision_id,
            ExtractionCorrection.extraction_id == extraction_id,
        )
        .order_by(ExtractionCorrection.input_seq.asc(), ExtractionCorrection.created_at.asc())
    )
    effective = copy.deepcopy(original_data)
    max_seq = 1
    for corr in session.scalars(stmt).all():
        effective, _ = set_pointer_value_immutable(
            effective,
            corr.field_pointer,
            json.loads(corr.new_value),
        )
        if corr.input_seq > max_seq:
            max_seq = corr.input_seq
    return effective, max_seq


class AiWorkflowService:
    """Orchestrates submission snapshots, AI job control, progress, extractions, and findings."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        cursor_codec: CursorCodec,
        worker: AiProcessingWorker,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.cursor_codec = cursor_codec
        self.worker = worker

    def submit_expedient(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        request_path: str,
        correlation_id: str | None = None,
    ) -> tuple[SubmitResultResponse, int, str]:
        """Atomically snapshot documents into a new revision and enqueue a durable AI job."""
        expedient_id_str = str(expedient_id)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            expedient_check = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient_check,
            action=ExpedientAction.MUTATE_AS_OWNER,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )

        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _submit_op_key(expedient_id_str)
        request_hash = compute_request_hash(
            {
                "expedientId": expedient_id_str,
                "expectedVersion": expected_version,
                "action": "submit",
            }
        )

        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)
            if expedient is None or expedient.owner_id != actor.id:
                raise NotFoundError()

            # A05 replay check BEFORE stale-version or state rejection
            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                if replay.resource_id is not None:
                    rev = AiProcessingRepository.get_revision_by_id(session, replay.resource_id)
                    if rev is None or rev.expedient_id != expedient.id:
                        raise ForbiddenError()
                replayed = SubmitResultResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            if expedient.state not in _SUBMITTABLE_STATES:
                raise ConflictError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=expedient.version,
            )

            source_state = expedient.state
            next_revision_no = (expedient.current_revision_no or 0) + 1
            revision_id = str(uuid.uuid4())
            revision = DocumentRevision(
                id=revision_id,
                expedient_id=expedient.id,
                revision_no=next_revision_no,
                submitted_by=actor.id,
                submitted_at=now_iso,
            )
            session.add(revision)
            session.flush()

            # Pin latest saved version per slot into immutable snapshot (RN-005/006)
            latest_doc_ids = DocumentRepository.get_latest_document_ids_by_slot(
                session,
                expedient_id=expedient.id,
            )
            pinned_docs: list[Document] = []
            if latest_doc_ids:
                pinned_docs = list(
                    session.scalars(select(Document).where(Document.id.in_(latest_doc_ids))).all()
                )
                for doc in pinned_docs:
                    session.add(
                        RevisionDocument(
                            revision_id=revision.id,
                            expedient_id=expedient.id,
                            doc_type=doc.doc_type,
                            document_id=doc.id,
                        )
                    )
                session.flush()

            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=expected_version,
                updated_at=now_iso,
                extra_values={
                    "state": PublicState.PRESENTADO.value,
                    "current_revision_no": next_revision_no,
                    "effective_input_seq": 0,
                },
            )
            if not bumped:
                raise StaleVersionError()

            new_version = expected_version + 1
            job_id = str(uuid.uuid4())
            job = ProcessingJob(
                id=job_id,
                revision_id=revision.id,
                status=ProcessingJobStatus.QUEUED.value,
                active_attempt_id=None,
                published_attempt_id=None,
                available_at=now_iso,
                created_at=now_iso,
                version=1,
            )
            session.add(job)
            session.flush()

            event_payload = {
                "sourceState": source_state,
                "state": PublicState.PRESENTADO.value,
                "revisionNo": next_revision_no,
                "processingJobId": job_id,
                "actorKind": "HUMAN",
                "fromState": source_state,
                "toState": PublicState.PRESENTADO.value,
            }
            ExpedientRepository.add_workflow_event(
                session,
                WorkflowEvent(
                    id=str(uuid.uuid4()),
                    expedient_id=expedient.id,
                    revision_id=revision.id,
                    event_type=WorkflowEventType.EXPEDIENT_SUBMITTED.value,
                    schema_version=1,
                    aggregate_version=new_version,
                    correlation_id=resolved_corr,
                    payload=json.dumps(
                        event_payload,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    occurred_at=now_iso,
                ),
            )

            audit_expedient_submitted(
                session,
                actor_user_id=actor.id,
                expedient_id=expedient.id,
                revision_id=revision.id,
                revision_no=next_revision_no,
                processing_job_id=job_id,
                source_state=source_state,
                document_count=len(pinned_docs),
                new_version=new_version,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
            )

            response = SubmitResultResponse(
                expedientId=expedient.id,
                revisionId=revision.id,
                revisionNo=next_revision_no,
                processingJobId=job_id,
                state="PRESENTADO",
                version=new_version,
            )
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=202,
                resource_id=revision.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        self.worker.notify()
        return response, 202, format_etag(response.version)

    def request_processing(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        request_path: str,
        correlation_id: str | None = None,
    ) -> tuple[ProcessingResultResponse, int, str]:
        """Request or retry AI processing for the current revision without duplicating attempts."""
        expedient_id_str = str(expedient_id)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            expedient_check = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient_check,
            action=ExpedientAction.TRIGGER_AI_PROCESS,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )

        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _process_op_key(expedient_id_str)
        request_hash = compute_request_hash(
            {
                "expedientId": expedient_id_str,
                "expectedVersion": expected_version,
                "action": "process",
            }
        )

        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)
            if expedient is None:
                raise NotFoundError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = ProcessingResultResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            if expedient.state not in _PROCESSABLE_STATES or expedient.current_revision_no is None:
                raise ConflictError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=expedient.version,
            )

            revision = DocumentRepository.get_current_revision(
                session,
                expedient_id=expedient.id,
                current_revision_no=expedient.current_revision_no,
            )
            if revision is None:
                raise ConflictError()

            job = AiProcessingRepository.get_job_by_revision(session, revision.id)
            if job is None or job.status == ProcessingJobStatus.SUCCEEDED.value:
                raise ConflictError()

            prev_status = job.status
            new_job_status = job.status
            result_version = expedient.version

            if job.status == ProcessingJobStatus.FAILED.value:
                updated = AiProcessingRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=ProcessingJobStatus.FAILED.value,
                    values={
                        "status": ProcessingJobStatus.QUEUED.value,
                        "active_attempt_id": None,
                        "available_at": now_iso,
                    },
                )
                if not updated:
                    raise ConflictError()
                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=expected_version,
                    updated_at=now_iso,
                )
                if not bumped:
                    raise StaleVersionError()
                new_job_status = ProcessingJobStatus.QUEUED.value
                result_version = expected_version + 1
            elif job.status == ProcessingJobStatus.QUEUED.value:
                updated = AiProcessingRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=ProcessingJobStatus.QUEUED.value,
                    values={"available_at": now_iso},
                )
                if not updated:
                    raise ConflictError()
                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=expected_version,
                    updated_at=now_iso,
                )
                if not bumped:
                    raise StaleVersionError()
                new_job_status = ProcessingJobStatus.QUEUED.value
                result_version = expected_version + 1
            elif job.status == ProcessingJobStatus.RUNNING.value:
                active_attempt = (
                    AiProcessingRepository.get_attempt_by_id(session, job.active_attempt_id)
                    if job.active_attempt_id
                    else None
                )
                if active_attempt is not None and active_attempt.lease_until <= now_iso:
                    active_attempt.finished_at = now_iso
                    active_attempt.result_code = "LEASE_EXPIRED_MANUAL_RETRY"
                    updated = AiProcessingRepository.cas_update_job(
                        session,
                        job_id=job.id,
                        expected_version=job.version,
                        expected_status=ProcessingJobStatus.RUNNING.value,
                        values={
                            "status": ProcessingJobStatus.QUEUED.value,
                            "active_attempt_id": None,
                            "available_at": now_iso,
                        },
                    )
                    if not updated:
                        raise ConflictError()
                    bumped = ExpedientRepository.bump_version_cas(
                        session,
                        expedient_id=expedient.id,
                        expected_version=expected_version,
                        updated_at=now_iso,
                    )
                    if not bumped:
                        raise StaleVersionError()
                    new_job_status = ProcessingJobStatus.QUEUED.value
                    result_version = expected_version + 1
                else:
                    # Active non-expired attempt: do NOT duplicate attempt
                    new_job_status = ProcessingJobStatus.RUNNING.value
                    result_version = expedient.version

            audit_processing_requested(
                session,
                actor_user_id=actor.id,
                expedient_id=expedient.id,
                job_id=job.id,
                revision_id=revision.id,
                previous_status=prev_status,
                new_status=new_job_status,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
            )

            response = ProcessingResultResponse(
                jobId=job.id,
                revisionId=revision.id,
                status=ProcessingJobStatus(new_job_status),
                state=PublicState(expedient.state),
                version=result_version,
            )
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=202,
                resource_id=job.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        self.worker.notify()
        return response, 202, format_etag(response.version)

    def get_processing_view(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        revision_id: uuid.UUID | None,
        request_path: str,
    ) -> ProcessingViewResponse:
        """Return sanitized E03 processing status without internal leases or provider errors."""
        expedient_id_str = str(expedient_id)
        revision_id_str = str(revision_id) if revision_id is not None else None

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

        with self.db_manager.read_session() as session:
            refreshed = ExpedientRepository.get_by_id(session, expedient.id)
            if refreshed is None:
                raise NotFoundError()

            target_revision: DocumentRevision | None
            if revision_id_str is not None:
                target_revision = DocumentRepository.get_revision_for_expedient(
                    session,
                    expedient_id=refreshed.id,
                    revision_id=revision_id_str,
                )
                if target_revision is None:
                    raise NotFoundError()
            else:
                target_revision = DocumentRepository.get_current_revision(
                    session,
                    expedient_id=refreshed.id,
                    current_revision_no=refreshed.current_revision_no,
                )

            if target_revision is None:
                return ProcessingViewResponse(
                    revisionId=None,
                    jobId=None,
                    status=None,
                    state=PublicState(refreshed.state),
                    version=refreshed.version,
                    recoverable=False,
                    updatedAt=refreshed.updated_at,
                )

            job = AiProcessingRepository.get_job_by_revision(session, target_revision.id)
            if job is None:
                return ProcessingViewResponse(
                    revisionId=target_revision.id,
                    jobId=None,
                    status=None,
                    state=PublicState(refreshed.state),
                    version=refreshed.version,
                    recoverable=False,
                    updatedAt=refreshed.updated_at,
                )

            timestamps = [job.created_at, refreshed.updated_at]
            attempts = AiProcessingRepository.list_attempts_for_job(session, job_id=job.id)
            for att in attempts:
                timestamps.append(att.started_at)
                if att.finished_at:
                    timestamps.append(att.finished_at)
            ia_event_ts = AiProcessingRepository.get_latest_ia_event_time(
                session,
                expedient_id=refreshed.id,
                revision_id=target_revision.id,
            )
            if ia_event_ts:
                timestamps.append(ia_event_ts)

            is_current_rev = refreshed.current_revision_no == target_revision.revision_no
            recoverable = (
                job.status == ProcessingJobStatus.FAILED.value
                and is_current_rev
                and refreshed.state in _PROCESSABLE_STATES
            )
            return ProcessingViewResponse(
                revisionId=target_revision.id,
                jobId=job.id,
                status=ProcessingJobStatus(job.status),
                state=PublicState(refreshed.state),
                version=refreshed.version,
                recoverable=recoverable,
                updatedAt=max(timestamps),
            )

    def list_expedient_extractions(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        cursor: str | None,
        limit: int,
        revision_id: uuid.UUID | None,
        doc_type: DocumentType | None,
        request_path: str,
    ) -> ExtractionPageResponse:
        """Return E04 immutable original + effective extractions for authorized reviewer."""
        expedient_id_str = str(expedient_id)
        revision_id_str = str(revision_id) if revision_id is not None else None

        with self.db_manager.read_session() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.REVIEW_OR_DECIDE,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )
        assert expedient is not None

        scope = {
            "expedientId": expedient.id,
            "revisionId": revision_id_str,
            "docType": doc_type.value if doc_type else None,
        }
        cursor_created_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_EXTRACTIONS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_created_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            refreshed = ExpedientRepository.get_by_id(session, expedient.id)
            if refreshed is None:
                raise NotFoundError()

            target_revision: DocumentRevision | None
            if revision_id_str is not None:
                target_revision = DocumentRepository.get_revision_for_expedient(
                    session,
                    expedient_id=refreshed.id,
                    revision_id=revision_id_str,
                )
                if target_revision is None:
                    raise NotFoundError()
            else:
                target_revision = DocumentRepository.get_current_revision(
                    session,
                    expedient_id=refreshed.id,
                    current_revision_no=refreshed.current_revision_no,
                )

            if target_revision is None:
                return ExtractionPageResponse(items=[], nextCursor=None)

            job = AiProcessingRepository.get_job_by_revision(session, target_revision.id)
            if job is None or job.published_attempt_id is None:
                return ExtractionPageResponse(items=[], nextCursor=None)

            rows = AiProcessingRepository.list_published_extractions_paged(
                session,
                revision_id=target_revision.id,
                published_attempt_id=job.published_attempt_id,
                doc_type=doc_type.value if doc_type else None,
                cursor_created_at=cursor_created_at,
                cursor_id=cursor_id,
                limit=limit,
            )

            has_more = len(rows) > limit
            page_rows = rows[:limit]
            next_cursor: str | None = None
            if has_more and page_rows:
                last_ext = page_rows[-1][0]
                next_cursor = self.cursor_codec.encode(
                    operation=_OP_LIST_EXTRACTIONS,
                    actor_id=actor.id,
                    actor_role=actor.role.value,
                    scope=scope,
                    keyset=[last_ext.created_at, last_ext.id],
                )

            is_current_rev = refreshed.current_revision_no == target_revision.revision_no
            items: list[ExtractionViewResponse] = []
            for ext, doc in page_rows:
                envelope = json.loads(ext.original_data)
                original_data = envelope["data"]
                effective_data, max_corr_seq = _apply_corrections_for_extraction(
                    session,
                    revision_id=target_revision.id,
                    extraction_id=ext.id,
                    original_data=original_data,
                )
                effective_seq = (
                    max(1, refreshed.effective_input_seq)
                    if is_current_rev
                    else max(1, max_corr_seq)
                )
                items.append(
                    ExtractionViewResponse(
                        id=ext.id,
                        revisionId=ext.revision_id,
                        documentId=ext.document_id,
                        documentType=DocumentType(doc.doc_type),
                        inputSeq=effective_seq,
                        schemaVersion=1,
                        original=original_data,
                        effective=effective_data,
                        fieldEvidence=envelope.get("fieldEvidence", {}),
                    )
                )

        return ExtractionPageResponse(items=items, nextCursor=next_cursor)

    def get_validations(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        request_path: str,
    ) -> tuple[ValidationSnapshotResponse, str]:
        """Return current ValidationSnapshot (or NOT_READY) with role-based privacy filtering."""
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

        with self.db_manager.read_session() as session:
            refreshed = ExpedientRepository.get_by_id(session, expedient.id)
            if refreshed is None:
                raise NotFoundError()

            current_rev = DocumentRepository.get_current_revision(
                session,
                expedient_id=refreshed.id,
                current_revision_no=refreshed.current_revision_no,
            )
            if current_rev is None or refreshed.effective_input_seq < 1:
                snapshot = ValidationSnapshotResponse(
                    revisionId=current_rev.id if current_rev is not None else None,
                    runId=None,
                    inputSeq=refreshed.effective_input_seq,
                    status="NOT_READY",
                    findings=[],
                    version=refreshed.version,
                )
                return snapshot, format_etag(refreshed.version)

            run = AiProcessingRepository.get_latest_validation_run(
                session,
                revision_id=current_rev.id,
                input_seq=refreshed.effective_input_seq,
            )
            if run is None:
                snapshot = ValidationSnapshotResponse(
                    revisionId=current_rev.id,
                    runId=None,
                    inputSeq=refreshed.effective_input_seq,
                    status="NOT_READY",
                    findings=[],
                    version=refreshed.version,
                )
                return snapshot, format_etag(refreshed.version)

            results = AiProcessingRepository.list_validation_results(session, run_id=run.id)
            findings: list[FindingResponse] = []
            for row in results:
                try:
                    parsed_ev = json.loads(row.evidence)
                    msg = str(parsed_ev.get("message", "")).strip()
                except Exception:
                    msg = ""
                if not msg:
                    msg = f"Resultado {row.outcome} para regla {row.rule_id}."

                # Privacy guard: SOLICITANTE never sees cross-expedient duplicate statistics/states
                if (
                    actor.role == HumanRole.SOLICITANTE
                    and row.rule_id == "RN-R06"
                    and row.outcome == ValidationOutcome.FAIL.value
                ):
                    msg = "Coincidencia documental pendiente de revisión por el evaluador."

                findings.append(
                    FindingResponse(
                        ruleId=row.rule_id,
                        subjectKey=row.subject_key,
                        outcome=ValidationOutcome(row.outcome),
                        severity=ValidationSeverity(row.severity),
                        message=msg[:2000],
                    )
                )

            snapshot = ValidationSnapshotResponse(
                revisionId=current_rev.id,
                runId=run.id,
                inputSeq=run.input_seq,
                status="READY",
                findings=findings,
                version=refreshed.version,
            )
            return snapshot, format_etag(refreshed.version)
