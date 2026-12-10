"""Transactional sanitized RN-020 audit helpers for document custody operations (IMP-011).

Security invariants:
- Never stores document bytes, storage_key, physical filesystem paths, JWTs, or credentials.
- All mutation audits run inside the caller's active SQLite transaction (RN-020).
"""

from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.constants import AuditActorKind
from app.db.models import AuditLog, Document, Expedient


def audit_document_uploaded(
    session: Session,
    *,
    actor_user_id: str,
    expedient: Expedient,
    document: Document,
    new_expedient_version: int,
    correlation_id: str | None = None,
    occurred_at: str | None = None,
) -> AuditLog:
    """Record an immutable RN-020 audit event for a new or replacement document version."""
    action = "DOCUMENT_UPLOADED" if document.version_no == 1 else "DOCUMENT_VERSION_REPLACED"
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        expedient_id=expedient.id,
        subject_id=document.id,
        action=action,
        outcome="SUCCESS",
        correlation_id=correlation_id,
        occurred_at=occurred_at,
        details={
            "expedientCode": expedient.code,
            "expedientState": expedient.state,
            "expedientVersion": new_expedient_version,
            "procedureCode": expedient.procedure_code,
            "docType": document.doc_type,
            "versionNo": document.version_no,
            "mediaType": document.media_type,
            "sizeBytes": document.size_bytes,
            "sha256": document.sha256,
            "pages": document.pages,
            "originalName": document.original_name,
        },
    )


def audit_document_upload_rejected(
    session: Session,
    *,
    actor_user_id: str,
    expedient_id: str | None,
    reason_code: str,
    http_status: int,
    doc_type: str | None = None,
    size_bytes: int | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    """Record a sanitized audit entry when an upload fails validation, state, or version checks."""
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        expedient_id=expedient_id,
        subject_id=expedient_id,
        action="DOCUMENT_UPLOAD_REJECTED",
        outcome="DENIED" if http_status in {403, 404} else "REJECTED",
        correlation_id=correlation_id,
        details={
            "reasonCode": reason_code,
            "httpStatus": http_status,
            "docType": doc_type,
            "sizeBytes": size_bytes,
        },
    )


def audit_document_content_accessed(
    session: Session,
    *,
    actor_user_id: str,
    actor_role: str,
    expedient: Expedient,
    document: Document,
    correlation_id: str | None = None,
) -> AuditLog:
    """Record authorized retrieval of an immutable original document (no bytes or paths)."""
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.HUMAN,
        actor_user_id=actor_user_id,
        expedient_id=expedient.id,
        subject_id=document.id,
        action="DOCUMENT_CONTENT_ACCESSED",
        outcome="SUCCESS",
        correlation_id=correlation_id,
        details={
            "actorRole": actor_role,
            "expedientCode": expedient.code,
            "docType": document.doc_type,
            "versionNo": document.version_no,
            "mediaType": document.media_type,
            "sizeBytes": document.size_bytes,
            "sha256": document.sha256,
        },
    )


def audit_orphans_reconciled(
    session: Session,
    *,
    orphans_removed: int,
    temp_files_removed: int,
    referenced_count: int,
) -> AuditLog:
    """Record an internal custody reconciliation summary when unreferenced artifacts were purged."""
    return record_audit_event(
        session,
        actor_kind=AuditActorKind.INTERNAL,
        service_principal="system:document-custody",
        action="DOCUMENT_ORPHANS_RECONCILED",
        outcome="SUCCESS",
        details={
            "orphansRemoved": orphans_removed,
            "tempFilesRemoved": temp_files_removed,
            "referencedCount": referenced_count,
        },
    )
