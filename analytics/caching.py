from __future__ import annotations

from typing import Dict, List, Tuple

from analytics.types import EndpointAccumulator
from config import COST_RATES


def _estimate_cost_savings_usd(potential_requests_saved: int, avg_ms: float) -> float:
    per_req = COST_RATES["per_request_usd"]
    per_ms = COST_RATES["per_ms_execution_usd"]
    return round(potential_requests_saved * (per_req + (avg_ms * per_ms)), 6)


def find_caching_opportunities(
    endpoint_stats: List[dict],
    endpoint_accumulators: Dict[str, EndpointAccumulator],
) -> dict:
    """
    Identify endpoints that meet caching criteria:
    - request_count > 100
    - GET ratio >= 0.8
    - error rate < 2%
    - "consistent" responses: (slow-fast) within a reasonable band relative to avg
    Returns:
    {
      "caching_opportunities": [ ... ],
      "total_potential_savings": {
        "requests_eliminated": int,
        "cost_savings_usd": float,
        "performance_improvement_ms": int
      }
    }
    """
    opportunities: List[dict] = []
    total_requests_eliminated = 0
    total_cost_savings = 0.0
    total_perf_ms = 0.0

    for s in endpoint_stats:
        endpoint = s["endpoint"]
        acc = endpoint_accumulators.get(endpoint)
        if not acc or acc.request_count <= 100:
            continue
        get_count = acc.method_counts.get("GET", 0)
        get_ratio = (get_count / acc.request_count) if acc.request_count else 0.0
        error_rate = (acc.error_count / acc.request_count) * 100.0 if acc.request_count else 0.0
        avg_ms = s["avg_response_time_ms"] or 0.0
        fast = acc.fastest_request_ms or 0
        slow = acc.slowest_request_ms or 0
        spread = slow - fast
        # Consider consistent if spread is within 1x average or absolute spread under 1000ms
        consistent = spread <= max(1000, avg_ms)

        if get_ratio >= 0.8 and error_rate < 2.0 and consistent:
            potential_cache_hit_rate = int(get_ratio * 100)
            potential_requests_saved = int(acc.request_count * get_ratio)
            est_cost_savings = _estimate_cost_savings_usd(potential_requests_saved, avg_ms)
            perf_improvement_ms = potential_requests_saved * avg_ms
            confidence = "high" if get_ratio >= 0.9 and error_rate < 1.0 else "medium"

            opportunities.append(
                {
                    "endpoint": endpoint,
                    "potential_cache_hit_rate": potential_cache_hit_rate,
                    "current_requests": acc.request_count,
                    "potential_requests_saved": potential_requests_saved,
                    "estimated_cost_savings_usd": round(est_cost_savings, 6),
                    "recommended_ttl_minutes": 15,
                    "recommendation_confidence": confidence,
                }
            )
            total_requests_eliminated += potential_requests_saved
            total_cost_savings += est_cost_savings
            total_perf_ms += perf_improvement_ms

    return {
        "caching_opportunities": opportunities,
        "total_potential_savings": {
            "requests_eliminated": total_requests_eliminated,
            "cost_savings_usd": round(total_cost_savings, 6),
            "performance_improvement_ms": int(total_perf_ms),
        },
    }


