"""Canonical frozen procedure catalog definitions for DocuFlow AI v1.0.0 (DF-01 & DF-02).

Source of truth:
- `docs/source/Info del proyecto.docx` §2.1 & §2.2
- `docs/domain/data-model.md` (`procedure_types` & `procedure_requirements`)
- `docs/contracts/openapi.yaml` (`Procedure`, `ProcedureCode`, `DocumentType`)
"""

from dataclasses import dataclass

from app.core.constants import DocumentType, ProcedureCode


@dataclass(frozen=True)
class ProcedureCatalogSpec:
    """Immutable definition of one frozen procedure type and its required document slots."""

    code: ProcedureCode
    name: str
    required_documents: tuple[DocumentType, ...]


CANONICAL_PROCEDURES: tuple[ProcedureCatalogSpec, ...] = (
    ProcedureCatalogSpec(
        code=ProcedureCode.DF_01,
        name="Reembolso de gastos",
        required_documents=(
            DocumentType.DOC_R01,
            DocumentType.DOC_R02,
            DocumentType.DOC_R03,
        ),
    ),
    ProcedureCatalogSpec(
        code=ProcedureCode.DF_02,
        name="Solicitud de adquisición",
        required_documents=(
            DocumentType.DOC_C01,
            DocumentType.DOC_C02,
        ),
    ),
)

DOCUMENT_ORDER_INDEX: dict[str, int] = {
    doc_type.value: index
    for spec in CANONICAL_PROCEDURES
    for index, doc_type in enumerate(spec.required_documents)
}
