"""SQLite engine, connection PRAGMAs (D08), session factory and transaction boundaries.

Enforced SQLite invariants (ADR D08):
- `PRAGMA foreign_keys = ON` executed on every DB-API connection.
- Traditional rollback journal mode (`PRAGMA journal_mode = DELETE`) enforced on file DBs.
- Short explicit transactions via `transaction_scope`, rolling back atomically on any error.
- Zero network calls permitted inside database transactions.
"""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.metrics import BackendMetricHooks


def configure_sqlite_connection(dbapi_connection: Any, _connection_record: Any) -> None:
    """Apply mandatory D08 SQLite PRAGMAs on every physical connection."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA journal_mode = DELETE")
        cursor.execute("PRAGMA busy_timeout = 5000")
    finally:
        cursor.close()


def create_sqlite_engine(database_path: Path, *, echo: bool = False) -> Engine:
    """Create a configured SQLite SQLAlchemy Engine for an isolated database file."""
    resolved = database_path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{resolved.as_posix()}",
        echo=echo,
        future=True,
        connect_args={"check_same_thread": False},
    )
    event.listen(engine, "connect", configure_sqlite_connection)
    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a SQLAlchemy 2 sessionmaker with expire_on_commit=False."""
    return sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


class DatabaseManager:
    """Owns SQLite Engine, sessionmaker, health probe, and transactional scope."""

    def __init__(
        self,
        database_path: Path,
        *,
        echo: bool = False,
        metrics: BackendMetricHooks | None = None,
    ) -> None:
        self.database_path = database_path.resolve()
        self.engine = create_sqlite_engine(self.database_path, echo=echo)
        self.session_factory = create_session_factory(self.engine)
        self.metrics = metrics

    @contextmanager
    def transaction_scope(self) -> Generator[Session, None, None]:
        """Run an atomic unit of work; commit on success or rollback everything on error."""
        session = self.session_factory()
        try:
            yield session
            session.commit()
            if self.metrics is not None:
                self.metrics.record_transaction(committed=True)
                for actor_kind, outcome in session.info.pop("pending_audit_metrics", ()):
                    self.metrics.record_audit_event(actor_kind=actor_kind, outcome=outcome)
        except BaseException:
            session.info.pop("pending_audit_metrics", None)
            session.rollback()
            if self.metrics is not None:
                self.metrics.record_transaction(committed=False)
            raise
        finally:
            session.close()

    @contextmanager
    def read_session(self) -> Generator[Session, None, None]:
        """Provide a read-only session context that always closes cleanly."""
        session = self.session_factory()
        try:
            yield session
        finally:
            session.close()

    def check_health(self) -> bool:
        """Verify SQLite responsiveness and active PRAGMA foreign_keys=ON."""
        try:
            with self.engine.connect() as conn:
                ping = conn.execute(text("SELECT 1")).scalar_one()
                fk_enabled = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
                return ping == 1 and fk_enabled == 1
        except Exception:
            return False

    def dispose(self) -> None:
        """Close pooled SQLite connections cleanly."""
        self.engine.dispose()
