"""Stage G - depth, behind the section 5.4 gate.

Registered but **disabled by default**. ``settings.depth_enabled`` is false until the
experiment in ``scripts/depth_experiment.py`` justifies otherwise, and the stage no-ops
cleanly when off so the pipeline ordering does not change with the flag.

Read ``docs/part4_depth_gate.md`` before enabling it. The roadmap explicitly permits - and
half expects - the conclusion "cut it", and a negative result recorded there is a
deliverable, not a failure.
"""

from __future__ import annotations

import structlog

from app.config import get_settings
from app.cv.depth import DepthEstimator, foreshortening
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import model_manager
from app.schemas.evidence import DepthInfo

logger = structlog.get_logger(__name__)

MODEL_KEY = "depth"


class DepthStage(PipelineStage):
    """Score foreshortening so the packet knows which proportions to trust."""

    name = "depth"
    label = "Checking the camera angle"
    version = "1.0"
    requires = ("segmentation",)
    provides = ("depth",)
    needs_gpu = True

    def __init__(self) -> None:
        model_manager.ensure_registered(MODEL_KEY, lambda: DepthEstimator().load())

    def warmup(self) -> None:
        if get_settings().depth_enabled:
            model_manager.get(MODEL_KEY)

    def release(self) -> None:
        model_manager.release(MODEL_KEY)

    def run(self, context: PipelineContext) -> PipelineContext:
        settings = get_settings()
        if not settings.depth_enabled:
            # Recorded as unavailable rather than omitted: "we did not measure this" is
            # different from "this dog has no depth information", and the packet has to
            # be able to say which.
            context.packet.depth = DepthInfo(available=False)
            return context

        image = context.artifacts.get("analysis_image")
        mask = context.artifacts.get("mask")
        pose_result = context.artifacts.get("pose_result")
        if image is None or mask is None or pose_result is None:
            context.packet.depth = DepthInfo(available=False)
            return context

        estimator: DepthEstimator = model_manager.get(MODEL_KEY)
        depth_map = estimator.predict(image)
        result = foreshortening(
            depth_map,
            mask,
            pose_result,
            floor=settings.pose_keypoint_confidence_floor,
            threshold=settings.foreshortening_threshold,
        )

        context.packet.depth = DepthInfo(
            available=result.foreshortening_score is not None,
            foreshortening_score=result.foreshortening_score,
            measurements_trustworthy=result.measurements_trustworthy,
        )

        logger.info(
            "depth.complete",
            analysis_id=str(context.analysis_id),
            foreshortening=result.foreshortening_score,
            trustworthy=result.measurements_trustworthy,
        )

        if result.measurements_trustworthy is False:
            context.warn(
                "The dog is angled towards the camera, so measurements of its length and "
                "proportions are less reliable. A side-on photo would measure better."
            )
        return context


__all__ = ["MODEL_KEY", "DepthStage"]
