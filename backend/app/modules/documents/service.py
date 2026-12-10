"""Core Document Custody service: upload, validation, versioning, E02, content access (IMP-011).

Architectural guarantees:
- Zero SQLite transactions held open during multipart streaming or PyMuPDF/Pillow validation.
- Strict enforcement of OpenAPI v1.0.0, RN-004, RN-006, RN-020, A04 (If-Match/ETag/CAS),
  A05 (24h REST idempotency replay before stale-version rejection), and authorization-matrix.md.
- Non-overwriting atomic blob promotion + immediate rollback compensation + safe startup
  orphan reconciliation that never deletes any original referenced in SQLite.
"""

import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

from sqlalchemy import inspect as sa_inspect
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.config import Settings
from app.core.constants import AllowedMediaType, DocumentType, PublicState
from app.core.errors import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    StaleVersionError,
    ValidationDomainError,
)
from app.core.etag import assert_matching_version, format_etag, parse_if_match
from app.core.idempotency import (
    compute_request_hash,
    parse_idempotency_key,
    record_idempotency,
    resolve_idempotency,
)
from app.core.logging import get_correlation_id, get_logger
from app.core.pagination import CursorCodec
from app.core.time import format_utc_iso, utc_now
from app.db.models import Document, Expedient
from app.db.session import DatabaseManager
from app.modules.documents.audit import (
    audit_document_content_accessed,
    audit_document_upload_rejected,
    audit_document_uploaded,
    audit_orphans_reconciled,
)
from app.modules.documents.multipart import StagedMultipartUpload
from app.modules.documents.repository import DocumentRepository
from app.modules.documents.schemas import (
    DocumentListItemResponse,
    DocumentPageResponse,
    DocumentResponse,
)
from app.modules.documents.storage import (
    BlobNotFoundError,
    DocumentStorage,
    OrphanReconciliationReport,
    StorageError,
    StorageSecurityError,
)
from app.modules.documents.validator import (
    ValidatedDocumentMetadata,
    build_safe_content_disposition,
    validate_staged_document,
)
from app.modules.expedients.repository import ExpedientRepository
from app.modules.identity.audit import audit_access_denied
from app.modules.identity.dependencies import (
    authorize_document_or_raise,
    authorize_expedient_or_raise,
)
from app.modules.identity.policies import ExpedientAction
from app.modules.identity.schemas import AuthenticatedHuman
from app.modules.procedures.repository import ProcedureRepository

logger = get_logger(__name__)

_OP_LIST_DOCUMENTS = "listExpedientDocuments"
_MUTABLE_UPLOAD_STATES = frozenset({PublicState.BORRADOR.value, PublicState.OBSERVADO.value})
_MAX_SQLITE_CONTENTION_RETRIES = 6


def _upload_operation_key(expedient_id: str) -> str:
    return f"POST:/api/v1/expedients/{expedient_id}/documents"


def _is_sqlite_lock_error(exc: OperationalError) -> bool:
    detail = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return "locked" in detail or "busy" in detail


def _is_document_version_collision(exc: IntegrityError) -> bool:
    detail = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return (
        "uq_documents_expedient_doc_type_version" in detail
        or "documents.expedient_id, documents.doc_type, documents.version_no" in detail
    )


def _is_idempotency_pk_collision(exc: IntegrityError) -> bool:
    detail = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return "idempotency_requests" in detail


class _CasLostCheckReplay(Exception):
    """Internal signal to exit a stale SQLite snapshot and check for a winning replay."""


@dataclass(frozen=True)
class UploadPrecheckContext:
    """Validated pre-stream upload context (headers + ownership verified before body I/O)."""

    expedient_id: str
    procedure_code: str
    expected_version: int
    idempotency_key: str
    principal_key: str
    operation_key: str


@dataclass(frozen=True)
class DocumentContentStream:
    """Authorized binary content handle ready to be streamed by the HTTP layer."""

    media_type: AllowedMediaType
    size_bytes: int
    content_disposition: str
    chunks: Iterator[bytes]


class DocumentCustodyService:
    """Orchestrates document validation, atomic storage custody, versioning, E02, and streaming."""

    def __init__(
        self,
        *,
        settings: Settings,
        db_manager: DatabaseManager,
        storage: DocumentStorage,
        cursor_codec: CursorCodec,
    ) -> None:
        self.settings = settings
        self.db_manager = db_manager
        self.storage = storage
        self.cursor_codec = cursor_codec

    def precheck_upload(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        if_match_raw: str | None,
        idempotency_key_raw: str | None,
        request_path: str,
        correlation_id: str | None = None,
    ) -> UploadPrecheckContext:
        """Verify ownership, headers, and fast-fail non-replay state/version mismatches."""
        expedient_id_str = str(expedient_id)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.MUTATE_AS_OWNER,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )
        assert expedient is not None

        expected_version = parse_if_match(if_match_raw)
        idempotency_key = parse_idempotency_key(idempotency_key_raw)
        principal_key = f"human:{actor.id}"
        operation_key = _upload_operation_key(expedient_id_str)

        # Only fast-fail on state or stale ETag when NO unexpired idempotency entry exists.
        # Per data-model.md (A05), an exact matching replay must be served even though the
        # original upload itself incremented `expedient.version`.
        now_iso = format_utc_iso(utc_now())
        with self.db_manager.read_session() as session:
            has_replay_candidate = DocumentRepository.has_unexpired_idempotency_record(
                session,
                principal_key=principal_key,
                operation_key=operation_key,
                idempotency_key=idempotency_key,
                now_iso=now_iso,
            )

        if not has_replay_candidate:
            if expedient.state not in _MUTABLE_UPLOAD_STATES:
                self._record_rejection_audit(
                    actor_user_id=actor.id,
                    expedient_id=expedient.id,
                    reason_code=f"STATE_NOT_MUTABLE:{expedient.state}",
                    http_status=409,
                    correlation_id=resolved_corr,
                )
                raise ConflictError()
            if expected_version != expedient.version:
                self._record_rejection_audit(
                    actor_user_id=actor.id,
                    expedient_id=expedient.id,
                    reason_code="STALE_VERSION",
                    http_status=412,
                    correlation_id=resolved_corr,
                )
                raise StaleVersionError()

        return UploadPrecheckContext(
            expedient_id=expedient.id,
            procedure_code=expedient.procedure_code,
            expected_version=expected_version,
            idempotency_key=idempotency_key,
            principal_key=principal_key,
            operation_key=operation_key,
        )

    def complete_staged_upload(
        self,
        *,
        actor: AuthenticatedHuman,
        precheck: UploadPrecheckContext,
        staged: StagedMultipartUpload,
        correlation_id: str | None = None,
    ) -> tuple[DocumentResponse, int, str]:
        """Validate staged binary outside DB, promote blob atomically, and commit metadata."""
        resolved_corr = correlation_id or get_correlation_id()
        promoted_storage_key: str | None = None
        committed = False

        try:
            # 1. Validate docType against frozen enum & real catalog (no write tx open yet)
            try:
                doc_type = DocumentType(staged.doc_type_raw)
            except ValueError as exc:
                self._record_rejection_audit(
                    actor_user_id=actor.id,
                    expedient_id=precheck.expedient_id,
                    reason_code="INVALID_DOCUMENT_TYPE_ENUM",
                    http_status=422,
                    doc_type=staged.doc_type_raw[:64],
                    size_bytes=staged.size_bytes,
                    correlation_id=resolved_corr,
                )
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="INVALID_DOCUMENT_TYPE",
                ) from exc

            with self.db_manager.read_session() as session:
                requirement = ProcedureRepository.get_requirement(
                    session,
                    precheck.procedure_code,
                    doc_type.value,
                )
            if requirement is None:
                self._record_rejection_audit(
                    actor_user_id=actor.id,
                    expedient_id=precheck.expedient_id,
                    reason_code="DOC_TYPE_NOT_IN_PROCEDURE_CATALOG",
                    http_status=422,
                    doc_type=doc_type.value,
                    size_bytes=staged.size_bytes,
                    correlation_id=resolved_corr,
                )
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="INVALID_DOCUMENT_TYPE",
                )

            # 2. Validate actual bytes with PyMuPDF / Pillow OUTSIDE any SQLite transaction
            try:
                validated = validate_staged_document(
                    temp_path=staged.temp_path,
                    size_bytes=staged.size_bytes,
                    sha256=staged.sha256,
                    raw_filename=staged.raw_filename,
                    declared_content_type=staged.declared_content_type,
                )
            except AppError as exc:
                reason = exc.fields[0].code if exc.fields else exc.code
                self._record_rejection_audit(
                    actor_user_id=actor.id,
                    expedient_id=precheck.expedient_id,
                    reason_code=reason,
                    http_status=exc.status_code,
                    doc_type=doc_type.value,
                    size_bytes=staged.size_bytes,
                    correlation_id=resolved_corr,
                )
                raise

            request_hash = compute_request_hash(
                {
                    "expedientId": precheck.expedient_id,
                    "expectedVersion": precheck.expected_version,
                    "docType": doc_type.value,
                    "sha256": validated.sha256,
                    "mediaType": validated.media_type.value,
                    "sizeBytes": validated.size_bytes,
                    "originalName": validated.original_name,
                }
            )

            # 3. Fast check for exact idempotency replay BEFORE promoting a duplicate blob
            replay_hit = self._check_replay_before_promotion(
                actor=actor,
                precheck=precheck,
                request_hash=request_hash,
            )
            if replay_hit is not None:
                return replay_hit

            # 4. Promote staged temp file to immutable blob storage (non-overwriting)
            try:
                promoted_storage_key = self.storage.promote_temp_to_blob(
                    temp_path=staged.temp_path,
                    media_type=validated.media_type,
                )
            except StorageError as exc:
                logger.error(
                    "Document storage promotion failed",
                    extra={
                        "event": "document_storage_promotion_failed",
                        "expedient_id": precheck.expedient_id,
                        "error_type": type(exc).__name__,
                    },
                )
                raise ServiceUnavailableError() from exc

            # 5. Short atomic SQLite transaction (CAS + Document + RN-020 Audit + A05 Idempotency)
            response, status_code, etag, was_replayed = self._commit_upload_with_retries(
                actor=actor,
                precheck=precheck,
                doc_type=doc_type,
                validated=validated,
                storage_key=promoted_storage_key,
                request_hash=request_hash,
                correlation_id=resolved_corr,
            )
            if was_replayed:
                # A concurrent identical request won the race; discard our unused blob copy.
                self.storage.compensate_uncommitted_blob(promoted_storage_key)
                promoted_storage_key = None
            committed = True
            return response, status_code, etag
        except BaseException:
            if not committed and promoted_storage_key is not None:
                self.storage.compensate_uncommitted_blob(promoted_storage_key)
            raise
        finally:
            self.storage.cleanup_temp_file(staged.temp_path)

    def _check_replay_before_promotion(
        self,
        *,
        actor: AuthenticatedHuman,
        precheck: UploadPrecheckContext,
        request_hash: str,
    ) -> tuple[DocumentResponse, int, str] | None:
        now_dt = utc_now()
        with self.db_manager.transaction_scope() as session:
            replay = resolve_idempotency(
                session,
                principal_key=precheck.principal_key,
                operation_key=precheck.operation_key,
                idempotency_key=precheck.idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is None or replay.payload is None:
                return None
            if replay.resource_id is not None:
                existing_doc = DocumentRepository.get_by_id(session, replay.resource_id)
                if existing_doc is None or existing_doc.expedient_id != precheck.expedient_id:
                    raise ForbiddenError()
            replayed = DocumentResponse.model_validate(replay.payload)
            return replayed, replay.status_code, format_etag(replayed.expedientVersion)

    def _commit_upload_with_retries(
        self,
        *,
        actor: AuthenticatedHuman,
        precheck: UploadPrecheckContext,
        doc_type: DocumentType,
        validated: ValidatedDocumentMetadata,
        storage_key: str,
        request_hash: str,
        correlation_id: str,
    ) -> tuple[DocumentResponse, int, str, bool]:
        for attempt in range(_MAX_SQLITE_CONTENTION_RETRIES):
            try:
                return self._commit_upload_once(
                    actor=actor,
                    precheck=precheck,
                    doc_type=doc_type,
                    validated=validated,
                    storage_key=storage_key,
                    request_hash=request_hash,
                    correlation_id=correlation_id,
                )
            except _CasLostCheckReplay:
                # Re-check idempotency in a fresh transaction snapshot before declaring 412.
                replay_hit = self._check_replay_before_promotion(
                    actor=actor,
                    precheck=precheck,
                    request_hash=request_hash,
                )
                if replay_hit is not None:
                    replayed_resp, replayed_status, replayed_etag = replay_hit
                    return replayed_resp, replayed_status, replayed_etag, True
                raise StaleVersionError() from None
            except OperationalError as exc:
                if _is_sqlite_lock_error(exc) and attempt < _MAX_SQLITE_CONTENTION_RETRIES - 1:
                    time.sleep(0.015 * (attempt + 1))
                    continue
                raise ServiceUnavailableError() from exc
            except IntegrityError as exc:
                if (
                    _is_document_version_collision(exc) or _is_idempotency_pk_collision(exc)
                ) and attempt < _MAX_SQLITE_CONTENTION_RETRIES - 1:
                    time.sleep(0.01 * (attempt + 1))
                    continue
                raise

        raise ServiceUnavailableError()

    def _commit_upload_once(
        self,
        *,
        actor: AuthenticatedHuman,
        precheck: UploadPrecheckContext,
        doc_type: DocumentType,
        validated: ValidatedDocumentMetadata,
        storage_key: str,
        request_hash: str,
        correlation_id: str,
    ) -> tuple[DocumentResponse, int, str, bool]:
        now_dt = utc_now()
        now_iso = format_utc_iso(now_dt)

        with self.db_manager.transaction_scope() as session:
            expedient = ExpedientRepository.get_by_id(session, precheck.expedient_id)
            if expedient is None or expedient.owner_id != actor.id:
                raise NotFoundError()

            # A05: check idempotency inside the write transaction BEFORE rejecting stale version.
            replay = resolve_idempotency(
                session,
                principal_key=precheck.principal_key,
                operation_key=precheck.operation_key,
                idempotency_key=precheck.idempotency_key,
                request_hash=request_hash,
                now=now_dt,
            )
            if replay is not None and replay.payload is not None:
                if replay.resource_id is not None:
                    existing_doc = DocumentRepository.get_by_id(session, replay.resource_id)
                    if existing_doc is None or existing_doc.expedient_id != expedient.id:
                        raise ForbiddenError()
                replayed = DocumentResponse.model_validate(replay.payload)
                return replayed, replay.status_code, format_etag(replayed.expedientVersion), True

            if expedient.state not in _MUTABLE_UPLOAD_STATES:
                raise ConflictError()

            assert_matching_version(
                expected_version=precheck.expected_version,
                current_version=expedient.version,
            )

            if (
                ProcedureRepository.get_requirement(
                    session,
                    expedient.procedure_code,
                    doc_type.value,
                )
                is None
            ):
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="INVALID_DOCUMENT_TYPE",
                )

            next_version_no = DocumentRepository.get_next_version_no(
                session,
                expedient_id=expedient.id,
                doc_type=doc_type.value,
            )

            bumped = ExpedientRepository.bump_version_cas(
                session,
                expedient_id=expedient.id,
                expected_version=precheck.expected_version,
                updated_at=now_iso,
            )
            if not bumped:
                raise _CasLostCheckReplay()

            new_expedient_version = precheck.expected_version + 1
            document_id = str(uuid.uuid4())
            document = Document(
                id=document_id,
                expedient_id=expedient.id,
                procedure_code=expedient.procedure_code,
                doc_type=doc_type.value,
                version_no=next_version_no,
                storage_key=storage_key,
                original_name=validated.original_name,
                sha256=validated.sha256,
                media_type=validated.media_type.value,
                size_bytes=validated.size_bytes,
                pages=validated.pages,
                uploaded_by=actor.id,
                uploaded_at=now_iso,
            )
            DocumentRepository.create(session, document)

            audit_document_uploaded(
                session,
                actor_user_id=actor.id,
                expedient=expedient,
                document=document,
                new_expedient_version=new_expedient_version,
                correlation_id=correlation_id,
                occurred_at=now_iso,
            )

            response = DocumentResponse(
                id=document.id,
                docType=DocumentType(document.doc_type),
                version=document.version_no,
                mediaType=AllowedMediaType(document.media_type),
                sizeBytes=document.size_bytes,
                sha256=document.sha256,
                pages=document.pages,
                expedientVersion=new_expedient_version,
            )

            record_idempotency(
                session,
                principal_key=precheck.principal_key,
                operation_key=precheck.operation_key,
                idempotency_key=precheck.idempotency_key,
                request_hash=request_hash,
                status_code=201,
                resource_id=document.id,
                response_payload=response.to_contract_dict(),
                now=now_dt,
            )

        logger.info(
            "Document version stored in custody",
            extra={
                "event": "document_stored",
                "expedient_id": precheck.expedient_id,
                "document_id": response.id,
                "doc_type": response.docType.value,
                "doc_version": response.version,
                "media_type": response.mediaType.value,
                "size_bytes": response.sizeBytes,
                "expedient_version": response.expedientVersion,
            },
        )
        return response, 201, format_etag(response.expedientVersion), False

    def list_expedient_documents(
        self,
        *,
        actor: AuthenticatedHuman,
        expedient_id: uuid.UUID,
        cursor: str | None,
        limit: int,
        revision_id: uuid.UUID | None,
        doc_type: DocumentType | None,
        include_versions: bool,
        request_path: str,
    ) -> DocumentPageResponse:
        """List authorized documents and versions for an expedient (E02 / RF-005 / RN-006)."""
        expedient_id_str = str(expedient_id)
        revision_id_str = str(revision_id) if revision_id is not None else None

        with self.db_manager.read_session() as session:
            expedient = ExpedientRepository.get_by_id(session, expedient_id_str)

        authorize_expedient_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            resource=expedient,
            action=ExpedientAction.VIEW_DETAIL,
            request_path=request_path,
            requested_resource_id=expedient_id_str,
        )
        assert expedient is not None

        if revision_id_str is not None and include_versions:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="includeVersions",
                field_code="REVISION_AND_INCLUDE_VERSIONS_CONFLICT",
            )

        scope = {
            "expedientId": expedient.id,
            "revisionId": revision_id_str,
            "docType": doc_type.value if doc_type else None,
            "includeVersions": include_versions,
        }
        cursor_uploaded_at: str | None = None
        cursor_id: str | None = None
        if cursor is not None:
            keyset = self.cursor_codec.decode(
                cursor,
                expected_operation=_OP_LIST_DOCUMENTS,
                expected_actor_id=actor.id,
                expected_actor_role=actor.role.value,
                expected_scope=scope,
            )
            if len(keyset) != 2 or not isinstance(keyset[0], str) or not isinstance(keyset[1], str):
                raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
            cursor_uploaded_at, cursor_id = keyset[0], keyset[1]

        with self.db_manager.read_session() as session:
            refreshed = ExpedientRepository.get_by_id(session, expedient.id)
            if refreshed is None:
                raise NotFoundError()

            is_owner = refreshed.owner_id == actor.id
            active_ids: set[str]
            allowed_ids: set[str] | None

            if revision_id_str is not None:
                revision = DocumentRepository.get_revision_for_expedient(
                    session,
                    expedient_id=refreshed.id,
                    revision_id=revision_id_str,
                )
                if revision is None:
                    raise NotFoundError()
                active_ids = DocumentRepository.get_revision_document_ids(
                    session,
                    revision_id=revision.id,
                )
                allowed_ids = active_ids
            elif is_owner and refreshed.state in _MUTABLE_UPLOAD_STATES:
                # Owner in BORRADOR/OBSERVADO sees latest saved version per slot as active.
                active_ids = DocumentRepository.get_latest_document_ids_by_slot(
                    session,
                    expedient_id=refreshed.id,
                )
                allowed_ids = None if include_versions else active_ids
            else:
                # Non-owner (assigned evaluator/admin) or owner outside mutable states:
                # active selection is the current submitted revision snapshot.
                current_rev = DocumentRepository.get_current_revision(
                    session,
                    expedient_id=refreshed.id,
                    current_revision_no=refreshed.current_revision_no,
                )
                active_ids = (
                    DocumentRepository.get_revision_document_ids(
                        session,
                        revision_id=current_rev.id,
                    )
                    if current_rev is not None
                    else set()
                )
                if include_versions:
                    if is_owner:
                        allowed_ids = None
                    else:
                        allowed_ids = DocumentRepository.get_all_submitted_document_ids(
                            session,
                            expedient_id=refreshed.id,
                        )
                else:
                    allowed_ids = active_ids

            rows = DocumentRepository.list_documents(
                session,
                expedient_id=refreshed.id,
                allowed_document_ids=allowed_ids,
                doc_type=doc_type.value if doc_type else None,
                cursor_uploaded_at=cursor_uploaded_at,
                cursor_id=cursor_id,
                limit=limit,
            )
            expedient_version = refreshed.version

        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor: str | None = None
        if has_more and page_rows:
            last = page_rows[-1]
            next_cursor = self.cursor_codec.encode(
                operation=_OP_LIST_DOCUMENTS,
                actor_id=actor.id,
                actor_role=actor.role.value,
                scope=scope,
                keyset=[last.uploaded_at, last.id],
            )

        items = [
            DocumentListItemResponse(
                id=doc.id,
                docType=DocumentType(doc.doc_type),
                version=doc.version_no,
                mediaType=AllowedMediaType(doc.media_type),
                sizeBytes=doc.size_bytes,
                sha256=doc.sha256,
                pages=doc.pages,
                originalName=doc.original_name,
                uploadedAt=doc.uploaded_at,
                active=(doc.id in active_ids),
            )
            for doc in page_rows
        ]
        return DocumentPageResponse(
            items=items,
            nextCursor=next_cursor,
            expedientVersion=expedient_version,
        )

    def open_document_content(
        self,
        *,
        actor: AuthenticatedHuman,
        document_id: uuid.UUID,
        request_path: str,
        correlation_id: str | None = None,
    ) -> DocumentContentStream:
        """Authorize access and open an immutable original document for bounded streaming."""
        document_id_str = str(document_id)
        resolved_corr = correlation_id or get_correlation_id()

        with self.db_manager.read_session() as session:
            document = DocumentRepository.get_by_id(session, document_id_str)
            expedient: Expedient | None = None
            in_submitted_revision = False
            if document is not None:
                expedient = ExpedientRepository.get_by_id(session, document.expedient_id)
                if expedient is not None and expedient.owner_id != actor.id:
                    in_submitted_revision = DocumentRepository.is_document_in_any_revision(
                        session,
                        expedient_id=expedient.id,
                        document_id=document.id,
                    )

        authorize_document_or_raise(
            db_manager=self.db_manager,
            actor=actor,
            expedient=expedient,
            document=document,
            request_path=request_path,
            requested_document_id=document_id_str,
        )
        assert document is not None
        assert expedient is not None

        # Non-owners (assigned evaluator / assigned admin) may access ONLY documents pinned
        # in a submitted revision, matching E02 and authorization-matrix.md.
        if expedient.owner_id != actor.id and not in_submitted_revision:
            with self.db_manager.transaction_scope() as session:
                audit_access_denied(
                    session,
                    actor_user_id=actor.id,
                    actor_role=actor.role,
                    reason="DOCUMENT_ACCESS:UNSUBMITTED_DRAFT_OUT_OF_SCOPE",
                    http_status=404,
                    request_path=request_path,
                    resource_type="document",
                    expedient_id=expedient.id,
                    subject_id=document.id,
                )
            raise NotFoundError()

        try:
            media_type = AllowedMediaType(document.media_type)
            chunks = self.storage.iter_blob_chunks(document.storage_key)
        except (ValueError, BlobNotFoundError, StorageSecurityError, StorageError) as exc:
            logger.error(
                "Authorized document blob unavailable in custody storage",
                extra={
                    "event": "document_blob_unavailable",
                    "document_id": document.id,
                    "expedient_id": expedient.id,
                    "error_type": type(exc).__name__,
                },
            )
            raise ServiceUnavailableError() from exc

        # Brief audit transaction BEFORE streaming bytes so SQLite stays closed during I/O
        try:
            with self.db_manager.transaction_scope() as session:
                audit_document_content_accessed(
                    session,
                    actor_user_id=actor.id,
                    actor_role=actor.role.value,
                    expedient=expedient,
                    document=document,
                    correlation_id=resolved_corr,
                )
        except BaseException:
            # Close opened file handle cleanly if audit fails
            close_fn = getattr(chunks, "close", None)
            if callable(close_fn):
                close_fn()
            raise

        return DocumentContentStream(
            media_type=media_type,
            size_bytes=document.size_bytes,
            content_disposition=build_safe_content_disposition(document.original_name, media_type),
            chunks=chunks,
        )

    def reconcile_orphans(
        self,
        *,
        min_age_seconds: float = 0.0,
    ) -> OrphanReconciliationReport | None:
        """Safely purge unreferenced blobs & stale temp files once `documents` table exists."""
        try:
            inspector = sa_inspect(self.db_manager.engine)
            if not inspector.has_table("documents"):
                return None
            with self.db_manager.read_session() as session:
                referenced = DocumentRepository.list_all_storage_keys(session)
        except Exception:
            logger.warning(
                "Skipping document orphan reconciliation because SQLite metadata is unavailable",
                extra={"event": "document_orphan_reconcile_skipped"},
            )
            return None

        report = self.storage.reconcile_orphans(
            referenced_storage_keys=referenced,
            min_age_seconds=min_age_seconds,
        )
        if report.orphans_removed > 0 or report.temp_files_removed > 0:
            try:
                with self.db_manager.transaction_scope() as session:
                    audit_orphans_reconciled(
                        session,
                        orphans_removed=report.orphans_removed,
                        temp_files_removed=report.temp_files_removed,
                        referenced_count=report.referenced_count,
                    )
            except Exception:
                logger.warning(
                    "Could not write orphan reconciliation audit record",
                    extra={"event": "document_orphan_reconcile_audit_failed"},
                )
            logger.info(
                "Document custody orphan reconciliation completed",
                extra={
                    "event": "document_orphans_reconciled",
                    "orphans_removed": report.orphans_removed,
                    "temp_files_removed": report.temp_files_removed,
                    "referenced_count": report.referenced_count,
                },
            )
        return report

    def _record_rejection_audit(
        self,
        *,
        actor_user_id: str,
        expedient_id: str | None,
        reason_code: str,
        http_status: int,
        doc_type: str | None = None,
        size_bytes: int | None = None,
        correlation_id: str | None = None,
    ) -> None:
        try:
            with self.db_manager.transaction_scope() as session:
                audit_document_upload_rejected(
                    session,
                    actor_user_id=actor_user_id,
                    expedient_id=expedient_id,
                    reason_code=reason_code,
                    http_status=http_status,
                    doc_type=doc_type,
                    size_bytes=size_bytes,
                    correlation_id=correlation_id,
                )
        except Exception:
            logger.warning(
                "Could not record rejected document upload audit",
                extra={"event": "document_rejection_audit_failed"},
            )
