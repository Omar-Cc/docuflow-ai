"""Procedure catalog query service bound to OpenAPI v1.0.0."""

from app.core.constants import ProcedureCode
from app.db.session import DatabaseManager
from app.modules.procedures.repository import ProcedureRepository
from app.modules.procedures.schemas import ProcedureResponse


class ProcedureService:
    """Read-only catalog service for frozen procedure types DF-01 and DF-02."""

    def __init__(self, *, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def list_procedures(self) -> list[ProcedureResponse]:
        """Return all active procedure types and their ordered required document classes."""
        with self.db_manager.read_session() as session:
            active_types = ProcedureRepository.list_active(session)
            codes = [item.code for item in active_types]
            reqs_by_code = ProcedureRepository.list_requirements_by_codes(session, codes)

        return [
            ProcedureResponse(
                code=ProcedureCode(item.code),
                name=item.name,
                requiredDocuments=reqs_by_code.get(item.code, []),
            )
            for item in active_types
        ]
