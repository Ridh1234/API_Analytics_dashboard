from __future__ import annotations

import argparse
import json
from typing import Any, Dict, List, Optional

from analytics.aggregation import AggregationArtifacts, aggregate_logs
from analytics.anomalies import detect_anomalies
from analytics.cost import compute_costs
from analytics.performance import build_endpoint_stats, detect_performance_issues
from analytics.recommendations import generate_recommendations
from analytics.rate_limits import analyze_rate_limit_violations
from analytics.caching import find_caching_opportunities
from config import TOP_USERS_LIMIT
from utils import format_iso8601_utc


def analyze_api_logs(logs: List[dict], rate_limits_config: Optional[dict] = None) -> dict:
    """
    Core function that processes API call logs and generates analytics.
    Returns a dictionary matching the assignment's expected output structure.
    """
    artifacts: AggregationArtifacts = aggregate_logs(logs)

    # Summary
    avg_response_time_ms = (
        artifacts.total_response_time_ms / artifacts.total_requests if artifacts.total_requests else 0.0
    )
    error_rate_percentage = (
        (artifacts.total_errors / artifacts.total_requests) * 100.0 if artifacts.total_requests else 0.0
    )
    summary = {
        "total_requests": artifacts.total_requests,
        "time_range": {
            "start": format_iso8601_utc(artifacts.time_min),
            "end": format_iso8601_utc(artifacts.time_max),
        },
        "avg_response_time_ms": round(avg_response_time_ms, 2),
        "error_rate_percentage": round(error_rate_percentage, 2),
    }

    # Endpoint stats and performance issues
    endpoint_stats = build_endpoint_stats(artifacts.endpoint_accumulators)
    performance_issues = detect_performance_issues(endpoint_stats, artifacts.endpoint_accumulators)

    # Recommendations
    recommendations = generate_recommendations(endpoint_stats, performance_issues, artifacts.endpoint_accumulators)

    # Hourly distribution
    hourly_distribution = dict(sorted(artifacts.hourly_distribution.items()))

    # Top users
    users_sorted = sorted(artifacts.user_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_USERS_LIMIT]
    top_users_by_requests = [{"user_id": u, "request_count": c} for u, c in users_sorted]

    # Advanced features
    cost_analysis = compute_costs(artifacts.endpoint_accumulators)
    anomalies = detect_anomalies(artifacts)
    rate_limit_violations = analyze_rate_limit_violations(artifacts, rate_limits_config or {})
    caching = find_caching_opportunities(endpoint_stats, artifacts.endpoint_accumulators)

    return {
        "summary": summary,
        "endpoint_stats": endpoint_stats,
        "performance_issues": performance_issues,
        "recommendations": recommendations,
        "hourly_distribution": hourly_distribution,
        "top_users_by_requests": top_users_by_requests,
        "cost_analysis": cost_analysis,
        "anomalies": anomalies,
        "rate_limit_violations": rate_limit_violations,
        "caching_opportunities": caching["caching_opportunities"],
        "total_potential_savings": caching["total_potential_savings"],
    }


def _load_logs_from_file(path: str) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_output_to_file(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze API logs and output analytics as JSON.")
    parser.add_argument("--input", "-i", required=True, help="Path to JSON file containing log entries array")
    parser.add_argument("--output", "-o", required=False, help="Path to write analytics JSON (optional)")
    parser.add_argument("--rate-limits", required=False, help="Optional path to JSON rate limits config")
    args = parser.parse_args()

    logs = _load_logs_from_file(args.input)
    rate_limits_config = None
    if args.rate_limits:
        with open(args.rate_limits, "r", encoding="utf-8") as rf:
            rate_limits_config = json.load(rf)
    result = analyze_api_logs(logs, rate_limits_config=rate_limits_config)
    if args.output:
        _write_output_to_file(args.output, result)
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()


