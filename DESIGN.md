## DESIGN

### Overview
This solution is engineered as a modular, production-ready analytics component rather than a one-off script. The core entry (`function.py`) orchestrates well-defined modules for validation, aggregation, performance diagnostics, anomaly detection, recommendations, cost estimation, rate limit analysis, and caching opportunities.

### Key Decisions
- Single-pass aggregation: We aggregate once and compute downstream views from shared artifacts to keep performance linear and memory bounded.
- Strict validation and normalization: Malformed entries are skipped safely to avoid contaminating metrics.
- UTC normalization: All timestamp handling is done in UTC to avoid time zone ambiguity.
- Deterministic outputs: Endpoint stats are sorted for consistent diffs and test stability.
- Config-driven thresholds: Response time and error rate thresholds live in `config.py` for clarity and tuning.

### Modules
- `analytics/validators.py`: Converts raw dicts into `NormalizedLogEntry` or drops invalid data.
- `analytics/aggregation.py`: Builds `AggregationArtifacts` containing endpoint accumulators, hourly distribution, five-minute windows, per-user and per-endpoint minute/hour counts, users, and global timing.
- `analytics/performance.py`: Produces endpoint stats and detects performance issues with severity mapped to thresholds.
- `analytics/anomalies.py`: Implements Advanced Feature B (request spikes, response degradation, error clusters, unusual users) using 5-minute windows.
- `analytics/recommendations.py`: Actionable advice grounded in the above diagnostics and usage patterns (e.g., caching).
- `analytics/cost.py`: Implements Advanced Feature A. Computes per-request, execution time, and memory tier costs, and a realistic optimization potential by bringing slow endpoints to 500ms.
- `analytics/rate_limits.py`: Implements Advanced Feature C. Detects per-user and per-endpoint rate limit violations per minute and per hour.
- `analytics/caching.py`: Implements Advanced Feature D. Flags endpoints with high GET ratio, low error rate, and consistent behavior; estimates hit rate, savings, TTL, and confidence.

### Advanced Features Implemented
1) Cost Estimation Engine (A): Useful in serverless contexts for operational awareness and prioritization of optimization work.
2) Anomaly Detection (B): Provides operational signals for spikes, degradations, and error clusters beyond static thresholds.
3) Rate Limiting Analysis (C): Surfaces per-user and per-endpoint breaches against provided config.
4) Caching Opportunity Analysis (D): Identifies high-impact caching targets and quantifies benefits.

### Trade-offs
- Anomaly baselines: We compute normal rates using observed windows in-range rather than long historical priors. This is robust for the assignment dataset; in production, baselines should be persisted and seasonality-aware.
- Hour bucket key format: Use `HH:00` instead of multi-day keys for clarity in typical single-day datasets. For multi-day data, keys could be `YYYY-MM-DD HH:00` or returned as a time series.
- Memory cost tiers use response size only. Real systems may incorporate request size and memory duration with allocated memory vs. used memory models.

### Scaling to 1M+ Logs
- The algorithmic core is O(n). Python can handle millions of rows if GC pressure and object churn are minimized.
- Practical steps:
  - Use iterators/streaming parsing (e.g., `ijson`) for very large inputs to avoid loading full JSON arrays.
  - Replace Python dicts with specialized arrays or `numpy` for hot paths if profiling shows bottlenecks.
  - Persist windowed aggregates to a columnar store for cross-run baselines and lower memory footprint.
  - Parallelize by partitioning on time or endpoint, then reduce partial aggregates.

### Future Improvements
- Adopt `pydantic` or `attrs` for validation speed and clarity.
- Pluggable storage for baselines to improve anomaly accuracy.
- Optional `pandas` pathway for extremely large datasets with vectorized operations.
- CLI subcommands for streaming mode and output filtering.

### Time Spent
- Design and implementation: ~6 hours
- Tests and datasets/scripts: ~2 hours
- Documentation and polish: ~1 hour


