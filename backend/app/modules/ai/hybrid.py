"""Hybrid digital + multimodal document preparation using PyMuPDF (D09 / D10).

Strategy:
- PDF documents: inspect page-by-page text via PyMuPDF (`fitz`).
  * If digital text has sufficient meaningful characters across pages (and no page is an
    image-only scan lacking text), use `DIGITAL_TEXT` mode with explicit `--- PAGE N ---`
    delimiters so page references remain accurate and token cost stays minimal.
  * Otherwise (scanned / image-heavy PDF), fall back to `MULTIMODAL_BYTES` passing the
    original PDF bytes directly to Gemini.
- JPEG / PNG documents: always `MULTIMODAL_BYTES` with `page_count = 1`.
"""

from __future__ import annotations

import pymupdf

from app.core.constants import AllowedMediaType, DocumentType
from app.modules.ai.ports import AiPermanentError, PreparedDocumentInput

_MIN_ALNUM_CHARS_PER_DIGITAL_PAGE = 20


def _alnum_count(text: str) -> int:
    return sum(1 for ch in text if ch.isalnum())


def prepare_document_input(
    *,
    document_id: str,
    revision_id: str,
    attempt_id: str,
    expected_doc_type: DocumentType,
    media_type: AllowedMediaType,
    pages: int | None,
    raw_bytes: bytes,
) -> PreparedDocumentInput:
    """Build a hybrid digital-text or multimodal-bytes input from custody bytes."""
    if not raw_bytes:
        raise AiPermanentError(code="INVALID_DOCUMENT", detail="Archivo vacío en custodia.")

    if media_type in {AllowedMediaType.JPEG, AllowedMediaType.PNG}:
        return PreparedDocumentInput(
            document_id=document_id,
            revision_id=revision_id,
            attempt_id=attempt_id,
            expected_doc_type=expected_doc_type,
            media_type=media_type,
            page_count=1,
            extraction_mode="MULTIMODAL_BYTES",
            raw_bytes=raw_bytes,
        )

    if media_type == AllowedMediaType.PDF:
        try:
            with pymupdf.open(stream=raw_bytes, filetype="pdf") as pdf_doc:
                actual_pages = len(pdf_doc)
                if actual_pages < 1 or actual_pages > 10:
                    raise AiPermanentError(
                        code="INVALID_DOCUMENT",
                        detail="Número de páginas PDF fuera de rango.",
                    )
                page_texts: list[str] = []
                all_pages_digital = True
                for page in pdf_doc:
                    extracted = (page.get_text("text") or "").strip()
                    page_texts.append(extracted)
                    if _alnum_count(extracted) < _MIN_ALNUM_CHARS_PER_DIGITAL_PAGE:
                        all_pages_digital = False
        except AiPermanentError:
            raise
        except Exception as exc:
            raise AiPermanentError(
                code="INVALID_DOCUMENT",
                detail=f"No se pudo abrir PDF en custodia: {type(exc).__name__}",
            ) from exc

        resolved_pages = pages if (pages is not None and 1 <= pages <= 10) else actual_pages
        if all_pages_digital and any(page_texts):
            return PreparedDocumentInput(
                document_id=document_id,
                revision_id=revision_id,
                attempt_id=attempt_id,
                expected_doc_type=expected_doc_type,
                media_type=media_type,
                page_count=resolved_pages,
                extraction_mode="DIGITAL_TEXT",
                page_texts=tuple(page_texts),
                raw_bytes=None,
            )

        return PreparedDocumentInput(
            document_id=document_id,
            revision_id=revision_id,
            attempt_id=attempt_id,
            expected_doc_type=expected_doc_type,
            media_type=media_type,
            page_count=resolved_pages,
            extraction_mode="MULTIMODAL_BYTES",
            page_texts=tuple(page_texts),
            raw_bytes=raw_bytes,
        )

    raise AiPermanentError(code="INVALID_DOCUMENT", detail="Tipo de medio no soportado.")
