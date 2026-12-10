"""FastAPI dependency providers for the document custody module (IMP-011)."""

from fastapi import Request

from app.core.errors import ServiceUnavailableError
from app.modules.documents.service import DocumentCustodyService


def get_document_service(request: Request) -> DocumentCustodyService:
    """Resolve the active `DocumentCustodyService` from FastAPI application state."""
    service: DocumentCustodyService | None = getattr(request.app.state, "document_service", None)
    if service is None:
        raise ServiceUnavailableError()
    return service
