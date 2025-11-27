from __future__ import annotations

from typing import Dict, List

from analytics.types import EndpointAccumulator
from config import RESPONSE_TIME_THRESHOLDS_MS, ERROR_RATE_THRESHOLDS_PERCENT


def build_endpoint_stats(endpoint_accumulators: Dict[str, EndpointAccumulator]) -> List[dict]:
    stats: List[dict] = []
    for endpoint, acc in endpoint_accumulators.items():
        if acc.request_count == 0:
            avg_ms = 0.0
        else:
            avg_ms = acc.sum_response_time_ms / acc.request_count
        most_common_status = None
        if acc.status_counts:
            # In ties, choose the smallest status code for stability
            most_common_status = sorted(acc.status_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        stats.append(
            {
                "endpoint": endpoint,
                "request_count": acc.request_count,
                "avg_response_time_ms": round(avg_ms, 2),
                "slowest_request_ms": acc.slowest_request_ms or 0,
                "fastest_request_ms": acc.fastest_request_ms or 0,
                "error_count": acc.error_count,
                "most_common_status": most_common_status,
            }
        )
    # Sort stats by endpoint name for determinism
    stats.sort(key=lambda s: s["endpoint"])
    return stats


def _severity_from_response_time(avg_ms: float) -> str | None:
    if avg_ms > RESPONSE_TIME_THRESHOLDS_MS["critical"]:
        return "critical"
    if avg_ms > RESPONSE_TIME_THRESHOLDS_MS["high"]:
        return "high"
    if avg_ms > RESPONSE_TIME_THRESHOLDS_MS["medium"]:
        return "medium"
    return None


def _severity_from_error_rate(rate_percent: float) -> str | None:
    if rate_percent > ERROR_RATE_THRESHOLDS_PERCENT["critical"]:
        return "critical"
    if rate_percent > ERROR_RATE_THRESHOLDS_PERCENT["high"]:
        return "high"
    if rate_percent > ERROR_RATE_THRESHOLDS_PERCENT["medium"]:
        return "medium"
    return None


def detect_performance_issues(stats: List[dict], endpoint_accumulators: Dict[str, EndpointAccumulator]) -> List[dict]:
    issues: List[dict] = []
    for s in stats:
        endpoint = s["endpoint"]
        avg_ms = float(s["avg_response_time_ms"])
        severity = _severity_from_response_time(avg_ms)
        if severity:
            issues.append(
                {
                    "type": "slow_endpoint",
                    "endpoint": endpoint,
                    "avg_response_time_ms": avg_ms,
                    "threshold_ms": RESPONSE_TIME_THRESHOLDS_MS[severity],
                    "severity": severity,
                }
            )
        acc = endpoint_accumulators[endpoint]
        if acc.request_count > 0:
            error_rate_percent = (acc.error_count / acc.request_count) * 100.0
            severity_er = _severity_from_error_rate(error_rate_percent)
            if severity_er:
                issues.append(
                    {
                        "type": "high_error_rate",
                        "endpoint": endpoint,
                        "error_rate_percentage": round(error_rate_percent, 2),
                        "severity": severity_er,
                    }
                )
    return issues


