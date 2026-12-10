"""Dashboard summary aggregation service scoped strictly by role (IMP-028)."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.constants import HumanRole, ProcedureCode, PublicState
from app.db.models import Expedient
from app.db.session import DatabaseManager
from app.modules.dashboard.schemas import DashboardSummaryResponse
from app.modules.identity.schemas import AuthenticatedHuman

_PENDING_STATES: frozenset[str] = frozenset(
    {
        PublicState.BORRADOR.value,
        PublicState.PRESENTADO.value,
        PublicState.EN_PROCESAMIENTO_IA.value,
        PublicState.EN_EVALUACION.value,
        PublicState.APROBADO.value,
        PublicState.PENDIENTE_REGISTRO.value,
        PublicState.REGISTRO_EN_PROCESO.value,
        PublicState.ERROR_RPA.value,
    }
)


class DashboardService:
    """Computes live SQLite dashboard aggregations for ADMINISTRADOR (GLOBAL) & EVALUADOR."""

    def __init__(self, *, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def get_summary(
        self,
        *,
        actor: AuthenticatedHuman,
        procedure_code: ProcedureCode | None = None,
    ) -> DashboardSummaryResponse:
        is_global = actor.role == HumanRole.ADMINISTRADOR
        scope = "GLOBAL" if is_global else "ASSIGNED"

        with self.db_manager.read_session() as session:
            stmt = select(Expedient.state, func.count(Expedient.id)).group_by(Expedient.state)
            if not is_global:
                stmt = stmt.where(Expedient.assignee_id == actor.id)
            if procedure_code is not None:
                stmt = stmt.where(Expedient.procedure_code == procedure_code.value)

            counts = {row[0]: int(row[1]) for row in session.execute(stmt).all()}

        total = sum(counts.values())
        registered = counts.get(PublicState.REGISTRADO.value, 0)
        observed = counts.get(PublicState.OBSERVADO.value, 0)
        pending = sum(counts.get(st, 0) for st in _PENDING_STATES)

        return DashboardSummaryResponse(
            total=total,
            registered=registered,
            observed=observed,
            pending=pending,
            scope=scope,  # type: ignore[arg-type]
        )
