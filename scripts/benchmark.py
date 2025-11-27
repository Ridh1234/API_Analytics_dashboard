from __future__ import annotations

import json
import time
from pathlib import Path

from function import analyze_api_logs
from scripts.generate_synthetic_data import generate_logs


def run_benchmark(count: int) -> float:
    logs = generate_logs(count)
    start = time.perf_counter()
    _ = analyze_api_logs(logs)
    return time.perf_counter() - start


def main():
    sizes = [1_000, 5_000, 10_000, 20_000]
    for n in sizes:
        elapsed = run_benchmark(n)
        print(f"{n:>6} logs -> {elapsed:.3f}s")


if __name__ == "__main__":
    main()


