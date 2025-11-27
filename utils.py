from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Any, Optional


def parse_iso8601_utc(timestamp_str: str) -> Optional[datetime]:
    """
    Parse an ISO-8601 timestamp string into an aware datetime in UTC.
    Accepts a trailing 'Z' or explicit offsets.
    Returns None if invalid.
    """
    if not isinstance(timestamp_str, str) or not timestamp_str.strip():
        return None
    ts = timestamp_str.strip()
    try:
        if ts.endswith("Z"):
            # Replace Z with +00:00 for fromisoformat compatibility
            ts = ts[:-1] + "+00:00"
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            # Assume UTC if naive
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception:
        return None


def floor_to_5min(dt: datetime) -> datetime:
    """
    Floor a datetime to the start of its 5-minute window in UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    minute = dt.minute - (dt.minute % 5)
    return dt.replace(minute=minute, second=0, microsecond=0)


def hour_bucket_label(dt: datetime) -> str:
    """
    Return hour-of-day bucket like '10:00' (local UTC view).
    """
    from config import HOURLY_BUCKET_STRFTIME

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.strftime(HOURLY_BUCKET_STRFTIME)


def floor_to_minute(dt: datetime) -> datetime:
    """
    Floor a datetime to the start of its minute in UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.replace(second=0, microsecond=0)


def floor_to_hour(dt: datetime) -> datetime:
    """
    Floor a datetime to the start of its hour in UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.replace(minute=0, second=0, microsecond=0)


def to_non_negative_int(value: Any) -> Optional[int]:
    """
    Convert to int and ensure non-negative.
    Return None if invalid.
    """
    try:
        if isinstance(value, bool):
            return None
        iv = int(value)
        if iv < 0:
            return None
        return iv
    except Exception:
        return None


def format_iso8601_utc(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


