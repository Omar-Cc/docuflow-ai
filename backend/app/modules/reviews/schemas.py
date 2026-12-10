"""OpenAPI v1.0.0 Pydantic schemas for extraction corrections and review decisions (IMP-019)."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import ReviewDecision
from app.modules.ai.contracts import JSON_POINTER_PATTERN


class CorrectionItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=2, max_length=500)
    value: Any

    @field_validator("field")
    @classmethod
    def _validate_pointer(cls, value: str) -> str:
        if not JSON_POINTER_PATTERN.fullmatch(value):
            raise ValueError("field debe ser un JSON Pointer RFC 6901 válido.")
        return value


class CorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revisionId: uuid.UUID
    changes: list[CorrectionItemRequest] = Field(min_length=1, max_length=50)
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reason no puede ser vacío ni solo espacios.")
        return cleaned

    @model_validator(mode="after")
    def _validate_unique_fields(self) -> CorrectionRequest:
        seen: set[str] = set()
        for item in self.changes:
            if item.field in seen:
                raise ValueError(f"Ruta repetida en changes: {item.field}")
            seen.add(item.field)
        return self


class CorrectionResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    extractionId: str
    revisionId: str
    inputSeq: int = Field(ge=1)
    version: int = Field(ge=1)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class DuplicateReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ruleId: Literal["RN-R06"]
    note: str = Field(min_length=1, max_length=2000)

    @field_validator("note")
    @classmethod
    def _validate_note(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("duplicateReview.note no puede ser vacío.")
        return cleaned


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revisionId: uuid.UUID
    inputSeq: int = Field(ge=0)
    decision: ReviewDecision
    reason: str | None = Field(default=None, max_length=2000)
    duplicateReview: DuplicateReviewRequest | None = None

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @model_validator(mode="after")
    def _validate_decision_reason(self) -> ReviewRequest:
        if self.decision in {ReviewDecision.OBSERVE, ReviewDecision.REJECT}:
            if not self.reason:
                raise ValueError("OBSERVE y REJECT exigen reason no vacío (RN-013).")
        return self


class ReviewResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewId: str
    expedientId: str
    revisionId: str
    state: Literal["OBSERVADO", "RECHAZADO", "PENDIENTE_REGISTRO"]
    version: int = Field(ge=1)
    rpaJobId: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
