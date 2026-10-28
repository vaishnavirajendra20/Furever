"""Executes a sequence of pipeline stages, publishing progress as it goes.

The runner owns three things stages should not have to think about: ordering validation,
progress events, and making sure an abort halts the rest cleanly.

It is deliberately synchronous. The stages are CPU- and GPU-bound, so the caller runs the
whole pipeline in a worker thread (``asyncio.to_thread``) and the event loop stays free to
serve the SSE stream that reports its progress.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import structlog

from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext

logger = structlog.get_logger(__name__)

#: Called with (stage_name, label, state). Runs on the worker thread, so implementations
#: must be thread-safe.
ProgressCallback = Callable[[str, str, str], None]


class PipelineRunner:
    """Runs stages in order against one context."""

    def __init__(self, stages: Sequence[PipelineStage]) -> None:
        self.stages = list(stages)
        self._validate_order()

    def _validate_order(self) -> None:
        """Fail at construction if a stage needs something no earlier stage provides.

        Catching this here rather than mid-run means a misordered pipeline is a startup
        error, not a confusing failure halfway through a user's upload.
        """
        available: set[str] = {"analysis_image", "working_image", "original_width", "original_height"}
        for stage in self.stages:
            missing = [r for r in stage.requires if r not in available]
            if missing:
                raise ValueError(
                    f"Stage {stage.name!r} requires {missing}, which no earlier stage provides. "
                    f"Available at that point: {sorted(available)}"
                )
            available.update(stage.provides)

    @property
    def stage_list(self) -> list[dict[str, str]]:
        """Name and label for each stage, for the UI's progress list."""
        return [{"name": s.name, "label": s.label} for s in self.stages]

    def run(
        self,
        context: PipelineContext,
        progress: ProgressCallback | None = None,
    ) -> PipelineContext:
        """Execute every stage. Stops publishing work once the context aborts."""

        def emit(name: str, label: str, state: str) -> None:
            if progress is not None:
                progress(name, label, state)

        for stage in self.stages:
            if context.aborted:
                emit(stage.name, stage.label, "skipped")
                continue

            emit(stage.name, stage.label, "running")
            try:
                context = stage(context)
            except Exception:
                emit(stage.name, stage.label, "failed")
                logger.exception("pipeline.stage_failed", stage=stage.name)
                raise

            emit(stage.name, stage.label, "done" if not context.aborted else "done")

        return context

    def release(self) -> None:
        """Release every stage's resources. Safe to call repeatedly."""
        for stage in self.stages:
            try:
                stage.release()
            except Exception:
                logger.exception("pipeline.release_failed", stage=stage.name)


__all__ = ["PipelineRunner", "ProgressCallback"]
