"""Alembic migration environment for DocuFlow AI (SQLite D08, 22 frozen tables)."""

from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import Engine, pool

from app.core.config import load_settings
from app.db import models  # noqa: F401  # Registers all 22 ORM tables on Base.metadata
from app.db.base import Base
from app.db.session import create_sqlite_engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _resolve_database_path() -> Path:
    x_args = context.get_x_argument(as_dictionary=True)
    if "db_path" in x_args and x_args["db_path"]:
        return Path(x_args["db_path"])
    configured_url = config.get_main_option("sqlalchemy.url")
    if configured_url and configured_url.startswith("sqlite:///"):
        return Path(configured_url.removeprefix("sqlite:///"))
    return load_settings().database_path


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode without a live database connection."""
    db_path = _resolve_database_path().resolve()
    url = f"sqlite:///{db_path.as_posix()}"
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode with D08 SQLite PRAGMAs enforced."""
    existing_connection = config.attributes.get("connection")
    if existing_connection is not None:
        context.configure(
            connection=existing_connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    db_path = _resolve_database_path()
    connectable: Engine = create_sqlite_engine(db_path)
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                render_as_batch=True,
                compare_type=True,
                poolclass=pool.NullPool,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
