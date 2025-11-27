from __future__ import annotations

from typing import Dict, List

from analytics.types import EndpointAccumulator


def generate_recommendations(
    endpoint_stats: List[dict],
    performance_issues: List[dict],
    endpoint_accumulators: Dict[str, EndpointAccumulator],
) -> List[str]:
    recs: List[str] = []

    # Performance-based recommendations
    for issue in performance_issues:
        if issue["type"] == "slow_endpoint":
            recs.append(
                f"Investigate {issue['endpoint']} performance (avg {int(issue['avg_response_time_ms'])}ms "
                f"exceeds {issue['threshold_ms']}ms threshold)"
            )
        elif issue["type"] == "high_error_rate":
            recs.append(
                f"Alert: {issue['endpoint']} has {issue['error_rate_percentage']}% error rate"
            )

    # Caching hints for highly requested, mostly GET, low-error endpoints
    for s in endpoint_stats:
        endpoint = s["endpoint"]
        acc = endpoint_accumulators[endpoint]
        if acc.request_count < 1:
            continue
        get_count = acc.method_counts.get("GET", 0)
        get_ratio = (get_count / acc.request_count) if acc.request_count else 0.0
        error_rate = (acc.error_count / acc.request_count) * 100.0
        if acc.request_count >= 100 and get_ratio >= 0.8 and error_rate < 2.0:
            potential = int(get_ratio * 100)
            recs.append(
                f"Consider caching for {endpoint} ({acc.request_count} requests, {potential}% cache-hit potential)"
            )

    # Deduplicate while preserving order
    seen = set()
    result: List[str] = []
    for r in recs:
        if r not in seen:
            result.append(r)
            seen.add(r)
    return result


