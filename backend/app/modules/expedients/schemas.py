"""Pydantic DTOs for expedients, assignment queue, and history matching OpenAPI v1.0.0."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import AutomationJobStatus, ProcedureCode, PublicState


class AssignmentStateFilter(StrEnum):
    """Contractual administrative queue filter on GET /api/v1/expedients."""

    UNASSIGNED = "UNASSIGNED"


class HistoryActorKind(StrEnum):
    """OpenAPI v1.0.0 HistoryItem.actorKind enum."""

    HUMAN = "HUMAN"
    TECHNICAL = "TECHNICAL"
    SYSTEM = "SYSTEM"


class CreateExpedientRequest(BaseModel):
    """OpenAPI v1.0.0 CreateExpedient schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    procedureCode: ProcedureCode


class RpaJobSummaryResponse(BaseModel):
    """OpenAPI v1.0.0 RpaJob embedded projection (reserved for authorized ADMINISTRADOR)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=36, max_length=36)
    status: AutomationJobStatus
    version: int = Field(ge=1)
    externalCode: str | None = Field(default=None, min_length=1, max_length=500)


class ExpedientResponse(BaseModel):
    """OpenAPI v1.0.0 Expedient schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=36, max_length=36)
    code: str = Field(min_length=1, max_length=500)
    procedureCode: ProcedureCode
    state: PublicState
    version: int = Field(ge=1)
    revisionId: str | None = Field(default=None, min_length=36, max_length=36)
    assigneeId: str | None = Field(default=None, min_length=36, max_length=36)
    updatedAt: str = Field(min_length=1, max_length=64)
    rpaJob: RpaJobSummaryResponse | None = None

    def to_contract_dict(self) -> dict[str, Any]:
        """Serialize preserving required nulls while omitting non-nullable optional `rpaJob`."""
        data = self.model_dump(mode="json")
        if data.get("rpaJob") is None:
            data.pop("rpaJob", None)
        return data


class ExpedientPageResponse(BaseModel):
    """OpenAPI v1.0.0 ExpedientPage schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    items: list[ExpedientResponse]
    nextCursor: str | None = Field(default=None, min_length=1, max_length=500)

    def to_contract_dict(self) -> dict[str, Any]:
        return {
            "items": [item.to_contract_dict() for item in self.items],
            "nextCursor": self.nextCursor,
        }


class AssignmentQueueItemResponse(BaseModel):
    """OpenAPI v1.0.0 AssignmentQueueItem minimal administrative projection."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=36, max_length=36)
    code: str = Field(min_length=1, max_length=500)
    procedureCode: ProcedureCode
    state: PublicState
    version: int = Field(ge=1)
    updatedAt: str = Field(min_length=1, max_length=64)


class AssignmentQueuePageResponse(BaseModel):
    """OpenAPI v1.0.0 AssignmentQueuePage schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    items: list[AssignmentQueueItemResponse]
    nextCursor: str | None = Field(default=None, min_length=1, max_length=512)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class HistoryItemResponse(BaseModel):
    """OpenAPI v1.0.0 HistoryItem schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    at: str = Field(min_length=1, max_length=64)
    actorKind: HistoryActorKind
    eventType: str = Field(min_length=1, max_length=500)
    fromState: PublicState | None = None
    toState: PublicState | None = None
    revisionId: str | None = Field(default=None, min_length=36, max_length=36)
    reason: str | None = Field(default=None, min_length=1, max_length=2000)

    def to_contract_dict(self) -> dict[str, Any]:
        """Serialize preserving required nulls while omitting non-nullable optional `reason`."""
        data = self.model_dump(mode="json")
        if data.get("reason") is None:
            data.pop("reason", None)
        return data


class HistoryPageResponse(BaseModel):
    """OpenAPI v1.0.0 HistoryPage schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    items: list[HistoryItemResponse]
    nextCursor: str | None = Field(default=None, min_length=1, max_length=500)

    def to_contract_dict(self) -> dict[str, Any]:
        return {
            "items": [item.to_contract_dict() for item in self.items],
            "nextCursor": self.nextCursor,
        }
