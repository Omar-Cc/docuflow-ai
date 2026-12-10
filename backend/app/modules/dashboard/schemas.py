"""OpenAPI v1.0.0 DashboardSummary schema (IMP-028)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class DashboardSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int = Field(ge=0)
    registered: int = Field(ge=0)
    observed: int = Field(ge=0)
    pending: int = Field(ge=0)
    scope: Literal["GLOBAL", "ASSIGNED"]

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
