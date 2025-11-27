from __future__ import annotations

from typing import Any, Optional

from analytics.types import NormalizedLogEntry
from utils import parse_iso8601_utc, to_non_negative_int


def normalize_log_entry(entry: Any) -> Optional[NormalizedLogEntry]:
    """
    Validate and normalize a raw log entry dict into NormalizedLogEntry.
    Returns None if the entry is malformed or invalid.
    """
    if not isinstance(entry, dict):
        return None
    ts = parse_iso8601_utc(entry.get("timestamp"))
    endpoint = entry.get("endpoint")
    method = entry.get("method")
    response_time_ms = to_non_negative_int(entry.get("response_time_ms"))
    status_code = to_non_negative_int(entry.get("status_code"))
    user_id = entry.get("user_id")
    request_size_bytes = to_non_negative_int(entry.get("request_size_bytes"))
    response_size_bytes = to_non_negative_int(entry.get("response_size_bytes"))

    if (
        ts is None
        or not isinstance(endpoint, str)
        or not isinstance(method, str)
        or response_time_ms is None
        or status_code is None
        or not isinstance(user_id, str)
        or request_size_bytes is None
        or response_size_bytes is None
    ):
        return None

    endpoint = endpoint.strip()
    method = method.strip().upper()
    user_id = user_id.strip()

    if not endpoint or not user_id or method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
        return None

    return NormalizedLogEntry(
        timestamp=ts,
        endpoint=endpoint,
        method=method,
        response_time_ms=response_time_ms,
        status_code=status_code,
        user_id=user_id,
        request_size_bytes=request_size_bytes,
        response_size_bytes=response_size_bytes,
    )


