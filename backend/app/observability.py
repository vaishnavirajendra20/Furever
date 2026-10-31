"""Small in-process metrics used for Part 15 local performance checks."""

from __future__ import annotations

from collections import deque
from threading import Lock


class RequestMetrics:
    def __init__(self, sample_size: int = 500) -> None:
        self._lock = Lock()
        self._sample: deque[float] = deque(maxlen=sample_size)
        self._requests = 0
        self._errors = 0

    def record(self, duration_ms: float, *, error: bool = False) -> None:
        with self._lock:
            self._requests += 1
            self._errors += int(error)
            self._sample.append(duration_ms)

    def snapshot(self) -> dict[str, int | float]:
        with self._lock:
            values = sorted(self._sample)
            p95 = values[min(len(values) - 1, int(len(values) * 0.95))] if values else 0.0
            return {
                "requests": self._requests,
                "errors": self._errors,
                "sample_count": len(values),
                "latency_p95_ms": round(p95, 2),
            }


request_metrics = RequestMetrics()

