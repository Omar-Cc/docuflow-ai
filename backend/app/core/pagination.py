"""HMAC-signed opaque keyset pagination cursors bound to actor, role, and query scope.

Contractual requirements (`docs/contracts/openapi.yaml`):
- Cursor parameter: opaque string (`maxLength: 512`), signed and bound to the actor,
  filters, and ordering.
- Invalid, tampered, actor-mismatched, role-mismatched, or scope-mismatched cursors are
  rejected cleanly with HTTP 422 `INVALID_INPUT`.
"""

import base64
import hashlib
import hmac
import json
from typing import Any

from app.core.config import Settings
from app.core.errors import ServiceUnavailableError, ValidationDomainError

MAX_CURSOR_LENGTH = 500
_CURSOR_SCHEMA_VERSION = 1
_CURSOR_KEY_DOMAIN = b"docuflow:opaque-cursor:v1"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(token: str) -> bytes:
    padding = "=" * (-len(token) % 4)
    return base64.urlsafe_b64decode((token + padding).encode("ascii"))


def compute_scope_hash(scope: dict[str, Any]) -> str:
    """Return a compact, deterministic SHA-256 prefix for query filters and sort scope."""
    canonical = json.dumps(scope, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


class CursorCodec:
    """Signs and verifies opaque pagination cursors using an HMAC key derived from settings."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _signing_key(self) -> bytes:
        if self._settings.jwt_secret_key is None:
            raise ServiceUnavailableError()
        raw_secret = self._settings.jwt_secret_key.get_secret_value().encode("utf-8")
        return hmac.new(raw_secret, _CURSOR_KEY_DOMAIN, hashlib.sha256).digest()

    def encode(
        self,
        *,
        operation: str,
        actor_id: str,
        actor_role: str,
        scope: dict[str, Any],
        keyset: list[Any],
    ) -> str:
        """Encode and sign a cursor bound to operation, actor, role, and filter scope."""
        payload = {
            "v": _CURSOR_SCHEMA_VERSION,
            "op": operation,
            "sub": actor_id,
            "r": actor_role,
            "s": compute_scope_hash(scope),
            "k": keyset,
        }
        raw_payload = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        payload_b64 = _b64url_encode(raw_payload)
        sig = hmac.new(self._signing_key(), payload_b64.encode("ascii"), hashlib.sha256).digest()
        token = f"{payload_b64}.{_b64url_encode(sig[:16])}"
        if len(token) > MAX_CURSOR_LENGTH:
            raise ValueError("El cursor generado excede el límite contractual de longitud.")
        return token

    def decode(
        self,
        token: str,
        *,
        expected_operation: str,
        expected_actor_id: str,
        expected_actor_role: str,
        expected_scope: dict[str, Any],
    ) -> list[Any]:
        """Verify HMAC signature and actor/role/scope bindings; return the keyset values."""
        if not token or len(token) > 512 or "." not in token:
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")

        parts = token.split(".")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")

        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(
            self._signing_key(),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()[:16]
        expected_sig_b64 = _b64url_encode(expected_sig)
        if not hmac.compare_digest(sig_b64, expected_sig_b64):
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")

        try:
            decoded = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except Exception as exc:
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR") from exc

        if not isinstance(decoded, dict):
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")

        expected_scope_hash = compute_scope_hash(expected_scope)
        if (
            decoded.get("v") != _CURSOR_SCHEMA_VERSION
            or decoded.get("op") != expected_operation
            or decoded.get("sub") != expected_actor_id
            or decoded.get("r") != expected_actor_role
            or decoded.get("s") != expected_scope_hash
        ):
            raise ValidationDomainError(field="cursor", field_code="CURSOR_SCOPE_MISMATCH")

        keyset = decoded.get("k")
        if not isinstance(keyset, list) or not keyset:
            raise ValidationDomainError(field="cursor", field_code="INVALID_CURSOR")
        return keyset
