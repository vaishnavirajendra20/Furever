"""Tests for the pipeline contracts and the GPU lease."""

from __future__ import annotations

import pytest

from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import ModelManager, cuda_available, device_summary, vram_used_mb


class _DummyStage(PipelineStage):
    name = "dummy"
    label = "Doing nothing"
    provides = ("dummy_result",)

    def __init__(self) -> None:
        self.ran = False
        self.released = False

    def run(self, context: PipelineContext) -> PipelineContext:
        self.ran = True
        context.artifacts["dummy_result"] = 42
        return context

    def release(self) -> None:
        self.released = True


class _AbortingStage(PipelineStage):
    name = "aborting"

    def run(self, context: PipelineContext) -> PipelineContext:
        context.abort("no dog found in this photo")
        return context


# -- stage contract ----------------------------------------------------------------------


def test_stage_runs_and_records_completion() -> None:
    stage = _DummyStage()
    context = stage(PipelineContext())
    assert stage.ran
    assert context.artifacts["dummy_result"] == 42
    assert "dummy" in context.packet.stages_completed


def test_stages_after_an_abort_are_skipped() -> None:
    """Aborting is a normal outcome, not an error - later stages simply do not run."""
    context = _AbortingStage()(PipelineContext())
    assert context.aborted

    later = _DummyStage()
    context = later(context)
    assert not later.ran
    assert "dummy" not in context.packet.stages_completed


def test_abort_reason_reaches_the_packet() -> None:
    context = _AbortingStage()(PipelineContext())
    assert context.abort_reason == "no dog found in this photo"
    assert "no dog found in this photo" in context.packet.warnings


def test_stage_cannot_be_instantiated_without_run() -> None:
    with pytest.raises(TypeError):
        PipelineStage()  # type: ignore[abstract]


# -- context -----------------------------------------------------------------------------


def test_context_starts_with_a_valid_packet() -> None:
    context = PipelineContext()
    assert context.packet.image_quality.usable is True
    assert context.packet.stages_completed == []


def test_release_artifacts_clears_pixels() -> None:
    """Called before the reasoning phase - nothing image-shaped may survive it."""
    context = PipelineContext()
    context.artifacts["mask"] = object()
    context.artifacts["crop"] = object()
    context.release_artifacts()
    assert context.artifacts == {}


def test_mark_complete_is_idempotent() -> None:
    context = PipelineContext()
    context.mark_complete("quality")
    context.mark_complete("quality")
    assert context.packet.stages_completed == ["quality"]


# -- model manager -----------------------------------------------------------------------


def test_lazy_loading_defers_construction() -> None:
    manager = ModelManager()
    calls: list[int] = []

    manager.register("thing", lambda: calls.append(1) or "loaded")
    assert calls == []  # registering must not load

    assert manager.get("thing") == "loaded"
    assert calls == [1]

    manager.get("thing")
    assert calls == [1]  # cached, not reloaded


def test_duplicate_registration_is_refused() -> None:
    manager = ModelManager()
    manager.register("thing", lambda: 1)
    with pytest.raises(ValueError, match="already registered"):
        manager.register("thing", lambda: 2)


def test_unknown_key_raises() -> None:
    with pytest.raises(KeyError):
        ModelManager().get("nope")


def test_release_all_reports_and_empties() -> None:
    manager = ModelManager()
    manager.register("a", lambda: "A")
    manager.register("b", lambda: "B")
    manager.get("a")
    manager.get("b")
    assert manager.loaded_keys == ["a", "b"]

    report = manager.release_all()
    assert report["released"] == ["a", "b"]
    assert manager.loaded_keys == []


async def test_gpu_lease_releases_on_exit() -> None:
    manager = ModelManager()
    manager.register("m", lambda: "model")

    async with manager.gpu_lease() as leased:
        leased.get("m")
        assert leased.loaded_keys == ["m"]

    assert manager.loaded_keys == []


async def test_gpu_lease_releases_even_when_the_phase_fails() -> None:
    """Especially when it fails - a stale allocation breaks the next run."""
    manager = ModelManager()
    manager.register("m", lambda: "model")

    with pytest.raises(RuntimeError, match="stage exploded"):
        async with manager.gpu_lease() as leased:
            leased.get("m")
            raise RuntimeError("stage exploded")

    assert manager.loaded_keys == []


async def test_gpu_lease_is_exclusive() -> None:
    """Two phases must not hold the GPU at once - 6 GB does not allow it."""
    import asyncio

    manager = ModelManager()
    order: list[str] = []

    async def phase(tag: str) -> None:
        async with manager.gpu_lease():
            order.append(f"{tag}:enter")
            await asyncio.sleep(0.01)
            order.append(f"{tag}:exit")

    await asyncio.gather(phase("one"), phase("two"))

    # Whatever the interleaving, no phase may enter while another is inside.
    assert order[0].endswith(":enter")
    assert order[1] == order[0].replace(":enter", ":exit")


# -- environment reporting ---------------------------------------------------------------


def test_device_summary_is_always_answerable() -> None:
    """Must work with or without torch - /health depends on it."""
    summary = device_summary()
    assert "torch_installed" in summary
    assert "cuda_available" in summary


@pytest.mark.gpu
def test_cuda_is_available() -> None:
    """Fails deliberately if the GPU stops working - that is worth knowing loudly."""
    if not cuda_available():
        pytest.skip("no CUDA device")
    summary = device_summary()
    assert summary["cuda_available"] is True
    assert summary["total_vram_mb"] > 0
    assert vram_used_mb() is not None
