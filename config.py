from typing import Dict, Final

# Core thresholds and configuration. Keep values centralized and override via env/config if needed.

# Response time thresholds in milliseconds by severity
RESPONSE_TIME_THRESHOLDS_MS: Final[Dict[str, int]] = {
    "medium": 500,
    "high": 1000,
    "critical": 2000,
}

# Error rate thresholds in percentage by severity
ERROR_RATE_THRESHOLDS_PERCENT: Final[Dict[str, float]] = {
    "medium": 5.0,
    "high": 10.0,
    "critical": 15.0,
}

# Cost model (Advanced Feature A)
COST_RATES: Final[Dict[str, float]] = {
    "per_request_usd": 0.0001,
    "per_ms_execution_usd": 0.000002,
    "memory_small_usd": 0.00001,   # 0-1KB
    "memory_medium_usd": 0.00005,  # 1-10KB
    "memory_large_usd": 0.0001,    # 10KB+
}

# Bucketing
FIVE_MIN_WINDOW_MINUTES: Final[int] = 5
HOURLY_BUCKET_STRFTIME: Final[str] = "%H:00"

# Limits and defaults
TOP_USERS_LIMIT: Final[int] = 5


