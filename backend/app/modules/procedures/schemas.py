"""Pydantic DTOs for procedure catalog responses strictly matching OpenAPI v1.0.0."""

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import DocumentType, ProcedureCode


class ProcedureResponse(BaseModel):
    """OpenAPI v1.0.0 Procedure schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    code: ProcedureCode
    name: str = Field(min_length=1, max_length=500)
    requiredDocuments: list[DocumentType]
