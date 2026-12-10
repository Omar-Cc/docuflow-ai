"""UTC timestamp normalization and America/Lima date helpers (D06)."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

LIMA_TIMEZONE_NAME = "America/Lima"


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(UTC)


def format_utc_iso(value: datetime | None = None) -> str:
    """Return normalized UTC ISO 8601 timestamp string (YYYY-MM-DDTHH:MM:SSZ)."""
    dt = utc_now() if value is None else value
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def to_local_date(value: datetime, timezone_name: str = LIMA_TIMEZONE_NAME) -> date:
    """Convert an aware UTC datetime to its local calendar date in the configured IANA zone."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(ZoneInfo(timezone_name)).date()
