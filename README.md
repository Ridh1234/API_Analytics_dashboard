# API Analytics Engine

**A production-grade serverless analytics function for processing and analyzing API call logs at scale**

---

## Overview

This project implements a comprehensive API log analytics engine designed for serverless environments. Built with production-quality standards, it processes large-scale API logs to generate actionable insights, performance diagnostics, cost estimations, and anomaly detection across multiple dimensions.

The system demonstrates enterprise-grade software engineering practices including modular architecture, comprehensive testing, performance optimization, and scalability considerations for datasets ranging from thousands to millions of log entries.

### Key Capabilities

- **Core Analytics**: Request summaries, endpoint statistics, temporal distributions, user activity patterns
- **Performance Diagnostics**: Intelligent detection of slow endpoints and high error rates with configurable severity thresholds
- **Cost Analysis**: Multi-dimensional cost estimation covering request, execution time, and memory tier costs with optimization recommendations
- **Anomaly Detection**: Statistical identification of traffic spikes, response time degradation, error clusters, and unusual user behavior patterns
- **Rate Limiting Analysis**: Violation detection for per-user and per-endpoint rate limits across minute and hour windows
- **Caching Optimization**: Data-driven identification of caching opportunities with hit-rate predictions and ROI calculations
- **Edge Case Handling**: Robust validation and error handling for malformed data, invalid timestamps, and boundary conditions
- **Performance Optimization**: Single-pass O(n) aggregation algorithm capable of processing 10,000+ logs in under 2 seconds

---

## Architecture

The system follows a modular pipeline architecture with clear separation of concerns:

![Backend Architecture](public/Backend_architecture.png)

### Component Overview

1. **Validators**: Input normalization and sanitization layer
2. **Aggregation Engine**: Single-pass O(n) data collection with windowed time series
3. **Analytics Modules**: Specialized processors for performance, cost, anomalies, rate limits, and caching analysis
4. **Orchestrator**: Central coordinator managing the analysis pipeline
5. **Output Layer**: Structured JSON generation for consumption by downstream systems

---

## User Interface

The system includes a sophisticated web-based visualization dashboard for interactive data exploration:

### Main Dashboard View
![Dashboard Interface 1](public/interface1.png)

Features include performance gauges, traffic flow visualization, and response time heatmaps.

### Analytics & Insights
![Dashboard Interface 2](public/interface2.png)

Comprehensive charts for cost breakdown, endpoint performance, top users, and anomaly timelines.

---

## Technology Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.10+ |
| **Testing Framework** | pytest |
| **Data Processing** | Native Python (datetime, collections) |
| **Configuration** | Centralized config.py |
| **Frontend** | HTML5, CSS3, Chart.js |
| **Development Tools** | Virtual environments, type hints |

---

## Project Structure

```
.
├── function.py                     # Main entry point and orchestrator
├── config.py                       # Configuration and thresholds
├── utils.py                        # Utility functions and helpers
├── analytics/                      # Core analytics modules
│   ├── aggregation.py             # Data aggregation engine
│   ├── validators.py              # Input validation and normalization
│   ├── performance.py             # Performance issue detection
│   ├── anomalies.py               # Anomaly detection algorithms
│   ├── cost.py                    # Cost estimation engine
│   ├── rate_limits.py             # Rate limiting analysis
│   ├── caching.py                 # Caching opportunity identification
│   └── recommendations.py         # Recommendation generation
├── tests/                         # Comprehensive test suite
│   ├── test_function.py           # Core functionality tests
│   ├── test_edge_cases.py         # Edge case validation
│   ├── test_performance.py        # Performance benchmarks
│   ├── test_integration.py        # End-to-end integration tests
│   ├── conftest.py                # pytest configuration
│   └── test_data/                 # Test datasets
├── scripts/                       # Utility scripts
│   ├── generate_synthetic_data.py # Realistic data generation
│   └── benchmark.py               # Performance benchmarking
├── dashboards/                    # Visualization layer
│   ├── index.html                 # Dashboard UI
│   ├── app.js                     # Client-side logic
│   └── styles.css                 # Styling
├── public/                        # Documentation assets
├── DESIGN.md                      # Design decisions and rationale
└── requirements.txt               # Python dependencies
```

---

## Installation & Setup

### Prerequisites

- Python 3.10 or higher
- pip package manager
- Virtual environment (recommended)

### Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd api-analytics-engine

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\Activate

# Install dependencies
pip install -r requirements.txt

# Run tests to verify installation
python -m pytest -q
```

---

## Usage

### Basic Analysis

Process a JSON array of API logs and output analytics:

```bash
python function.py --input tests/test_data/sample_small.json --output results.json
```

### Advanced: Rate Limiting Analysis

Include rate limit violation detection with custom thresholds:

```bash
python function.py \
  --input tests/test_data/sample_small.json \
  --rate-limits config/rate_limits.json \
  --output results.json
```

Rate limits configuration format:
```json
{
  "rate_limits": {
    "per_user": {
      "requests_per_minute": 100,
      "requests_per_hour": 1000
    },
    "per_endpoint": {
      "requests_per_minute": 500,
      "requests_per_hour": 5000
    }
  }
}
```

### Generate Synthetic Data

Create realistic test datasets with varied characteristics:

```bash
# Generate 5,000 logs spanning 8 hours
python scripts/generate_synthetic_data.py \
  --count 5000 \
  --output tests/test_data/sample_5k.json \
  --hours 8

# Generate large-scale dataset (250K logs) with compact output
python scripts/generate_synthetic_data.py \
  --count 250000 \
  --output tests/test_data/sample_250k.json \
  --hours 24 \
  --compact
```

### Performance Benchmarking

```bash
python scripts/benchmark.py
```

### Interactive Dashboard

Open `dashboards/index.html` in a web browser and upload either:
- Raw dataset JSON (will compute analytics in-browser)
- Pre-computed analytics JSON (for visualization)

---

## Testing

The project includes a comprehensive test suite covering multiple dimensions:

### Test Categories

- **Unit Tests**: Core functionality validation
- **Edge Cases**: Boundary conditions and error handling
- **Performance Tests**: Processing speed benchmarks (10K+ logs under 2s)
- **Integration Tests**: End-to-end pipeline validation

### Running Tests

```bash
# Run all tests
python -m pytest -q

# Run with coverage report
python -m pytest --cov=analytics --cov-report=html

# Run specific test categories
python -m pytest tests/test_edge_cases.py -v
python -m pytest tests/test_performance.py -v
```

### Test Results

Test execution results are automatically persisted to `tests/test_results.json` for audit and tracking purposes.

---

## Performance Characteristics

### Time Complexity

- **Aggregation**: O(n) single-pass over log entries
- **Endpoint Sorting**: O(e log e) where e = number of unique endpoints
- **Overall**: O(n + e log e) ≈ O(n) for typical datasets

### Space Complexity

- O(e + u + w) where:
  - e = unique endpoints
  - u = unique users
  - w = 5-minute time windows observed

### Benchmarks

| Dataset Size | Processing Time | Memory Usage |
|-------------|-----------------|--------------|
| 10,000 logs | ~0.3s | ~15 MB |
| 50,000 logs | ~1.2s | ~60 MB |
| 100,000 logs | ~2.5s | ~120 MB |
| 250,000 logs | ~6.0s | ~280 MB |

*Benchmarks measured on standard development hardware (Intel i7, 16GB RAM)*

---

## Configuration

All thresholds and settings are centralized in `config.py`:

```python
# Response time thresholds (milliseconds)
RESPONSE_TIME_THRESHOLDS_MS = {
    'medium': 500,
    'high': 1000,
    'critical': 2000
}

# Error rate thresholds (percentage)
ERROR_RATE_THRESHOLDS_PERCENT = {
    'medium': 5.0,
    'high': 10.0,
    'critical': 15.0
}

# Cost rates (USD)
COST_PER_REQUEST_USD = 0.0001
COST_PER_MS_EXECUTION_USD = 0.000002
```

---

## Output Format

The analytics engine produces structured JSON output:

```json
{
  "summary": {
    "total_requests": 5000,
    "time_range": { "start": "...", "end": "..." },
    "avg_response_time_ms": 342.5,
    "error_rate_percentage": 4.2
  },
  "endpoint_stats": [...],
  "performance_issues": [...],
  "recommendations": [...],
  "cost_analysis": {...},
  "anomalies": [...],
  "rate_limit_violations": {...},
  "caching_opportunities": [...],
  "hourly_distribution": {...},
  "top_users_by_requests": [...]
}
```

Full schema documentation available in `DESIGN.md`.

---

## Design Decisions

Key architectural and implementation decisions are documented in `DESIGN.md`, including:

- Single-pass aggregation strategy
- Anomaly detection baseline computation
- Cost optimization heuristics
- Scaling considerations for 1M+ logs
- Trade-offs and future improvements

---

## Scaling Considerations

### Current Capabilities

- Handles datasets up to 1M logs in reasonable time
- Memory-efficient single-pass processing
- Configurable for various deployment environments

### Production Scaling Strategies

1. **Streaming Processing**: Use iterators (ijson) for extremely large files
2. **Parallel Processing**: Partition by time/endpoint and aggregate results
3. **Database Integration**: Persist window aggregates for historical baseline analysis
4. **Columnar Storage**: Leverage pandas/numpy for vectorized operations at scale

---

## Development

### Code Quality Standards

- PEP 8 compliance for Python code
- Type hints throughout codebase
- Comprehensive docstrings
- Modular design with clear separation of concerns
- No hardcoded values (configuration-driven)

### Contributing Guidelines

1. Maintain test coverage above 80%
2. Document design decisions for significant changes
3. Follow existing code structure and naming conventions
4. Add integration tests for new features
5. Update DESIGN.md for architectural changes

---

## License

MIT License - see LICENSE file for details

---

## Contact

For questions, issues, or contributions, please open an issue in the repository.

---

**Built with production-grade engineering practices | Optimized for scale | Designed for maintainability**
