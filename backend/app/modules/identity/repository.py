"""SQLAlchemy data-access repository for the frozen `users` table."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import HumanRole
from app.core.time import format_utc_iso
from app.db.models import User


def normalize_login(raw_login: str) -> str:
    """Canonical login normalization matching `users.login_normalized`."""
    return raw_login.strip().lower()


class UserRepository:
    """Repository encapsulating all reads and controlled writes on `users`."""

    @staticmethod
    def get_by_login(session: Session, raw_login: str) -> User | None:
        normalized = normalize_login(raw_login)
        if not normalized:
            return None
        stmt = select(User).where(User.login_normalized == normalized)
        return session.scalar(stmt)

    @staticmethod
    def get_by_id(session: Session, user_id: str) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return session.scalar(stmt)

    @staticmethod
    def create_user(
        session: Session,
        *,
        user_id: str,
        login: str,
        password_hash: str,
        display_name: str,
        role: HumanRole,
        email: str | None = None,
        is_active: bool = True,
        created_at: str | None = None,
    ) -> User:
        user = User(
            id=user_id,
            login_normalized=normalize_login(login),
            password_hash=password_hash,
            display_name=display_name.strip(),
            email=email.strip().lower() if email else None,
            role=role.value,
            is_active=1 if is_active else 0,
            version=1,
            created_at=created_at or format_utc_iso(),
        )
        session.add(user)
        session.flush()
        return user

    @staticmethod
    def update_password_hash(session: Session, user: User, new_password_hash: str) -> None:
        """Persist an upgraded Argon2id hash within an active transaction."""
        user.password_hash = new_password_hash
        session.flush()
