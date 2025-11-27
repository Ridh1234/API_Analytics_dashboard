from function import analyze_api_logs


def test_empty_input():
    result = analyze_api_logs([])
    assert result["summary"]["total_requests"] == 0
    assert result["summary"]["time_range"]["start"] is None
    assert result["summary"]["time_range"]["end"] is None
    assert result["endpoint_stats"] == []
    assert result["hourly_distribution"] == {}
    assert result["top_users_by_requests"] == []


def test_single_valid_entry():
    logs = [
        {
            "timestamp": "2025-01-15T10:00:00Z",
            "endpoint": "/api/one",
            "method": "GET",
            "response_time_ms": 100,
            "status_code": 200,
            "user_id": "u1",
            "request_size_bytes": 10,
            "response_size_bytes": 100,
        }
    ]
    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] == 1
    assert len(result["endpoint_stats"]) == 1
    es = result["endpoint_stats"][0]
    assert es["endpoint"] == "/api/one"
    assert es["request_count"] == 1


def test_malformed_entries_ignored():
    logs = [
        {"foo": "bar"},
        {
            "timestamp": "bad",
            "endpoint": "/api/a",
            "method": "GET",
            "response_time_ms": -10,
            "status_code": 200,
            "user_id": "u1",
            "request_size_bytes": 10,
            "response_size_bytes": 100,
        },
        {
            "timestamp": "2025-01-15T10:00:00Z",
            "endpoint": "/api/ok",
            "method": "GET",
            "response_time_ms": 50,
            "status_code": 200,
            "user_id": "u2",
            "request_size_bytes": 10,
            "response_size_bytes": 100,
        },
    ]
    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] == 1
    assert len(result["endpoint_stats"]) == 1
    assert result["endpoint_stats"][0]["endpoint"] == "/api/ok"


