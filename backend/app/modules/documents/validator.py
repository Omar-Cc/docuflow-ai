"""Real content validation, hostile file controls, and filename sanitization (IMP-011).

Enforces RN-004, D10 (PyMuPDF), D12 (10,000,000 bytes, 10 PDF pages), D15 (Pillow), A06:
- Never trusts extension, declared Content-Type, or client filename alone.
- Validates magic bytes, parser integrity, encryption, page limits, and image pixel limits.
- Rejects MIME spoofing and deceptive file extensions with HTTP 415 UNSUPPORTED_MEDIA.
- Rejects empty, corrupt, encrypted PDFs, >10-page PDFs, and hostile image bombs with 422.
"""

import re
import warnings
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import pymupdf
from PIL import Image, ImageFile, UnidentifiedImageError

from app.core.constants import (
    MAX_DOCUMENT_SIZE_BYTES,
    MAX_PDF_PAGES,
    MIN_DOCUMENT_SIZE_BYTES,
    MIN_PDF_PAGES,
    AllowedMediaType,
)
from app.core.errors import FileTooLargeError, UnsupportedMediaError, ValidationDomainError

# Conservative resource bounds to block decompression bombs & hostile coordinate vectors
MAX_IMAGE_DIMENSION_PX = 12_000
MAX_IMAGE_PIXELS = 40_000_000
MAX_PDF_PAGE_DIMENSION_PT = 25_000.0
MAX_ORIGINAL_NAME_LENGTH = 255

_PDF_MAGIC = b"%PDF-"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"

_GENERIC_DECLARED_MIMES = frozenset({"", "application/octet-stream", "binary/octet-stream"})

_EXT_TO_MEDIA_TYPE: dict[str, AllowedMediaType] = {
    ".pdf": AllowedMediaType.PDF,
    ".jpg": AllowedMediaType.JPEG,
    ".jpeg": AllowedMediaType.JPEG,
    ".png": AllowedMediaType.PNG,
}

_MEDIA_TYPE_TO_DEFAULT_NAME: dict[AllowedMediaType, str] = {
    AllowedMediaType.PDF: "documento.pdf",
    AllowedMediaType.JPEG: "documento.jpg",
    AllowedMediaType.PNG: "documento.png",
}

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_DISPOSITION_UNSAFE_RE = re.compile(r"[^A-Za-z0-9._\- ]+")


@dataclass(frozen=True)
class ValidatedDocumentMetadata:
    """Verified binary metadata derived strictly from actual file bytes and parsers."""

    media_type: AllowedMediaType
    size_bytes: int
    sha256: str
    pages: int | None
    original_name: str


def _extract_raw_basename(raw_filename: str | None) -> str:
    """Strip control chars, null bytes, and directory/drive traversal components."""
    if not raw_filename:
        return ""
    cleaned = _CONTROL_CHARS_RE.sub("", raw_filename)
    segments = [seg for seg in re.split(r"[/\\]+", cleaned) if seg and seg not in {".", ".."}]
    if not segments:
        return ""
    candidate = segments[-1].strip()
    # Strip Windows drive prefixes if someone supplied e.g. "C:file.pdf"
    if len(candidate) >= 2 and candidate[1] == ":" and candidate[0].isalpha():
        candidate = candidate[2:].lstrip()
    candidate = candidate.replace('"', "").replace(";", "_").strip(" .")
    return candidate


def _extract_declared_extension(raw_filename: str | None) -> str | None:
    """Extract lowercase extension (including dot) from the sanitized basename, if any."""
    basename = _extract_raw_basename(raw_filename)
    if not basename or "." not in basename:
        return None
    suffix = Path(basename).suffix.lower()
    return suffix if suffix else None


def sanitize_original_name(raw_filename: str | None, media_type: AllowedMediaType) -> str:
    """Produce a safe display-only original filename bounded to 1..255 chars (no paths/CRLF)."""
    basename = _extract_raw_basename(raw_filename)
    if not basename:
        return _MEDIA_TYPE_TO_DEFAULT_NAME[media_type]

    if len(basename) > MAX_ORIGINAL_NAME_LENGTH:
        suffix = Path(basename).suffix[:16]
        stem_budget = MAX_ORIGINAL_NAME_LENGTH - len(suffix)
        basename = f"{basename[:stem_budget].rstrip(' .')}{suffix}"
        if not basename or basename == suffix:
            return _MEDIA_TYPE_TO_DEFAULT_NAME[media_type]
    return basename


def build_safe_content_disposition(original_name: str, media_type: AllowedMediaType) -> str:
    """Build a safe inline Content-Disposition header immune to header injection."""
    safe_display = sanitize_original_name(original_name, media_type)
    ascii_fallback = _DISPOSITION_UNSAFE_RE.sub("_", safe_display).strip(" ._")
    if not ascii_fallback:
        ascii_fallback = _MEDIA_TYPE_TO_DEFAULT_NAME[media_type]
    encoded_utf8 = quote(safe_display, safe="")
    if ascii_fallback == safe_display:
        return f'inline; filename="{ascii_fallback}"'
    return f"inline; filename=\"{ascii_fallback}\"; filename*=UTF-8''{encoded_utf8}"


def _detect_magic_media_type(header_bytes: bytes) -> AllowedMediaType | None:
    if header_bytes.startswith(_PDF_MAGIC):
        return AllowedMediaType.PDF
    if header_bytes.startswith(_PNG_MAGIC):
        return AllowedMediaType.PNG
    if header_bytes.startswith(_JPEG_MAGIC):
        return AllowedMediaType.JPEG
    return None


def _validate_declared_mime_and_extension(
    *,
    detected: AllowedMediaType,
    declared_content_type: str | None,
    raw_filename: str | None,
) -> None:
    """Reject spoofed MIME headers and deceptive file extensions (RN-004)."""
    normalized_declared = (declared_content_type or "").split(";", 1)[0].strip().lower()
    if normalized_declared not in _GENERIC_DECLARED_MIMES:
        if normalized_declared != detected.value:
            raise UnsupportedMediaError()

    declared_ext = _extract_declared_extension(raw_filename)
    if declared_ext is not None:
        expected_by_ext = _EXT_TO_MEDIA_TYPE.get(declared_ext)
        if expected_by_ext != detected:
            raise UnsupportedMediaError()


def _validate_pdf_file(file_path: Path) -> int:
    """Validate a PDF via PyMuPDF (D10): readable, unencrypted, 1..10 pages, finite geometry."""
    # File size is already capped at <= 10,000,000 bytes. Passing in-memory bytes avoids
    # PyMuPDF holding an OS file handle in exception frames on Windows when parsing fails.
    with file_path.open("rb") as fh:
        pdf_bytes = fh.read()

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        raise ValidationDomainError(
            message="Invariante o campo inválido",
            field="file",
            field_code="CORRUPT_PDF",
        ) from None

    try:
        if not getattr(doc, "is_pdf", False):
            raise UnsupportedMediaError()

        metadata = doc.metadata or {}
        has_encryption_meta = bool(metadata.get("encryption"))
        encrypt_trailer_type = (
            doc.xref_get_key(-1, "Encrypt")[0] if hasattr(doc, "xref_get_key") else "null"
        )
        if (
            getattr(doc, "is_encrypted", False)
            or getattr(doc, "needs_pass", False)
            or has_encryption_meta
            or encrypt_trailer_type != "null"
        ):
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="file",
                field_code="ENCRYPTED_PDF",
            )

        page_count = int(doc.page_count)
        if page_count < MIN_PDF_PAGES:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="file",
                field_code="CORRUPT_PDF",
            )
        if page_count > MAX_PDF_PAGES:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="file",
                field_code="PDF_TOO_MANY_PAGES",
            )

        for page_index in range(page_count):
            try:
                page = doc.load_page(page_index)
                rect = page.rect
                if (
                    rect.width <= 0
                    or rect.height <= 0
                    or rect.width > MAX_PDF_PAGE_DIMENSION_PT
                    or rect.height > MAX_PDF_PAGE_DIMENSION_PT
                ):
                    raise ValidationDomainError(
                        message="Invariante o campo inválido",
                        field="file",
                        field_code="HOSTILE_PDF_DIMENSIONS",
                    )
                # Exercise parser readability without rendering full bitmaps or running OCR
                _ = page.get_text("text")
            except ValidationDomainError:
                raise
            except Exception as exc:
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="file",
                    field_code="CORRUPT_PDF",
                ) from exc

        return page_count
    finally:
        doc.close()


def _validate_image_file(file_path: Path, expected: AllowedMediaType) -> None:
    """Validate a JPEG or PNG image via Pillow (D15) with strict pixel/dimension bomb guards."""
    expected_pillow_format = "JPEG" if expected == AllowedMediaType.JPEG else "PNG"
    ImageFile.LOAD_TRUNCATED_IMAGES = False

    previous_max_pixels = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            # Pass 1: inspect format, check dimensions before pixel allocation, verify structure
            try:
                with Image.open(file_path, formats=("JPEG", "PNG")) as img:
                    if img.format != expected_pillow_format:
                        raise UnsupportedMediaError()
                    width, height = img.size
                    if width < 1 or height < 1:
                        raise ValidationDomainError(
                            message="Invariante o campo inválido",
                            field="file",
                            field_code="CORRUPT_IMAGE",
                        )
                    if (
                        width > MAX_IMAGE_DIMENSION_PX
                        or height > MAX_IMAGE_DIMENSION_PX
                        or (width * height) > MAX_IMAGE_PIXELS
                    ):
                        raise ValidationDomainError(
                            message="Invariante o campo inválido",
                            field="file",
                            field_code="IMAGE_DIMENSIONS_EXCEEDED",
                        )
                    img.verify()
            except (UnsupportedMediaError, ValidationDomainError):
                raise
            except (Image.DecompressionBombError, Image.DecompressionBombWarning):
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="file",
                    field_code="IMAGE_DIMENSIONS_EXCEEDED",
                ) from None
            except (UnidentifiedImageError, SyntaxError, ValueError, OSError):
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="file",
                    field_code="CORRUPT_IMAGE",
                ) from None

            # Pass 2: reopen and fully decode pixel stream to catch truncated/corrupt payloads
            try:
                with Image.open(file_path, formats=("JPEG", "PNG")) as img_decode:
                    img_decode.load()
            except (Image.DecompressionBombError, Image.DecompressionBombWarning):
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="file",
                    field_code="IMAGE_DIMENSIONS_EXCEEDED",
                ) from None
            except (UnidentifiedImageError, SyntaxError, ValueError, OSError):
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="file",
                    field_code="CORRUPT_IMAGE",
                ) from None
    finally:
        Image.MAX_IMAGE_PIXELS = previous_max_pixels


def validate_staged_document(
    *,
    temp_path: Path,
    size_bytes: int,
    sha256: str,
    raw_filename: str | None,
    declared_content_type: str | None,
) -> ValidatedDocumentMetadata:
    """Run full byte-level and parser-level validation against a closed staged file."""
    if size_bytes < MIN_DOCUMENT_SIZE_BYTES:
        raise ValidationDomainError(
            message="Invariante o campo inválido",
            field="file",
            field_code="EMPTY_FILE",
        )
    if size_bytes > MAX_DOCUMENT_SIZE_BYTES:
        raise FileTooLargeError()

    with temp_path.open("rb") as fh:
        header = fh.read(16)

    detected = _detect_magic_media_type(header)
    if detected is None:
        raise UnsupportedMediaError()

    _validate_declared_mime_and_extension(
        detected=detected,
        declared_content_type=declared_content_type,
        raw_filename=raw_filename,
    )

    pages: int | None
    if detected == AllowedMediaType.PDF:
        pages = _validate_pdf_file(temp_path)
    else:
        _validate_image_file(temp_path, detected)
        pages = None

    original_name = sanitize_original_name(raw_filename, detected)
    return ValidatedDocumentMetadata(
        media_type=detected,
        size_bytes=size_bytes,
        sha256=sha256,
        pages=pages,
        original_name=original_name,
    )
