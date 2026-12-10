"""HS256 JWT issuance and strict validation using PyJWT (ADR D03 / D15).

Security invariants:
- Fixed algorithm allow-list (`HS256`); never trusts token header `alg` (blocks `none`, `RS256`,
  `HS384`, `HS512`, etc.).
- Enforces `iss`, `aud`, `sub`, `iat`, `nbf`, `exp`, `jti`, and `typ=human_access`.
- 15-minute baseline TTL (900 seconds), no refresh tokens, no server-side revocation list (D03).
- Never includes passwords, hashes, emails, or unnecessary PII in token claims.
- Never includes raw JWT strings in error messages or logs.
- Fails closed if `JWT_SECRET_KEY` is unconfigured.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from jwt import InvalidTokenError

from app.core.config import Settings
from app.core.constants import HumanRole
from app.core.time import utc_now

ALLOWED_JWT_ALGORITHMS: tuple[str, ...] = ("HS256",)
JWT_ISSUER = "docuflow-ai-backend"
JWT_AUDIENCE = "docuflow-ai-api"
JWT_TOKEN_USE = "human_access"  # noqa: S105


class JwtNotConfiguredError(RuntimeError):
    """Raised when JWT operations are attempted without a configured JWT_SECRET_KEY."""


class JwtValidationError(ValueError):
    """Raised on any invalid, expired, tampered, or non-compliant JWT (sanitized reason)."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class HumanTokenClaims:
    """Validated claims extracted from a human access JWT."""

    sub: str
    role: HumanRole
    jti: str
    iat: int
    nbf: int
    exp: int
    iss: str
    aud: str
    typ: str


class JwtService:
    """Issues and validates DocuFlow AI human HS256 JWT tokens."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def ttl_seconds(self) -> int:
        return self._settings.jwt_expire_minutes * 60

    def _require_signing_key(self) -> str:
        if self._settings.jwt_secret_key is None:
            raise JwtNotConfiguredError("JWT_SECRET_KEY no configurado.")
        secret = self._settings.jwt_secret_key.get_secret_value()
        if len(secret.encode("utf-8")) < 32:
            raise JwtNotConfiguredError("JWT_SECRET_KEY no cumple entropía mínima.")
        return secret

    def issue_access_token(
        self,
        *,
        user_id: str,
        role: HumanRole,
        issued_at: datetime | None = None,
        ttl_seconds: int | None = None,
    ) -> str:
        """Issue a signed HS256 access token with minimal contractual claims."""
        secret = self._require_signing_key()
        now = (issued_at or utc_now()).astimezone(UTC)
        effective_ttl = self.ttl_seconds if ttl_seconds is None else ttl_seconds
        exp_dt = now + timedelta(seconds=effective_ttl)

        payload = {
            "sub": str(uuid.UUID(user_id)),
            "role": role.value,
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "iat": int(now.timestamp()),
            "nbf": int(now.timestamp()),
            "exp": int(exp_dt.timestamp()),
            "jti": str(uuid.uuid4()),
            "typ": JWT_TOKEN_USE,
        }
        token = jwt.encode(
            payload,
            secret,
            algorithm=self._settings.jwt_algorithm,
            headers={"typ": "JWT"},
        )
        return str(token)

    def decode_access_token(
        self,
        token: str,
        *,
        leeway_seconds: int = 0,
    ) -> HumanTokenClaims:
        """Strictly validate JWT header, signature, expiration, and required claims."""
        secret = self._require_signing_key()
        if not isinstance(token, str) or token.count(".") != 2:
            raise JwtValidationError("MALFORMED_TOKEN")

        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as exc:
            raise JwtValidationError("MALFORMED_HEADER") from exc

        alg = header.get("alg")
        if not isinstance(alg, str) or alg not in ALLOWED_JWT_ALGORITHMS:
            raise JwtValidationError("DISALLOWED_ALGORITHM")

        try:
            decoded = jwt.decode(
                token,
                secret,
                algorithms=list(ALLOWED_JWT_ALGORITHMS),
                issuer=JWT_ISSUER,
                audience=JWT_AUDIENCE,
                leeway=leeway_seconds,
                options={
                    "require": ["sub", "role", "iss", "aud", "iat", "nbf", "exp", "jti", "typ"],
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_nbf": True,
                    "verify_iat": True,
                    "verify_iss": True,
                    "verify_aud": True,
                },
            )
        except jwt.ExpiredSignatureError as exc:
            raise JwtValidationError("TOKEN_EXPIRED") from exc
        except jwt.InvalidSignatureError as exc:
            raise JwtValidationError("INVALID_SIGNATURE") from exc
        except jwt.InvalidAlgorithmError as exc:
            raise JwtValidationError("DISALLOWED_ALGORITHM") from exc
        except jwt.MissingRequiredClaimError as exc:
            raise JwtValidationError("MISSING_REQUIRED_CLAIM") from exc
        except jwt.InvalidIssuerError as exc:
            raise JwtValidationError("INVALID_ISSUER") from exc
        except jwt.InvalidAudienceError as exc:
            raise JwtValidationError("INVALID_AUDIENCE") from exc
        except jwt.ImmatureSignatureError as exc:
            raise JwtValidationError("TOKEN_NOT_YET_VALID") from exc
        except InvalidTokenError as exc:
            raise JwtValidationError("INVALID_TOKEN") from exc

        return self._validate_claims_payload(decoded)

    @staticmethod
    def _validate_claims_payload(decoded: dict[str, object]) -> HumanTokenClaims:
        sub_raw = decoded.get("sub")
        jti_raw = decoded.get("jti")
        role_raw = decoded.get("role")
        typ_raw = decoded.get("typ")
        iss_raw = decoded.get("iss")
        aud_raw = decoded.get("aud")
        iat_raw = decoded.get("iat")
        nbf_raw = decoded.get("nbf")
        exp_raw = decoded.get("exp")

        if typ_raw != JWT_TOKEN_USE:
            raise JwtValidationError("INVALID_TOKEN_USE")

        if not isinstance(sub_raw, str) or not isinstance(jti_raw, str):
            raise JwtValidationError("INVALID_SUBJECT_OR_JTI")
        try:
            sub_uuid = str(uuid.UUID(sub_raw))
            jti_uuid = str(uuid.UUID(jti_raw))
        except ValueError as exc:
            raise JwtValidationError("INVALID_UUID_CLAIM") from exc

        if not isinstance(role_raw, str):
            raise JwtValidationError("INVALID_ROLE_CLAIM")
        try:
            parsed_role = HumanRole(role_raw)
        except ValueError as exc:
            raise JwtValidationError("INVALID_ROLE_CLAIM") from exc

        if (
            not isinstance(iat_raw, int)
            or isinstance(iat_raw, bool)
            or not isinstance(nbf_raw, int)
            or isinstance(nbf_raw, bool)
            or not isinstance(exp_raw, int)
            or isinstance(exp_raw, bool)
        ):
            raise JwtValidationError("INVALID_TIME_CLAIMS")

        if exp_raw <= iat_raw or nbf_raw < iat_raw:
            raise JwtValidationError("INVALID_TIME_ORDER")

        if not isinstance(iss_raw, str) or not isinstance(aud_raw, str):
            raise JwtValidationError("INVALID_ISSUER_OR_AUDIENCE")

        return HumanTokenClaims(
            sub=sub_uuid,
            role=parsed_role,
            jti=jti_uuid,
            iat=iat_raw,
            nbf=nbf_raw,
            exp=exp_raw,
            iss=iss_raw,
            aud=aud_raw,
            typ=str(typ_raw),
        )
