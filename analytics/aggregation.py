from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from analytics.types import EndpointAccumulator, NormalizedLogEntry, WindowAggregate
from analytics.validators import normalize_log_entry
from utils import floor_to_5min, hour_bucket_label, floor_to_minute, floor_to_hour


@dataclass
class AggregationArtifacts:
    total_requests: int
    total_response_time_ms: int
    total_errors: int
    time_min: Optional[datetime]
    time_max: Optional[datetime]
    endpoint_accumulators: Dict[str, EndpointAccumulator]
    hourly_distribution: Dict[str, int]
    user_counts: Dict[str, int]
    five_min_windows: Dict[str, Dict[datetime, WindowAggregate]]
    user_minute_counts: Dict[str, Dict[datetime, int]]
    user_hour_counts: Dict[str, Dict[datetime, int]]
    endpoint_minute_counts: Dict[str, Dict[datetime, int]]
    endpoint_hour_counts: Dict[str, Dict[datetime, int]]


def aggregate_logs(raw_entries: Iterable[dict]) -> AggregationArtifacts:
    endpoint_accumulators: Dict[str, EndpointAccumulator] = {}
    hourly_distribution: Dict[str, int] = {}
    user_counts: Dict[str, int] = {}
    five_min_windows: Dict[str, Dict[datetime, WindowAggregate]] = {}
    user_minute_counts: Dict[str, Dict[datetime, int]] = {}
    user_hour_counts: Dict[str, Dict[datetime, int]] = {}
    endpoint_minute_counts: Dict[str, Dict[datetime, int]] = {}
    endpoint_hour_counts: Dict[str, Dict[datetime, int]] = {}

    total_requests = 0
    total_response_time_ms = 0
    total_errors = 0
    time_min: Optional[datetime] = None
    time_max: Optional[datetime] = None

    for raw in raw_entries:
        entry: Optional[NormalizedLogEntry] = normalize_log_entry(raw)
        if entry is None:
            continue

        total_requests += 1
        total_response_time_ms += entry.response_time_ms
        if entry.status_code >= 400:
            total_errors += 1

        if time_min is None or entry.timestamp < time_min:
            time_min = entry.timestamp
        if time_max is None or entry.timestamp > time_max:
            time_max = entry.timestamp

        # Endpoint accumulators
        acc = endpoint_accumulators.get(entry.endpoint)
        if acc is None:
            acc = EndpointAccumulator()
            endpoint_accumulators[entry.endpoint] = acc
        acc.update(entry)

        # Hourly distribution
        hour_label = hour_bucket_label(entry.timestamp)
        hourly_distribution[hour_label] = hourly_distribution.get(hour_label, 0) + 1

        # User counts
        user_counts[entry.user_id] = user_counts.get(entry.user_id, 0) + 1
        # Per-user minute/hour
        m_start = floor_to_minute(entry.timestamp)
        h_start = floor_to_hour(entry.timestamp)
        um = user_minute_counts.get(entry.user_id)
        if um is None:
            um = {}
            user_minute_counts[entry.user_id] = um
        um[m_start] = um.get(m_start, 0) + 1
        uh = user_hour_counts.get(entry.user_id)
        if uh is None:
            uh = {}
            user_hour_counts[entry.user_id] = uh
        uh[h_start] = uh.get(h_start, 0) + 1

        # Five-minute windows per endpoint (for anomalies)
        window_start = floor_to_5min(entry.timestamp)
        endpoint_windows = five_min_windows.get(entry.endpoint)
        if endpoint_windows is None:
            endpoint_windows = {}
            five_min_windows[entry.endpoint] = endpoint_windows
        win = endpoint_windows.get(window_start)
        if win is None:
            win = WindowAggregate()
            endpoint_windows[window_start] = win
        win.update(entry)

        # Per-endpoint minute/hour
        em = endpoint_minute_counts.get(entry.endpoint)
        if em is None:
            em = {}
            endpoint_minute_counts[entry.endpoint] = em
        em[m_start] = em.get(m_start, 0) + 1
        eh = endpoint_hour_counts.get(entry.endpoint)
        if eh is None:
            eh = {}
            endpoint_hour_counts[entry.endpoint] = eh
        eh[h_start] = eh.get(h_start, 0) + 1

    return AggregationArtifacts(
        total_requests=total_requests,
        total_response_time_ms=total_response_time_ms,
        total_errors=total_errors,
        time_min=time_min,
        time_max=time_max,
        endpoint_accumulators=endpoint_accumulators,
        hourly_distribution=hourly_distribution,
        user_counts=user_counts,
        five_min_windows=five_min_windows,
        user_minute_counts=user_minute_counts,
        user_hour_counts=user_hour_counts,
        endpoint_minute_counts=endpoint_minute_counts,
        endpoint_hour_counts=endpoint_hour_counts,
    )


