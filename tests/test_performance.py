import time
from function import analyze_api_logs


def _gen_logs(n: int):
    logs = []
    base_ts = "2025-01-15T10:{:02d}:{:02d}Z"
    endpoints = ["/api/users", "/api/payments", "/api/reports", "/api/search", "/api/data"]
    methods = ["GET", "POST"]
    for i in range(n):
        m = methods[i % len(methods)]
        ep = endpoints[i % len(endpoints)]
        mm = i % 60
        ss = (i * 7) % 60
        logs.append(
            {
                "timestamp": base_ts.format(mm, ss),
                "endpoint": ep,
                "method": m,
                "response_time_ms": 50 + (i % 1200),
                "status_code": 200 if i % 20 else 500,
                "user_id": f"user_{i % 200}",
                "request_size_bytes": 200 + (i % 4000),
                "response_size_bytes": 800 + (i % 20000),
            }
        )
    return logs


def test_performance_10k_under_2s():
    logs = _gen_logs(12000)
    start = time.perf_counter()
    result = analyze_api_logs(logs)
    elapsed = time.perf_counter() - start
    assert result["summary"]["total_requests"] == 12000
    assert elapsed < 2.0, f"Performance: took {elapsed:.3f}s which exceeds 2s budget"


