"""OpenAPI v1.0.0 Pydantic schemas for Notification callback and E05 history (IMP-024)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import (
    NotificationOutcome,
    NotificationStatus,
    NotificationWorkflow,
)


class NotificationResultRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eventId: uuid.UUID
    attemptId: uuid.UUID
    occurredAt: datetime
    status: NotificationOutcome
    providerMessageId: str | None = Field(default=None, min_length=1, max_length=500)
    reasonCode: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("providerMessageId")
    @classmethod
    def _validate_provider_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if any(ch.isspace() for ch in value) or not value:
            raise ValueError("providerMessageId no puede contener espacios.")
        return value

    @field_validator("reasonCode")
    @classmethod
    def _validate_reason_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reasonCode no puede estar vacío.")
        return cleaned

    @model_validator(mode="after")
    def _validate_status_evidence(self) -> NotificationResultRequest:
        if self.status == NotificationOutcome.ACCEPTED:
            if not self.providerMessageId:
                raise ValueError("ACCEPTED exige providerMessageId.")
            if self.reasonCode is not None:
                raise ValueError("ACCEPTED no admite reasonCode.")
        else:
            if not self.reasonCode:
                raise ValueError("FAILED/UNCERTAIN exige reasonCode.")
            if self.providerMessageId is not None:
                raise ValueError("FAILED/UNCERTAIN no admite providerMessageId.")
        return self


class NotificationResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    notificationId: str
    eventId: str
    attemptId: str
    status: NotificationOutcome
    providerMessageId: str | None = None
    reasonCode: str | None = None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class NotificationListItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workflow: NotificationWorkflow
    status: NotificationStatus
    createdAt: str
    updatedAt: str


class NotificationPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[NotificationListItemResponse]
    nextCursor: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
