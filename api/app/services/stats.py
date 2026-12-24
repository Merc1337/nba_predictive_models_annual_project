from collections import deque
from threading import Lock

import numpy as np

from app.schemas.stats import StatsResponse


class ForwardStats:
    """Счётчики процесса и ограниченная выборка времени ответа в миллисекундах."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._durations: deque[float] = deque(maxlen=1000)
        self._total = 0
        self._successful = 0

    def record(self, status_code: int, elapsed_ms: float) -> None:
        with self._lock:
            self._total += 1
            self._successful += int(200 <= status_code < 300)
            self._durations.append(elapsed_ms)

    def snapshot(self) -> StatsResponse:
        with self._lock:
            total, successful = self._total, self._successful
            sample = list(self._durations)
        p50, p95, p99 = (
            np.percentile(sample, [50, 95, 99]).tolist() if sample else (None, None, None)
        )
        return StatsResponse(
            total=total,
            successful=successful,
            errors=total - successful,
            sample_size=len(sample),
            p50_ms=p50,
            p95_ms=p95,
            p99_ms=p99,
        )
