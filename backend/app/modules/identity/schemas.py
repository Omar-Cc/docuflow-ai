"""Pydantic DTOs and internal identity principals strictly matching OpenAPI v1.0.0."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import HumanRole


class LoginRequest(BaseModel):
    """OpenAPI v1.0.0 LoginRequest schema (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("login")
    @classmethod
    def _require_non_blank_login(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El identificador de inicio de sesión no puede estar vacío.")
        return value


class ActorResponse(BaseModel):
    """OpenAPI v1.0.0 Actor schema (never exposes password hashes, emails, or tokens)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=36, max_length=36)
    displayName: str = Field(min_length=1, max_length=500)
    role: HumanRole


class LoginResponse(BaseModel):
    """OpenAPI v1.0.0 LoginResult schema (`tokenType=Bearer`, `expiresInSeconds=900`)."""

    model_config = ConfigDict(extra="forbid")

    accessToken: str = Field(min_length=1)
    tokenType: Literal["Bearer"] = "Bearer"
    expiresInSeconds: Literal[900] = 900
    actor: ActorResponse


@dataclass(frozen=True)
class AuthenticatedHuman:
    """Authoritative live human principal hydrated from SQLite `users` on every request."""

    id: str
    login_normalized: str
    display_name: str
    email: str | None
    role: HumanRole
    is_active: bool
    version: int

    def to_actor_response(self) -> ActorResponse:
        return ActorResponse(
            id=self.id,
            displayName=self.display_name,
            role=self.role,
        )


class TechnicalPrincipalKind(StrEnum):
    """Distinct inbound technical authentication schemes from OpenAPI v1.0.0."""

    UIPATH = "UiPathBearer"
    N8N = "N8nBearer"


@dataclass(frozen=True)
class TechnicalPrincipal:
    """Authenticated technical service principal (never has a human role)."""

    kind: TechnicalPrincipalKind
    principal_id: str
