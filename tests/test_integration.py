import json
from pathlib import Path
from function import analyze_api_logs


def test_integration_with_sample_small_file():
    sample_path = Path("tests/test_data/sample_small.json")
    with sample_path.open("r", encoding="utf-8") as f:
        logs = json.load(f)
    result = analyze_api_logs(logs)
    assert "summary" in result
    assert "endpoint_stats" in result
    assert any(s["endpoint"] == "/api/users" for s in result["endpoint_stats"])


