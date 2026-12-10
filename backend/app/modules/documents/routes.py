"""Contractual document custody routes strictly matching OpenAPI v1.0.0 for IMP-011.

Implemented operations (IMP-011):
- POST /api/v1/expedients/{id}/documents (`operationId: uploadDocument`)
- GET  /api/v1/expedients/{id}/documents (`operationId: listExpedientDocuments`, E02)
- GET  /api/v1/documents/{id}/content    (`operationId: getDocumentContent`)

Explicitly NOT implemented per contract and scope:
- No physical deletion or destructive overwrite endpoints.
- No public/unauthenticated static file routes.
- No submission (`IMP-013`) or AI processing (`IMP-013`/`IMP-014`) routes.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.constants import DocumentType
from app.core.errors import AppError
from app.core.logging import get_correlation_id
from app.modules.documents.dependencies import get_document_service
from app.modules.documents.multipart import parse_bounded_document_upload
from app.modules.documents.service import DocumentCustodyService
from app.modules.identity.dependencies import get_current_human, require_human_roles
from app.modules.identity.policies import EXPEDIENT_SUBMIT_ROLES
from app.modules.identity.schemas import AuthenticatedHuman

router = APIRouter(prefix="/api/v1", tags=["Dominio"])


@router.post(
    "/expedients/{id}/documents",
    operation_id="uploadDocument",
    status_code=status.HTTP_201_CREATED,
    summary="Adjuntar documento",
)
async def upload_document(
    id: uuid.UUID,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: AuthenticatedHuman = Depends(require_human_roles(*EXPEDIENT_SUBMIT_ROLES)),  # noqa: B008
    document_service: DocumentCustodyService = Depends(get_document_service),  # noqa: B008
) -> JSONResponse:
    """Validate and store a new immutable document version for an expedient slot."""
    correlation_id = get_correlation_id()
    precheck = await run_in_threadpool(
        document_service.precheck_upload,
        actor=actor,
        expedient_id=id,
        if_match_raw=if_match,
        idempotency_key_raw=idempotency_key,
        request_path=request.url.path,
        correlation_id=correlation_id,
    )

    try:
        staged = await parse_bounded_document_upload(
            request,
            storage=document_service.storage,
        )
    except AppError as exc:
        reason = exc.fields[0].code if exc.fields else exc.code
        await run_in_threadpool(
            document_service._record_rejection_audit,
            actor_user_id=actor.id,
            expedient_id=precheck.expedient_id,
            reason_code=reason,
            http_status=exc.status_code,
            correlation_id=correlation_id,
        )
        raise

    response, status_code, etag = await run_in_threadpool(
        document_service.complete_staged_upload,
        actor=actor,
        precheck=precheck,
        staged=staged,
        correlation_id=correlation_id,
    )
    return JSONResponse(
        status_code=status_code,
        content=response.to_contract_dict(),
        headers={"ETag": etag},
    )


@router.get(
    "/expedients/{id}/documents",
    operation_id="listExpedientDocuments",
    status_code=status.HTTP_200_OK,
    summary="Listar documentos y versiones",
)
def list_expedient_documents(
    id: uuid.UUID,
    request: Request,
    cursor: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    revisionId: Annotated[uuid.UUID | None, Query()] = None,  # noqa: N803
    docType: Annotated[DocumentType | None, Query()] = None,  # noqa: N803
    includeVersions: Annotated[bool, Query()] = False,  # noqa: N803
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    document_service: DocumentCustodyService = Depends(get_document_service),  # noqa: B008
) -> JSONResponse:
    """List authorized documents and historical versions for an expedient (E02)."""
    page = document_service.list_expedient_documents(
        actor=actor,
        expedient_id=id,
        cursor=cursor,
        limit=limit,
        revision_id=revisionId,
        doc_type=docType,
        include_versions=includeVersions,
        request_path=request.url.path,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=page.to_contract_dict())


@router.get(
    "/documents/{id}/content",
    operation_id="getDocumentContent",
    status_code=status.HTTP_200_OK,
    summary="Consultar contenido original",
)
def get_document_content(
    id: uuid.UUID,
    request: Request,
    actor: AuthenticatedHuman = Depends(get_current_human),  # noqa: B008
    document_service: DocumentCustodyService = Depends(get_document_service),  # noqa: B008
) -> StreamingResponse:
    """Stream an authorized immutable original document with private no-store headers."""
    stream = document_service.open_document_content(
        actor=actor,
        document_id=id,
        request_path=request.url.path,
        correlation_id=get_correlation_id(),
    )
    return StreamingResponse(
        content=stream.chunks,
        status_code=status.HTTP_200_OK,
        media_type=stream.media_type.value,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": stream.content_disposition,
            "Content-Length": str(stream.size_bytes),
        },
    )
