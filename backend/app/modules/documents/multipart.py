"""Bounded streaming multipart/form-data parser for IMP-011 document uploads.

Security guarantees:
- Streams incoming ASGI chunks directly to a controlled `.tmp/` staging file via
  `python-multipart` (`MultipartParser`), avoiding unbounded RAM buffering.
- Computes SHA-256 and exact byte length in a single streaming pass.
- Aborts immediately with HTTP 413 (`FILE_TOO_LARGE`) as soon as either `Content-Length`,
  total multipart bytes, or file part bytes exceed ratified limits (`10,000,000` bytes).
- Enforces OpenAPI `DocumentUpload` (`additionalProperties: false`): strictly accepts
  only `docType` and `file` parts, rejecting extra or duplicate fields with HTTP 422.
- Guarantees temp file descriptor closure and `.tmp/` deletion on any failure.
"""

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from fastapi import Request
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import MultipartParser, parse_options_header

from app.core.constants import MAX_DOCUMENT_SIZE_BYTES
from app.core.errors import (
    BadRequestError,
    FileTooLargeError,
    ServiceUnavailableError,
    UnsupportedMediaError,
    ValidationDomainError,
)
from app.modules.documents.storage import DocumentStorage, StorageError

_MULTIPART_OVERHEAD_BYTES = 256 * 1024
_MAX_TOTAL_REQUEST_BYTES = MAX_DOCUMENT_SIZE_BYTES + _MULTIPART_OVERHEAD_BYTES
_MAX_DOCTYPE_BYTES = 128
_MAX_HEADER_BUFFER_BYTES = 8192
_ALLOWED_FORM_FIELDS = frozenset({"docType", "file"})


@dataclass(frozen=True)
class StagedMultipartUpload:
    """Result of bounded multipart streaming into a closed temporary staging file."""

    doc_type_raw: str
    raw_filename: str | None
    declared_content_type: str | None
    temp_path: Path
    size_bytes: int
    sha256: str


def _decode_bytes_safe(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


def _extract_filename_from_disposition(params: dict[bytes, bytes]) -> str | None:
    ext_value = params.get(b"filename*")
    if ext_value:
        decoded_ext = _decode_bytes_safe(ext_value).strip()
        if "''" in decoded_ext:
            charset_part, encoded_name = decoded_ext.split("''", 1)
            encoding = charset_part.split("'", 1)[0].strip() or "utf-8"
            try:
                return unquote(encoded_name, encoding=encoding, errors="replace")
            except LookupError:
                return unquote(encoded_name, encoding="utf-8", errors="replace")
        return unquote(decoded_ext)

    basic_value = params.get(b"filename")
    if basic_value is not None:
        return _decode_bytes_safe(basic_value)
    return None


def _write_all_bytes(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    total = len(view)
    while written < total:
        n = os.write(fd, view[written:])
        if n <= 0:
            raise StorageError("Escritura incompleta en archivo temporal.")
        written += n


async def parse_bounded_document_upload(
    request: Request,
    *,
    storage: DocumentStorage,
) -> StagedMultipartUpload:
    """Stream and parse a `multipart/form-data` `DocumentUpload` under strict byte limits."""
    raw_ct = request.headers.get("content-type")
    if not raw_ct:
        raise UnsupportedMediaError()

    media_type_bytes, ct_params = parse_options_header(raw_ct.encode("latin-1", errors="ignore"))
    if media_type_bytes.lower() != b"multipart/form-data":
        raise UnsupportedMediaError()

    boundary = ct_params.get(b"boundary")
    if not boundary:
        raise BadRequestError()

    raw_content_length = request.headers.get("content-length")
    if raw_content_length is not None:
        try:
            declared_length = int(raw_content_length.strip())
        except ValueError as exc:
            raise BadRequestError() from exc
        if declared_length < 0:
            raise BadRequestError()
        if declared_length > _MAX_TOTAL_REQUEST_BYTES:
            raise FileTooLargeError()

    # Mutable parser state isolated to this upload request
    current_field_buf = bytearray()
    current_value_buf = bytearray()
    part_headers: dict[bytes, bytes] = {}
    current_part_name: str | None = None

    doc_type_seen = False
    doc_type_buf = bytearray()
    doc_type_value: str | None = None

    file_seen = False
    raw_filename: str | None = None
    declared_content_type: str | None = None
    temp_path: Path | None = None
    file_fd: int | None = None
    file_size = 0
    sha256_hasher = hashlib.sha256()
    multipart_finished = False

    def _close_file_fd(*, sync: bool) -> None:
        nonlocal file_fd
        if file_fd is not None:
            fd_to_close = file_fd
            file_fd = None
            try:
                if sync:
                    os.fsync(fd_to_close)
            finally:
                os.close(fd_to_close)

    def on_part_begin() -> None:
        nonlocal current_part_name
        current_field_buf.clear()
        current_value_buf.clear()
        part_headers.clear()
        current_part_name = None

    def on_header_field(data: bytes, start: int, end: int) -> None:
        if len(current_field_buf) + (end - start) > _MAX_HEADER_BUFFER_BYTES:
            raise BadRequestError()
        current_field_buf.extend(data[start:end])

    def on_header_value(data: bytes, start: int, end: int) -> None:
        if len(current_value_buf) + (end - start) > _MAX_HEADER_BUFFER_BYTES:
            raise BadRequestError()
        current_value_buf.extend(data[start:end])

    def on_header_end() -> None:
        key = bytes(current_field_buf).strip().lower()
        val = bytes(current_value_buf).strip()
        if key:
            part_headers[key] = val
        current_field_buf.clear()
        current_value_buf.clear()

    def on_headers_finished() -> None:
        nonlocal current_part_name, doc_type_seen, file_seen
        nonlocal raw_filename, declared_content_type, temp_path, file_fd

        disposition_raw = part_headers.get(b"content-disposition")
        if not disposition_raw:
            raise BadRequestError()

        disp_type, disp_params = parse_options_header(disposition_raw)
        if disp_type.lower() != b"form-data":
            raise BadRequestError()

        raw_name_bytes = disp_params.get(b"name")
        if not raw_name_bytes:
            raise BadRequestError()
        field_name = _decode_bytes_safe(raw_name_bytes)

        if field_name not in _ALLOWED_FORM_FIELDS:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field=field_name,
                field_code="EXTRA_FORBIDDEN",
            )

        current_part_name = field_name

        if field_name == "docType":
            if doc_type_seen:
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="DUPLICATE_FIELD",
                )
            if b"filename" in disp_params or b"filename*" in disp_params:
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="INVALID_VALUE",
                )
            doc_type_seen = True
            doc_type_buf.clear()
            return

        # field_name == "file"
        if file_seen:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="file",
                field_code="DUPLICATE_FIELD",
            )
        file_seen = True
        raw_filename = _extract_filename_from_disposition(disp_params)
        part_ct = part_headers.get(b"content-type")
        declared_content_type = _decode_bytes_safe(part_ct) if part_ct is not None else None
        try:
            temp_path, file_fd = storage.create_temp_upload_file()
        except StorageError as exc:
            raise ServiceUnavailableError() from exc

    def on_part_data(data: bytes, start: int, end: int) -> None:
        nonlocal file_size
        length = end - start
        if length <= 0:
            return
        segment = data[start:end]

        if current_part_name == "docType":
            if len(doc_type_buf) + length > _MAX_DOCTYPE_BYTES:
                raise ValidationDomainError(
                    message="Invariante o campo inválido",
                    field="docType",
                    field_code="VALUE_TOO_LONG",
                )
            doc_type_buf.extend(segment)
            return

        if current_part_name == "file":
            file_size += length
            if file_size > MAX_DOCUMENT_SIZE_BYTES:
                raise FileTooLargeError()
            if file_fd is None:
                raise ServiceUnavailableError()
            try:
                _write_all_bytes(file_fd, segment)
            except (OSError, StorageError) as exc:
                raise ServiceUnavailableError() from exc
            sha256_hasher.update(segment)

    def on_part_end() -> None:
        nonlocal doc_type_value
        if current_part_name == "docType":
            doc_type_value = _decode_bytes_safe(bytes(doc_type_buf)).strip()
        elif current_part_name == "file":
            try:
                _close_file_fd(sync=True)
            except OSError as exc:
                raise ServiceUnavailableError() from exc

    def on_end() -> None:
        nonlocal multipart_finished
        multipart_finished = True

    parser = MultipartParser(
        boundary=boundary,
        callbacks={
            "on_part_begin": on_part_begin,
            "on_header_field": on_header_field,
            "on_header_value": on_header_value,
            "on_header_end": on_header_end,
            "on_headers_finished": on_headers_finished,
            "on_part_data": on_part_data,
            "on_part_end": on_part_end,
            "on_end": on_end,
        },
        max_size=_MAX_TOTAL_REQUEST_BYTES,
    )

    total_received = 0
    try:
        async for chunk in request.stream():
            if not chunk:
                continue
            total_received += len(chunk)
            if total_received > _MAX_TOTAL_REQUEST_BYTES:
                raise FileTooLargeError()
            try:
                parser.write(chunk)
            except MultipartParseError as exc:
                raise BadRequestError() from exc

        try:
            parser.finalize()
        except MultipartParseError as exc:
            raise BadRequestError() from exc

        if not multipart_finished:
            raise BadRequestError()

        if not doc_type_seen or not doc_type_value:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="docType",
                field_code="MISSING",
            )
        if not file_seen or temp_path is None:
            raise ValidationDomainError(
                message="Invariante o campo inválido",
                field="file",
                field_code="MISSING",
            )

        return StagedMultipartUpload(
            doc_type_raw=doc_type_value,
            raw_filename=raw_filename,
            declared_content_type=declared_content_type,
            temp_path=temp_path,
            size_bytes=file_size,
            sha256=sha256_hasher.hexdigest(),
        )
    except BaseException:
        try:
            _close_file_fd(sync=False)
        except OSError:
            pass
        storage.cleanup_temp_file(temp_path)
        raise
