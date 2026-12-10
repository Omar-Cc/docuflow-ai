"""Idempotent initialization of the frozen DF-01 / DF-02 procedure catalog (2 types, 5 slots).

Guarantees:
- Never duplicates or corrupts existing `procedure_types` or `procedure_requirements`.
- Preserves existing `name`, `active`, and `default_evaluator_id` on repeated runs unless
  `bind_missing_evaluator=True` is explicitly requested to populate NULL evaluators.
- Validates any explicit `default_evaluator_id` with `is_eligible_evaluator()` (ADR D04).
- Records RN-020 audit trail when rows are created.
"""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.config import load_settings
from app.core.constants import AuditActorKind, HumanRole
from app.core.logging import get_logger
from app.db.models import ProcedureRequirement, ProcedureType, User
from app.db.session import DatabaseManager
from app.modules.identity.policies import is_eligible_evaluator
from app.modules.identity.repository import UserRepository
from app.modules.procedures.catalog import CANONICAL_PROCEDURES
from app.modules.procedures.repository import ProcedureRepository

logger = get_logger(__name__)

CATALOG_SEED_PRINCIPAL = "docuflow-catalog-seed"


@dataclass(frozen=True)
class ProcedureSeedOutcome:
    """Sanitized status for one catalog procedure type."""

    code: str
    status: str  # "created" | "skipped" | "evaluator_bound"
    default_evaluator_id: str | None
    requirements_created: int
    requirements_skipped: int


@dataclass(frozen=True)
class CatalogSeedReport:
    """Sanitized summary returned after idempotent catalog seeding."""

    procedures: tuple[ProcedureSeedOutcome, ...]

    @property
    def procedures_created(self) -> int:
        return sum(1 for item in self.procedures if item.status == "created")

    @property
    def procedures_skipped(self) -> int:
        return sum(1 for item in self.procedures if item.status == "skipped")

    @property
    def requirements_created(self) -> int:
        return sum(item.requirements_created for item in self.procedures)

    @property
    def requirements_skipped(self) -> int:
        return sum(item.requirements_skipped for item in self.procedures)

    def to_sanitized_dict(self) -> dict[str, object]:
        return {
            "proceduresCreated": self.procedures_created,
            "proceduresSkipped": self.procedures_skipped,
            "requirementsCreated": self.requirements_created,
            "requirementsSkipped": self.requirements_skipped,
            "procedures": [
                {
                    "code": item.code,
                    "status": item.status,
                    "defaultEvaluatorId": item.default_evaluator_id,
                    "requirementsCreated": item.requirements_created,
                    "requirementsSkipped": item.requirements_skipped,
                }
                for item in self.procedures
            ],
        }


def _resolve_seed_evaluator_id(
    session: Session,
    *,
    default_evaluator_id: str | None,
    auto_select_default_evaluator: bool,
) -> str | None:
    if default_evaluator_id is not None:
        cleaned = default_evaluator_id.strip()
        user = UserRepository.get_by_id(session, cleaned)
        if user is None or not is_eligible_evaluator(user):
            raise ValueError(
                f"El evaluador por defecto '{cleaned}' no existe, está inactivo o no es elegible."
            )
        return user.id

    if not auto_select_default_evaluator:
        return None

    # Deterministic selection of the first active EVALUADOR (D04/A03), never implicitly
    # picking SOLICITANTE or inactive accounts.
    stmt = (
        select(User)
        .where(
            User.role == HumanRole.EVALUADOR.value,
            User.is_active == 1,
        )
        .order_by(User.created_at.asc(), User.id.asc())
    )
    candidate = session.scalars(stmt).first()
    if candidate is not None and is_eligible_evaluator(candidate):
        return candidate.id
    return None


def ensure_procedure_catalog(
    session: Session,
    *,
    default_evaluator_id: str | None = None,
    auto_select_default_evaluator: bool = False,
    bind_missing_evaluator: bool = False,
) -> CatalogSeedReport:
    """Idempotently ensure DF-01, DF-02, and all 5 required document slots exist."""
    resolved_evaluator = _resolve_seed_evaluator_id(
        session,
        default_evaluator_id=default_evaluator_id,
        auto_select_default_evaluator=auto_select_default_evaluator,
    )

    outcomes: list[ProcedureSeedOutcome] = []
    any_created = False

    for spec in CANONICAL_PROCEDURES:
        existing_proc = ProcedureRepository.get_by_code(session, spec.code.value)
        if existing_proc is None:
            created_proc = ProcedureType(
                code=spec.code.value,
                name=spec.name,
                active=1,
                default_evaluator_id=resolved_evaluator,
            )
            session.add(created_proc)
            session.flush()
            proc_status = "created"
            current_evaluator = created_proc.default_evaluator_id
            any_created = True
        else:
            proc_status = "skipped"
            if (
                bind_missing_evaluator
                and existing_proc.default_evaluator_id is None
                and resolved_evaluator is not None
            ):
                existing_proc.default_evaluator_id = resolved_evaluator
                session.flush()
                proc_status = "evaluator_bound"
                any_created = True
            current_evaluator = existing_proc.default_evaluator_id

        req_created = 0
        req_skipped = 0
        for doc_type in spec.required_documents:
            existing_req = ProcedureRepository.get_requirement(
                session,
                spec.code.value,
                doc_type.value,
            )
            if existing_req is None:
                session.add(
                    ProcedureRequirement(
                        procedure_code=spec.code.value,
                        doc_type=doc_type.value,
                        required=1,
                    )
                )
                req_created += 1
                any_created = True
            else:
                req_skipped += 1

        session.flush()
        outcomes.append(
            ProcedureSeedOutcome(
                code=spec.code.value,
                status=proc_status,
                default_evaluator_id=current_evaluator,
                requirements_created=req_created,
                requirements_skipped=req_skipped,
            )
        )

    report = CatalogSeedReport(procedures=tuple(outcomes))
    if any_created:
        record_audit_event(
            session,
            actor_kind=AuditActorKind.INTERNAL,
            service_principal=CATALOG_SEED_PRINCIPAL,
            action="PROCEDURE_CATALOG_SEEDED",
            outcome="SUCCEEDED",
            details=report.to_sanitized_dict(),
        )
    return report


def seed_procedure_catalog(
    db_manager: DatabaseManager,
    *,
    default_evaluator_id: str | None = None,
    auto_select_default_evaluator: bool = False,
    bind_missing_evaluator: bool = False,
) -> CatalogSeedReport:
    """Transactionally and idempotently seed DF-01/DF-02 and their 5 document slots."""
    with db_manager.transaction_scope() as session:
        report = ensure_procedure_catalog(
            session,
            default_evaluator_id=default_evaluator_id,
            auto_select_default_evaluator=auto_select_default_evaluator,
            bind_missing_evaluator=bind_missing_evaluator,
        )

    logger.info(
        "Procedure catalog seed completed",
        extra={
            "event": "procedure_catalog_seed_completed",
            "procedures_created": report.procedures_created,
            "procedures_skipped": report.procedures_skipped,
            "requirements_created": report.requirements_created,
            "requirements_skipped": report.requirements_skipped,
        },
    )
    return report


def seed_catalog_if_migrated(db_manager: DatabaseManager) -> CatalogSeedReport | None:
    """Safely seed the procedure catalog during startup only when tables exist."""
    inspector = inspect(db_manager.engine)
    if not (
        inspector.has_table("procedure_types") and inspector.has_table("procedure_requirements")
    ):
        return None
    return seed_procedure_catalog(
        db_manager,
        auto_select_default_evaluator=True,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint: `uv run python -m app.modules.procedures.seed`."""
    parser = argparse.ArgumentParser(
        description=(
            "Inicializa de forma idempotente el catálogo congelado de trámites "
            "DF-01 y DF-02 con sus 5 requisitos documentales."
        )
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=None,
        help="Ruta opcional a la base SQLite ya migrada (por defecto DATABASE_PATH).",
    )
    parser.add_argument(
        "--default-evaluator-id",
        type=str,
        default=None,
        help="UUID de evaluador activo elegible a configurar como evaluador por defecto.",
    )
    parser.add_argument(
        "--no-auto-evaluator",
        action="store_true",
        help="No asignar evaluador automáticamente si no se indica --default-evaluator-id.",
    )
    parser.add_argument(
        "--bind-missing-evaluator",
        action="store_true",
        help="Asociar evaluador por defecto si el trámite existe sin evaluador configurado.",
    )
    args = parser.parse_args(argv)

    db_path = args.db_path or load_settings().database_path
    db_manager = DatabaseManager(db_path)
    try:
        report = seed_procedure_catalog(
            db_manager,
            default_evaluator_id=args.default_evaluator_id,
            auto_select_default_evaluator=not args.no_auto_evaluator,
            bind_missing_evaluator=args.bind_missing_evaluator,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    finally:
        db_manager.dispose()

    print(json.dumps(report.to_sanitized_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
