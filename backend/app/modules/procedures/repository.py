"""SQLAlchemy repository for frozen `procedure_types` and `procedure_requirements` tables."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import DocumentType
from app.db.models import ProcedureRequirement, ProcedureType
from app.modules.procedures.catalog import DOCUMENT_ORDER_INDEX


class ProcedureRepository:
    """Read and controlled seed queries for the frozen procedure catalog."""

    @staticmethod
    def get_by_code(session: Session, code: str) -> ProcedureType | None:
        return session.get(ProcedureType, code)

    @staticmethod
    def list_active(session: Session) -> list[ProcedureType]:
        stmt = (
            select(ProcedureType)
            .where(ProcedureType.active == 1)
            .order_by(ProcedureType.code.asc())
        )
        return list(session.scalars(stmt).all())

    @staticmethod
    def list_requirements_by_codes(
        session: Session,
        procedure_codes: list[str],
    ) -> dict[str, list[DocumentType]]:
        if not procedure_codes:
            return {}
        stmt = select(ProcedureRequirement).where(
            ProcedureRequirement.procedure_code.in_(procedure_codes),
            ProcedureRequirement.required == 1,
        )
        rows = session.scalars(stmt).all()
        grouped: dict[str, list[DocumentType]] = {code: [] for code in procedure_codes}
        for row in rows:
            grouped.setdefault(row.procedure_code, []).append(DocumentType(row.doc_type))
        for doc_list in grouped.values():
            doc_list.sort(key=lambda item: (DOCUMENT_ORDER_INDEX.get(item.value, 999), item.value))
        return grouped

    @staticmethod
    def get_requirement(
        session: Session,
        procedure_code: str,
        doc_type: str,
    ) -> ProcedureRequirement | None:
        return session.get(ProcedureRequirement, (procedure_code, doc_type))
