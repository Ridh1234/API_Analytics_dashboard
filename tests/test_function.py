import json
from pathlib import Path

from function import analyze_api_logs


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_analyze_api_logs_basic_sample():
    logs = load_json("tests/test_data/sample_small.json")
    result = analyze_api_logs(logs)

    assert "summary" in result
    assert result["summary"]["total_requests"] == 15
    assert result["summary"]["avg_response_time_ms"] > 0
    assert "endpoint_stats" in result and len(result["endpoint_stats"]) >= 1

    # Ensure /api/reports appears and is slow
    reports = [e for e in result["endpoint_stats"] if e["endpoint"] == "/api/reports"]
    assert len(reports) == 1
    assert reports[0]["request_count"] == 3
    assert reports[0]["avg_response_time_ms"] >= 1950

    issues = result["performance_issues"]
    slow_reports = [i for i in issues if i["type"] == "slow_endpoint" and i["endpoint"] == "/api/reports"]
    assert slow_reports, "Expected slow endpoint issue for /api/reports"
    assert slow_reports[0]["severity"] in {"high", "critical", "medium"}

    # Advanced outputs present
    assert "cost_analysis" in result
    assert "anomalies" in result


