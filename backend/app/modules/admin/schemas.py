"""OpenAPI v1.0.0 Pydantic schemas for E07 Users, E08 Assignment, and E09 Audit (IMP-027)."""

from __future__ import annotations

import re
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import AuditActorKind, HumanRole

_BASIC_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_optional_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 254 or not _BASIC_EMAIL_PATTERN.fullmatch(cleaned):
        raise ValueError("Formato de correo electrónico inválido.")
    return cleaned


class UserCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=254)
    displayName: str = Field(min_length=1, max_length=500)
    email: str | None = Field(default=None, max_length=254)
    role: HumanRole
    initialPassword: str = Field(min_length=1, max_length=1024)

    @field_validator("login", "displayName")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Campo requerido no puede estar vacío.")
        return cleaned

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return _validate_optional_email(value)


class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    displayName: str | None = Field(default=None, min_length=1, max_length=500)
    email: str | None = Field(default=None, max_length=254)
    role: HumanRole | None = None
    isActive: bool | None = None

    @field_validator("displayName")
    @classmethod
    def _validate_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("displayName no puede ser vacío.")
        return cleaned

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        return _validate_optional_email(value)

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> UserUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("Debe enviar al menos un campo para actualizar.")
        if "displayName" in self.model_fields_set and self.displayName is None:
            raise ValueError("displayName no puede ser null.")
        if "role" in self.model_fields_set and self.role is None:
            raise ValueError("role no puede ser null.")
        if "isActive" in self.model_fields_set and self.isActive is None:
            raise ValueError("isActive no puede ser null.")
        return self


class UserAdminViewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    login: str
    displayName: str
    email: str | None
    role: HumanRole
    isActive: bool
    version: int = Field(ge=1)
    createdAt: str

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class UserPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[UserAdminViewResponse]
    nextCursor: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class AssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigneeId: uuid.UUID
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def _strip_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reason no puede estar vacío.")
        return cleaned


class AssignmentResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    assigneeId: str
    version: int = Field(ge=1)
    updatedAt: str

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class AuditItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    action: str
    actorKind: AuditActorKind
    actorUserId: str | None
    subjectId: str | None
    expedientId: str | None
    outcome: str
    correlationId: str
    occurredAt: str


class AuditPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AuditItemResponse]
    nextCursor: str | None

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
