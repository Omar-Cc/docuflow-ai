"""Administrative service: E07 Users, E08 Assignment, and E09 Audit log (IMP-027)."""

from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime

from sqlalchemy import and_, func, or_, select, update

from app.audit.service import record_audit_event
from app.core.config import Settings
from app.core.constants import AuditActorKind, HumanRole
from app.core.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    StaleVersionError,
    UnauthenticatedError,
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
from app.db.models import AuditLog, User
from app.db.session import DatabaseManager
from app.modules.admin.schemas import (
    AssignmentRequest,
    AssignmentResultResponse,
    AuditItemResponse,
    AuditPageResponse,
    UserAdminViewResponse,
    UserCreateRequest,
    UserPageResponse,
    UserUpdateRequest,
)
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.passwords import PasswordService
from app.modules.identity.policies import is_eligible_evaluator
from app.modules.identity.repository import UserRepository
from app.modules.identity.schemas import AuthenticatedHuman

_OP_LIST_USERS = "listUsers"
_OP_CREATE_USER = "POST:/api/v1/users"
_OP_LIST_AUDIT = "listAudit"
_LIKE_ESCAPE_CHAR = "\\"


def _escape_like(raw: str) -> str:
    return (
        raw.replace(_LIKE_ESCAPE_CHAR, _LIKE_ESCAPE_CHAR * 2)
        .replace("%", f"{_LIKE_ESCAPE_CHAR}%")
        .replace("_", f"{_LIKE_ESCAPE_CHAR}_")
    )


def _to_user_view(user: User) -> UserAdminViewResponse:
    return UserAdminViewResponse(
        id=user.id,
        login=user.login_normalized,
        displayName=user.display_name,
        email=user.email,
        role=HumanRole(user.role),
        isActive=bool(user.is_active),
        version=user.version,
        createdAt=user.created_at,
    )


class AdminService:
    """Handles admin-only user lifecycle (E07), expedient assignment (E08), and audit (E09)."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        password_service: PasswordService,
        cursor_codec: CursorCodec,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.password_service = password_service
        self.cursor_codec = cursor_codec

    def _hmac_password_for_fingerprint(self, raw_password: str) -> str:
        """Server-keyed HMAC over initialPassword for A05 fingerprint without storing secret."""
        key_bytes = (
            self.settings.jwt_secret_key.get_secret_value().encode("utf-8")
            if self.settings.jwt_secret_key is not None
            else b"docuflow-ephemeral-hmac-fallback"
        )
        return hmac.new(key_bytes, raw_password.encode("utf-8"), hashlib.sha256).hexdigest()

    def list_users(
        self,
        *,
        actor: AuthenticatedHuman,
        cursor: str | None,
        limit: int,
        role: HumanRole | None,
        is_active: bool | None,
        q: str | None,
    ) -> UserPageResponse:
        cleaned_q = q.strip() if q is not None else None
        if q is not None and not cleaned_q:
            raise ValidationDomainError(field="q", field_code="BLANK_QUERY")

        scope = {
            "role": role.value if role else None,
            "isActive": is_active,
            "q": cleaned_q.lower() if cleaned_q else None,
        }
        cursor_created_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_USERS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_created_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            stmt = select(User)
            if role is not None:
                stmt = stmt.where(User.role == role.value)
            if is_active is not None:
                stmt = stmt.where(User.is_active == (1 if is_active else 0))
            if cleaned_q is not None:
                esc = _escape_like(cleaned_q.lower())
                stmt = stmt.where(
                    or_(
                        func.lower(User.login_normalized).like(
                            f"%{esc}%", escape=_LIKE_ESCAPE_CHAR
                        ),
                        func.lower(User.display_name).like(f"%{esc}%", escape=_LIKE_ESCAPE_CHAR),
                    )
                )
            if cursor_created_at is not None and cursor_id is not None:
                stmt = stmt.where(
                    or_(
                        User.created_at < cursor_created_at,
                        and_(User.created_at == cursor_created_at, User.id < cursor_id),
                    )
                )
            stmt = stmt.order_by(User.created_at.desc(), User.id.desc()).limit(limit + 1)
            rows = list(session.scalars(stmt).all())

        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor: str | None = None
        if has_more and page_rows:
            last = page_rows[-1]
            next_cursor = self.cursor_codec.encode(
                operation=_OP_LIST_USERS,
                actor_id=actor.id,
                actor_role=actor.role.value,
                scope=scope,
                keyset=[last.created_at, last.id],
            )
        return UserPageResponse(
            items=[_to_user_view(u) for u in page_rows],
            nextCursor=next_cursor,
        )

    def create_user(
        self,
        *,
        actor: AuthenticatedHuman,
        payload: UserCreateRequest,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> tuple[UserAdminViewResponse, int, str]:
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        login_norm = payload.login.strip().lower()
        request_hash = compute_request_hash(
            {
                "login": login_norm,
                "displayName": payload.displayName,
                "email": payload.email,
                "role": payload.role.value,
                "passwordMac": self._hmac_password_for_fingerprint(payload.initialPassword),
            }
        )
        resolved_corr = correlation_id or get_correlation_id()

        # Hash Argon2id outside SQLite write transaction
        password_hash = self.password_service.hash_password(payload.initialPassword)
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            live_actor = session.get(User, actor.id)
            if live_actor is None or live_actor.is_active != 1:
                raise UnauthenticatedError()
            if live_actor.role != HumanRole.ADMINISTRADOR.value:
                raise ForbiddenError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CREATE_USER,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = UserAdminViewResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            existing = UserRepository.get_by_login(session, login_norm)
            if existing is not None:
                raise ConflictError()

            user_id = str(uuid.uuid4())
            created = User(
                id=user_id,
                login_normalized=login_norm,
                password_hash=password_hash,
                display_name=payload.displayName,
                email=payload.email,
                role=payload.role.value,
                is_active=1,
                version=1,
                created_at=now_iso,
            )
            session.add(created)
            session.flush()

            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=actor.id,
                action="USER_CREATED",
                outcome="SUCCESS",
                subject_id=user_id,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
                details={"role": payload.role.value, "isActive": True},
            )

            view = _to_user_view(created)
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=_OP_CREATE_USER,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=201,
                resource_id=user_id,
                response_payload=view.to_contract_dict(),
                now=now_dt,
            )

        return view, 201, format_etag(view.version)

    def update_user(
        self,
        *,
        actor: AuthenticatedHuman,
        user_id: uuid.UUID,
        payload: UserUpdateRequest,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> tuple[UserAdminViewResponse, int, str]:
        user_id_str = str(user_id)
        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = f"PATCH:/api/v1/users/{user_id_str}"
        explicit_fields = {k: getattr(payload, k) for k in sorted(payload.model_fields_set)}
        request_hash = compute_request_hash(
            {
                "userId": user_id_str,
                "expectedVersion": expected_version,
                "fields": {
                    k: (v.value if isinstance(v, HumanRole) else v)
                    for k, v in explicit_fields.items()
                },
            }
        )
        resolved_corr = correlation_id or get_correlation_id()
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            live_actor = session.get(User, actor.id)
            if live_actor is None or live_actor.is_active != 1:
                raise UnauthenticatedError()
            if live_actor.role != HumanRole.ADMINISTRADOR.value:
                raise ForbiddenError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = UserAdminViewResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            target = session.get(User, user_id_str)
            if target is None:
                raise NotFoundError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=target.version,
            )

            before = {
                "displayName": target.display_name,
                "role": target.role,
                "isActive": bool(target.is_active),
                "hasEmail": target.email is not None,
            }
            updates: dict[str, object] = {"version": expected_version + 1}
            if "displayName" in payload.model_fields_set and payload.displayName is not None:
                updates["display_name"] = payload.displayName
            if "email" in payload.model_fields_set:
                updates["email"] = payload.email
            if "role" in payload.model_fields_set and payload.role is not None:
                updates["role"] = payload.role.value
            if "isActive" in payload.model_fields_set and payload.isActive is not None:
                updates["is_active"] = 1 if payload.isActive else 0

            res = session.execute(
                update(User)
                .where(User.id == user_id_str, User.version == expected_version)
                .values(**updates)
            )
            session.flush()
            if int(res.rowcount or 0) != 1:
                raise StaleVersionError()

            session.refresh(target)
            after = {
                "displayName": target.display_name,
                "role": target.role,
                "isActive": bool(target.is_active),
                "hasEmail": target.email is not None,
            }

            record_audit_event(
                session,
                actor_kind=AuditActorKind.HUMAN,
                actor_user_id=actor.id,
                action="USER_UPDATED",
                outcome="SUCCESS",
                subject_id=target.id,
                correlation_id=resolved_corr,
                occurred_at=now_iso,
                details={"before": before, "after": after},
            )

            view = _to_user_view(target)
            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=200,
                resource_id=target.id,
                response_payload=view.to_contract_dict(),
                now=now_dt,
            )

        return view, 200, format_etag(view.version)

    def assign_expedient(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        payload: AssignmentRequest,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        correlation_id: str | None = None,
    ) -> tuple[AssignmentResultResponse, int, str]:
        """Assign or reassign an expedient to an eligible active evaluator/admin (E08 / D04)."""
        expedient_id_str = str(expedient_id)
        assignee_id_str = str(payload.assigneeId)
        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = f"PATCH:/api/v1/expedients/{expedient_id_str}/assignment"
        request_hash = compute_request_hash(
            {
                "expedientId": expedient_id_str,
                "expectedVersion": expected_version,
                "assigneeId": assignee_id_str,
                "reason": payload.reason,
            }
        )
        resolved_corr = correlation_id or get_correlation_id()
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            live_actor = session.get(User, actor.id)
            if live_actor is None or live_actor.is_active != 1:
                raise UnauthenticatedError()
            if live_actor.role != HumanRole.ADMINISTRADOR.value:
                raise ForbiddenError()

            replay = resolve_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                replayed = AssignmentResultResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.version)

            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)
            if expedient is None:
                raise NotFoundError()

            assert_matching_version(
                expected_version=expected_version,
                current_version=expedient.version,
            )

            target_user = session.get(User, assignee_id_str)
            if target_user is None or not is_eligible_evaluator(target_user):
                raise ValidationDomainError(
                    message="El usuario destino no es elegible para asignación (D04).",
                    field="assigneeId",
                    field_code="INELIGIBLE_ASSIGNEE",
                )

            if expedient.assignee_id == target_user.id:
                # Per OpenAPI E08: same assignee does not generate another reassignment
                response = AssignmentResultResponse(
                    id=expedient.id,
                    assigneeId=target_user.id,
                    version=expedient.version,
                    updatedAt=expedient.updated_at,
                )
            else:
                previous_assignee = expedient.assignee_id
                bumped = ExpedientRepository.bump_version_cas(
                    session,
                    expedient_id=expedient.id,
                    expected_version=expected_version,
                    updated_at=now_iso,
                    extra_values={"assignee_id": target_user.id},
                )
                if not bumped:
                    raise StaleVersionError()
                new_ver = expected_version + 1

                record_audit_event(
                    session,
                    actor_kind=AuditActorKind.HUMAN,
                    actor_user_id=actor.id,
                    action="ASSIGN_EXPEDIENT",
                    outcome="SUCCESS",
                    expedient_id=expedient.id,
                    subject_id=expedient.id,
                    correlation_id=resolved_corr,
                    occurred_at=now_iso,
                    details={
                        "previousAssigneeId": previous_assignee,
                        "newAssigneeId": target_user.id,
                        "reason": payload.reason,
                    },
                )
                response = AssignmentResultResponse(
                    id=expedient.id,
                    assigneeId=target_user.id,
                    version=new_ver,
                    updatedAt=now_iso,
                )

            record_idempotency(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                status_code=200,
                resource_id=expedient.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        return response, 200, format_etag(response.version)

    def list_audit(
        self,
        *,
        actor: AuthenticatedHuman,
        cursor: str | None,
        limit: int,
        correlation_id: uuid.UUID | None,
        action: str | None,
        from_dt: datetime | None,
        to_dt: datetime | None,
    ) -> AuditPageResponse:
        """Return redacted global administrative audit trail (E09)."""
        from_iso = format_utc_iso(from_dt) if from_dt is not None else None
        to_iso = format_utc_iso(to_dt) if to_dt is not None else None
        if from_iso is not None and to_iso is not None and from_iso >= to_iso:
            raise ValidationDomainError(
                message="El parámetro 'from' debe ser estrictamente menor que 'to'.",
                field="from",
                field_code="INVALID_TIME_RANGE",
            )

        corr_str = str(correlation_id) if correlation_id is not None else None
        cleaned_action = action.strip() if action is not None else None
        if action is not None and not cleaned_action:
            raise ValidationDomainError(field="action", field_code="BLANK_ACTION")

        scope = {
            "correlationId": corr_str,
            "action": cleaned_action,
            "from": from_iso,
            "to": to_iso,
        }
        cursor_occ: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_AUDIT,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_occ, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            stmt = select(AuditLog)
            if corr_str is not None:
                stmt = stmt.where(AuditLog.correlation_id == corr_str)
            if cleaned_action is not None:
                stmt = stmt.where(AuditLog.action == cleaned_action)
            if from_iso is not None:
                stmt = stmt.where(AuditLog.occurred_at >= from_iso)
            if to_iso is not None:
                stmt = stmt.where(AuditLog.occurred_at < to_iso)
            if cursor_occ is not None and cursor_id is not None:
                stmt = stmt.where(
                    or_(
                        AuditLog.occurred_at < cursor_occ,
                        and_(AuditLog.occurred_at == cursor_occ, AuditLog.id < cursor_id),
                    )
                )
            stmt = stmt.order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc()).limit(limit + 1)
            rows = list(session.scalars(stmt).all())

        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor: str | None = None
        if has_more and page_rows:
            last = page_rows[-1]
            next_cursor = self.cursor_codec.encode(
                operation=_OP_LIST_AUDIT,
                actor_id=actor.id,
                actor_role=actor.role.value,
                scope=scope,
                keyset=[last.occurred_at, last.id],
            )

        items = [
            AuditItemResponse(
                id=row.id,
                action=row.action,
                actorKind=AuditActorKind(row.actor_kind),
                actorUserId=row.actor_user_id,
                subjectId=row.subject_id,
                expedientId=row.expedient_id,
                outcome=row.outcome,
                correlationId=row.correlation_id,
                occurredAt=row.occurred_at,
            )
            for row in page_rows
        ]
        return AuditPageResponse(items=items, nextCursor=next_cursor)
