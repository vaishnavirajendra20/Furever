"""The stage contract.

Every computer-vision stage in Parts 2 through 6 implements this interface and nothing
else. That is what makes the pipeline modular: replacing one segmentation model with a
better one means writing a new ``PipelineStage`` and changing one line of registration -
not touching the API layer, the packet, or any other stage.

Keep this interface thin. Widen it only when a real stage proves it needs more.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Sequence

import structlog

from app.pipeline.context import PipelineContext

logger = structlog.get_logger(__name__)


class PipelineStage(ABC):
    """One step of the computer-vision pipeline.

    Subclasses declare what they need and what they produce, so the runner can validate
    an ordering before executing it rather than failing halfway through.
    """

    #: Stable identifier. Appears in logs, SSE progress events and ``stages_completed``.
    name: str = "unnamed"

    #: Human-readable label shown in the UI progress list. Keep it plain - users read it.
    label: str = "Working"

    #: Bumped when the stage's behaviour changes in a way that invalidates cached results.
    version: str = "1.0"

    #: Artifact keys, or packet section names, this stage needs to already exist.
    requires: Sequence[str] = ()

    #: Artifact keys, or packet section names, this stage populates.
    provides: Sequence[str] = ()

    #: Whether this stage needs the GPU. Used by ModelManager to sequence loading.
    needs_gpu: bool = False

    @abstractmethod
    def run(self, context: PipelineContext) -> PipelineContext:
        """Execute the stage, mutating and returning the context.

        Implementations should:

        * write results into ``context.packet``, using ``None`` for anything they could
          not measure - never a placeholder value;
        * put intermediate arrays into ``context.artifacts``;
        * call ``context.abort(reason)`` rather than raising when the run cannot
          usefully continue (no dog in the photo is an outcome, not an error);
        * raise only on genuine faults.
        """

    def warmup(self) -> None:
        """Optionally preload weights. Called before timing-sensitive work."""

    def release(self) -> None:
        """Free models and GPU memory. Must be safe to call more than once.

        With 6 GB of VRAM this is not optional housekeeping - the LLM cannot load until
        the CV stack has actually let go. See PROJECT_ROADMAP.md section 3.1.
        """

    # -- runner plumbing ---------------------------------------------------------------

    def __call__(self, context: PipelineContext) -> PipelineContext:
        if context.aborted:
            logger.debug("stage.skipped", stage=self.name, reason=context.abort_reason)
            return context

        started = time.perf_counter()
        logger.info("stage.start", stage=self.name, analysis_id=str(context.analysis_id))
        try:
            context = self.run(context)
        except Exception:
            logger.exception("stage.failed", stage=self.name)
            raise
        elapsed_ms = (time.perf_counter() - started) * 1000
        context.mark_complete(self.name)
        logger.info(
            "stage.done",
            stage=self.name,
            elapsed_ms=round(elapsed_ms, 1),
            aborted=context.aborted,
        )
        return context

    def __repr__(self) -> str:
        return f"<{type(self).__name__} name={self.name!r} version={self.version!r}>"


__all__ = ["PipelineStage"]
