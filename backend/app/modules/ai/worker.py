"""Durable internal AI worker: lease recovery, CAS claim, Prompt Chaining, retries (IMP-013–017).

Strict architectural guarantees (D01, D08, D09, A07):
- Zero SQLite transactions held open during storage I/O or Gemini HTTP calls.
- Claim, publish, failure recording, and lease recovery use short atomic SQLite transactions
  with CAS version/state guards.
- Attempt budget (`ia_attempt_seconds`, default 120s), per-call cap (`gemini_timeout_seconds`,
  default 45s), and lease (`ia_lease_seconds`, default 150s) are strictly enforced.
- Automatic retries: up to `ia_max_auto_retries` (default 2) per cycle with delays 5s / 20s
  and +/-20% bounded jitter, respecting 429 Retry-After within budget.
- Stale/expired attempts or superseded revisions are discarded without publishing or advancing
  expedient state.
"""

from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import inspect as sa_inspect

from app.core.config import Settings
from app.core.constants import (
    AllowedMediaType,
    DocumentType,
    ProcessingJobStatus,
    PublicState,
    ValidationOutcome,
    ValidationSeverity,
    WorkflowEventType,
)
from app.core.logging import get_logger
from app.core.metrics import BackendMetricHooks
from app.core.time import format_utc_iso, utc_now
from app.db.models import (
    ExtractionResult,
    ProcessingAttempt,
    WorkflowEvent,
)
from app.db.session import DatabaseManager
from app.modules.ai.audit import audit_ai_worker_event
from app.modules.ai.contracts import BaseExtractionContract, compute_commercial_key
from app.modules.ai.hybrid import prepare_document_input
from app.modules.ai.ports import (
    AiPermanentError,
    AiProcessingError,
    AiTransientError,
    DocumentAiPort,
    TokenUsage,
)
from app.modules.ai.repository import AiProcessingRepository
from app.modules.documents.storage import DocumentStorage
from app.modules.expedients.repository import ExpedientRepository
from app.modules.validation.engine import run_validation_for_revision
from app.modules.validation.rules_df01 import EvaluatedFinding

logger = get_logger(__name__)

_RETRY_BASE_DELAYS_SECONDS: tuple[float, ...] = (5.0, 20.0)
_TERMINAL_CYCLE_RESULT_PREFIX = "FAILED_"


@dataclass(frozen=True)
class ClaimedDocumentSnapshot:
    document_id: str
    doc_type: DocumentType
    media_type: AllowedMediaType
    pages: int | None
    storage_key: str


@dataclass(frozen=True)
class ClaimedAiAttempt:
    job_id: str
    attempt_id: str
    attempt_no: int
    revision_id: str
    revision_no: int
    expedient_id: str
    procedure_code: str
    correlation_id: str
    documents: tuple[ClaimedDocumentSnapshot, ...]


def _compute_retry_delay(
    retry_index: int,
    *,
    retry_after_seconds: float | None = None,
    jitter_fn: Any = None,
) -> float:
    base = _RETRY_BASE_DELAYS_SECONDS[min(retry_index, len(_RETRY_BASE_DELAYS_SECONDS) - 1)]
    factor = jitter_fn() if jitter_fn is not None else random.uniform(0.8, 1.2)  # noqa: S311
    computed = base * factor
    if retry_after_seconds is not None and retry_after_seconds > computed:
        return retry_after_seconds
    return computed


def _count_attempts_in_current_cycle(attempts: list[ProcessingAttempt]) -> int:
    """Count attempts since the last terminal-cycle failure (supporting manual admin retries)."""
    count = 0
    for att in reversed(attempts):
        if att.result_code and att.result_code.startswith(_TERMINAL_CYCLE_RESULT_PREFIX):
            break
        count += 1
    return count


class AiProcessingWorker:
    """Durable background processor for SQLite-backed `processing_jobs`."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        storage: DocumentStorage,
        ai_port: DocumentAiPort,
        metrics: BackendMetricHooks | None = None,
        poll_interval_seconds: float = 1.0,
    ) -> None:
        self._settings = settings
        self._db_manager = db_manager
        self._storage = storage
        self._ai_port = ai_port
        self._metrics = metrics
        self._poll_interval_seconds = poll_interval_seconds
        self._wake_event: asyncio.Event | None = None
        self._stop_event: asyncio.Event | None = None
        self._task: asyncio.Task[None] | None = None

    def notify(self) -> None:
        """Wake the background worker immediately after `/submit` or `/process` commits."""
        if self._wake_event is not None:
            self._wake_event.set()

    def start(self) -> None:
        """Start the background asyncio loop inside FastAPI lifespan."""
        if self._task is not None and not self._task.done():
            return
        self._wake_event = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._run_loop(), name="docuflow-ai-worker")

    async def stop(self) -> None:
        """Gracefully stop the background asyncio loop during FastAPI shutdown."""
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
                logger.debug("AI background worker task cancelled during shutdown")
            self._task = None

    async def _run_loop(self) -> None:
        assert self._wake_event is not None and self._stop_event is not None
        while not self._stop_event.is_set():
            try:
                await asyncio.to_thread(self.recover_expired_leases)
                processed = await asyncio.to_thread(self.process_next_job)
                if processed:
                    continue
            except Exception as exc:
                logger.error(
                    "Unhandled error in AI background worker loop",
                    extra={"event": "ai_worker_loop_error", "error_type": type(exc).__name__},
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
            return inspector.has_table("processing_jobs") and inspector.has_table(
                "processing_attempts"
            )
        except Exception:
            return False

    def recover_expired_leases(self) -> int:
        """Recover any RUNNING processing jobs whose lease expired (startup & periodic)."""
        if not self._is_migrated():
            return 0
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        recovered = 0
        max_attempts_per_cycle = 1 + self._settings.ia_max_auto_retries

        with self._db_manager.transaction_scope() as session:
            expired_pairs = AiProcessingRepository.list_expired_running_jobs(
                session,
                now_iso=now_iso,
            )
            for job, attempt in expired_pairs:
                revision = AiProcessingRepository.get_revision_by_id(session, job.revision_id)
                expedient = (
                    ExpedientRepository.get_by_id(session, revision.expedient_id)
                    if revision is not None
                    else None
                )
                attempts = AiProcessingRepository.list_attempts_for_job(session, job_id=job.id)
                cycle_attempts = _count_attempts_in_current_cycle(attempts)
                can_retry = (
                    expedient is not None
                    and revision is not None
                    and expedient.current_revision_no == revision.revision_no
                    and expedient.state
                    in {
                        PublicState.PRESENTADO.value,
                        PublicState.EN_PROCESAMIENTO_IA.value,
                    }
                    and cycle_attempts < max_attempts_per_cycle
                )

                attempt.finished_at = now_iso
                if can_retry:
                    retry_idx = max(0, cycle_attempts - 1)
                    delay = _compute_retry_delay(retry_idx)
                    next_available_iso = format_utc_iso(now_dt + timedelta(seconds=delay))
                    attempt.result_code = "LEASE_EXPIRED_RETRY"
                    AiProcessingRepository.cas_update_job(
                        session,
                        job_id=job.id,
                        expected_version=job.version,
                        expected_status=ProcessingJobStatus.RUNNING.value,
                        values={
                            "status": ProcessingJobStatus.QUEUED.value,
                            "active_attempt_id": None,
                            "available_at": next_available_iso,
                        },
                    )
                    outcome = "REQUEUED"
                else:
                    attempt.result_code = "FAILED_LEASE_EXPIRED"
                    AiProcessingRepository.cas_update_job(
                        session,
                        job_id=job.id,
                        expected_version=job.version,
                        expected_status=ProcessingJobStatus.RUNNING.value,
                        values={
                            "status": ProcessingJobStatus.FAILED.value,
                            "active_attempt_id": None,
                        },
                    )
                    outcome = "FAILED"

                audit_ai_worker_event(
                    session,
                    action="AI_LEASE_RECOVERED",
                    outcome=outcome,
                    expedient_id=expedient.id if expedient else None,
                    subject_id=attempt.id,
                    correlation_id=str(uuid.uuid4()),
                    occurred_at=now_iso,
                    details={
                        "jobId": job.id,
                        "attemptNo": attempt.attempt_no,
                        "cycleAttempts": cycle_attempts,
                    },
                )
                recovered += 1
        return recovered

    def claim_next_job(self) -> ClaimedAiAttempt | None:
        """Atomically claim the next available QUEUED job via CAS (short SQLite transaction)."""
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        lease_until_iso = format_utc_iso(
            now_dt + timedelta(seconds=self._settings.ia_lease_seconds)
        )
        correlation_id = str(uuid.uuid4())

        with self._db_manager.transaction_scope() as session:
            job = AiProcessingRepository.find_next_claimable_job(session, now_iso=now_iso)
            if job is None:
                return None

            revision = AiProcessingRepository.get_revision_by_id(session, job.revision_id)
            if revision is None:
                return None
            expedient = ExpedientRepository.get_by_id(session, revision.expedient_id)
            if expedient is None:
                return None

            # Discard job if revision was superseded or expedient left processing states
            if expedient.current_revision_no != revision.revision_no or expedient.state not in {
                PublicState.PRESENTADO.value,
                PublicState.EN_PROCESAMIENTO_IA.value,
            }:
                AiProcessingRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=ProcessingJobStatus.QUEUED.value,
                    values={
                        "status": ProcessingJobStatus.FAILED.value,
                        "active_attempt_id": None,
                    },
                )
                audit_ai_worker_event(
                    session,
                    action="AI_STALE_JOB_CANCELLED",
                    outcome="SKIPPED",
                    expedient_id=expedient.id,
                    subject_id=job.id,
                    correlation_id=correlation_id,
                    occurred_at=now_iso,
                    details={"reason": "SUPERSEDED_REVISION_OR_STATE", "state": expedient.state},
                )
                return None

            next_attempt_no = AiProcessingRepository.get_next_attempt_no(session, job_id=job.id)
            attempt_id = str(uuid.uuid4())
            attempt = ProcessingAttempt(
                id=attempt_id,
                job_id=job.id,
                revision_id=revision.id,
                attempt_no=next_attempt_no,
                started_at=now_iso,
                lease_until=lease_until_iso,
                finished_at=None,
                result_code=None,
            )
            session.add(attempt)
            session.flush()

            claimed = AiProcessingRepository.cas_update_job(
                session,
                job_id=job.id,
                expected_version=job.version,
                expected_status=ProcessingJobStatus.QUEUED.value,
                values={
                    "status": ProcessingJobStatus.RUNNING.value,
                    "active_attempt_id": attempt_id,
                },
            )
            if not claimed:
                # Lost race: rollback cleans up the unflushed/flushed attempt cleanly
                raise RuntimeError("AI_CLAIM_CAS_LOST")

            if expedient.state == PublicState.PRESENTADO.value:
                prev_exp_version = expedient.version
                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=prev_exp_version,
                    updated_at=now_iso,
                    extra_values={"state": PublicState.EN_PROCESAMIENTO_IA.value},
                )
                if not bumped:
                    raise RuntimeError("EXPEDIENT_CLAIM_CAS_LOST")
                new_exp_version = prev_exp_version + 1
                event_payload = {
                    "processingJobId": job.id,
                    "attemptId": attempt_id,
                    "actorKind": "SYSTEM",
                    "fromState": PublicState.PRESENTADO.value,
                    "toState": PublicState.EN_PROCESAMIENTO_IA.value,
                }
                ExpedientRepository.add_workflow_event(
                    session,
                    WorkflowEvent(
                        id=str(uuid.uuid4()),
                        expedient_id=expedient.id,
                        revision_id=revision.id,
                        event_type=WorkflowEventType.IA_PROCESSING_STARTED.value,
                        schema_version=1,
                        aggregate_version=new_exp_version,
                        correlation_id=correlation_id,
                        payload=json.dumps(
                            event_payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        occurred_at=now_iso,
                    ),
                )

            audit_ai_worker_event(
                session,
                action="AI_ATTEMPT_CLAIMED",
                outcome="STARTED",
                expedient_id=expedient.id,
                subject_id=attempt_id,
                correlation_id=correlation_id,
                occurred_at=now_iso,
                details={
                    "jobId": job.id,
                    "revisionId": revision.id,
                    "attemptNo": next_attempt_no,
                },
            )

            rev_docs = AiProcessingRepository.list_revision_documents(
                session,
                revision_id=revision.id,
            )
            doc_snapshots = tuple(
                ClaimedDocumentSnapshot(
                    document_id=doc.id,
                    doc_type=DocumentType(doc.doc_type),
                    media_type=AllowedMediaType(doc.media_type),
                    pages=doc.pages,
                    storage_key=doc.storage_key,
                )
                for doc in rev_docs
            )

            return ClaimedAiAttempt(
                job_id=job.id,
                attempt_id=attempt_id,
                attempt_no=next_attempt_no,
                revision_id=revision.id,
                revision_no=revision.revision_no,
                expedient_id=expedient.id,
                procedure_code=expedient.procedure_code,
                correlation_id=correlation_id,
                documents=doc_snapshots,
            )

    def _record_usage_metrics(self, usage: TokenUsage) -> None:
        if self._metrics is None or not hasattr(self._metrics, "record_ai_tokens"):
            return
        self._metrics.record_ai_tokens(
            prompt_tokens=usage.prompt_tokens,
            output_tokens=usage.output_tokens,
            thought_tokens=usage.thought_tokens,
        )

    def _execute_claimed_attempt(
        self,
        claimed: ClaimedAiAttempt,
    ) -> tuple[
        list[tuple[ClaimedDocumentSnapshot, BaseExtractionContract]], list[EvaluatedFinding]
    ]:
        """Run Prompt Chaining (zero-shot classify -> few-shot extract) OUTSIDE SQLite."""
        deadline = time.monotonic() + float(self._settings.ia_attempt_seconds)
        extractions: list[tuple[ClaimedDocumentSnapshot, BaseExtractionContract]] = []
        discrepancies: list[EvaluatedFinding] = []

        for doc in claimed.documents:
            remaining = deadline - time.monotonic()
            if remaining <= 0.5:
                raise AiTransientError(
                    code="TIMEOUT",
                    detail="Presupuesto acumulado de intento IA agotado (A07).",
                )

            try:
                raw_bytes = b"".join(self._storage.iter_blob_chunks(doc.storage_key))
            except Exception as exc:
                raise AiPermanentError(
                    code="INVALID_DOCUMENT",
                    detail=f"No se pudo leer original en custodia: {type(exc).__name__}",
                ) from exc

            prepared = prepare_document_input(
                document_id=doc.document_id,
                revision_id=claimed.revision_id,
                attempt_id=claimed.attempt_id,
                expected_doc_type=doc.doc_type,
                media_type=doc.media_type,
                pages=doc.pages,
                raw_bytes=raw_bytes,
            )

            # Stage 1: Zero-shot classification
            call_timeout = min(float(self._settings.gemini_timeout_seconds), remaining)
            cls_outcome = self._ai_port.classify_document(
                prepared,
                timeout_seconds=call_timeout,
            )
            self._record_usage_metrics(cls_outcome.usage)
            cls_contract = cls_outcome.contract

            if cls_contract.documentType is None:
                discrepancies.append(
                    EvaluatedFinding(
                        rule_id="RN-009",
                        subject_key=doc.doc_type.value,
                        outcome=ValidationOutcome.PENDING,
                        severity=ValidationSeverity.PEND,
                        message=(
                            f"El documento en slot {doc.doc_type.value} no pudo clasificarse "
                            f"({cls_contract.reason}); queda pendiente de revisión o subsanación."
                        ),
                        evidence={
                            "expectedSlot": doc.doc_type.value,
                            "classifiedType": None,
                            "reason": cls_contract.reason,
                            "documentId": doc.document_id,
                        },
                    )
                )
                continue

            if cls_contract.documentType != doc.doc_type.value:
                discrepancies.append(
                    EvaluatedFinding(
                        rule_id="RN-008",
                        subject_key=doc.doc_type.value,
                        outcome=ValidationOutcome.PENDING,
                        severity=ValidationSeverity.PEND,
                        message=(
                            f"Discrepancia documental en slot {doc.doc_type.value}: "
                            f"clasificado como {cls_contract.documentType}. "
                            "No se asoció extracción incompatible; requiere revisión o subsanación."
                        ),
                        evidence={
                            "expectedSlot": doc.doc_type.value,
                            "classifiedType": cls_contract.documentType,
                            "reason": cls_contract.reason,
                            "documentId": doc.document_id,
                        },
                    )
                )
                continue

            # Stage 2: Few-shot extraction bound to verified doc_type
            remaining = deadline - time.monotonic()
            if remaining <= 0.5:
                raise AiTransientError(
                    code="TIMEOUT",
                    detail="Presupuesto acumulado de intento IA agotado antes de extracción.",
                )
            call_timeout = min(float(self._settings.gemini_timeout_seconds), remaining)
            ext_outcome = self._ai_port.extract_document(
                prepared,
                doc_type=doc.doc_type,
                timeout_seconds=call_timeout,
            )
            self._record_usage_metrics(ext_outcome.usage)
            extractions.append((doc, ext_outcome.contract))

        return extractions, discrepancies

    def _publish_success(
        self,
        claimed: ClaimedAiAttempt,
        extractions: list[tuple[ClaimedDocumentSnapshot, BaseExtractionContract]],
        discrepancies: list[EvaluatedFinding],
    ) -> bool:
        """Atomically publish validated extractions, initial validation run, and EN_EVALUACION."""
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self._db_manager.transaction_scope() as session:
            job = AiProcessingRepository.get_job_by_id(session, claimed.job_id)
            attempt = AiProcessingRepository.get_attempt_by_id(session, claimed.attempt_id)
            revision = AiProcessingRepository.get_revision_by_id(session, claimed.revision_id)
            expedient = ExpedientRepository.get_by_id(session, claimed.expedient_id)

            # Strict staleness & lease verification (A07 / state-machine.md)
            if (
                job is None
                or attempt is None
                or revision is None
                or expedient is None
                or job.status != ProcessingJobStatus.RUNNING.value
                or job.active_attempt_id != claimed.attempt_id
                or attempt.finished_at is not None
                or attempt.lease_until <= now_iso
                or expedient.current_revision_no != revision.revision_no
                or expedient.state != PublicState.EN_PROCESAMIENTO_IA.value
            ):
                audit_ai_worker_event(
                    session,
                    action="AI_STALE_ATTEMPT_DISCARDED",
                    outcome="DISCARDED",
                    expedient_id=claimed.expedient_id,
                    subject_id=claimed.attempt_id,
                    correlation_id=claimed.correlation_id,
                    occurred_at=now_iso,
                    details={"jobId": claimed.job_id, "reason": "STALE_ATTEMPT"},
                )
                return False

            for doc_snap, contract in extractions:
                envelope_dict = contract.model_dump(mode="json")
                commercial_key = compute_commercial_key(doc_snap.doc_type, envelope_dict["data"])
                ext_row = ExtractionResult(
                    id=str(uuid.uuid4()),
                    revision_id=revision.id,
                    document_id=doc_snap.document_id,
                    attempt_id=attempt.id,
                    schema_version=str(contract.schemaVersion),
                    prompt_version=contract.promptVersion,
                    model=contract.model,
                    original_data=json.dumps(
                        envelope_dict,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    commercial_key=commercial_key,
                    created_at=now_iso,
                )
                session.add(ext_row)
            session.flush()

            # Mark published attempt BEFORE validation so effective extractions load cleanly
            attempt.finished_at = now_iso
            attempt.result_code = "SUCCEEDED"
            updated_job = AiProcessingRepository.cas_update_job(
                session,
                job_id=job.id,
                expected_version=job.version,
                expected_status=ProcessingJobStatus.RUNNING.value,
                values={
                    "status": ProcessingJobStatus.SUCCEEDED.value,
                    "active_attempt_id": None,
                    "published_attempt_id": attempt.id,
                },
            )
            if not updated_job:
                raise RuntimeError("AI_PUBLISH_JOB_CAS_LOST")

            # Run deterministic DF-01 / DF-02 engine at input_seq = 1
            val_bundle = run_validation_for_revision(
                session,
                expedient=expedient,
                revision=revision,
                input_seq=1,
                evaluated_at_dt=now_dt,
                classification_discrepancies=discrepancies,
            )

            prev_exp_version = expedient.version
            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=prev_exp_version,
                updated_at=now_iso,
                extra_values={
                    "state": PublicState.EN_EVALUACION.value,
                    "effective_input_seq": 1,
                },
            )
            if not bumped:
                raise RuntimeError("AI_PUBLISH_EXPEDIENT_CAS_LOST")

            new_exp_version = prev_exp_version + 1
            event_payload = {
                "processingJobId": job.id,
                "attemptId": attempt.id,
                "validationRunId": val_bundle.run.id,
                "actorKind": "SYSTEM",
                "fromState": PublicState.EN_PROCESAMIENTO_IA.value,
                "toState": PublicState.EN_EVALUACION.value,
            }
            ExpedientRepository.add_workflow_event(
                session,
                WorkflowEvent(
                    id=str(uuid.uuid4()),
                    expedient_id=expedient.id,
                    revision_id=revision.id,
                    event_type=WorkflowEventType.IA_PROCESSING_COMPLETED.value,
                    schema_version=1,
                    aggregate_version=new_exp_version,
                    correlation_id=claimed.correlation_id,
                    payload=json.dumps(
                        event_payload,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    occurred_at=now_iso,
                ),
            )

            audit_ai_worker_event(
                session,
                action="AI_PROCESSING_COMPLETED",
                outcome="SUCCEEDED",
                expedient_id=expedient.id,
                subject_id=attempt.id,
                correlation_id=claimed.correlation_id,
                occurred_at=now_iso,
                details={
                    "jobId": job.id,
                    "revisionId": revision.id,
                    "validationRunId": val_bundle.run.id,
                    "extractedCount": len(extractions),
                    "discrepancyCount": len(discrepancies),
                },
            )

            if self._metrics is not None and hasattr(self._metrics, "record_validation_findings"):
                self._metrics.record_validation_findings(
                    procedure_code=claimed.procedure_code,
                    findings=val_bundle.findings,
                )

        return True

    def _record_failure(self, claimed: ClaimedAiAttempt, error: AiProcessingError) -> None:
        """Record attempt failure and either schedule retry or mark job FAILED (recoverable)."""
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        max_attempts_per_cycle = 1 + self._settings.ia_max_auto_retries

        with self._db_manager.transaction_scope() as session:
            job = AiProcessingRepository.get_job_by_id(session, claimed.job_id)
            attempt = AiProcessingRepository.get_attempt_by_id(session, claimed.attempt_id)
            if (
                job is None
                or attempt is None
                or job.status != ProcessingJobStatus.RUNNING.value
                or job.active_attempt_id != claimed.attempt_id
                or attempt.finished_at is not None
            ):
                return

            attempts = AiProcessingRepository.list_attempts_for_job(session, job_id=job.id)
            cycle_attempts = _count_attempts_in_current_cycle(attempts)

            # Respect provider 429 retry-after budget guard (state-machine.md)
            retry_after_exceeds_budget = (
                error.retry_after_seconds is not None
                and error.retry_after_seconds > float(self._settings.ia_attempt_seconds)
            )
            can_retry = (
                error.retryable
                and not retry_after_exceeds_budget
                and cycle_attempts < max_attempts_per_cycle
            )

            attempt.finished_at = now_iso
            if can_retry:
                retry_idx = max(0, cycle_attempts - 1)
                delay = _compute_retry_delay(
                    retry_idx,
                    retry_after_seconds=error.retry_after_seconds,
                )
                next_available_iso = format_utc_iso(now_dt + timedelta(seconds=delay))
                attempt.result_code = error.code
                AiProcessingRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=ProcessingJobStatus.RUNNING.value,
                    values={
                        "status": ProcessingJobStatus.QUEUED.value,
                        "active_attempt_id": None,
                        "available_at": next_available_iso,
                    },
                )
                audit_outcome = "REQUEUED"
            else:
                attempt.result_code = f"{_TERMINAL_CYCLE_RESULT_PREFIX}{error.code}"
                AiProcessingRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=ProcessingJobStatus.RUNNING.value,
                    values={
                        "status": ProcessingJobStatus.FAILED.value,
                        "active_attempt_id": None,
                    },
                )
                audit_outcome = "FAILED"

            audit_ai_worker_event(
                session,
                action="AI_ATTEMPT_FAILED",
                outcome=audit_outcome,
                expedient_id=claimed.expedient_id,
                subject_id=attempt.id,
                correlation_id=claimed.correlation_id,
                occurred_at=now_iso,
                details={
                    "jobId": job.id,
                    "attemptNo": claimed.attempt_no,
                    "errorCode": error.code,
                    "retryable": error.retryable,
                    "cycleAttempts": cycle_attempts,
                },
            )

    def process_next_job(self) -> bool:
        """Claim and execute at most one queued AI job. Returns True if one ran."""
        if not self._is_migrated():
            return False
        try:
            claimed = self.claim_next_job()
        except RuntimeError:
            return False
        if claimed is None:
            return False

        started = time.monotonic()
        try:
            extractions, discrepancies = self._execute_claimed_attempt(claimed)
            published = self._publish_success(claimed, extractions, discrepancies)
            duration = max(time.monotonic() - started, 0.0)
            if self._metrics is not None and hasattr(self._metrics, "record_ai_attempt"):
                self._metrics.record_ai_attempt(
                    procedure_code=claimed.procedure_code,
                    outcome="succeeded" if published else "stale_discarded",
                    duration_seconds=duration,
                )
            return True
        except AiProcessingError as exc:
            self._record_failure(claimed, exc)
            duration = max(time.monotonic() - started, 0.0)
            if self._metrics is not None and hasattr(self._metrics, "record_ai_attempt"):
                self._metrics.record_ai_attempt(
                    procedure_code=claimed.procedure_code,
                    outcome="retryable_error" if exc.retryable else "permanent_error",
                    duration_seconds=duration,
                )
            return True
        except Exception as exc:
            logger.error(
                "Unexpected failure during AI attempt execution",
                extra={
                    "event": "ai_attempt_unexpected_error",
                    "job_id": claimed.job_id,
                    "attempt_id": claimed.attempt_id,
                    "error_type": type(exc).__name__,
                },
            )
            self._record_failure(
                claimed,
                AiPermanentError(
                    code="INVALID_OUTPUT",
                    detail=f"Fallo inesperado en procesamiento IA: {type(exc).__name__}",
                ),
            )
            duration = max(time.monotonic() - started, 0.0)
            if self._metrics is not None and hasattr(self._metrics, "record_ai_attempt"):
                self._metrics.record_ai_attempt(
                    procedure_code=claimed.procedure_code,
                    outcome="permanent_error",
                    duration_seconds=duration,
                )
            return True
