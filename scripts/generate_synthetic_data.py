from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from typing import List


# Endpoint configurations with realistic characteristics
ENDPOINT_PROFILES = {
    "/api/users": {
        "methods": ["GET", "POST", "PUT"],
        "method_weights": [70, 20, 10],
        "base_response_ms": (80, 250),
        "spike_response_ms": (300, 600),
        "error_rate": 0.02,
        "memory_profile": "small",
    },
    "/api/posts": {
        "methods": ["GET", "POST", "DELETE"],
        "method_weights": [60, 35, 5],
        "base_response_ms": (100, 300),
        "spike_response_ms": (400, 800),
        "error_rate": 0.03,
        "memory_profile": "medium",
    },
    "/api/comments": {
        "methods": ["GET", "POST"],
        "method_weights": [55, 45],
        "base_response_ms": (90, 200),
        "spike_response_ms": (250, 500),
        "error_rate": 0.025,
        "memory_profile": "small",
    },
    "/api/payments": {
        "methods": ["POST", "GET"],
        "method_weights": [80, 20],
        "base_response_ms": (200, 600),
        "spike_response_ms": (800, 1500),
        "error_rate": 0.12,  # Higher error rate for payments
        "memory_profile": "medium",
    },
    "/api/reports": {
        "methods": ["GET", "POST"],
        "method_weights": [90, 10],
        "base_response_ms": (800, 1800),  # Slow endpoint
        "spike_response_ms": (2000, 3500),
        "error_rate": 0.04,
        "memory_profile": "large",
    },
    "/api/search": {
        "methods": ["GET", "POST"],
        "method_weights": [95, 5],
        "base_response_ms": (150, 400),
        "spike_response_ms": (600, 1200),
        "error_rate": 0.05,
        "memory_profile": "medium",
    },
    "/api/analytics": {
        "methods": ["GET"],
        "method_weights": [100],
        "base_response_ms": (400, 900),
        "spike_response_ms": (1000, 2000),
        "error_rate": 0.03,
        "memory_profile": "large",
    },
    "/api/auth": {
        "methods": ["POST"],
        "method_weights": [100],
        "base_response_ms": (150, 350),
        "spike_response_ms": (500, 900),
        "error_rate": 0.08,
        "memory_profile": "small",
    },
}

MEMORY_PROFILES = {
    "small": (200, 1024),       # 200B - 1KB
    "medium": (1024, 10240),    # 1KB - 10KB
    "large": (10240, 102400),   # 10KB - 100KB
}

STATUS_CODES = {
    "success": [200, 201, 204],
    "client_error": [400, 401, 403, 404, 422],
    "server_error": [500, 502, 503],
}


def generate_logs(n: int, start_date: str = "2025-01-15T08:00:00Z", hours: int = 12) -> List[dict]:
    """
    Generate realistic synthetic API logs with varied characteristics.
    
    Args:
        n: Number of log entries to generate
        start_date: Starting timestamp (ISO format)
        hours: Time span in hours for the logs
    """
    logs = []
    random.seed(42)  # For reproducibility, remove for true randomness
    
    base_time = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
    time_span_seconds = hours * 3600
    
    # User pool - create realistic user distribution (some power users, many casual)
    num_users = max(100, n // 20)  # ~5% unique users
    user_weights = [random.paretovariate(1.5) for _ in range(num_users)]
    user_pool = [f"user_{str(i).zfill(6)}" for i in range(num_users)]
    
    # Endpoint popularity weights (some endpoints get more traffic)
    endpoint_list = list(ENDPOINT_PROFILES.keys())
    endpoint_weights = [100, 80, 60, 120, 30, 90, 40, 70]  # Relative traffic volumes
    
    print(f"Generating {n:,} logs across {hours} hours with {num_users:,} unique users...")
    
    for i in range(n):
        # Progress indicator for large datasets
        if i > 0 and i % 50000 == 0:
            print(f"  Generated {i:,}/{n:,} logs ({(i/n)*100:.1f}%)")
        
        # Select endpoint based on weights
        endpoint = random.choices(endpoint_list, weights=endpoint_weights, k=1)[0]
        profile = ENDPOINT_PROFILES[endpoint]
        
        # Select method based on endpoint profile
        method = random.choices(profile["methods"], weights=profile["method_weights"], k=1)[0]
        
        # Generate timestamp with realistic distribution (more traffic during certain hours)
        # Add traffic patterns: peaks and valleys
        hour_factor = (i / n) * hours
        traffic_multiplier = 1 + 0.5 * random.random() * abs(((hour_factor % 24) - 12) / 6)
        random_offset = random.uniform(0, time_span_seconds * traffic_multiplier)
        timestamp = base_time + timedelta(seconds=random_offset)
        
        # Determine if this is a spike period (5% chance)
        is_spike = random.random() < 0.05
        
        # Generate response time based on endpoint and spike status
        if is_spike:
            response_time_ms = random.randint(*profile["spike_response_ms"])
        else:
            response_time_ms = random.randint(*profile["base_response_ms"])
        
        # Add occasional outliers (very slow responses, 1% chance)
        if random.random() < 0.01:
            response_time_ms = int(response_time_ms * random.uniform(2.0, 4.0))
        
        # Generate status code based on error rate
        if random.random() < profile["error_rate"]:
            # Error case
            if random.random() < 0.6:
                status_code = random.choice(STATUS_CODES["client_error"])
            else:
                status_code = random.choice(STATUS_CODES["server_error"])
        else:
            # Success case
            status_code = random.choice(STATUS_CODES["success"])
        
        # Select user with weighted distribution (power users appear more)
        user_id = random.choices(user_pool, weights=user_weights, k=1)[0]
        
        # Generate request/response sizes based on memory profile
        memory_range = MEMORY_PROFILES[profile["memory_profile"]]
        request_size_bytes = random.randint(100, 5000)
        response_size_bytes = random.randint(*memory_range)
        
        # Errors typically have smaller response sizes
        if status_code >= 400:
            response_size_bytes = random.randint(200, 2000)
        
        logs.append({
            "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "endpoint": endpoint,
            "method": method,
            "response_time_ms": response_time_ms,
            "status_code": status_code,
            "user_id": user_id,
            "request_size_bytes": request_size_bytes,
            "response_size_bytes": response_size_bytes,
        })
    
    # Sort logs by timestamp for realism
    logs.sort(key=lambda x: x["timestamp"])
    
    print(f"✓ Generated {n:,} logs successfully")
    return logs


def main():
    parser = argparse.ArgumentParser(
        description="Generate realistic synthetic API log dataset with varied characteristics."
    )
    parser.add_argument(
        "--count", "-c",
        type=int,
        default=10000,
        help="Number of log entries to generate (default: 10000)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        required=True,
        help="Output JSON file path"
    )
    parser.add_argument(
        "--start",
        type=str,
        default="2025-01-15T08:00:00Z",
        help="Start timestamp in ISO format (default: 2025-01-15T08:00:00Z)"
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=12,
        help="Time span in hours for the logs (default: 12)"
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Output compact JSON (no indentation) for large files"
    )
    
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print("Synthetic API Log Generator")
    print(f"{'='*60}\n")
    
    data = generate_logs(args.count, start_date=args.start, hours=args.hours)
    
    print(f"\nWriting to {args.output}...")
    indent = None if args.compact else 2
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent)
    
    # Print statistics
    file_size_mb = len(json.dumps(data)) / (1024 * 1024)
    print(f"\n{'='*60}")
    print("✓ Generation Complete!")
    print(f"{'='*60}")
    print(f"  Logs generated: {args.count:,}")
    print(f"  Time span: {args.hours} hours")
    print(f"  Output file: {args.output}")
    print(f"  File size: ~{file_size_mb:.2f} MB")
    print(f"  Endpoints: {len(ENDPOINT_PROFILES)}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()


