"""Explicit, reproducible, idempotent initialization of the 3 fictitious DocuFlow accounts.

Security guarantees (IMP-008 §8):
- Exclusively fictitious data aligned with OpenAPI v1.0.0 (`*.sintetico`, `*@example.test`).
- Zero hardcoded default passwords in source code or runtime configuration.
- Passwords are supplied locally via dedicated ephemeral environment variables or masked
  interactive `getpass` prompts (`--prompt`), never via command-line arguments.
- Never prints passwords, password hashes, or JWT tokens to stdout, stderr, or logs.
- Repeated execution is strictly idempotent: never duplicates users, never overwrites existing
  password hashes, never elevates roles, and never reactivates disabled accounts.
- Does NOT seed procedure types (DF-01/DF-02) or requirements (deferred to IMP-010).
"""

import argparse
import getpass
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from app.core.config import load_settings
from app.core.constants import HumanRole
from app.core.logging import get_logger
from app.db.session import DatabaseManager
from app.modules.identity.audit import audit_seed_user_created
from app.modules.identity.passwords import PasswordService
from app.modules.identity.repository import UserRepository

logger = get_logger(__name__)

MIN_SEED_PASSWORD_LENGTH = 12

ENV_SOLICITANTE_PASSWORD = "DOCUFLOW_SEED_SOLICITANTE_PASSWORD"  # noqa: S105
ENV_EVALUADOR_PASSWORD = "DOCUFLOW_SEED_EVALUADOR_PASSWORD"  # noqa: S105
ENV_ADMINISTRADOR_PASSWORD = "DOCUFLOW_SEED_ADMINISTRADOR_PASSWORD"  # noqa: S105


@dataclass(frozen=True)
class SeedAccountSpec:
    """Immutable specification of one synthetic DocuFlow account."""

    user_id: str
    login: str
    display_name: str
    email: str
    role: HumanRole
    env_var_name: str


INITIAL_ACCOUNTS: tuple[SeedAccountSpec, ...] = (
    SeedAccountSpec(
        user_id="00000000-0000-4000-8000-000000000008",
        login="solicitante.sintetico",
        display_name="Solicitante sintético",
        email="solicitante@example.test",
        role=HumanRole.SOLICITANTE,
        env_var_name=ENV_SOLICITANTE_PASSWORD,
    ),
    SeedAccountSpec(
        user_id="00000000-0000-4000-8000-000000000009",
        login="evaluador.sintetico",
        display_name="Evaluador sintético",
        email="evaluador@example.test",
        role=HumanRole.EVALUADOR,
        env_var_name=ENV_EVALUADOR_PASSWORD,
    ),
    SeedAccountSpec(
        user_id="00000000-0000-4000-8000-000000000010",
        login="administrador.sintetico",
        display_name="Administrador sintético",
        email="administrador@example.test",
        role=HumanRole.ADMINISTRADOR,
        env_var_name=ENV_ADMINISTRADOR_PASSWORD,
    ),
)


@dataclass(frozen=True)
class SeedCredentials:
    """Ephemeral plaintext passwords supplied strictly at initialization time."""

    solicitante_password: str
    evaluador_password: str
    administrador_password: str

    def password_for_role(self, role: HumanRole) -> str:
        if role == HumanRole.SOLICITANTE:
            return self.solicitante_password
        if role == HumanRole.EVALUADOR:
            return self.evaluador_password
        if role == HumanRole.ADMINISTRADOR:
            return self.administrador_password
        raise ValueError(f"Rol no soportado para inicialización: {role}")

    def validate(self) -> None:
        for role in (HumanRole.SOLICITANTE, HumanRole.EVALUADOR, HumanRole.ADMINISTRADOR):
            raw = self.password_for_role(role)
            if not isinstance(raw, str) or len(raw) < MIN_SEED_PASSWORD_LENGTH or not raw.strip():
                raise ValueError(
                    f"La contraseña inicial para {role.value} debe tener al menos "
                    f"{MIN_SEED_PASSWORD_LENGTH} caracteres no vacíos."
                )

    def __repr__(self) -> str:
        return "SeedCredentials(solicitante=***, evaluador=***, administrador=***)"


@dataclass(frozen=True)
class SeedAccountOutcome:
    """Sanitized result for a single account initialization step."""

    user_id: str
    login: str
    role: HumanRole
    status: str  # "created" | "skipped"


@dataclass(frozen=True)
class SeedReport:
    """Sanitized summary returned after idempotent seeding."""

    accounts: tuple[SeedAccountOutcome, ...]

    @property
    def created_count(self) -> int:
        return sum(1 for item in self.accounts if item.status == "created")

    @property
    def skipped_count(self) -> int:
        return sum(1 for item in self.accounts if item.status == "skipped")

    def to_sanitized_dict(self) -> dict[str, object]:
        return {
            "created": self.created_count,
            "skipped": self.skipped_count,
            "accounts": [
                {
                    "userId": item.user_id,
                    "login": item.login,
                    "role": item.role.value,
                    "status": item.status,
                }
                for item in self.accounts
            ],
        }


def seed_initial_users(
    db_manager: DatabaseManager,
    *,
    credentials: SeedCredentials,
    password_service: PasswordService | None = None,
) -> SeedReport:
    """Idempotently create the 3 fictitious role accounts with Argon2id hashes and RN-020 audit."""
    credentials.validate()
    hasher = password_service or PasswordService()
    outcomes: list[SeedAccountOutcome] = []

    with db_manager.transaction_scope() as session:
        for spec in INITIAL_ACCOUNTS:
            existing_by_login = UserRepository.get_by_login(session, spec.login)
            existing_by_id = UserRepository.get_by_id(session, spec.user_id)
            if existing_by_login is not None or existing_by_id is not None:
                existing = existing_by_login or existing_by_id
                assert existing is not None
                outcomes.append(
                    SeedAccountOutcome(
                        user_id=existing.id,
                        login=existing.login_normalized,
                        role=HumanRole(existing.role),
                        status="skipped",
                    )
                )
                continue

            password_hash = hasher.hash_password(credentials.password_for_role(spec.role))
            created = UserRepository.create_user(
                session,
                user_id=spec.user_id,
                login=spec.login,
                password_hash=password_hash,
                display_name=spec.display_name,
                email=spec.email,
                role=spec.role,
                is_active=True,
            )
            audit_seed_user_created(
                session,
                user_id=created.id,
                login_normalized=created.login_normalized,
                role=spec.role,
            )
            outcomes.append(
                SeedAccountOutcome(
                    user_id=created.id,
                    login=created.login_normalized,
                    role=spec.role,
                    status="created",
                )
            )

    report = SeedReport(accounts=tuple(outcomes))
    logger.info(
        "Initial synthetic user seed completed",
        extra={
            "event": "identity_seed_completed",
            "created_count": report.created_count,
            "skipped_count": report.skipped_count,
        },
    )
    return report


def _load_credentials_from_env() -> SeedCredentials:
    missing: list[str] = []
    values: dict[str, str] = {}
    for spec in INITIAL_ACCOUNTS:
        raw = os.environ.get(spec.env_var_name, "")
        if not raw:
            missing.append(spec.env_var_name)
        values[spec.env_var_name] = raw

    if missing:
        raise ValueError(
            "Faltan variables de entorno locales para inicializar contraseñas: "
            + ", ".join(missing)
            + ". Usa --prompt para ingreso interactivo enmascarado."
        )

    return SeedCredentials(
        solicitante_password=values[ENV_SOLICITANTE_PASSWORD],
        evaluador_password=values[ENV_EVALUADOR_PASSWORD],
        administrador_password=values[ENV_ADMINISTRADOR_PASSWORD],
    )


def _prompt_credentials_interactively() -> SeedCredentials:
    collected: dict[HumanRole, str] = {}
    for spec in INITIAL_ACCOUNTS:
        first = getpass.getpass(f"Contraseña inicial para {spec.login} ({spec.role.value}): ")
        second = getpass.getpass(f"Confirmar contraseña para {spec.login}: ")
        if first != second:
            raise ValueError(f"Las contraseñas ingresadas para {spec.login} no coinciden.")
        collected[spec.role] = first

    return SeedCredentials(
        solicitante_password=collected[HumanRole.SOLICITANTE],
        evaluador_password=collected[HumanRole.EVALUADOR],
        administrador_password=collected[HumanRole.ADMINISTRADOR],
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint: `uv run python -m app.modules.identity.seed [--prompt] [--db-path ...]`."""
    parser = argparse.ArgumentParser(
        description=(
            "Inicializa de forma idempotente las 3 cuentas ficticias de DocuFlow AI "
            "(SOLICITANTE, EVALUADOR, ADMINISTRADOR) usando Argon2id."
        )
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=None,
        help="Ruta opcional a la base SQLite ya migrada (por defecto DATABASE_PATH).",
    )
    parser.add_argument(
        "--prompt",
        action="store_true",
        help="Solicitar contraseñas de forma interactiva enmascarada (sin variables de entorno).",
    )
    args = parser.parse_args(argv)

    try:
        credentials = (
            _prompt_credentials_interactively() if args.prompt else _load_credentials_from_env()
        )
        credentials.validate()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    db_path = args.db_path or load_settings().database_path
    db_manager = DatabaseManager(db_path)
    try:
        report = seed_initial_users(db_manager, credentials=credentials)
    finally:
        db_manager.dispose()

    print(json.dumps(report.to_sanitized_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
