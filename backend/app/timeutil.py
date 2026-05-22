"""Server-authoritative time helpers.

All lifecycle and sealed-bid decisions are made against the *server* clock in
UTC. The frontend renders Hawaii Standard Time (HST = UTC-10, no DST) for
display only — it is never trusted for enforcement.
"""

from datetime import datetime, timezone, timedelta

HST = timezone(timedelta(hours=-10))


def utcnow() -> datetime:
    """Timezone-aware current time in UTC. The single source of truth."""
    return datetime.now(timezone.utc)


def as_utc(dt: datetime | None) -> datetime | None:
    """Normalize a (possibly naive, SQLite-sourced) datetime to aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_hst(dt: datetime | None) -> datetime | None:
    aware = as_utc(dt)
    return aware.astimezone(HST) if aware else None
