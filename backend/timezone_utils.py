"""
Consistent Asia/Kolkata (IST, UTC+05:30) timezone helpers and SQLAlchemy column type.

Historical SQLite records created with datetime.utcnow() are naive UTC strings
without an offset. To preserve existing records without modifying the database
and prevent double conversion:
  - Naive datetimes read from the database are interpreted as UTC and converted
    once to Asia/Kolkata (+05:30).
  - Aware datetimes (including new IST writes stored with +05:30) keep their
    explicit offset and are normalized to Asia/Kolkata via astimezone().
"""
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import DateTime, String, TypeDecorator

APP_TIMEZONE_NAME = "Asia/Kolkata"

try:
    APP_TZ = ZoneInfo(APP_TIMEZONE_NAME)
except ZoneInfoNotFoundError:  # pragma: no cover - fallback if OS lacks tzdata
    APP_TZ = timezone(timedelta(hours=5, minutes=30), name="IST")


def now_ist() -> datetime:
    """Return the current timezone-aware datetime in Asia/Kolkata (IST)."""
    return datetime.now(APP_TZ)


def today_ist() -> date:
    """Return the current calendar date in Asia/Kolkata (IST)."""
    return now_ist().date()


def to_ist(dt: Optional[datetime]) -> Optional[datetime]:
    """
    Convert a datetime (or ISO string) to timezone-aware Asia/Kolkata.
    Naive values are assumed to be UTC (legacy SQLite / utcnow storage).
    Aware values are converted without shifting twice.
    """
    if dt is None:
        return None
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(APP_TZ)


def wall_clock_to_ist(dt: Optional[datetime]) -> datetime:
    """
    Normalize a wall-clock cutoff/schedule datetime to Asia/Kolkata.
    If naive, treat as an IST wall-clock time; if aware, convert to IST.
    """
    if dt is None:
        return now_ist()
    if dt.tzinfo is None:
        return dt.replace(tzinfo=APP_TZ)
    return dt.astimezone(APP_TZ)


class ISTDateTime(TypeDecorator):
    """
    SQLAlchemy DateTime type that stores new timestamps with explicit +05:30
    offset on SQLite while reading legacy naive UTC strings as UTC -> IST once.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String(64))
        return dialect.type_descriptor(DateTime(timezone=True))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        dt = to_ist(value)
        if dialect.name == "sqlite":
            return dt.isoformat(sep=" ")
        return dt

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return to_ist(value)
