"""Core Expedient domain service: drafts, assignment, queries, and history (IMP-010)."""

import json
import uuid
from typing import Any

from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AutomationJobStatus,
    HumanRole,
    ProcedureCode,
    PublicState,
    WorkflowEventType,
)
from app.core.errors import ForbiddenError, ValidationDomainError
from app.core.etag import format_etag
from app.core.idempotency import (
    compute_request_hash,
    parse_idempotency_key,
    record_idempotency,
    resolve_idempotency,
)
from app.core.logging import get_correlation_id, get_logger
from app.core.pagination import CursorCodec
from app.core.time import format_utc_iso, to_local_date, utc_now
from app.db.models import AutomationJob, Expedient, WorkflowEvent
from app.db.session import DatabaseManager
from app.modules.expedients.assignment import resolve_initial_assignment
from app.modules.expedients.audit import audit_expedient_created
from app.modules.expedients.repository import ExpedientRepository
from app.modules.expedients.schemas import (
    AssignmentQueueItemResponse,
    AssignmentQueuePageResponse,
    AssignmentStateFilter,
    CreateExpedientRequest,
    ExpedientPageResponse,
    ExpedientResponse,
    HistoryActorKind,
    HistoryItemResponse,
    HistoryPageResponse,
    RpaJobSummaryResponse,
)
from app.modules.identity.audit import audit_access_denied
from app.modules.identity.dependencies import authorize_expedient_or_raise
from app.modules.identity.policies import ExpedientAction, build_expedient_visibility_filter
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.procedures.repository import ProcedureRepository

logger = get_logger(__name__)

_OP_CREATE_EXPEDIENT = "POST:/api/v1/expedients"
_OP_LIST_EXPEDIENTS = "listExpedients"
_OP_GET_HISTORY = "getExpedientHistory"
_MAX_CODE_COLLISION_RETRIES = 8

_DEFAULT_EVENT_ACTOR_KIND: dict[str, HistoryActorKind] = {
    WorkflowEventType.EXPEDIENT_CREATED.value: HistoryActorKind.HUMAN,
    WorkflowEventType.EXPEDIENT_SUBMITTED.value: HistoryActorKind.HUMAN,
    WorkflowEventType.IA_PROCESSING_STARTED.value: HistoryActorKind.SYSTEM,
    WorkflowEventType.IA_PROCESSING_COMPLETED.value: HistoryActorKind.SYSTEM,
    WorkflowEventType.REVIEW_DECIDED.value: HistoryActorKind.HUMAN,
    WorkflowEventType.RPA_TASK_QUEUED.value: HistoryActorKind.SYSTEM,
    WorkflowEventType.RPA_CLAIMED.value: HistoryActorKind.TECHNICAL,
    WorkflowEventType.RPA_FAILED.value: HistoryActorKind.SYSTEM,
    WorkflowEventType.RPA_UNCERTAIN.value: HistoryActorKind.SYSTEM,
    WorkflowEventType.RPA_RETRY_REQUESTED.value: HistoryActorKind.HUMAN,
    WorkflowEventType.RPA_REGISTERED.value: HistoryActorKind.TECHNICAL,
}

_SOLICITANTE_HIDDEN_EVENTS: frozenset[str] = frozenset(
    {
        WorkflowEventType.RPA_TASK_QUEUED.value,
        WorkflowEventType.RPA_CLAIMED.value,
        WorkflowEventType.RPA_RETRY_REQUESTED.value,
    }
)


def _is_code_uniqueness_error(exc: IntegrityError) -> bool:
    detail = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return "expedients.code" in detail or "uq_expedients_code" in detail


def _is_sqlite_lock_error(exc: OperationalError) -> bool:
    detail = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return "locked" in detail or "busy" in detail


def _build_expedient_response(
    expedient: Expedient,
    *,
    revision_id: str | None,
    rpa_job: AutomationJob | None = None,
) -> ExpedientResponse:
    rpa_summary = (
        RpaJobSummaryResponse(
            id=rpa_job.id,
            status=AutomationJobStatus(rpa_job.status),
            version=rpa_job.version,
            externalCode=rpa_job.external_code,
        )
        if rpa_job is not None
        else None
    )
    return ExpedientResponse(
        id=expedient.id,
        code=expedient.code,
        procedureCode=ProcedureCode(expedient.procedure_code),
        state=PublicState(expedient.state),
        version=expedient.version,
        revisionId=revision_id,
        assigneeId=expedient.assignee_id,
        updatedAt=expedient.updated_at,
        rpaJob=rpa_summary,
    )


def _map_history_item(
    event: WorkflowEvent,
    *,
    actor_role: HumanRole,
) -> HistoryItemResponse | None:
    if actor_role == HumanRole.SOLICITANTE and event.event_type in _SOLICITANTE_HIDDEN_EVENTS:
        return None

    try:
        payload: dict[str, Any] = json.loads(event.payload)
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        payload = {}

    raw_actor_kind = payload.get("actorKind")
    if raw_actor_kind == "INTERNAL":
        actor_kind = HistoryActorKind.SYSTEM
    elif raw_actor_kind in {kind.value for kind in HistoryActorKind}:
        actor_kind = HistoryActorKind(raw_actor_kind)
    else:
        actor_kind = _DEFAULT_EVENT_ACTOR_KIND.get(event.event_type, HistoryActorKind.SYSTEM)

    raw_from = payload.get("fromState", payload.get("sourceState"))
    from_state = PublicState(raw_from) if isinstance(raw_from, str) else None

    raw_to = payload.get("toState", payload.get("state"))
    to_state = PublicState(raw_to) if isinstance(raw_to, str) else None

    visible_reason: str | None = None
    raw_reason = payload.get("reason")
    if isinstance(raw_reason, str) and raw_reason.strip():
        visible_reason = raw_reason.strip()[:2000]

    return HistoryItemResponse(
        at=event.occurred_at,
        actorKind=actor_kind,
        eventType=event.event_type,
        fromState=from_state,
        toState=to_state,
        revisionId=event.revision_id,
        reason=visible_reason,
    )


class ExpedientService:
    """Orchestrates expedient drafts, initial assignment, authorized queries, and history."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        cursor_codec: CursorCodec,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.cursor_codec = cursor_codec

    def create_expedient(
        self,
        *,
        actor: AuthenticatedHuman,
        payload: CreateExpedientRequest,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> tuple[ExpedientResponse, int, str]:
        """Create a BORRADOR expedient atomically with D04 assignment, A05 idempotency, RN-020."""
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        request_hash = compute_request_hash({"procedureCode": payload.procedureCode.value})
        resolved_corr = correlation_id or get_correlation_id()

        for attempt in range(_MAX_CODE_COLLISION_RETRIES):
            try:
                return self._create_expedient_once(
                    actor=actor,
                    payload=payload,
                    principal_key=principal_key,
                    idempotency_key=idempotency_key,
                    request_hash=request_hash,
                    correlation_id=resolved_corr,
                    code_offset=attempt,
                )
            except IntegrityError as exc:
                if _is_code_uniqueness_error(exc) and attempt < _MAX_CODE_COLLISION_RETRIES - 1:
                    continue
                raise
            except OperationalError as exc:
                if _is_sqlite_lock_error(exc) and attempt < _MAX_CODE_COLLISION_RETRIES - 1:
                    continue
                raise

        raise RuntimeError("No se pudo generar un código único de expediente tras reintentos.")

    def _create_expedient_once(
        self,
        *,
        actor: AuthenticatedHuman,
        payload: CreateExpedientRequest,
        principal_key: str,
        idempotency_key: str,
        request_hash: str,
        correlation_id: str,
        code_offset: int,
    ) -> tuple[ExpedientResponse, int, str]:
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)
        local_year = to_local_date(now_dt, self.settings.app_timezone).year

        with self.db_manager.transaction_scope() as session:
            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CREATE_EXPEDIENT,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                # Re-verify resource ownership before serving replay (A05 / data-model.md).
                if replay.resource_id is not None:
                    owned = ExpedientRepository.get_by_id(session, replay.resource_id)
                    if owned is None or owned.owner_id != actor.id:
                        raise ForbiddenError()
                replayed = ExpedientResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            procedure_type = ProcedureRepository.get_by_code(session, payload.procedureCode.value)
            if procedure_type is None or procedure_type.active != 1:
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="procedureCode",
                    field_code="PROCEDURE_NOT_ACTIVE",
                )

            assignment = resolve_initial_assignment(session, procedure_type)
            public_code = ExpedientRepository.generate_next_public_code(
                session,
                year=local_year,
                offset=code_offset,
            )
            expedient_id = str(uuid.uuid4())
            expedient = Expedient(
                id=expedient_id,
                code=public_code,
                procedure_code=procedure_type.code,
                owner_id=actor.id,
                assignee_id=assignment.assignee_id,
                state=PublicState.BORRADOR.value,
                version=1,
                current_revision_no=None,
                effective_input_seq=0,
                created_at=now_iso,
                updated_at=now_iso,
            )
            ExpedientRepository.create(session, expedient)

            event_payload = {
                "procedureCode": expedient.procedure_code,
                "state": PublicState.BORRADOR.value,
                "actorKind": HistoryActorKind.HUMAN.value,
                "fromState": None,
                "toState": PublicState.BORRADOR.value,
                "assignmentStatus": assignment.status,
                "assigneeId": expedient.assignee_id,
            }
            ExpedientRepository.add_workflow_event(
                session,
                WorkflowEvent(
                    id=str(uuid.uuid4()),
                    expedient_id=expedient.id,
                    revision_id=None,
                    event_type=WorkflowEventType.EXPEDIENT_CREATED.value,
                    schema_version=1,
                    aggregate_version=1,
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

            audit_expedient_created(
                session,
                actor_user_id=actor.id,
                expedient=expedient,
                assignment=assignment,
                correlation_id=correlation_id,
                occurred_at=now_iso,
            )

            response = _build_expedient_response(expedient, revision_id=None, rpa_job=None)
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CREATE_EXPEDIENT,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=201,
                resource_id=expedient.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        logger.info(
            "Expedient draft created",
            extra={
                "event": "expedient_created",
                "expedient_id": response.id,
                "procedure_code": response.procedureCode.value,
                "assignment_status": assignment.status,
            },
        )
        return response, 201, format_etag(response.version)

    def list_expedients(
        self,
        *,
        actor: AuthenticatedHuman,
        cursor: str | None,
        limit: int,
        procedure_code: ProcedureCode | None,
        state: PublicState | None,
        q: str | None,
        assignment_state: AssignmentStateFilter | None,
        request_path: str,
    ) -> dict[str, Any]:
        """List authorized expedients or admin-only minimal UNASSIGNED queue with keyset cursor."""
        unassigned_only = assignment_state == AssignmentStateFilter.UNASSIGNED
        if unassigned_only and actor.role != HumanRole.ADMINISTRADOR:
            with self.db_manager.transaction_scope() as session:
                audit_access_denied(
                    session,
                    actor_user_id=actor.id,
                    actor_role=actor.role,
                    reason="ASSIGNMENT_QUEUE_ADMIN_ONLY",
                    http_status=403,
                    request_path=request_path,
                    resource_type="expedient_queue",
                )
            raise ForbiddenError()

        normalized_q: str | None = None
        if q is not None:
            normalized_q = q.strip()
            if not normalized_q:
                raise ValidationDomainError(field="q", field_code="BLANK_QUERY")

        visibility_filter = build_expedient_visibility_filter(
            actor,
            unassigned_only=unassigned_only,
        )
        scope = {
            "assignmentState": assignment_state.value if assignment_state else None,
            "procedureCode": procedure_code.value if procedure_code else None,
            "state": state.value if state else None,
            "q": normalized_q.lower() if normalized_q else None,
        }

        cursor_updated_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_EXPEDIENTS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_updated_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            rows = ExpedientRepository.list_authorized(
                session,
                visibility_filter=visibility_filter,
                procedure_code=procedure_code.value if procedure_code else None,
                state=state.value if state else None,
                q=normalized_q,
                cursor_updated_at=cursor_updated_at,
                cursor_id=cursor_id,
                limit=limit,
            )

            has_more = len(rows) > limit
            page_rows = rows[:limit]
            next_cursor: str | None = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = self.cursor_codec.encode(
                    operation=_OP_LIST_EXPEDIENTS,
                    actor_id=actor.id,
                    actor_role=actor.role.value,
                    scope=scope,
                    keyset=[last.updated_at, last.id],
                )

            if unassigned_only:
                queue_page = AssignmentQueuePageResponse(
                    items=[
                        AssignmentQueueItemResponse(
                            id=item.id,
                            code=item.code,
                            procedureCode=ProcedureCode(item.procedure_code),
                            state=PublicState(item.state),
                            version=item.version,
                            updatedAt=item.updated_at,
                        )
                        for item in page_rows
                    ],
                    nextCursor=next_cursor,
                )
                return queue_page.to_contract_dict()

            revision_ids = ExpedientRepository.get_current_revision_ids(session, page_rows)
            rpa_jobs: dict[str, AutomationJob] = {}
            if actor.role == HumanRole.ADMINISTRADOR:
                rpa_jobs = ExpedientRepository.get_automation_jobs(
                    session,
                    [item.id for item in page_rows],
                )

        ordinary_page = ExpedientPageResponse(
            items=[
                _build_expedient_response(
                    item,
                    revision_id=revision_ids.get(item.id),
                    rpa_job=rpa_jobs.get(item.id),
                )
                for item in page_rows
            ],
            nextCursor=next_cursor,
        )
        return ordinary_page.to_contract_dict()

    def get_expedient(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        request_path: str,
    ) -> tuple[ExpedientResponse, str]:
        """Return authorized expedient detail and strong ETag (404 uniform when out of scope)."""
        expedient_id_str = str(expedient_id)
        with self.db_manager.read_session() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)
            revision_id: str | None = None
            rpa_job: AutomationJob | None = None
            if expedient is not None:
                revision_id = ExpedientRepository.get_current_revision_ids(
                    session,
                    [expedient],
                ).get(expedient.id)
                if actor.role == HumanRole.ADMINISTRADOR:
                    rpa_job = ExpedientRepository.get_automation_jobs(
                        session,
                        [expedient.id],
                    ).get(expedient.id)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.VIEW_DETAIL,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )
        assert expedient is not None
        response = _build_expedient_response(
            expedient,
            revision_id=revision_id,
            rpa_job=rpa_job,
        )
        return response, format_etag(expedient.version)

    def get_expedient_history(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        cursor: str | None,
        limit: int,
        request_path: str,
    ) -> HistoryPageResponse:
        """Return authorized, role-filtered, cursor-paginated workflow history for an expedient."""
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

        scope = {"expedientId": expedient.id}
        cursor_version: int | None = None
        cursor_occurred_at: str | None = None
        cursor_event_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_GET_HISTORY,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if (
                len(keyset) != 3
                or not isinstance(keyset[0], int)
                or isinstance(keyset[0], bool)
                or not isinstance(keyset[1], str)
                or not isinstance(keyset[2], str)
            ):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_version, cursor_occurred_at, cursor_event_id = (
                keyset[0],
                keyset[1],
                keyset[2],
            )

        items: list[HistoryItemResponse] = []
        next_cursor: str | None = None

        with self.db_manager.read_session() as session:
            events = self._fetch_filtered_history_window(
                session,
                expedient_id=expedient.id,
                actor_role=actor.role,
                cursor_version=cursor_version,
                cursor_occurred_at=cursor_occurred_at,
                cursor_event_id=cursor_event_id,
                limit=limit,
            )

        has_more = len(events) > limit
        page_pairs = events[:limit]
        items = [mapped for _, mapped in page_pairs]
        if has_more and page_pairs:
            last_event = page_pairs[-1][0]
            next_cursor = self.cursor_codec.encode(
                operation=_OP_GET_HISTORY,
                actor_id=actor.id,
                actor_role=actor.role.value,
                scope=scope,
                keyset=[
                    last_event.aggregate_version,
                    last_event.occurred_at,
                    last_event.id,
                ],
            )

        return HistoryPageResponse(items=items, nextCursor=next_cursor)

    @staticmethod
    def _fetch_filtered_history_window(
        session: Session,
        *,
        expedient_id: str,
        actor_role: HumanRole,
        cursor_version: int | None,
        cursor_occurred_at: str | None,
        cursor_event_id: str | None,
        limit: int,
    ) -> list[tuple[WorkflowEvent, HistoryItemResponse]]:
        collected: list[tuple[WorkflowEvent, HistoryItemResponse]] = []
        cur_ver = cursor_version
        cur_occ = cursor_occurred_at
        cur_id = cursor_event_id

        while len(collected) <= limit:
            batch = ExpedientRepository.list_history_events(
                session,
                expedient_id=expedient_id,
                cursor_version=cur_ver,
                cursor_occurred_at=cur_occ,
                cursor_event_id=cur_id,
                limit=limit,
            )
            if not batch:
                break
            for event in batch:
                mapped = _map_history_item(event, actor_role=actor_role)
                if mapped is not None:
                    collected.append((event, mapped))
                    if len(collected) > limit:
                        break
            if len(batch) <= limit:
                break
            last_raw = batch[-1]
            cur_ver = last_raw.aggregate_version
            cur_occ = last_raw.occurred_at
            cur_id = last_raw.id

        return collected
