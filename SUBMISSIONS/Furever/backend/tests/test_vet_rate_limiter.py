"""Tests for the rate limiter (PROJECT_ROADMAP.md Part 10, task 3)."""

from __future__ import annotations

import time

from app.vet.rate_limiter import RateLimiter


async def test_first_call_does_not_wait() -> None:
    limiter = RateLimiter(min_interval_seconds=1.0)
    start = time.monotonic()
    await limiter.wait()
    assert time.monotonic() - start < 0.05


async def test_second_call_waits_out_the_minimum_interval() -> None:
    limiter = RateLimiter(min_interval_seconds=0.2)
    await limiter.wait()
    start = time.monotonic()
    await limiter.wait()
    elapsed = time.monotonic() - start
    assert elapsed >= 0.18  # small tolerance for scheduling jitter


async def test_calls_spaced_out_already_do_not_wait_again() -> None:
    import asyncio

    limiter = RateLimiter(min_interval_seconds=0.1)
    await limiter.wait()
    await asyncio.sleep(0.15)
    start = time.monotonic()
    await limiter.wait()
    assert time.monotonic() - start < 0.05
