"""Argon2id password hashing and verification via argon2-cffi (ADR D03 / D15).

Effective parameters calibrated for local academic execution and low-RAM INT/E2E hosts:
- Algorithm: Argon2id (`argon2.Type.ID`, hybrid side-channel & GPU/ASIC resistance)
- Memory cost: 32 768 KiB (32 MiB) — exceeds OWASP Argon2id minimum (19 MiB, t=2, p=1)
  while keeping per-login memory footprint half of 64 MiB for single-process D08/INT-E2E.
- Time cost: 2 iterations
- Parallelism: 1 lane
- Hash length: 32 bytes (256 bits)
- Salt length: 16 bytes (128 bits, CSPRNG generated per hash)
"""

from dataclasses import dataclass

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

ARGON2ID_PREFIX = "$argon2id$"
DEFAULT_ARGON2_TIME_COST = 2
DEFAULT_ARGON2_MEMORY_COST_KIB = 32_768
DEFAULT_ARGON2_PARALLELISM = 1
DEFAULT_ARGON2_HASH_LEN = 32
DEFAULT_ARGON2_SALT_LEN = 16


@dataclass(frozen=True)
class Argon2Parameters:
    """Explicit Argon2id parameter snapshot for documentation and rehash checks."""

    time_cost: int = DEFAULT_ARGON2_TIME_COST
    memory_cost_kib: int = DEFAULT_ARGON2_MEMORY_COST_KIB
    parallelism: int = DEFAULT_ARGON2_PARALLELISM
    hash_len: int = DEFAULT_ARGON2_HASH_LEN
    salt_len: int = DEFAULT_ARGON2_SALT_LEN


class PasswordService:
    """Handles Argon2id hashing, strict verification, rehash checks, and dummy timing parity."""

    def __init__(self, params: Argon2Parameters | None = None) -> None:
        self.params = params or Argon2Parameters()
        self._hasher = PasswordHasher(
            time_cost=self.params.time_cost,
            memory_cost=self.params.memory_cost_kib,
            parallelism=self.params.parallelism,
            hash_len=self.params.hash_len,
            salt_len=self.params.salt_len,
            type=Type.ID,
        )
        # Precomputed dummy Argon2id hash to equalize login timing for nonexistent/inactive users.
        self._dummy_hash = self._hasher.hash("docuflow-dummy-timing-equalization-value")

    def hash_password(self, plain_password: str) -> str:
        """Hash a plaintext password using Argon2id with a fresh random salt."""
        if not isinstance(plain_password, str) or not plain_password:
            raise ValueError("La contraseña en texto plano no puede estar vacía.")
        encoded = self._hasher.hash(plain_password)
        if not encoded.startswith(ARGON2ID_PREFIX):
            raise RuntimeError("El hash generado no corresponde al algoritmo Argon2id.")
        return encoded

    def verify_password(self, password_hash: str, plain_password: str) -> bool:
        """Verify a plaintext password strictly against an Argon2id encoded hash."""
        if (
            not isinstance(password_hash, str)
            or not isinstance(plain_password, str)
            or not password_hash.startswith(ARGON2ID_PREFIX)
            or not plain_password
        ):
            return False
        try:
            return bool(self._hasher.verify(password_hash, plain_password))
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False

    def verify_dummy(self, plain_password: str) -> None:
        """Execute a constant-cost Argon2id verification to mitigate user enumeration timing."""
        try:
            self._hasher.verify(self._dummy_hash, plain_password or "dummy")
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return

    def needs_rehash(self, password_hash: str) -> bool:
        """Return True if an existing valid Argon2id hash uses outdated parameters."""
        if not isinstance(password_hash, str) or not password_hash.startswith(ARGON2ID_PREFIX):
            return False
        try:
            return bool(self._hasher.check_needs_rehash(password_hash))
        except (InvalidHashError, ValueError):
            return False
