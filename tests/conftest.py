import json
from datetime import datetime, timezone
from typing import Any, Dict, List

_RESULTS: List[Dict[str, Any]] = []


def pytest_runtest_logreport(report):
    if report.when != "call":
        return
    entry = {
        "nodeid": report.nodeid,
        "outcome": report.outcome,
        "duration_s": getattr(report, "duration", None),
        "sections": [],
    }
    # Capture any sections (stdout/stderr/log) if available
    for name, content in getattr(report, "sections", []):
        entry["sections"].append({"name": name, "content": content})
    _RESULTS.append(entry)


def pytest_sessionfinish(session, exitstatus):
    passed = [r for r in _RESULTS if r["outcome"] == "passed"]
    failed = [r for r in _RESULTS if r["outcome"] == "failed"]
    skipped = [r for r in _RESULTS if r["outcome"] == "skipped"]
    summary = {
        "total": len(_RESULTS),
        "passed": len(passed),
        "failed": len(failed),
        "skipped": len(skipped),
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "duration_s_total": round(sum((r.get("duration_s") or 0.0) for r in _RESULTS), 6),
    }
    payload = {
        "summary": summary,
        "passed_tests": [r["nodeid"] for r in passed],
        "results": _RESULTS,
    }
    # Write into tests/ so it stays alongside datasets
    output_path = session.config.rootpath / "tests" / "test_results.json"
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    except Exception:
        # Best-effort; do not fail the session on write issues
        pass


