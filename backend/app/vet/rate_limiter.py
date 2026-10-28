"""A minimum-interval rate limiter. PROJECT_ROADMAP.md Part 10, task 3.

Nominatim's usage policy caps shared-instance use at 1 request/second; Overpass's public
instance asks for similarly light use. This is a "wait until enough time has passed since
the last call" limiter rather than a full token bucket with burst capacity - deliberately:
this application is single-process and single-user (PROJECT_STATE.md section 4.1), so there
is never more than one caller to arbitrate between, and a bucket's burst allowance would only
ever let this process itself briefly exceed the policy it exists to respect.
"""

from __future__ import annotations

import asyncio
import time


class RateLimiter:
    def __init__(self, min_interval_seconds: float) -> None:
        self._min_interval = min_interval_seconds
        self._lock = asyncio.Lock()
        self._last_call: float | None = None

    async def wait(self) -> None:
        """Block until at least `min_interval_seconds` have passed since the last call."""
        async with self._lock:
            now = time.monotonic()
            if self._last_call is not None:
                elapsed = now - self._last_call
                remaining = self._min_interval - elapsed
                if remaining > 0:
                    await asyncio.sleep(remaining)
            self._last_call = time.monotonic()


__all__ = ["RateLimiter"]
