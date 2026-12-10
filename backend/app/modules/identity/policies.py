"""Reusable RBAC, ownership, and assignment policies bound to authorization-matrix.md & D04.

Design guarantees:
- Deny by default; zero implicit permissions by convenience.
- Role lacking capability -> HTTP 403 FORBIDDEN.
- Resource missing or outside actor's ownership/assignment scope -> HTTP 404 NOT_FOUND
  (uniform non-disclosure per RN-003 and authorization-matrix.md).
- ADMINISTRADOR retains administrative actions (assign/reassign, /process, RPA retry/board,
  user management, unassigned queue) WITHOUT gaining implicit detail/content access to
  expedients they neither own nor are assigned to evaluate.
"""

from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from sqlalchemy import ColumnElement, or_

from app.core.constants import HumanRole
from app.core.errors import ForbiddenError
from app.db.models import Expedient, User
from app.modules.identity.schemas import AuthenticatedHuman

# Coarse-grained role capability sets strictly matching docs/domain/authorization-matrix.md
ALL_HUMAN_ROLES: frozenset[HumanRole] = frozenset(
    {HumanRole.SOLICITANTE, HumanRole.EVALUADOR, HumanRole.ADMINISTRADOR}
)
EXPEDIENT_CREATE_ROLES: frozenset[HumanRole] = frozenset({HumanRole.SOLICITANTE})
EXPEDIENT_SUBMIT_ROLES: frozenset[HumanRole] = frozenset({HumanRole.SOLICITANTE})
EXPEDIENT_REVIEW_ROLES: frozenset[HumanRole] = frozenset(
    {HumanRole.EVALUADOR, HumanRole.ADMINISTRADOR}
)
ADMIN_ONLY_ROLES: frozenset[HumanRole] = frozenset({HumanRole.ADMINISTRADOR})
DASHBOARD_ROLES: frozenset[HumanRole] = frozenset({HumanRole.EVALUADOR, HumanRole.ADMINISTRADOR})


class ExpedientAction(StrEnum):
    """Canonical resource-level actions evaluated against authorization-matrix.md."""

    VIEW_DETAIL = "VIEW_DETAIL"
    MUTATE_AS_OWNER = "MUTATE_AS_OWNER"
    REVIEW_OR_DECIDE = "REVIEW_OR_DECIDE"
    ASSIGN_OR_REASSIGN = "ASSIGN_OR_REASSIGN"
    TRIGGER_AI_PROCESS = "TRIGGER_AI_PROCESS"
    MANAGE_RPA = "MANAGE_RPA"


class ExpedientAccessTarget(Protocol):
    """Structural protocol satisfied by ORM `Expedient` and isolated synthetic fixtures."""

    id: str
    owner_id: str
    assignee_id: str | None


class DocumentAccessTarget(Protocol):
    """Structural protocol satisfied by ORM `Document` and isolated synthetic fixtures."""

    id: str
    expedient_id: str


@dataclass(frozen=True)
class AuthorizationDecision:
    """Explicit authorization outcome separating 403 (role forbidden) vs 404 (non-disclosure)."""

    allowed: bool
    http_status: int | None = None
    reason: str = "ALLOWED"


def require_roles(
    actor: AuthenticatedHuman,
    allowed_roles: Collection[HumanRole],
) -> AuthorizationDecision:
    """Verify that the actor's live database role is within `allowed_roles`."""
    if not actor.is_active:
        return AuthorizationDecision(allowed=False, http_status=401, reason="USER_INACTIVE")
    if actor.role not in allowed_roles:
        return AuthorizationDecision(allowed=False, http_status=403, reason="ROLE_FORBIDDEN")
    return AuthorizationDecision(allowed=True)


def authorize_expedient_access(
    actor: AuthenticatedHuman,
    resource: ExpedientAccessTarget | None,
    action: ExpedientAction,
) -> AuthorizationDecision:
    """Evaluate object-level access for an expedient under RBAC, RN-003, and D04."""
    if not actor.is_active:
        return AuthorizationDecision(allowed=False, http_status=401, reason="USER_INACTIVE")

    if action == ExpedientAction.VIEW_DETAIL:
        if actor.role not in ALL_HUMAN_ROLES:
            return AuthorizationDecision(allowed=False, http_status=403, reason="ROLE_FORBIDDEN")
        if resource is None:
            return AuthorizationDecision(allowed=False, http_status=404, reason="NOT_FOUND")
        if actor.role == HumanRole.SOLICITANTE:
            if resource.owner_id == actor.id:
                return AuthorizationDecision(allowed=True)
            return AuthorizationDecision(
                allowed=False,
                http_status=404,
                reason="OUT_OF_OWNER_SCOPE",
            )
        if actor.role == HumanRole.EVALUADOR:
            if resource.assignee_id == actor.id:
                return AuthorizationDecision(allowed=True)
            return AuthorizationDecision(
                allowed=False,
                http_status=404,
                reason="OUT_OF_ASSIGNEE_SCOPE",
            )
        if actor.role == HumanRole.ADMINISTRADOR:
            # Per authorization-matrix.md: admin views detail ONLY when own or assigned;
            # assignment management queue is strictly separate from full detail/content.
            if resource.owner_id == actor.id or resource.assignee_id == actor.id:
                return AuthorizationDecision(allowed=True)
            return AuthorizationDecision(
                allowed=False,
                http_status=404,
                reason="OUT_OF_ADMIN_RESOURCE_SCOPE",
            )

    if action == ExpedientAction.MUTATE_AS_OWNER:
        if actor.role not in EXPEDIENT_SUBMIT_ROLES:
            return AuthorizationDecision(allowed=False, http_status=403, reason="ROLE_FORBIDDEN")
        if resource is None or resource.owner_id != actor.id:
            return AuthorizationDecision(
                allowed=False,
                http_status=404,
                reason="OUT_OF_OWNER_SCOPE",
            )
        return AuthorizationDecision(allowed=True)

    if action == ExpedientAction.REVIEW_OR_DECIDE:
        if actor.role not in EXPEDIENT_REVIEW_ROLES:
            return AuthorizationDecision(allowed=False, http_status=403, reason="ROLE_FORBIDDEN")
        if resource is None or resource.assignee_id != actor.id:
            return AuthorizationDecision(
                allowed=False,
                http_status=404,
                reason="OUT_OF_ASSIGNEE_SCOPE",
            )
        return AuthorizationDecision(allowed=True)

    if action in {
        ExpedientAction.ASSIGN_OR_REASSIGN,
        ExpedientAction.TRIGGER_AI_PROCESS,
        ExpedientAction.MANAGE_RPA,
    }:
        if actor.role not in ADMIN_ONLY_ROLES:
            return AuthorizationDecision(allowed=False, http_status=403, reason="ROLE_FORBIDDEN")
        if resource is None:
            return AuthorizationDecision(allowed=False, http_status=404, reason="NOT_FOUND")
        return AuthorizationDecision(allowed=True)

    return AuthorizationDecision(allowed=False, http_status=403, reason="ACTION_DENIED_BY_DEFAULT")


def authorize_document_access(
    actor: AuthenticatedHuman,
    expedient: ExpedientAccessTarget | None,
    document: DocumentAccessTarget | None,
) -> AuthorizationDecision:
    """Evaluate object-level access to a document version (ready for IMP-011)."""
    expedient_decision = authorize_expedient_access(
        actor,
        expedient,
        ExpedientAction.VIEW_DETAIL,
    )
    if not expedient_decision.allowed:
        return expedient_decision
    if document is None or expedient is None or document.expedient_id != expedient.id:
        return AuthorizationDecision(
            allowed=False,
            http_status=404,
            reason="DOCUMENT_NOT_FOUND_OR_MISMATCH",
        )
    return AuthorizationDecision(allowed=True)


def build_expedient_visibility_filter(
    actor: AuthenticatedHuman,
    *,
    unassigned_only: bool = False,
) -> ColumnElement[bool]:
    """Return SQLAlchemy WHERE predicate scoping `Expedient` queries before filtering (IMP-010)."""
    if unassigned_only:
        if actor.role != HumanRole.ADMINISTRADOR:
            raise ForbiddenError()
        return Expedient.assignee_id.is_(None)

    if actor.role == HumanRole.SOLICITANTE:
        return Expedient.owner_id == actor.id
    if actor.role == HumanRole.EVALUADOR:
        return Expedient.assignee_id == actor.id
    if actor.role == HumanRole.ADMINISTRADOR:
        return or_(Expedient.owner_id == actor.id, Expedient.assignee_id == actor.id)
    raise ForbiddenError()


def is_eligible_evaluator(user: User | AuthenticatedHuman) -> bool:
    """Return True if the user is active and eligible for expedient assignment (ADR D04)."""
    if isinstance(user, AuthenticatedHuman):
        return user.is_active and user.role in EXPEDIENT_REVIEW_ROLES
    return user.is_active == 1 and user.role in {role.value for role in EXPEDIENT_REVIEW_ROLES}
