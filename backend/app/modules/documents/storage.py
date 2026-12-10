"""Secure local filesystem document storage with atomic promotion and orphan reconciliation.

Security & custody invariants (D08, D12, RN-006, data-model.md):
- Physical paths NEVER incorporate user-supplied filenames, expedient codes, or public IDs.
- Public document UUID (`documents.id`) and physical storage UUID (`documents.storage_key`)
  are distinct opaque identifiers.
- Strict relative key format: `blobs/<h0h1>/<h2h3>/<blob_uuid>.<ext>`.
- Rejects path traversal, absolute paths, drive prefixes, null bytes, and symlinks on EVERY
  path component between `DOCUMENT_STORAGE_PATH` and the target blob.
- Staging writes occur inside `<DOCUMENT_STORAGE_PATH>/.tmp/` with `O_CREAT | O_EXCL`.
- Finalization promotes atomically without overwriting existing originals (`os.link` + unlink,
  falling back to non-overwriting `os.replace` only if hard links are unsupported).
- Reconciliation NEVER deletes any file whose `storage_key` is referenced in SQLite `documents`.
"""

import os
import re
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from app.core.constants import AllowedMediaType
from app.core.logging import get_logger

logger = get_logger(__name__)

_TMP_DIR_NAME = ".tmp"
_BLOBS_DIR_NAME = "blobs"
_STREAM_CHUNK_BYTES = 64 * 1024

_MEDIA_TYPE_TO_EXT: dict[AllowedMediaType, str] = {
    AllowedMediaType.PDF: "pdf",
    AllowedMediaType.JPEG: "jpg",
    AllowedMediaType.PNG: "png",
}

_STORAGE_KEY_PATTERN = re.compile(
    r"^blobs/[0-9a-f]{2}/[0-9a-f]{2}/"
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(pdf|jpg|png)$"
)


class StorageError(Exception):
    """Base error for document storage I/O or integrity failures."""


class StorageSecurityError(StorageError):
    """Raised on path traversal, absolute path, symlink escape, or invalid storage key."""


class BlobNotFoundError(StorageError):
    """Raised when a referenced blob cannot be located on disk."""


@dataclass(frozen=True)
class OrphanReconciliationReport:
    """Summary of a safe orphan reconciliation run."""

    orphans_removed: int
    temp_files_removed: int
    referenced_count: int
    skipped_recent: int


class DocumentStorage:
    """Manages immutable original document blobs under `DOCUMENT_STORAGE_PATH`."""

    def __init__(self, root_path: Path) -> None:
        self._raw_root = root_path
        self._root = root_path.resolve()
        self._tmp_dir = self._root / _TMP_DIR_NAME
        self._blobs_dir = self._root / _BLOBS_DIR_NAME

    @property
    def root_path(self) -> Path:
        return self._root

    @property
    def tmp_dir(self) -> Path:
        return self._tmp_dir

    @property
    def blobs_dir(self) -> Path:
        return self._blobs_dir

    def ensure_directories(self) -> None:
        """Create root, `.tmp`, and `blobs` directories while rejecting symlinked roots."""
        if self._raw_root.exists() and self._raw_root.is_symlink():
            raise StorageSecurityError("DOCUMENT_STORAGE_PATH no puede ser un enlace simbólico.")
        self._root.mkdir(parents=True, exist_ok=True)
        for subdir in (self._tmp_dir, self._blobs_dir):
            if subdir.exists() and subdir.is_symlink():
                raise StorageSecurityError("Subdirectorio de custodia comprometido por symlink.")
            subdir.mkdir(parents=True, exist_ok=True)

    def create_temp_upload_file(self) -> tuple[Path, int]:
        """Create an exclusive staging file inside `.tmp/` and return `(path, os_fd)`."""
        self.ensure_directories()
        temp_name = f"upload-{uuid.uuid4()}.part"
        temp_path = self._tmp_dir / temp_name
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        try:
            fd = os.open(str(temp_path), flags, 0o600)
        except OSError as exc:
            raise StorageError("No se pudo crear archivo temporal de carga.") from exc
        return temp_path, fd

    def cleanup_temp_file(self, temp_path: Path | None) -> None:
        """Best-effort removal of a staging file strictly inside `.tmp/`."""
        if temp_path is None:
            return
        try:
            resolved_tmp = self._tmp_dir.resolve()
            candidate = temp_path.resolve()
            if not candidate.is_relative_to(resolved_tmp) or candidate == resolved_tmp:
                return
            if temp_path.is_symlink():
                return
            temp_path.unlink(missing_ok=True)
        except OSError:
            logger.warning(
                "Could not remove temporary upload file",
                extra={"event": "document_tmp_cleanup_warning"},
            )

    @staticmethod
    def generate_storage_key(media_type: AllowedMediaType) -> str:
        """Generate a fresh server-owned opaque storage key distinct from `documents.id`."""
        ext = _MEDIA_TYPE_TO_EXT[media_type]
        blob_uuid = uuid.uuid4()
        blob_hex = blob_uuid.hex
        return f"{_BLOBS_DIR_NAME}/{blob_hex[:2]}/{blob_hex[2:4]}/{blob_uuid}.{ext}"

    def validate_storage_key(self, storage_key: str) -> str:
        """Strictly validate a relative storage key against traversal and formatting rules."""
        if (
            not isinstance(storage_key, str)
            or not storage_key
            or "\x00" in storage_key
            or "\\" in storage_key
            or storage_key.startswith("/")
            or ".." in storage_key.split("/")
            or _STORAGE_KEY_PATTERN.fullmatch(storage_key) is None
        ):
            raise StorageSecurityError("Clave de almacenamiento documental inválida.")
        return storage_key

    def _resolve_target_path(self, storage_key: str, *, must_exist: bool) -> Path:
        """Resolve `storage_key` inside `self._root` checking every segment for symlinks."""
        validated = self.validate_storage_key(storage_key)
        if self._raw_root.exists() and self._raw_root.is_symlink():
            raise StorageSecurityError("Directorio raíz documental es un enlace simbólico.")

        current = self._root
        parts = validated.split("/")
        for idx, part in enumerate(parts):
            current = current / part
            is_last = idx == len(parts) - 1
            if current.exists() or current.is_symlink():
                if current.is_symlink():
                    raise StorageSecurityError(
                        "Enlace simbólico detectado en la ruta de custodia documental."
                    )
                if not is_last and not current.is_dir():
                    raise StorageSecurityError("Segmento intermedio inválido en custodia.")

        resolved = current.resolve()
        if not resolved.is_relative_to(self._blobs_dir.resolve()):
            raise StorageSecurityError("Intento de acceso fuera del directorio de custodia.")

        if must_exist:
            if not current.exists():
                raise BlobNotFoundError("Objeto documental no encontrado en almacenamiento.")
            if not current.is_file() or current.is_symlink():
                raise StorageSecurityError("El objeto documental no es un archivo regular seguro.")
        return resolved

    def promote_temp_to_blob(
        self,
        *,
        temp_path: Path,
        media_type: AllowedMediaType,
    ) -> str:
        """Atomically promote a validated temp file into immutable `blobs/` without overwriting."""
        self.ensure_directories()
        if temp_path.is_symlink() or not temp_path.is_file():
            raise StorageSecurityError("Archivo temporal inválido para promoción.")
        if not temp_path.resolve().is_relative_to(self._tmp_dir.resolve()):
            raise StorageSecurityError("Archivo temporal fuera del área de staging autorizada.")

        storage_key = self.generate_storage_key(media_type)
        final_path = self._resolve_target_path(storage_key, must_exist=False)

        try:
            final_path.parent.mkdir(parents=True, exist_ok=True)
            # Re-verify parent chain after directory creation
            self._resolve_target_path(storage_key, must_exist=False)

            if final_path.exists():
                raise StorageError("Colisión de clave de almacenamiento; sobrescritura prohibida.")

            try:
                # Non-overwriting atomic promotion on NTFS/POSIX: os.link fails if target exists.
                os.link(str(temp_path), str(final_path))
                temp_path.unlink(missing_ok=True)
            except FileExistsError as exc:
                raise StorageError(
                    "Colisión de clave de almacenamiento; sobrescritura prohibida."
                ) from exc
            except OSError:
                # Fallback when underlying filesystem does not support hard links.
                if final_path.exists():
                    raise StorageError(
                        "Colisión de clave de almacenamiento; sobrescritura prohibida."
                    ) from None
                os.replace(str(temp_path), str(final_path))
        except StorageError:
            raise
        except OSError as exc:
            raise StorageError("Error al promover documento al almacenamiento definitivo.") from exc

        return storage_key

    def compensate_uncommitted_blob(self, storage_key: str) -> bool:
        """Best-effort removal of a newly promoted blob whose DB transaction rolled back."""
        try:
            target = self._resolve_target_path(storage_key, must_exist=False)
            if target.exists() and target.is_file() and not target.is_symlink():
                target.unlink()
                return True
        except (StorageError, OSError):
            logger.warning(
                "Could not compensate uncommitted blob; deferred to orphan reconciliation",
                extra={"event": "document_blob_compensation_warning"},
            )
        return False

    def resolve_blob_path(self, storage_key: str) -> Path:
        """Safely resolve an existing immutable blob path after strict containment checks."""
        return self._resolve_target_path(storage_key, must_exist=True)

    def iter_blob_chunks(
        self,
        storage_key: str,
        *,
        chunk_size: int = _STREAM_CHUNK_BYTES,
    ) -> Iterator[bytes]:
        """Open a verified blob immediately and return a streaming chunk iterator."""
        blob_path = self.resolve_blob_path(storage_key)
        try:
            file_handle = blob_path.open("rb")
        except FileNotFoundError as exc:
            raise BlobNotFoundError("Objeto documental no disponible.") from exc
        except OSError as exc:
            raise StorageError("No se pudo abrir el objeto documental para lectura.") from exc

        def _generator() -> Iterator[bytes]:
            try:
                while True:
                    chunk = file_handle.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk
            finally:
                file_handle.close()

        return _generator()

    def reconcile_orphans(
        self,
        *,
        referenced_storage_keys: set[str],
        min_age_seconds: float = 0.0,
    ) -> OrphanReconciliationReport:
        """Remove unreferenced blobs and stale temp files without EVER touching referenced blobs."""
        self.ensure_directories()
        now_ts = time.time()
        temp_files_removed = 0
        orphans_removed = 0
        skipped_recent = 0

        # 1. Clean stale temporary staging files in `.tmp/`
        for entry in list(self._tmp_dir.iterdir()):
            if entry.is_symlink() or not entry.is_file():
                continue
            try:
                age = now_ts - entry.stat().st_mtime
                if age < min_age_seconds:
                    skipped_recent += 1
                    continue
                entry.unlink()
                temp_files_removed += 1
            except OSError:
                continue

        # 2. Clean unreferenced blobs strictly under `blobs/`
        blobs_root = self._blobs_dir.resolve()
        for dirpath, dirnames, filenames in os.walk(blobs_root, topdown=True, followlinks=False):
            current_dir = Path(dirpath)
            # Never descend into symlinks
            dirnames[:] = [name for name in dirnames if not (current_dir / name).is_symlink()]
            for filename in filenames:
                file_path = current_dir / filename
                if file_path.is_symlink() or not file_path.is_file():
                    continue
                try:
                    rel_key = file_path.resolve().relative_to(self._root).as_posix()
                except ValueError:
                    continue

                # Absolute custody safety rule: NEVER remove any referenced original.
                if rel_key in referenced_storage_keys:
                    continue

                try:
                    age = now_ts - file_path.stat().st_mtime
                    if age < min_age_seconds:
                        skipped_recent += 1
                        continue
                    file_path.unlink()
                    orphans_removed += 1
                except OSError:
                    continue

        return OrphanReconciliationReport(
            orphans_removed=orphans_removed,
            temp_files_removed=temp_files_removed,
            referenced_count=len(referenced_storage_keys),
            skipped_recent=skipped_recent,
        )
