"""Lazy model loading and the exclusive GPU lease.

This machine has 6 GB of VRAM (see HARDWARE_BASELINE.md). A 7B quantised LLM needs roughly
5.2-5.6 GB; the CV stack needs roughly 2.5-3.5 GB. They do not fit at the same time.

The strategy, from PROJECT_ROADMAP.md section 3.1, is phase exclusivity: the CV phase takes
the lease, loads what it needs, runs, then releases everything and verifies VRAM actually
came back. Only then may the LLM phase start. ``gpu_lease()`` serialises the two.

Torch is imported lazily and optionally so that the API, the schemas and the test suite all
work on a machine where torch is missing or broken.
"""

from __future__ import annotations

import asyncio
import gc
from collections.abc import Callable
from typing import Any

import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)


def _torch() -> Any | None:
    """Return the torch module, or None if it is unavailable."""
    try:
        import torch
    except ImportError:
        return None
    return torch


def cuda_available() -> bool:
    torch = _torch()
    return bool(torch and torch.cuda.is_available())


def vram_used_mb() -> float | None:
    """VRAM currently allocated by this process, in MB. None without CUDA."""
    torch = _torch()
    if not (torch and torch.cuda.is_available()):
        return None
    return torch.cuda.memory_allocated() / (1024 * 1024)


def vram_reserved_mb() -> float | None:
    """VRAM reserved by torch's caching allocator, in MB. None without CUDA."""
    torch = _torch()
    if not (torch and torch.cuda.is_available()):
        return None
    return torch.cuda.memory_reserved() / (1024 * 1024)


def device_summary() -> dict[str, Any]:
    """Describe the compute device, for /health and HARDWARE_BASELINE.md."""
    torch = _torch()
    if torch is None:
        return {"torch_installed": False, "cuda_available": False, "device": "cpu"}
    if not torch.cuda.is_available():
        return {
            "torch_installed": True,
            "torch_version": torch.__version__,
            "cuda_available": False,
            "device": "cpu",
        }
    props = torch.cuda.get_device_properties(0)
    return {
        "torch_installed": True,
        "torch_version": torch.__version__,
        "cuda_available": True,
        "cuda_version": torch.version.cuda,
        "device": "cuda:0",
        "device_name": props.name,
        "total_vram_mb": round(props.total_memory / (1024 * 1024)),
        "allocated_mb": round(vram_used_mb() or 0.0, 1),
        "reserved_mb": round(vram_reserved_mb() or 0.0, 1),
    }


class ModelManager:
    """Owns model lifetimes and the exclusive GPU lease.

    Models are registered with a loader callable and instantiated on first use, so an
    unused stage never costs VRAM.
    """

    def __init__(self) -> None:
        self._loaders: dict[str, Callable[[], Any]] = {}
        self._loaded: dict[str, Any] = {}
        self._lock = asyncio.Lock()
        self._settings = get_settings()

    # -- registration ------------------------------------------------------------------

    def register(self, key: str, loader: Callable[[], Any]) -> None:
        """Register a lazily-constructed model under ``key``."""
        if key in self._loaders:
            raise ValueError(f"A model is already registered under {key!r}")
        self._loaders[key] = loader
        logger.debug("model.registered", key=key)

    def ensure_registered(self, key: str, loader: Callable[[], Any]) -> None:
        """Register ``key`` if it is not already registered.

        Stages are constructed once per process but the manager is a singleton shared
        with the tests, so a stage cannot assume it is the first to register its model.
        """
        if key not in self._loaders:
            self.register(key, loader)

    def get(self, key: str) -> Any:
        """Return the model, loading it on first access."""
        if key in self._loaded:
            return self._loaded[key]
        if key not in self._loaders:
            raise KeyError(f"No model registered under {key!r}")

        before = vram_used_mb()
        model = self._loaders[key]()
        self._loaded[key] = model
        after = vram_used_mb()
        logger.info(
            "model.loaded",
            key=key,
            vram_delta_mb=round((after - before), 1)
            if (before is not None and after is not None)
            else None,
        )
        return model

    @property
    def loaded_keys(self) -> list[str]:
        return sorted(self._loaded)

    # -- release -----------------------------------------------------------------------

    def release(self, key: str) -> None:
        """Drop one model and free its memory."""
        if self._loaded.pop(key, None) is not None:
            self._collect()
            logger.info("model.released", key=key)

    def release_all(self) -> dict[str, Any]:
        """Drop every loaded model and verify VRAM actually came back.

        Returns a report with the before/after figures and whether the release met the
        configured threshold. A failure here is logged loudly rather than raised: the
        run has already produced its result, and crashing would lose it. The soak test
        in Part 11 is what turns a persistent leak into a hard failure.
        """
        keys = self.loaded_keys
        before = vram_used_mb()
        self._loaded.clear()
        self._collect()
        after = vram_used_mb()

        threshold = self._settings.vram_release_threshold_mb
        clean = after is None or after <= threshold

        report = {
            "released": keys,
            "vram_before_mb": round(before, 1) if before is not None else None,
            "vram_after_mb": round(after, 1) if after is not None else None,
            "threshold_mb": threshold,
            "clean": clean,
        }
        if not clean:
            logger.warning("model.release_incomplete", **report)
        else:
            logger.info("model.release_all", **report)
        return report

    def _collect(self) -> None:
        gc.collect()
        torch = _torch()
        if torch and torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

    # -- the lease ---------------------------------------------------------------------

    def gpu_lease(self) -> _GpuLease:
        """Acquire exclusive GPU use for a phase.

        Usage::

            async with manager.gpu_lease():
                ...run the CV stages...
            # every CV model is released here, before the LLM phase begins

        Concurrent requests queue. That is acceptable for single-user local use and is
        the documented behaviour - see PROJECT_ROADMAP.md section 3.1.
        """
        return _GpuLease(self)


class _GpuLease:
    """Async context manager that serialises GPU phases and guarantees release."""

    def __init__(self, manager: ModelManager) -> None:
        self._manager = manager
        self.report: dict[str, Any] | None = None

    async def __aenter__(self) -> ModelManager:
        await self._manager._lock.acquire()
        logger.debug("gpu.lease_acquired")
        return self._manager

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        try:
            # Release even when the phase failed - especially when it failed.
            self.report = self._manager.release_all()
        finally:
            self._manager._lock.release()
            logger.debug("gpu.lease_released")


#: Process-wide instance. One GPU, one manager.
model_manager = ModelManager()


__all__ = [
    "ModelManager",
    "cuda_available",
    "device_summary",
    "model_manager",
    "vram_reserved_mb",
    "vram_used_mb",
]
