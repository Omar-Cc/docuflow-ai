"""Core RPA queue service: claim, result, retry, lease recovery, and E06 board (IMP-022).

Guarantees (D05, RN-016..RN-019, RN-020, rpa-contract.md):
- Never creates RPA tasks (exclusively created atomically on human APPROVE in IMP-019).
- Never fabricates successful portal registration in runtime.
- Strict UiPathBearer technical principal verification on claim & result.
- Expired leases transition atomically to UNCERTAIN + ERROR_RPA (preserving APROBADO history)
  and force subsequent re-queued attempts into RECONCILE mode.
- Stale, expired, or contradictory callbacks are rejected with HTTP 409 and sanitized audit.
- Confirmed REGISTERED transitions Expedient -> REGISTRADO and atomically enqueues WF-03.
"""

from __future__ import annotations

import json
import uuid
from datetime import timedelta

from sqlalchemy import inspect as sa_inspect

from app.audit.service import record_audit_event
from app.core.config import Settings
from app.core.constants import (
    AuditActorKind,
    AutomationJobStatus,
    AutomationMode,
    AutomationOutcome,
    NotificationWorkflow,
    PublicState,
    WorkflowEventType,
)
from app.core.errors import (
    ConflictError,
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
from app.core.metrics import BackendMetricHooks
from app.core.pagination import CursorCodec
from app.core.time import format_utc_iso, utc_now
from app.db.models import AutomationAttempt, WorkflowEvent
from app.db.session import DatabaseManager
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.schemas import AuthenticatedHuman, TechnicalPrincipal
from app.modules.notifications.outbox import (
    NotificationOutboxDispatcher,
    enqueue_notification_in_tx,
)
from app.modules.rpa.repository import RpaRepository
from app.modules.rpa.schemas import (
    RpaClaimResponse,
    RpaJobListItemResponse,
    RpaJobPageResponse,
    RpaJobResponse,
    RpaResultRequest,
    RpaRetryRequest,
    RpaSnapshotResponse,
)

_RPA_RECOVERY_PRINCIPAL = "internal-rpa-recovery"
_OP_CLAIM_RPA = "POST:/api/v1/rpa/jobs/claim"
_OP_LIST_RPA_JOBS = "listRpaJobs"


def _retry_op_key(job_id: str) -> str:
    return f"POST:/api/v1/rpa/jobs/{job_id}/retry"


class RpaService:
    """Manages durable RPA claims, confirmations, reconciliation, retries, and E06 board."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        cursor_codec: CursorCodec,
        outbox_dispatcher: NotificationOutboxDispatcher,
        metrics: BackendMetricHooks | None = None,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.cursor_codec = cursor_codec
        self.outbox_dispatcher = outbox_dispatcher
        self.metrics = metrics

    def _is_migrated(self) -> bool:
        try:
            inspector = sa_inspect(self.db_manager.engine)
            return inspector.has_table("automation_jobs") and inspector.has_table(
                "automation_attempts"
            )
        except Exception:
            return False

    def recover_expired_leases(self) -> int:
        """Expire overdue RUNNING RPA attempts -> UNCERTAIN + ERROR_RPA (D05 / A07)."""
        if not self._is_migrated():
            return 0
        now_iso = format_utc_iso(utc_now())
        recovered = 0

        with self.db_manager.transaction_scope() as session:
            for job, attempt in RpaRepository.list_expired_running_jobs(session, now_iso=now_iso):
                expedient = ExpedientRepository.get_by_id(session, job.expedient_id)
                if expedient is None:
                    continue

                attempt.finished_at = now_iso
                attempt.outcome = AutomationOutcome.UNCERTAIN.value
                attempt.confirmation = json.dumps(
                    {"reasonCode": "LEASE_EXPIRED"},
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                )
                updated_job = RpaRepository.cas_update_job(
                    session,
                    job_id=job.id,
                    expected_version=job.version,
                    expected_status=AutomationJobStatus.RUNNING.value,
                    values={
                        "status": AutomationJobStatus.UNCERTAIN.value,
                        "active_attempt_id": None,
                    },
                )
                if not updated_job:
                    continue

                correlation_id = str(uuid.uuid4())
                if expedient.state == PublicState.REGISTRO_EN_PROCESO.value:
                    prev_exp_ver = expedient.version
                    bumped = ExpedientRepository.bump_version_cas(
                        session,
                        expedient_id=expedient.id,
                        expected_version=prev_exp_ver,
                        updated_at=now_iso,
                        extra_values={"state": PublicState.ERROR_RPA.value},
                    )
                    if bumped:
                        new_exp_ver = prev_exp_ver + 1
                        ev_payload = {
                            "jobId": job.id,
                            "attemptId": attempt.id,
                            "reasonCode": "LEASE_EXPIRED",
                            "actorKind": "SYSTEM",
                            "fromState": PublicState.REGISTRO_EN_PROCESO.value,
                            "toState": PublicState.ERROR_RPA.value,
                        }
                        ExpedientRepository.add_workflow_event(
                            session,
                            WorkflowEvent(
                                id=str(uuid.uuid4()),
                                expedient_id=expedient.id,
                                revision_id=job.revision_id,
                                event_type=WorkflowEventType.RPA_UNCERTAIN.value,
                                schema_version=1,
                                aggregate_version=new_exp_ver,
                                correlation_id=correlation_id,
                                payload=json.dumps(
                                    ev_payload,
                                    ensure_ascii=False,
                                    sort_keys=True,
                                    separators=(",", ":"),
                                ),
                                occurred_at=now_iso,
                            ),
                        )

                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.INTERNAL,
                    service_principal=_RPA_RECOVERY_PRINCIPAL,
                    action="RPA_LEASE_EXPIRED",
                    outcome="UNCERTAIN",
                    expedient_id=expedient.id,
                    subject_id=attempt.id,
                    correlation_id=correlation_id,
                    occurred_at=now_iso,
                    details={"jobId": job.id, "attemptNo": attempt.attempt_no},
                )
                if self.metrics is not None and hasattr(self.metrics, "record_rpa_result"):
                    self.metrics.record_rpa_result(outcome="uncertain", mode=attempt.mode)
                recovered += 1
        return recovered

    def claim_job(
        self,
        *,
        principal: TechnicalPrincipal,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> RpaClaimResponse | None:
        """Atomically claim the next PENDING RPA job with lease and REGISTER/RECONCILE mode."""
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"technical:{principal.principal_id}"
        request_hash = compute_request_hash(
            {"principal": principal.principal_id, "action": "claim"}
        )
        resolved_corr = correlation_id or get_correlation_id()

        # Reconcile any overdue leases before attempting to claim
        self.recover_expired_leases()

        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        lease_until_iso = format_utc_iso(
            now_dt + timedelta(seconds=self.settings.rpa_lease_seconds)
        )

        with self.db_manager.transaction_scope() as session:
            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CLAIM_RPA,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                # rpa-contract.md: repeated key replays ONLY while the claimed attempt is active
                replayed = RpaClaimResponse.model_validate(replay.payload)
                att = RpaRepository.get_attempt_by_id(session, replayed.attemptId)
                job = RpaRepository.get_job_by_id(session, replayed.jobId)
                is_still_valid = (
                    att is not None
                    and job is not None
                    and att.principal == principal.principal_id
                    and att.finished_at is None
                    and att.lease_until > now_iso
                    and job.status == AutomationJobStatus.RUNNING.value
                    and job.active_attempt_id == att.id
                )
                if not is_still_valid:
                    raise ConflictError()
                return replayed

            job = RpaRepository.find_next_pending_job(session)
            if job is None:
                return None

            expedient = ExpedientRepository.get_by_id(session, job.expedient_id)
            if expedient is None or expedient.state != PublicState.PENDIENTE_REGISTRO.value:
                return None

            mode = (
                AutomationMode.RECONCILE
                if RpaRepository.has_uncertain_attempt(session, job_id=job.id)
                else AutomationMode.REGISTER
            )
            attempt_no = RpaRepository.get_next_attempt_no(session, job_id=job.id)
            attempt_id = str(uuid.uuid4())
            attempt = AutomationAttempt(
                id=attempt_id,
                job_id=job.id,
                attempt_no=attempt_no,
                principal=principal.principal_id,
                mode=mode.value,
                lease_until=lease_until_iso,
                started_at=now_iso,
                finished_at=None,
                outcome=None,
                confirmation=None,
            )
            session.add(attempt)
            session.flush()

            claimed = RpaRepository.cas_update_job(
                session,
                job_id=job.id,
                expected_version=job.version,
                expected_status=AutomationJobStatus.PENDING.value,
                values={
                    "status": AutomationJobStatus.RUNNING.value,
                    "active_attempt_id": attempt_id,
                },
            )
            if not claimed:
                raise ConflictError()

            prev_exp_ver = expedient.version
            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=prev_exp_ver,
                updated_at=now_iso,
                extra_values={"state": PublicState.REGISTRO_EN_PROCESO.value},
            )
            if not bumped:
                raise ConflictError()
            new_exp_ver = prev_exp_ver + 1

            ev_payload = {
                "jobId": job.id,
                "attemptId": attempt_id,
                "mode": mode.value,
                "actorKind": "TECHNICAL",
                "fromState": PublicState.PENDIENTE_REGISTRO.value,
                "toState": PublicState.REGISTRO_EN_PROCESO.value,
            }
            ExpedientRepository.add_workflow_event(
                session,
                WorkflowEvent(
                    id=str(uuid.uuid4()),
                    expedient_id=expedient.id,
                    revision_id=job.revision_id,
                    event_type=WorkflowEventType.RPA_CLAIMED.value,
                    schema_version=1,
                    aggregate_version=new_exp_ver,
                    correlation_id=resolved_corr,
                    payload=json.dumps(
                        ev_payload,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    occurred_at=now_iso,
                ),
            )

            record_audit_event(
                session,
                actor_kind=AuditActorKind.TECHNICAL,
                service_principal=principal.principal_id,
                action="RPA_JOB_CLAIMED",
                outcome="CLAIMED",
                expedient_id=expedient.id,
                subject_id=attempt_id,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
                details={"jobId": job.id, "attemptNo": attempt_no, "mode": mode.value},
            )

            snapshot = RpaSnapshotResponse.model_validate(json.loads(job.payload_snapshot))
            response = RpaClaimResponse(
                jobId=job.id,
                attemptId=attempt_id,
                leaseUntil=lease_until_iso,
                mode=mode,
                snapshot=snapshot,
            )
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CLAIM_RPA,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=200,
                resource_id=attempt_id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )
            return response

    def report_result(
        self,
        *,
        principal: TechnicalPrincipal,
        job_id: uuid.UUID,
        payload: RpaResultRequest,
        correlation_id: str | None = None,
    ) -> RpaJobResponse:
        """Apply UiPath attempt result with strict lease, principal, and confirmation checks."""
        job_id_str = str(job_id)
        attempt_id_str = str(payload.attemptId)
        resolved_corr = correlation_id or get_correlation_id()
        now_iso = format_utc_iso(utc_now())
        enqueued_wf03 = False
        deferred_error: Exception | None = None
        response: RpaJobResponse | None = None

        with self.db_manager.transaction_scope() as session:
            job = RpaRepository.get_job_by_id(session, job_id_str)
            if job is None:
                raise NotFoundError()

            expedient = ExpedientRepository.get_by_id(session, job.expedient_id)
            if expedient is None:
                raise NotFoundError()

            attempt = RpaRepository.get_attempt_by_id(session, attempt_id_str)
            if (
                attempt is None
                or attempt.job_id != job.id
                or attempt.principal != principal.principal_id
            ):
                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.TECHNICAL,
                    service_principal=principal.principal_id,
                    action="RPA_RESULT_REJECTED",
                    outcome="CONFLICT",
                    expedient_id=expedient.id,
                    subject_id=job.id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={"reason": "ATTEMPT_MISMATCH_OR_WRONG_PRINCIPAL"},
                )
                deferred_error = ConflictError()
            else:
                latest_att = RpaRepository.get_latest_attempt(session, job_id=job.id)
                is_latest = latest_att is not None and latest_att.id == attempt.id

                # 1. Idempotent replay check for already-applied result of the latest attempt
                if attempt.finished_at is not None:
                    stored_conf: dict[str, object] = {}
                    if attempt.confirmation:
                        try:
                            stored_conf = json.loads(attempt.confirmation)
                        except ValueError:
                            stored_conf = {}
                    same_outcome = attempt.outcome == payload.outcome.value
                    same_evidence = (
                        (
                            payload.outcome == AutomationOutcome.REGISTERED
                            and payload.confirmation is not None
                            and stored_conf.get("externalCode") == payload.confirmation.externalCode
                            and stored_conf.get("portalExpedientCode")
                            == payload.confirmation.portalExpedientCode
                        )
                        if payload.outcome == AutomationOutcome.REGISTERED
                        else stored_conf.get("reasonCode") == payload.reasonCode
                    )
                    if same_outcome and same_evidence and is_latest:
                        return RpaJobResponse(
                            id=job.id,
                            status=AutomationJobStatus(job.status),
                            version=job.version,
                            externalCode=job.external_code,
                        )
                    record_audit_event(
                        session,
                        actor_kind=AuditActorKind.TECHNICAL,
                        service_principal=principal.principal_id,
                        action="RPA_RESULT_REJECTED",
                        outcome="CONFLICT",
                        expedient_id=expedient.id,
                        subject_id=attempt.id,
                        correlation_id=resolved_corr,
                        occurred_at=now_iso,
                        details={"reason": "CONTRADICTORY_OR_SUPERSEDED_ATTEMPT"},
                    )
                    deferred_error = ConflictError()
                # 2. Active attempt & lease expiry guard (expired lease strictly rejected -> 409)
                elif (
                    job.status != AutomationJobStatus.RUNNING.value
                    or job.active_attempt_id != attempt.id
                    or attempt.lease_until <= now_iso
                ):
                    record_audit_event(
                        session,
                        actor_kind=AuditActorKind.TECHNICAL,
                        service_principal=principal.principal_id,
                        action="RPA_STALE_RESULT_REJECTED",
                        outcome="CONFLICT",
                        expedient_id=expedient.id,
                        subject_id=attempt.id,
                        correlation_id=resolved_corr,
                        occurred_at=now_iso,
                        details={"reason": "LEASE_EXPIRED_OR_NOT_ACTIVE", "jobId": job.id},
                    )
                    deferred_error = ConflictError()
                elif payload.outcome == AutomationOutcome.REGISTERED:
                    assert payload.confirmation is not None
                    if payload.confirmation.portalExpedientCode != expedient.code:
                        record_audit_event(
                            session,
                            actor_kind=AuditActorKind.TECHNICAL,
                            service_principal=principal.principal_id,
                            action="RPA_RESULT_REJECTED",
                            outcome="VALIDATION_ERROR",
                            expedient_id=expedient.id,
                            subject_id=attempt.id,
                            correlation_id=resolved_corr,
                            occurred_at=now_iso,
                            details={"reason": "PORTAL_CODE_MISMATCH", "jobId": job.id},
                        )
                        deferred_error = ValidationDomainError(
                            message="portalExpedientCode no coincide con el expediente reclamado.",
                            field="confirmation.portalExpedientCode",
                            field_code="PORTAL_CODE_MISMATCH",
                        )
                    elif RpaRepository.exists_external_code(
                        session,
                        external_code=payload.confirmation.externalCode,
                        exclude_job_id=job.id,
                    ):
                        record_audit_event(
                            session,
                            actor_kind=AuditActorKind.TECHNICAL,
                            service_principal=principal.principal_id,
                            action="RPA_RESULT_REJECTED",
                            outcome="CONFLICT",
                            expedient_id=expedient.id,
                            subject_id=attempt.id,
                            correlation_id=resolved_corr,
                            occurred_at=now_iso,
                            details={"reason": "DUPLICATE_EXTERNAL_CODE", "jobId": job.id},
                        )
                        deferred_error = ConflictError()
                    else:
                        ext_code = payload.confirmation.externalCode
                        conf_payload = {
                            "portalExpedientCode": payload.confirmation.portalExpedientCode,
                            "externalCode": ext_code,
                            "confirmedAt": format_utc_iso(payload.confirmation.confirmedAt),
                            "evidenceRef": payload.confirmation.evidenceRef,
                        }
                        attempt.finished_at = now_iso
                        attempt.outcome = AutomationOutcome.REGISTERED.value
                        attempt.confirmation = json.dumps(
                            conf_payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        )

                        prev_job_ver = job.version
                        updated_job = RpaRepository.cas_update_job(
                            session,
                            job_id=job.id,
                            expected_version=prev_job_ver,
                            expected_status=AutomationJobStatus.RUNNING.value,
                            values={
                                "status": AutomationJobStatus.SUCCEEDED.value,
                                "active_attempt_id": None,
                                "external_code": ext_code,
                            },
                        )
                        if not updated_job:
                            raise ConflictError()
                        new_job_ver = prev_job_ver + 1

                        prev_exp_ver = expedient.version
                        bumped = ExpedientRepository.bump_version_cas(
                            session,
                            expedient_id=expedient.id,
                            expected_version=prev_exp_ver,
                            updated_at=now_iso,
                            extra_values={"state": PublicState.REGISTRADO.value},
                        )
                        if not bumped:
                            raise ConflictError()
                        new_exp_ver = prev_exp_ver + 1

                        ev_payload = {
                            "jobId": job.id,
                            "attemptId": attempt.id,
                            "externalCode": ext_code,
                            "actorKind": "TECHNICAL",
                            "fromState": PublicState.REGISTRO_EN_PROCESO.value,
                            "toState": PublicState.REGISTRADO.value,
                        }
                        wf_event = ExpedientRepository.add_workflow_event(
                            session,
                            WorkflowEvent(
                                id=str(uuid.uuid4()),
                                expedient_id=expedient.id,
                                revision_id=job.revision_id,
                                event_type=WorkflowEventType.RPA_REGISTERED.value,
                                schema_version=1,
                                aggregate_version=new_exp_ver,
                                correlation_id=resolved_corr,
                                payload=json.dumps(
                                    ev_payload,
                                    ensure_ascii=False,
                                    sort_keys=True,
                                    separators=(",", ":"),
                                ),
                                occurred_at=now_iso,
                            ),
                        )

                        # Atomically enqueue WF-03 notification + outbox in same commit (D07 / D16)
                        enqueue_notification_in_tx(
                            session,
                            event=wf_event,
                            expedient=expedient,
                            workflow=NotificationWorkflow.WF_03,
                            occurred_at=now_iso,
                        )
                        enqueued_wf03 = True

                        record_audit_event(
                            session,
                            actor_kind=AuditActorKind.TECHNICAL,
                            service_principal=principal.principal_id,
                            action="RPA_REGISTERED",
                            outcome="REGISTERED",
                            expedient_id=expedient.id,
                            subject_id=attempt.id,
                            correlation_id=resolved_corr,
                            occurred_at=now_iso,
                            details={
                                "jobId": job.id,
                                "externalCode": ext_code,
                                "evidenceRef": payload.confirmation.evidenceRef,
                            },
                        )
                        if self.metrics is not None and hasattr(self.metrics, "record_rpa_result"):
                            self.metrics.record_rpa_result(outcome="registered", mode=attempt.mode)

                        response = RpaJobResponse(
                            id=job.id,
                            status=AutomationJobStatus.SUCCEEDED,
                            version=new_job_ver,
                            externalCode=ext_code,
                        )
                else:
                    # FAILED or UNCERTAIN -> ERROR_RPA (preserves APROBADO in history per RN-017)
                    assert payload.reasonCode is not None
                    target_job_status = (
                        AutomationJobStatus.FAILED
                        if payload.outcome == AutomationOutcome.FAILED
                        else AutomationJobStatus.UNCERTAIN
                    )
                    ev_type = (
                        WorkflowEventType.RPA_FAILED
                        if payload.outcome == AutomationOutcome.FAILED
                        else WorkflowEventType.RPA_UNCERTAIN
                    )
                    attempt.finished_at = now_iso
                    attempt.outcome = payload.outcome.value
                    attempt.confirmation = json.dumps(
                        {"reasonCode": payload.reasonCode},
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    )

                    prev_job_ver = job.version
                    updated_job = RpaRepository.cas_update_job(
                        session,
                        job_id=job.id,
                        expected_version=prev_job_ver,
                        expected_status=AutomationJobStatus.RUNNING.value,
                        values={
                            "status": target_job_status.value,
                            "active_attempt_id": None,
                        },
                    )
                    if not updated_job:
                        raise ConflictError()
                    new_job_ver = prev_job_ver + 1

                    prev_exp_ver = expedient.version
                    bumped = ExpedientRepository.bump_version_cas(
                        session,
                        expedient_id=expedient.id,
                        expected_version=prev_exp_ver,
                        updated_at=now_iso,
                        extra_values={"state": PublicState.ERROR_RPA.value},
                    )
                    if not bumped:
                        raise ConflictError()
                    new_exp_ver = prev_exp_ver + 1

                    ev_payload = {
                        "jobId": job.id,
                        "attemptId": attempt.id,
                        "reasonCode": payload.reasonCode,
                        "actorKind": "TECHNICAL",
                        "fromState": PublicState.REGISTRO_EN_PROCESO.value,
                        "toState": PublicState.ERROR_RPA.value,
                    }
                    ExpedientRepository.add_workflow_event(
                        session,
                        WorkflowEvent(
                            id=str(uuid.uuid4()),
                            expedient_id=expedient.id,
                            revision_id=job.revision_id,
                            event_type=ev_type.value,
                            schema_version=1,
                            aggregate_version=new_exp_ver,
                            correlation_id=resolved_corr,
                            payload=json.dumps(
                                ev_payload,
                                ensure_ascii=False,
                                sort_keys=True,
                                separators=(",", ":"),
                            ),
                            occurred_at=now_iso,
                        ),
                    )

                    record_audit_event(
                        session,
                        actor_kind=AuditActorKind.TECHNICAL,
                        service_principal=principal.principal_id,
                        action=f"RPA_{payload.outcome.value}",
                        outcome=payload.outcome.value,
                        expedient_id=expedient.id,
                        subject_id=attempt.id,
                        correlation_id=resolved_corr,
                        occurred_at=now_iso,
                        details={"jobId": job.id, "reasonCode": payload.reasonCode},
                    )
                    if self.metrics is not None and hasattr(self.metrics, "record_rpa_result"):
                        self.metrics.record_rpa_result(
                            outcome=payload.outcome.value.lower(),
                            mode=attempt.mode,
                        )

                    response = RpaJobResponse(
                        id=job.id,
                        status=target_job_status,
                        version=new_job_ver,
                        externalCode=None,
                    )

        if deferred_error is not None:
            raise deferred_error
        assert response is not None
        if enqueued_wf03:
            self.outbox_dispatcher.notify()
        return response

    def retry_job(
        self,
        *,
        actor: AuthenticatedHuman,
        job_id: uuid.UUID,
        payload: RpaRetryRequest,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> tuple[RpaJobResponse, int, str]:
        """Admin-only re-queue of a FAILED/UNCERTAIN RPA job without duplicating the job row."""
        job_id_str = str(job_id)
        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _retry_op_key(job_id_str)
        request_hash = compute_request_hash(
            {
                "jobId": job_id_str,
                "expectedVersion": expected_version,
                "reason": payload.reason,
            }
        )
        resolved_corr = correlation_id or get_correlation_id()

        self.recover_expired_leases()
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            job = RpaRepository.get_job_by_id(session, job_id_str)
            if job is None:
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
                replayed = RpaJobResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            if (
                job.status
                not in {AutomationJobStatus.FAILED.value, AutomationJobStatus.UNCERTAIN.value}
                or job.active_attempt_id is not None
            ):
                raise ConflictError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=job.version,
            )

            expedient = ExpedientRepository.get_by_id(session, job.expedient_id)
            if expedient is None or expedient.state != PublicState.ERROR_RPA.value:
                raise ConflictError()

            next_mode = (
                AutomationMode.RECONCILE
                if (
                    job.status == AutomationJobStatus.UNCERTAIN.value
                    or RpaRepository.has_uncertain_attempt(session, job_id=job.id)
                )
                else AutomationMode.REGISTER
            )

            updated = RpaRepository.cas_update_job(
                session,
                job_id=job.id,
                expected_version=expected_version,
                expected_status=job.status,
                values={"status": AutomationJobStatus.PENDING.value},
            )
            if not updated:
                raise StaleVersionError()
            new_job_ver = expected_version + 1

            prev_exp_ver = expedient.version
            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=prev_exp_ver,
                updated_at=now_iso,
                extra_values={"state": PublicState.PENDIENTE_REGISTRO.value},
            )
            if not bumped:
                raise ConflictError()
            new_exp_ver = prev_exp_ver + 1

            ev_payload = {
                "jobId": job.id,
                "mode": next_mode.value,
                "reason": payload.reason,
                "actorKind": "HUMAN",
                "fromState": PublicState.ERROR_RPA.value,
                "toState": PublicState.PENDIENTE_REGISTRO.value,
            }
            ExpedientRepository.add_workflow_event(
                session,
                WorkflowEvent(
                    id=str(uuid.uuid4()),
                    expedient_id=expedient.id,
                    revision_id=job.revision_id,
                    event_type=WorkflowEventType.RPA_RETRY_REQUESTED.value,
                    schema_version=1,
                    aggregate_version=new_exp_ver,
                    correlation_id=resolved_corr,
                    payload=json.dumps(
                        ev_payload,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    occurred_at=now_iso,
                ),
            )

            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=actor.id,
                action="RPA_RETRY_REQUESTED",
                outcome="REQUEUED",
                expedient_id=expedient.id,
                subject_id=job.id,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
                details={
                    "previousStatus": job.status,
                    "nextMode": next_mode.value,
                    "reason": payload.reason,
                },
            )

            response = RpaJobResponse(
                id=job.id,
                status=AutomationJobStatus.PENDING,
                version=new_job_ver,
                externalCode=job.external_code,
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

        return response, 202, format_etag(response.version)

    def list_jobs(
        self,
        *,
        actor: AuthenticatedHuman,
        cursor: str | None,
        limit: int,
        status_filter: AutomationJobStatus | None,
        expedient_code: str | None,
    ) -> RpaJobPageResponse:
        """Admin-only E06 operational RPA board with signed keyset cursor."""
        self.recover_expired_leases()
        cleaned_code = expedient_code.strip() if expedient_code else None
        if expedient_code is not None and not cleaned_code:
            raise ValidationDomainError(field="expedientCode", field_code="BLANK_QUERY")

        scope = {
            "status": status_filter.value if status_filter else None,
            "expedientCode": cleaned_code.lower() if cleaned_code else None,
        }
        cursor_created_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_RPA_JOBS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_created_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            rows = RpaRepository.list_jobs_paged(
                session,
                status=status_filter.value if status_filter else None,
                expedient_code=cleaned_code,
                cursor_created_at=cursor_created_at,
                cursor_id=cursor_id,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            next_cursor: str | None = None
            if has_more and page_rows:
                last_job = page_rows[-1][0]
                next_cursor = self.cursor_codec.encode(
                    operation=_OP_LIST_RPA_JOBS,
                    actor_id=actor.id,
                    actor_role=actor.role.value,
                    scope=scope,
                    keyset=[last_job.created_at, last_job.id],
                )

            items: list[RpaJobListItemResponse] = []
            for job, exp in page_rows:
                latest_att = RpaRepository.get_latest_attempt(session, job_id=job.id)
                candidates = [job.created_at, exp.updated_at]
                if latest_att is not None:
                    candidates.append(latest_att.started_at)
                    if latest_att.finished_at:
                        candidates.append(latest_att.finished_at)
                items.append(
                    RpaJobListItemResponse(
                        id=job.id,
                        expedientCode=exp.code,
                        status=AutomationJobStatus(job.status),
                        version=job.version,
                        updatedAt=max(candidates),
                        attemptId=latest_att.id if latest_att else None,
                        attemptNo=latest_att.attempt_no if latest_att else None,
                        mode=AutomationMode(latest_att.mode) if latest_att else None,
                    )
                )

        return RpaJobPageResponse(items=items, nextCursor=next_cursor)
