"""Strict Pydantic v2 DTOs for IMP-011 document custody operations (OpenAPI v1.0.0)."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.constants import (
    MAX_DOCUMENT_SIZE_BYTES,
    MAX_PDF_PAGES,
    MIN_DOCUMENT_SIZE_BYTES,
    MIN_PDF_PAGES,
    AllowedMediaType,
    DocumentType,
)


class DocumentResponse(BaseModel):
    """Contractual `Document` schema returned by `POST /api/v1/expedients/{id}/documents`."""

    model_config = ConfigDict(extra="forbid")

    id: str
    docType: DocumentType
    version: int = Field(ge=1)
    mediaType: AllowedMediaType
    sizeBytes: int = Field(ge=MIN_DOCUMENT_SIZE_BYTES, le=MAX_DOCUMENT_SIZE_BYTES)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    pages: int | None = Field(default=None, ge=MIN_PDF_PAGES, le=MAX_PDF_PAGES)
    expedientVersion: int = Field(ge=1)

    @model_validator(mode="after")
    def _validate_pages_by_media_type(self) -> "DocumentResponse":
        if self.mediaType == AllowedMediaType.PDF:
            if self.pages is None:
                raise ValueError("Los documentos PDF requieren un conteo de páginas entre 1 y 10.")
        elif self.pages is not None:
            raise ValueError("Las imágenes JPEG/PNG deben informar pages=None.")
        return self

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class DocumentListItemResponse(BaseModel):
    """Contractual `DocumentListItem` schema returned inside `DocumentPage` (E02)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    docType: DocumentType
    version: int = Field(ge=1)
    mediaType: AllowedMediaType
    sizeBytes: int = Field(ge=MIN_DOCUMENT_SIZE_BYTES, le=MAX_DOCUMENT_SIZE_BYTES)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    pages: int | None = Field(default=None, ge=MIN_PDF_PAGES, le=MAX_PDF_PAGES)
    originalName: str = Field(min_length=1, max_length=500)
    uploadedAt: str
    active: bool

    @model_validator(mode="after")
    def _validate_pages_by_media_type(self) -> "DocumentListItemResponse":
        if self.mediaType == AllowedMediaType.PDF:
            if self.pages is None:
                raise ValueError("Los documentos PDF requieren un conteo de páginas entre 1 y 10.")
        elif self.pages is not None:
            raise ValueError("Las imágenes JPEG/PNG deben informar pages=None.")
        return self


class DocumentPageResponse(BaseModel):
    """Contractual `DocumentPage` schema returned by `GET /api/v1/expedients/{id}/documents`."""

    model_config = ConfigDict(extra="forbid")

    items: list[DocumentListItemResponse]
    nextCursor: str | None = Field(default=None, min_length=1, max_length=512)
    expedientVersion: int = Field(ge=1)

    def to_contract_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
