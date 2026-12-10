"""Strong ETag / If-Match optimistic concurrency helpers conforming to A04 and OpenAPI v1.0.0.

Contractual format (`docs/contracts/openapi.yaml`):
- Strong ETag pattern: `^"v[1-9][0-9]*"$` (e.g. `"v1"`, `"v7"`).
- Missing required `If-Match` -> HTTP 428 `VERSION_REQUIRED`.
- Malformed `If-Match` -> HTTP 422 `INVALID_INPUT`.
- Stale version mismatch -> HTTP 412 `STALE_VERSION`.
"""

import re

from app.core.errors import StaleVersionError, ValidationDomainError, VersionRequiredError

_STRONG_ETAG_PATTERN = re.compile(r'^"v([1-9][0-9]*)"$')


def format_etag(version: int) -> str:
    """Serialize a positive integer resource version into a contractual strong ETag."""
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ValueError(
            f"La versión de recurso debe ser un entero positivo, recibido: {version!r}"
        )
    return f'"v{version}"'


def parse_if_match(raw_header: str | None) -> int:
    """Parse and validate a mandatory strong `If-Match` header into an integer version."""
    if raw_header is None or not raw_header.strip():
        raise VersionRequiredError()

    candidate = raw_header.strip()
    match = _STRONG_ETAG_PATTERN.fullmatch(candidate)
    if match is None:
        raise ValidationDomainError(
            message="Invariante o campo inválido",
            field="If-Match",
            field_code="INVALID_ETAG_FORMAT",
        )
    return int(match.group(1))


def assert_matching_version(*, expected_version: int, current_version: int) -> None:
    """Enforce optimistic concurrency precondition (`412 STALE_VERSION` on mismatch)."""
    if expected_version != current_version:
        raise StaleVersionError()
