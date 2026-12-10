"""OpenAPI v1.0.0 Pydantic response schemas for Block A AI & Validation endpoints."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import (
    DocumentType,
    ProcessingJobStatus,
    PublicState,
    ValidationOutcome,
    ValidationSeverity,
)


class SubmitResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expedientId: str
    revisionId: str
    revisionNo: int = Field(ge=1)
    processingJobId: str
    state: Literal["PRESENTADO"] = "PRESENTADO"
    version: int = Field(ge=1)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class ProcessingResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jobId: str
    revisionId: str
    status: ProcessingJobStatus
    state: PublicState
    version: int = Field(ge=1)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class ProcessingViewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revisionId: str | None
    jobId: str | None
    status: ProcessingJobStatus | None
    state: PublicState
    version: int = Field(ge=1)
    recoverable: bool
    updatedAt: str

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class ExtractionViewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    revisionId: str
    documentId: str
    documentType: DocumentType
    inputSeq: int = Field(ge=1)
    schemaVersion: Literal[1] = 1
    original: dict[str, Any]
    effective: dict[str, Any]
    fieldEvidence: dict[str, Any]

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class ExtractionPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ExtractionViewResponse]
    nextCursor: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class FindingResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ruleId: str
    subjectKey: str
    outcome: ValidationOutcome
    severity: ValidationSeverity
    message: str


class ValidationSnapshotResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revisionId: str | None
    runId: str | None
    inputSeq: int = Field(ge=0)
    status: Literal["READY", "NOT_READY"]
    findings: list[FindingResponse]
    version: int = Field(ge=1)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
