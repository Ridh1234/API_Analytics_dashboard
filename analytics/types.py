from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, List, Tuple


@dataclass
class NormalizedLogEntry:
    timestamp: datetime
    endpoint: str
    method: str
    response_time_ms: int
    status_code: int
    user_id: str
    request_size_bytes: int
    response_size_bytes: int


@dataclass
class EndpointAccumulator:
    request_count: int = 0
    sum_response_time_ms: int = 0
    fastest_request_ms: Optional[int] = None
    slowest_request_ms: Optional[int] = None
    error_count: int = 0
    status_counts: Dict[int, int] = field(default_factory=dict)
    method_counts: Dict[str, int] = field(default_factory=dict)
    # Memory tier counts for cost analysis
    memory_tier_counts: Dict[str, int] = field(default_factory=lambda: {"small": 0, "medium": 0, "large": 0})

    def update(self, entry: NormalizedLogEntry) -> None:
        self.request_count += 1
        self.sum_response_time_ms += entry.response_time_ms
        if self.fastest_request_ms is None or entry.response_time_ms < self.fastest_request_ms:
            self.fastest_request_ms = entry.response_time_ms
        if self.slowest_request_ms is None or entry.response_time_ms > self.slowest_request_ms:
            self.slowest_request_ms = entry.response_time_ms
        if entry.status_code >= 400:
            self.error_count += 1
        self.status_counts[entry.status_code] = self.status_counts.get(entry.status_code, 0) + 1
        method = entry.method.upper()
        self.method_counts[method] = self.method_counts.get(method, 0) + 1
        # Memory tier by response size
        if entry.response_size_bytes <= 1024:
            self.memory_tier_counts["small"] += 1
        elif entry.response_size_bytes <= 10 * 1024:
            self.memory_tier_counts["medium"] += 1
        else:
            self.memory_tier_counts["large"] += 1


@dataclass
class WindowAggregate:
    count: int = 0
    sum_response_time_ms: int = 0
    error_count: int = 0

    def update(self, entry: NormalizedLogEntry) -> None:
        self.count += 1
        self.sum_response_time_ms += entry.response_time_ms
        if entry.status_code >= 400:
            self.error_count += 1



