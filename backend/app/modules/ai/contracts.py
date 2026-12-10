"""Strict Pydantic v2 contracts for all 6 frozen AI Draft 2020-12 schemas (IMP-014 / RN-007).

Source of truth: docs/contracts/ai-schemas/*.schema.json and README.md.
Enforces:
- `extra="forbid"` on every model.
- Exact regexes for currency (`^[A-Z]{3}$`), money (`^-?(0|[1-9][0-9]{0,11})\\.[0-9]{2}$`),
  quantities/unit prices (`^-?(0|[1-9][0-9]{0,11})(\\.[0-9]{1,6})?$`), ISO dates, JSON pointers.
- Semantic checks:
  * `documentType == null` <-> `reason in {MISSING_EVIDENCE, AMBIGUOUS, UNSUPPORTED}`;
    `documentType != null` <-> `reason == CLASSIFIED`.
  * Every JSON Pointer in `fieldEvidence` and `unknownFields` must resolve inside `data`.
  * `unknownFields` must NEVER mark a field whose value in `data` is non-null.
  * Every `page` in `evidence` / `fieldEvidence` must satisfy `1 <= page <= actual_doc_pages`.
- Gemini Structured Outputs JSON schema projections (provider-facing subset) without
  dropping local Pydantic authority.
"""

from __future__ import annotations

import re
import uuid
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import DocumentType

JSON_POINTER_PATTERN = re.compile(r"^/(?:[^~/]|~[01])+(?:/(?:[^~/]|~[01])+)*$")
MONEY_PATTERN = re.compile(r"^-?(0|[1-9][0-9]{0,11})\.[0-9]{2}$")
DECIMAL_QTY_PATTERN = re.compile(r"^-?(0|[1-9][0-9]{0,11})(\.[0-9]{1,6})?$")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

PROMPT_VERSION_BY_DOC_TYPE: dict[DocumentType, str] = {
    DocumentType.DOC_R01: "reimbursement-request-extractor.v1",
    DocumentType.DOC_R02: "expense-extractor.v1",
    DocumentType.DOC_R03: "payment-extractor.v1",
    DocumentType.DOC_C01: "purchase-extractor.v1",
    DocumentType.DOC_C02: "quotation-extractor.v1",
}
CLASSIFIER_PROMPT_VERSION = "document-classifier.v1"

UnknownFieldReason = Literal["MISSING", "ILLEGIBLE", "AMBIGUOUS", "NOT_APPLICABLE"]
ClassificationReason = Literal["CLASSIFIED", "MISSING_EVIDENCE", "AMBIGUOUS", "UNSUPPORTED"]
PriceBasis = Literal["FINAL", "BEFORE_ADJUSTMENTS"]


def _validate_uuid_str(value: str) -> str:
    try:
        parsed = uuid.UUID(value)
    except ValueError as exc:
        raise ValueError("Debe ser un UUID válido.") from exc
    return str(parsed)


def _validate_iso_date_str(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not ISO_DATE_PATTERN.fullmatch(value):
        raise ValueError("Fecha debe tener formato ISO YYYY-MM-DD.")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Fecha de calendario inválida.") from exc
    return value


def _validate_money_str(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not MONEY_PATTERN.fullmatch(value):
        raise ValueError("Importe monetario debe ser cadena decimal con 2 decimales exactos.")
    return value


def _validate_decimal_qty_str(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not DECIMAL_QTY_PATTERN.fullmatch(value):
        raise ValueError("Cantidad o precio unitario debe ser cadena decimal válida.")
    return value


def _validate_currency_str(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not CURRENCY_PATTERN.fullmatch(value):
        raise ValueError("Moneda debe ser código ISO de 3 letras mayúsculas.")
    return value


def _validate_nonempty_str(value: str | None, *, max_len: int = 500) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value or len(value) > max_len:
        raise ValueError(f"Cadena debe tener entre 1 y {max_len} caracteres.")
    return value


def decode_json_pointer(pointer: str) -> list[str]:
    """Decode an RFC 6901 JSON Pointer into unescaped path tokens."""
    if not JSON_POINTER_PATTERN.fullmatch(pointer):
        raise ValueError(f"JSON Pointer inválido: {pointer}")
    raw_tokens = pointer.split("/")[1:]
    return [tok.replace("~1", "/").replace("~0", "~") for tok in raw_tokens]


def resolve_json_pointer(data: dict[str, Any], pointer: str) -> tuple[bool, Any]:
    """Resolve an RFC 6901 JSON Pointer inside `data`. Returns `(exists, value)`."""
    tokens = decode_json_pointer(pointer)
    current: Any = data
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                return False, None
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                return False, None
            idx = int(token)
            if idx < 0 or idx >= len(current):
                return False, None
            current = current[idx]
        else:
            return False, None
    return True, current


class EvidenceRef(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    page: int = Field(ge=1, le=10)
    excerpt: str | None = Field(default=None, min_length=1, max_length=240)


class UnknownFieldItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    field: str = Field(min_length=2, max_length=500)
    reason: UnknownFieldReason

    @field_validator("field")
    @classmethod
    def _check_pointer(cls, value: str) -> str:
        if not JSON_POINTER_PATTERN.fullmatch(value):
            raise ValueError("Puntero JSON inválido en unknownFields.")
        return value


class ClassificationResultContract(BaseModel):
    """Frozen schema: docs/contracts/ai-schemas/classification-result.schema.json."""

    model_config = ConfigDict(extra="forbid", strict=True)

    schemaVersion: Literal[1] = 1
    documentId: str
    revisionId: str
    attemptId: str
    model: str = Field(min_length=1, max_length=500)
    promptVersion: Literal["document-classifier.v1"] = CLASSIFIER_PROMPT_VERSION
    documentType: Literal["DOC-R01", "DOC-R02", "DOC-R03", "DOC-C01", "DOC-C02"] | None
    reason: ClassificationReason
    evidence: list[EvidenceRef] = Field(max_length=10)

    @field_validator("documentId", "revisionId", "attemptId")
    @classmethod
    def _check_uuids(cls, value: str) -> str:
        return _validate_uuid_str(value)

    @model_validator(mode="after")
    def _check_type_reason_consistency(self) -> ClassificationResultContract:
        if self.documentType is None:
            if self.reason not in {"MISSING_EVIDENCE", "AMBIGUOUS", "UNSUPPORTED"}:
                raise ValueError(
                    "Cuando documentType es null, reason debe ser "
                    "MISSING_EVIDENCE, AMBIGUOUS o UNSUPPORTED."
                )
        elif self.reason != "CLASSIFIED":
            raise ValueError("Cuando documentType está presente, reason debe ser CLASSIFIED.")
        return self


class DocR01Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    requester: str | None = Field(min_length=1, max_length=500)
    reason: str | None = Field(min_length=1, max_length=500)
    requestDate: str | None
    requestedAmount: str | None
    currency: str | None

    @field_validator("requestDate")
    @classmethod
    def _v_date(cls, v: str | None) -> str | None:
        return _validate_iso_date_str(v)

    @field_validator("requestedAmount")
    @classmethod
    def _v_amount(cls, v: str | None) -> str | None:
        return _validate_money_str(v)

    @field_validator("currency")
    @classmethod
    def _v_currency(cls, v: str | None) -> str | None:
        return _validate_currency_str(v)


class DocR02Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    issuerName: str | None = Field(min_length=1, max_length=500)
    issuerRuc: str | None = Field(min_length=1, max_length=500)
    issueDate: str | None
    receiptType: str | None = Field(min_length=1, max_length=500)
    series: str | None = Field(min_length=1, max_length=500)
    number: str | None = Field(min_length=1, max_length=500)
    currency: str | None
    totalAmount: str | None

    @field_validator("issueDate")
    @classmethod
    def _v_date(cls, v: str | None) -> str | None:
        return _validate_iso_date_str(v)

    @field_validator("currency")
    @classmethod
    def _v_currency(cls, v: str | None) -> str | None:
        return _validate_currency_str(v)

    @field_validator("totalAmount")
    @classmethod
    def _v_amount(cls, v: str | None) -> str | None:
        return _validate_money_str(v)


class DocR03Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    paymentDate: str | None
    paidAmount: str | None
    operationReference: str | None = Field(min_length=1, max_length=500)
    currency: str | None

    @field_validator("paymentDate")
    @classmethod
    def _v_date(cls, v: str | None) -> str | None:
        return _validate_iso_date_str(v)

    @field_validator("paidAmount")
    @classmethod
    def _v_amount(cls, v: str | None) -> str | None:
        return _validate_money_str(v)

    @field_validator("currency")
    @classmethod
    def _v_currency(cls, v: str | None) -> str | None:
        return _validate_currency_str(v)


class DocC01Item(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    sku: str | None = Field(min_length=1, max_length=500)
    name: str | None = Field(min_length=1, max_length=500)
    unit: str | None = Field(min_length=1, max_length=500)
    quantity: str | None

    @field_validator("quantity")
    @classmethod
    def _v_qty(cls, v: str | None) -> str | None:
        return _validate_decimal_qty_str(v)


class DocC01Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    department: str | None = Field(min_length=1, max_length=500)
    requester: str | None = Field(min_length=1, max_length=500)
    justification: str | None = Field(min_length=1, max_length=500)
    budgetAmount: str | None
    currency: str | None
    items: list[DocC01Item] | None = Field(max_length=1000)

    @field_validator("budgetAmount")
    @classmethod
    def _v_budget(cls, v: str | None) -> str | None:
        return _validate_money_str(v)

    @field_validator("currency")
    @classmethod
    def _v_currency(cls, v: str | None) -> str | None:
        return _validate_currency_str(v)


class DocC02Item(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    sku: str | None = Field(min_length=1, max_length=500)
    name: str | None = Field(min_length=1, max_length=500)
    unit: str | None = Field(min_length=1, max_length=500)
    quantity: str | None
    unitPrice: str | None
    lineSubtotal: str | None
    lineTotal: str | None
    discountAmount: str | None
    taxAmount: str | None
    priceBasis: PriceBasis | None

    @field_validator("quantity", "unitPrice")
    @classmethod
    def _v_dec(cls, v: str | None) -> str | None:
        return _validate_decimal_qty_str(v)

    @field_validator("lineSubtotal", "lineTotal", "discountAmount", "taxAmount")
    @classmethod
    def _v_money(cls, v: str | None) -> str | None:
        return _validate_money_str(v)


class DocC02Data(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    supplier: str | None = Field(min_length=1, max_length=500)
    supplierRuc: str | None = Field(min_length=1, max_length=500)
    issueDate: str | None
    validFrom: str | None
    validUntil: str | None
    currency: str | None
    items: list[DocC02Item] | None = Field(max_length=1000)
    subtotal: str | None
    discountAmount: str | None
    taxAmount: str | None
    totalAmount: str | None

    @field_validator("issueDate", "validFrom", "validUntil")
    @classmethod
    def _v_dates(cls, v: str | None) -> str | None:
        return _validate_iso_date_str(v)

    @field_validator("currency")
    @classmethod
    def _v_currency(cls, v: str | None) -> str | None:
        return _validate_currency_str(v)

    @field_validator("subtotal", "discountAmount", "taxAmount", "totalAmount")
    @classmethod
    def _v_money(cls, v: str | None) -> str | None:
        return _validate_money_str(v)


class BaseExtractionContract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schemaVersion: Literal[1] = 1
    documentType: str
    documentId: str
    revisionId: str
    attemptId: str
    model: str = Field(min_length=1, max_length=500)
    promptVersion: str
    data: Any
    fieldEvidence: dict[str, list[EvidenceRef]]
    unknownFields: list[UnknownFieldItem]

    @field_validator("documentId", "revisionId", "attemptId")
    @classmethod
    def _check_uuids(cls, value: str) -> str:
        return _validate_uuid_str(value)

    @field_validator("fieldEvidence")
    @classmethod
    def _check_field_evidence_keys(
        cls,
        value: dict[str, list[EvidenceRef]],
    ) -> dict[str, list[EvidenceRef]]:
        for pointer, refs in value.items():
            if not JSON_POINTER_PATTERN.fullmatch(pointer):
                raise ValueError(f"Clave fieldEvidence no es JSON Pointer válido: {pointer}")
            if not (1 <= len(refs) <= 10):
                raise ValueError(f"fieldEvidence[{pointer}] debe tener entre 1 y 10 referencias.")
        return value

    @model_validator(mode="after")
    def _check_pointers_against_data(self) -> BaseExtractionContract:
        data_dict = self.data.model_dump(mode="python")
        for pointer in self.fieldEvidence:
            exists, _ = resolve_json_pointer(data_dict, pointer)
            if not exists:
                raise ValueError(f"fieldEvidence referencia un puntero inexistente: {pointer}")
        seen_unknown: set[str] = set()
        for item in self.unknownFields:
            if item.field in seen_unknown:
                raise ValueError(f"unknownFields contiene puntero duplicado: {item.field}")
            seen_unknown.add(item.field)
            exists, resolved_value = resolve_json_pointer(data_dict, item.field)
            if not exists:
                raise ValueError(f"unknownFields referencia un puntero inexistente: {item.field}")
            if resolved_value is not None:
                raise ValueError(f"unknownFields no puede marcar un campo no nulo: {item.field}")
        return self


class DocR01ExtractionContract(BaseExtractionContract):
    documentType: Literal["DOC-R01"] = "DOC-R01"
    promptVersion: Literal["reimbursement-request-extractor.v1"] = (
        "reimbursement-request-extractor.v1"
    )
    data: DocR01Data


class DocR02ExtractionContract(BaseExtractionContract):
    documentType: Literal["DOC-R02"] = "DOC-R02"
    promptVersion: Literal["expense-extractor.v1"] = "expense-extractor.v1"
    data: DocR02Data


class DocR03ExtractionContract(BaseExtractionContract):
    documentType: Literal["DOC-R03"] = "DOC-R03"
    promptVersion: Literal["payment-extractor.v1"] = "payment-extractor.v1"
    data: DocR03Data


class DocC01ExtractionContract(BaseExtractionContract):
    documentType: Literal["DOC-C01"] = "DOC-C01"
    promptVersion: Literal["purchase-extractor.v1"] = "purchase-extractor.v1"
    data: DocC01Data


class DocC02ExtractionContract(BaseExtractionContract):
    documentType: Literal["DOC-C02"] = "DOC-C02"
    promptVersion: Literal["quotation-extractor.v1"] = "quotation-extractor.v1"
    data: DocC02Data


EXTRACTION_CONTRACT_BY_DOC_TYPE: dict[DocumentType, type[BaseExtractionContract]] = {
    DocumentType.DOC_R01: DocR01ExtractionContract,
    DocumentType.DOC_R02: DocR02ExtractionContract,
    DocumentType.DOC_R03: DocR03ExtractionContract,
    DocumentType.DOC_C01: DocC01ExtractionContract,
    DocumentType.DOC_C02: DocC02ExtractionContract,
}

DATA_MODEL_BY_DOC_TYPE: dict[DocumentType, type[BaseModel]] = {
    DocumentType.DOC_R01: DocR01Data,
    DocumentType.DOC_R02: DocR02Data,
    DocumentType.DOC_R03: DocR03Data,
    DocumentType.DOC_C01: DocC01Data,
    DocumentType.DOC_C02: DocC02Data,
}


def validate_classification_pages(
    contract: ClassificationResultContract,
    *,
    max_pages: int,
) -> None:
    """Verify every classification evidence page lies within `[1, max_pages]`."""
    for ref in contract.evidence:
        if ref.page > max_pages:
            raise ValueError(
                f"Evidencia referencia página {ref.page} superior al documento ({max_pages})."
            )


def validate_extraction_pages(
    contract: BaseExtractionContract,
    *,
    max_pages: int,
) -> None:
    """Verify every extraction fieldEvidence page lies within `[1, max_pages]`."""
    for pointer, refs in contract.fieldEvidence.items():
        for ref in refs:
            if ref.page > max_pages:
                raise ValueError(
                    f"fieldEvidence[{pointer}] referencia página {ref.page} > {max_pages}."
                )


def compute_commercial_key(doc_type: DocumentType, data: dict[str, Any]) -> str | None:
    """Compute conservative normalized commercial key for DOC-R02 (D06 / RN-R06).

    Preserves leading zeros and significant characters in RUC, series, and number;
    only trims surrounding whitespace, collapses internal spaces, and uppercases.
    Returns None unless all 4 components are non-empty.
    """
    if doc_type != DocumentType.DOC_R02:
        return None
    parts: list[str] = []
    for key in ("issuerRuc", "receiptType", "series", "number"):
        raw = data.get(key)
        if not isinstance(raw, str):
            return None
        cleaned = re.sub(r"\s+", " ", raw.strip()).upper()
        if not cleaned:
            return None
        parts.append(cleaned)
    return "|".join(parts)


# ---------------------------------------------------------------------------
# Gemini Structured Outputs JSON Schema Projections (provider-facing subset)
# ---------------------------------------------------------------------------
# Per ai-schemas/README.md:
# - Classification projects: documentType, reason, evidence.
# - Extraction projects: data, fieldEvidence (projected as array of entries for
#   maximum Gemini Structured Outputs compatibility, then converted to dict map),
#   and unknownFields.
# - Local Pydantic contracts remain the authoritative validator.


def _nullable_string(description: str | None = None) -> dict[str, Any]:
    schema: dict[str, Any] = {"type": ["string", "null"]}
    if description:
        schema["description"] = description
    return schema


def _evidence_ref_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "page": {"type": "integer", "minimum": 1, "maximum": 10},
            "excerpt": _nullable_string("Fragmento literal breve del documento (<=240 chars)."),
        },
        "required": ["page", "excerpt"],
        "additionalProperties": False,
    }


def _field_evidence_entries_schema() -> dict[str, Any]:
    """List-based projection of fieldEvidence that Gemini Structured Outputs handles reliably."""
    return {
        "type": "array",
        "description": (
            "Evidencias por campo usando JSON Pointer relativo a data (ej. /totalAmount)."
        ),
        "items": {
            "type": "object",
            "properties": {
                "field": {"type": "string"},
                "items": {
                    "type": "array",
                    "items": _evidence_ref_schema(),
                },
            },
            "required": ["field", "items"],
            "additionalProperties": False,
        },
    }


def _unknown_fields_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "field": {"type": "string"},
                "reason": {
                    "type": "string",
                    "enum": ["MISSING", "ILLEGIBLE", "AMBIGUOUS", "NOT_APPLICABLE"],
                },
            },
            "required": ["field", "reason"],
            "additionalProperties": False,
        },
    }


def build_gemini_classification_schema() -> dict[str, Any]:
    """Build Gemini-compatible JSON Schema projection for zero-shot classification."""
    return {
        "type": "object",
        "properties": {
            "documentType": {
                "type": ["string", "null"],
                "enum": ["DOC-R01", "DOC-R02", "DOC-R03", "DOC-C01", "DOC-C02", None],
            },
            "reason": {
                "type": "string",
                "enum": ["CLASSIFIED", "MISSING_EVIDENCE", "AMBIGUOUS", "UNSUPPORTED"],
            },
            "evidence": {
                "type": "array",
                "items": _evidence_ref_schema(),
            },
        },
        "required": ["documentType", "reason", "evidence"],
        "additionalProperties": False,
    }


def _doc_data_projection(doc_type: DocumentType) -> dict[str, Any]:
    if doc_type == DocumentType.DOC_R01:
        return {
            "type": "object",
            "properties": {
                "requester": _nullable_string("Nombre del solicitante."),
                "reason": _nullable_string("Motivo o concepto del reembolso."),
                "requestDate": _nullable_string("Fecha YYYY-MM-DD."),
                "requestedAmount": _nullable_string("Monto con 2 decimales, ej. '350.00'."),
                "currency": _nullable_string("Código ISO de 3 letras, ej. 'PEN'."),
            },
            "required": ["requester", "reason", "requestDate", "requestedAmount", "currency"],
            "additionalProperties": False,
        }
    if doc_type == DocumentType.DOC_R02:
        return {
            "type": "object",
            "properties": {
                "issuerName": _nullable_string("Razón social o nombre del emisor."),
                "issuerRuc": _nullable_string("RUC textual preservando ceros a la izquierda."),
                "issueDate": _nullable_string("Fecha de emisión YYYY-MM-DD."),
                "receiptType": _nullable_string("Tipo de comprobante, ej. FACTURA o BOLETA."),
                "series": _nullable_string("Serie del comprobante preservando ceros, ej. F001."),
                "number": _nullable_string("Número correlativo preservando ceros, ej. 0001."),
                "currency": _nullable_string("Código ISO de 3 letras, ej. 'PEN'."),
                "totalAmount": _nullable_string("Total con 2 decimales, ej. '350.00'."),
            },
            "required": [
                "issuerName",
                "issuerRuc",
                "issueDate",
                "receiptType",
                "series",
                "number",
                "currency",
                "totalAmount",
            ],
            "additionalProperties": False,
        }
    if doc_type == DocumentType.DOC_R03:
        return {
            "type": "object",
            "properties": {
                "paymentDate": _nullable_string("Fecha de pago YYYY-MM-DD."),
                "paidAmount": _nullable_string("Importe pagado con 2 decimales, ej. '350.00'."),
                "operationReference": _nullable_string("Número o referencia de operación."),
                "currency": _nullable_string("Código ISO de 3 letras, ej. 'PEN'."),
            },
            "required": ["paymentDate", "paidAmount", "operationReference", "currency"],
            "additionalProperties": False,
        }
    if doc_type == DocumentType.DOC_C01:
        return {
            "type": "object",
            "properties": {
                "department": _nullable_string("Área o departamento solicitante."),
                "requester": _nullable_string("Persona solicitante."),
                "justification": _nullable_string("Justificación de la adquisición."),
                "budgetAmount": _nullable_string("Presupuesto con 2 decimales, ej. '500.00'."),
                "currency": _nullable_string("Código ISO de 3 letras, ej. 'PEN'."),
                "items": {
                    "type": ["array", "null"],
                    "items": {
                        "type": "object",
                        "properties": {
                            "sku": _nullable_string("Código SKU o null."),
                            "name": _nullable_string("Nombre o descripción del ítem."),
                            "unit": _nullable_string("Unidad de medida, ej. 'u', 'caja'."),
                            "quantity": _nullable_string("Cantidad numérica como cadena."),
                        },
                        "required": ["sku", "name", "unit", "quantity"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": [
                "department",
                "requester",
                "justification",
                "budgetAmount",
                "currency",
                "items",
            ],
            "additionalProperties": False,
        }
    if doc_type == DocumentType.DOC_C02:
        return {
            "type": "object",
            "properties": {
                "supplier": _nullable_string("Nombre o razón social del proveedor."),
                "supplierRuc": _nullable_string("RUC del proveedor como texto."),
                "issueDate": _nullable_string("Fecha de emisión YYYY-MM-DD."),
                "validFrom": _nullable_string("Inicio de vigencia YYYY-MM-DD o null."),
                "validUntil": _nullable_string("Fecha de vencimiento YYYY-MM-DD o null."),
                "currency": _nullable_string("Código ISO de 3 letras, ej. 'PEN'."),
                "items": {
                    "type": ["array", "null"],
                    "items": {
                        "type": "object",
                        "properties": {
                            "sku": _nullable_string("Código SKU o null."),
                            "name": _nullable_string("Nombre del ítem."),
                            "unit": _nullable_string("Unidad de medida."),
                            "quantity": _nullable_string("Cantidad como cadena."),
                            "unitPrice": _nullable_string("Precio unitario como cadena."),
                            "lineSubtotal": _nullable_string("Subtotal línea 2 decimales o null."),
                            "lineTotal": _nullable_string("Total línea 2 decimales o null."),
                            "discountAmount": _nullable_string("Descuento línea 2 dec o null."),
                            "taxAmount": _nullable_string("Impuesto línea 2 dec o null."),
                            "priceBasis": {
                                "type": ["string", "null"],
                                "enum": ["FINAL", "BEFORE_ADJUSTMENTS", None],
                            },
                        },
                        "required": [
                            "sku",
                            "name",
                            "unit",
                            "quantity",
                            "unitPrice",
                            "lineSubtotal",
                            "lineTotal",
                            "discountAmount",
                            "taxAmount",
                            "priceBasis",
                        ],
                        "additionalProperties": False,
                    },
                },
                "subtotal": _nullable_string("Subtotal general 2 decimales o null."),
                "discountAmount": _nullable_string("Descuento general 2 decimales o null."),
                "taxAmount": _nullable_string("Impuesto/IGV general 2 decimales o null."),
                "totalAmount": _nullable_string("Total general 2 decimales o null."),
            },
            "required": [
                "supplier",
                "supplierRuc",
                "issueDate",
                "validFrom",
                "validUntil",
                "currency",
                "items",
                "subtotal",
                "discountAmount",
                "taxAmount",
                "totalAmount",
            ],
            "additionalProperties": False,
        }
    raise ValueError(f"Tipo documental no soportado: {doc_type}")


def build_gemini_extraction_schema(doc_type: DocumentType) -> dict[str, Any]:
    """Build Gemini-compatible JSON Schema projection for few-shot extraction."""
    return {
        "type": "object",
        "properties": {
            "data": _doc_data_projection(doc_type),
            "fieldEvidence": _field_evidence_entries_schema(),
            "unknownFields": _unknown_fields_schema(),
        },
        "required": ["data", "fieldEvidence", "unknownFields"],
        "additionalProperties": False,
    }
