from __future__ import annotations

from typing import Dict, List, Tuple

from analytics.types import EndpointAccumulator
from config import COST_RATES, RESPONSE_TIME_THRESHOLDS_MS


def _memory_cost_for_tiers(tier_counts: Dict[str, int]) -> float:
    return (
        tier_counts.get("small", 0) * COST_RATES["memory_small_usd"]
        + tier_counts.get("medium", 0) * COST_RATES["memory_medium_usd"]
        + tier_counts.get("large", 0) * COST_RATES["memory_large_usd"]
    )


def compute_costs(endpoint_accumulators: Dict[str, EndpointAccumulator]) -> dict:
    request_costs = 0.0
    execution_costs = 0.0
    memory_costs = 0.0
    cost_by_endpoint: List[dict] = []

    # Optimization potential: assume we can reduce avg response time to 500ms where above it.
    # Sum potential execution time savings beyond 500ms, priced at per_ms_execution_usd.
    potential_savings_usd = 0.0

    for endpoint, acc in endpoint_accumulators.items():
        if acc.request_count <= 0:
            cost_by_endpoint.append({"endpoint": endpoint, "total_cost": 0.0, "cost_per_request": 0.0})
            continue

        endpoint_request_cost = acc.request_count * COST_RATES["per_request_usd"]
        endpoint_execution_cost = acc.sum_response_time_ms * COST_RATES["per_ms_execution_usd"]
        endpoint_memory_cost = _memory_cost_for_tiers(acc.memory_tier_counts)

        request_costs += endpoint_request_cost
        execution_costs += endpoint_execution_cost
        memory_costs += endpoint_memory_cost

        total_cost_endpoint = endpoint_request_cost + endpoint_execution_cost + endpoint_memory_cost
        cost_by_endpoint.append(
            {
                "endpoint": endpoint,
                "total_cost": round(total_cost_endpoint, 6),
                "cost_per_request": round(total_cost_endpoint / acc.request_count, 6),
            }
        )

        # Potential savings to bring average to 500ms threshold if above
        avg_ms = acc.sum_response_time_ms / acc.request_count
        threshold = RESPONSE_TIME_THRESHOLDS_MS["medium"]
        if avg_ms > threshold:
            extra_ms_per_req = avg_ms - threshold
            potential_savings_usd += (extra_ms_per_req * acc.request_count) * COST_RATES["per_ms_execution_usd"]

    total_cost = request_costs + execution_costs + memory_costs
    cost_by_endpoint.sort(key=lambda x: x["endpoint"])
    return {
        "total_cost_usd": round(total_cost, 6),
        "cost_breakdown": {
            "request_costs": round(request_costs, 6),
            "execution_costs": round(execution_costs, 6),
            "memory_costs": round(memory_costs, 6),
        },
        "cost_by_endpoint": cost_by_endpoint,
        "optimization_potential_usd": round(potential_savings_usd, 6),
    }


