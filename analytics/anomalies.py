from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List

from analytics.aggregation import AggregationArtifacts
from analytics.types import WindowAggregate
from config import FIVE_MIN_WINDOW_MINUTES


def _windows_span_count(time_min: datetime, time_max: datetime) -> int:
    if time_min is None or time_max is None:
        return 0
    delta = time_max - time_min
    total_minutes = int(delta.total_seconds() // 60) + 1
    windows = max(1, (total_minutes + (FIVE_MIN_WINDOW_MINUTES - 1)) // FIVE_MIN_WINDOW_MINUTES)
    return windows


def detect_anomalies(artifacts: AggregationArtifacts) -> List[dict]:
    anomalies: List[dict] = []
    if artifacts.total_requests == 0:
        return anomalies

    # Request spike, response time degradation, error clusters
    windows_span = _windows_span_count(artifacts.time_min, artifacts.time_max)
    for endpoint, windows in artifacts.five_min_windows.items():
        total_for_endpoint = sum(w.count for w in windows.values())
        # baseline per 5-min window for endpoint
        normal_rate = (total_for_endpoint / windows_span) if windows_span > 0 else 0.0
        # baseline response time avg for endpoint
        sum_rt = sum(w.sum_response_time_ms for w in windows.values())
        baseline_avg_rt = (sum_rt / total_for_endpoint) if total_for_endpoint > 0 else 0.0

        for w_start, agg in windows.items():
            # Spike detection
            if normal_rate > 0 and agg.count > (3.0 * normal_rate):
                anomalies.append(
                    {
                        "type": "request_spike",
                        "endpoint": endpoint,
                        "timestamp": w_start.isoformat().replace("+00:00", "Z"),
                        "normal_rate": round(normal_rate),
                        "actual_rate": agg.count,
                        "severity": "high",
                    }
                )
            # Response degradation
            if agg.count > 0:
                window_avg_rt = agg.sum_response_time_ms / agg.count
                if baseline_avg_rt > 0 and window_avg_rt > (2.0 * baseline_avg_rt):
                    anomalies.append(
                        {
                            "type": "response_time_degradation",
                            "endpoint": endpoint,
                            "timestamp": w_start.isoformat().replace("+00:00", "Z"),
                            "baseline_avg_ms": round(baseline_avg_rt, 2),
                            "window_avg_ms": round(window_avg_rt, 2),
                            "severity": "high",
                        }
                    )
            # Error clusters
            if agg.error_count > 10:
                end_time = (w_start + timedelta(minutes=FIVE_MIN_WINDOW_MINUTES)).strftime("%H:%M")
                start_time = w_start.strftime("%H:%M")
                anomalies.append(
                    {
                        "type": "error_cluster",
                        "endpoint": endpoint,
                        "time_window": f"{start_time}-{end_time}",
                        "error_count": agg.error_count,
                        "severity": "critical",
                    }
                )

    # Unusual user behavior: single user > 50% of total requests
    total = artifacts.total_requests
    for user_id, count in artifacts.user_counts.items():
        if total > 0 and (count / total) > 0.5:
            anomalies.append(
                {
                    "type": "unusual_user_behavior",
                    "user_id": user_id,
                    "request_share_percentage": round((count / total) * 100.0, 2),
                    "severity": "high",
                }
            )
            break

    return anomalies


