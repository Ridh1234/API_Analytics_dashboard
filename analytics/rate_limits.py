from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from analytics.aggregation import AggregationArtifacts


def _first_violation_time(counts: Dict[datetime, int], limit: int) -> Optional[datetime]:
    for t, c in sorted(counts.items(), key=lambda kv: kv[0]):
        if c > limit:
            return t
    return None


def analyze_rate_limit_violations(artifacts: AggregationArtifacts, rate_limits_config: dict) -> dict:
    """
    Evaluate user/endpoint request rates against provided rate limits.
    rate_limits_config format:
    {
      "rate_limits": {
        "per_user": { "requests_per_minute": 100, "requests_per_hour": 1000 },
        "per_endpoint": { "requests_per_minute": 500, "requests_per_hour": 5000 }
      }
    }
    """
    if not rate_limits_config or "rate_limits" not in rate_limits_config:
        return {"user_violations": [], "endpoint_violations": [], "total_violations": 0}

    rl = rate_limits_config["rate_limits"]
    per_user = rl.get("per_user", {})
    per_endpoint = rl.get("per_endpoint", {})

    upm = int(per_user.get("requests_per_minute", 0))
    uph = int(per_user.get("requests_per_hour", 0))
    epm = int(per_endpoint.get("requests_per_minute", 0))
    eph = int(per_endpoint.get("requests_per_hour", 0))

    user_violations: List[dict] = []
    for user_id, minute_counts in artifacts.user_minute_counts.items():
        if upm > 0:
            t = _first_violation_time(minute_counts, upm)
            if t:
                user_violations.append(
                    {
                        "user_id": user_id,
                        "violation_type": "per_minute",
                        "limit": upm,
                        "actual": minute_counts[t],
                        "timestamp": t.isoformat().replace("+00:00", "Z"),
                    }
                )
    for user_id, hour_counts in artifacts.user_hour_counts.items():
        if uph > 0:
            t = _first_violation_time(hour_counts, uph)
            if t:
                user_violations.append(
                    {
                        "user_id": user_id,
                        "violation_type": "per_hour",
                        "limit": uph,
                        "actual": hour_counts[t],
                        "timestamp": t.isoformat().replace("+00:00", "Z"),
                    }
                )

    endpoint_violations: List[dict] = []
    for endpoint, minute_counts in artifacts.endpoint_minute_counts.items():
        if epm > 0:
            t = _first_violation_time(minute_counts, epm)
            if t:
                endpoint_violations.append(
                    {
                        "endpoint": endpoint,
                        "violation_type": "per_minute",
                        "limit": epm,
                        "actual": minute_counts[t],
                        "timestamp": t.isoformat().replace("+00:00", "Z"),
                    }
                )
    for endpoint, hour_counts in artifacts.endpoint_hour_counts.items():
        if eph > 0:
            t = _first_violation_time(hour_counts, eph)
            if t:
                endpoint_violations.append(
                    {
                        "endpoint": endpoint,
                        "violation_type": "per_hour",
                        "limit": eph,
                        "actual": hour_counts[t],
                        # hour-level timestamp included for completeness
                        "timestamp": t.isoformat().replace("+00:00", "Z"),
                    }
                )

    total = len(user_violations) + len(endpoint_violations)
    return {
        "user_violations": user_violations,
        "endpoint_violations": endpoint_violations,
        "total_violations": total,
    }


