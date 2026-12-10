"""OpenAPI v1.0.0 Pydantic schemas for RPA queue, claim, result, retry, and E06 board."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import (
    AutomationJobStatus,
    AutomationMode,
    AutomationOutcome,
    ProcedureCode,
)


class RpaSnapshotResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jobId: str
    reviewId: str
    revisionId: str
    expedientCode: str
    procedureCode: ProcedureCode
    approvedAt: str
    approvedAmountMinor: int | None = Field(default=None, ge=0, le=99_999_999_999_999)
    currency: Literal["PEN"] = "PEN"

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class RpaClaimResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jobId: str
    attemptId: str
    leaseUntil: str
    mode: AutomationMode
    snapshot: RpaSnapshotResponse

    def to_contract_dict(self) -> dict[str, Any]:
        payload = self.model_dump(mode="json")
        payload["snapshot"] = self.snapshot.to_contract_dict()
        return payload


class RpaConfirmationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portalExpedientCode: str = Field(min_length=1, max_length=500)
    externalCode: str = Field(min_length=1, max_length=500)
    confirmedAt: datetime
    evidenceRef: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("portalExpedientCode", "externalCode")
    @classmethod
    def _strip_nonempty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El valor no puede estar vacío.")
        return cleaned


class RpaResultRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attemptId: uuid.UUID
    outcome: AutomationOutcome
    confirmation: RpaConfirmationRequest | None = None
    reasonCode: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("reasonCode")
    @classmethod
    def _clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reasonCode no puede estar vacío.")
        return cleaned

    @model_validator(mode="after")
    def _validate_outcome_fields(self) -> RpaResultRequest:
        if self.outcome == AutomationOutcome.REGISTERED:
            if self.confirmation is None:
                raise ValueError("REGISTERED exige confirmation observable del portal.")
            if self.reasonCode is not None:
                raise ValueError("REGISTERED no admite reasonCode.")
        else:
            if not self.reasonCode:
                raise ValueError("FAILED/UNCERTAIN exige reasonCode sanitizado.")
            if self.confirmation is not None:
                raise ValueError("FAILED/UNCERTAIN no admite confirmation.")
        return self


class RpaRetryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reason no puede ser vacío ni solo espacios.")
        return cleaned


class RpaJobResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    status: AutomationJobStatus
    version: int = Field(ge=1)
    externalCode: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class RpaJobListItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    expedientCode: str
    status: AutomationJobStatus
    version: int = Field(ge=1)
    updatedAt: str
    attemptId: str | None
    attemptNo: int | None
    mode: AutomationMode | None


class RpaJobPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[RpaJobListItemResponse]
    nextCursor: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
