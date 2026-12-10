"""Deterministic initial evaluator assignment policy conforming to ADR D04 and A03.

Contractual guarantees:
- Evaluates the configured `procedure_type.default_evaluator_id` against live `users` state.
- Assigns ONLY when the configured user exists, is active (`is_active == 1`), and has an
  eligible review role (`EVALUADOR` or `ADMINISTRADOR`) via `is_eligible_evaluator()`.
- Leaves `assignee_id = None` (unassigned condition within the 11 public states; never invents
  a new state or performs implicit load balancing) when no active eligible evaluator is configured.
- Returns explicit structured traceability (`status`, `reason`, `configured_evaluator_id`) for
  RN-020 audit and `ExpedientCreated` event metadata.
"""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy.orm import Session

from app.db.models import ProcedureType
from app.modules.identity.policies import is_eligible_evaluator
from app.modules.identity.repository import UserRepository


@dataclass(frozen=True)
class InitialAssignmentResult:
    """Deterministic outcome of initial assignment at expedient creation."""

    assignee_id: str | None
    status: Literal["ASSIGNED", "UNASSIGNED"]
    reason: str
    configured_evaluator_id: str | None


def resolve_initial_assignment(
    session: Session,
    procedure_type: ProcedureType,
) -> InitialAssignmentResult:
    """Resolve the deterministic initial assignee for a newly created expedient (D04 / A03)."""
    configured_id = procedure_type.default_evaluator_id
    if not configured_id:
        return InitialAssignmentResult(
            assignee_id=None,
            status="UNASSIGNED",
            reason="NO_DEFAULT_EVALUATOR_CONFIGURED",
            configured_evaluator_id=None,
        )

    candidate = UserRepository.get_by_id(session, configured_id)
    if candidate is None:
        return InitialAssignmentResult(
            assignee_id=None,
            status="UNASSIGNED",
            reason="CONFIGURED_EVALUATOR_NOT_FOUND",
            configured_evaluator_id=configured_id,
        )

    if candidate.is_active != 1:
        return InitialAssignmentResult(
            assignee_id=None,
            status="UNASSIGNED",
            reason="CONFIGURED_EVALUATOR_INACTIVE",
            configured_evaluator_id=candidate.id,
        )

    if not is_eligible_evaluator(candidate):
        return InitialAssignmentResult(
            assignee_id=None,
            status="UNASSIGNED",
            reason="CONFIGURED_EVALUATOR_INELIGIBLE",
            configured_evaluator_id=candidate.id,
        )

    return InitialAssignmentResult(
        assignee_id=candidate.id,
        status="ASSIGNED",
        reason="ASSIGNED_DEFAULT_EVALUATOR",
        configured_evaluator_id=candidate.id,
    )
