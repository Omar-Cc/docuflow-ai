"""SQLAlchemy repository for `documents`, revisions, and custody queries (IMP-011)."""

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentRevision, IdempotencyRequest, RevisionDocument


class DocumentRepository:
    """Persistence queries on `documents` and `document_revisions`/`revision_documents`."""

    @staticmethod
    def get_by_id(session: Session, document_id: str) -> Document | None:
        return session.get(Document, document_id)

    @staticmethod
    def create(session: Session, document: Document) -> Document:
        session.add(document)
        session.flush()
        return document

    @staticmethod
    def get_next_version_no(
        session: Session,
        *,
        expedient_id: str,
        doc_type: str,
    ) -> int:
        """Return the next append-only version number (`MAX(version_no) + 1`) for a slot."""
        stmt = select(func.coalesce(func.max(Document.version_no), 0)).where(
            Document.expedient_id == expedient_id,
            Document.doc_type == doc_type,
        )
        current_max = int(session.scalar(stmt) or 0)
        return current_max + 1

    @staticmethod
    def get_latest_document_ids_by_slot(session: Session, *, expedient_id: str) -> set[str]:
        """Return IDs of the highest `version_no` document per `doc_type` slot."""
        latest_subq = (
            select(
                Document.doc_type.label("doc_type"),
                func.max(Document.version_no).label("max_version_no"),
            )
            .where(Document.expedient_id == expedient_id)
            .group_by(Document.doc_type)
            .subquery()
        )
        stmt = select(Document.id).join(
            latest_subq,
            and_(
                Document.expedient_id == expedient_id,
                Document.doc_type == latest_subq.c.doc_type,
                Document.version_no == latest_subq.c.max_version_no,
            ),
        )
        return set(session.scalars(stmt).all())

    @staticmethod
    def get_revision_for_expedient(
        session: Session,
        *,
        expedient_id: str,
        revision_id: str,
    ) -> DocumentRevision | None:
        stmt = select(DocumentRevision).where(
            DocumentRevision.id == revision_id,
            DocumentRevision.expedient_id == expedient_id,
        )
        return session.scalar(stmt)

    @staticmethod
    def get_current_revision(
        session: Session,
        *,
        expedient_id: str,
        current_revision_no: int | None,
    ) -> DocumentRevision | None:
        if current_revision_no is None:
            return None
        stmt = select(DocumentRevision).where(
            DocumentRevision.expedient_id == expedient_id,
            DocumentRevision.revision_no == current_revision_no,
        )
        return session.scalar(stmt)

    @staticmethod
    def get_revision_document_ids(session: Session, *, revision_id: str) -> set[str]:
        stmt = select(RevisionDocument.document_id).where(
            RevisionDocument.revision_id == revision_id
        )
        return set(session.scalars(stmt).all())

    @staticmethod
    def get_all_submitted_document_ids(session: Session, *, expedient_id: str) -> set[str]:
        """Return IDs of all documents pinned in at least one submitted revision."""
        stmt = select(RevisionDocument.document_id).where(
            RevisionDocument.expedient_id == expedient_id
        )
        return set(session.scalars(stmt).all())

    @staticmethod
    def is_document_in_any_revision(
        session: Session,
        *,
        expedient_id: str,
        document_id: str,
    ) -> bool:
        stmt = (
            select(RevisionDocument.document_id)
            .where(
                RevisionDocument.expedient_id == expedient_id,
                RevisionDocument.document_id == document_id,
            )
            .limit(1)
        )
        return session.scalar(stmt) is not None

    @staticmethod
    def list_documents(
        session: Session,
        *,
        expedient_id: str,
        allowed_document_ids: set[str] | None,
        doc_type: str | None = None,
        cursor_uploaded_at: str | None = None,
        cursor_id: str | None = None,
        limit: int = 25,
    ) -> list[Document]:
        """Query authorized documents ordered by `(uploaded_at DESC, id DESC)` with keyset."""
        if allowed_document_ids is not None and not allowed_document_ids:
            return []

        stmt = select(Document).where(Document.expedient_id == expedient_id)
        if allowed_document_ids is not None:
            stmt = stmt.where(Document.id.in_(allowed_document_ids))
        if doc_type is not None:
            stmt = stmt.where(Document.doc_type == doc_type)

        if cursor_uploaded_at is not None and cursor_id is not None:
            stmt = stmt.where(
                or_(
                    Document.uploaded_at < cursor_uploaded_at,
                    and_(
                        Document.uploaded_at == cursor_uploaded_at,
                        Document.id < cursor_id,
                    ),
                )
            )

        stmt = stmt.order_by(Document.uploaded_at.desc(), Document.id.desc()).limit(limit + 1)
        return list(session.scalars(stmt).all())

    @staticmethod
    def list_all_storage_keys(session: Session) -> set[str]:
        """Return every referenced `storage_key` in `documents` for safe orphan reconciliation."""
        return set(session.scalars(select(Document.storage_key)).all())

    @staticmethod
    def has_unexpired_idempotency_record(
        session: Session,
        *,
        principal_key: str,
        operation_key: str,
        idempotency_key: str,
        now_iso: str,
    ) -> bool:
        stmt = (
            select(IdempotencyRequest.idempotency_key)
            .where(
                IdempotencyRequest.principal_key == principal_key,
                IdempotencyRequest.operation_key == operation_key,
                IdempotencyRequest.idempotency_key == idempotency_key,
                IdempotencyRequest.expires_at > now_iso,
            )
            .limit(1)
        )
        return session.scalar(stmt) is not None
