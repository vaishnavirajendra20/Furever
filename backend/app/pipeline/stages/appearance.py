"""Stage E - what the dog looks like: colour, pattern, coat, ears and tail.

This stage runs on the CPU and needs no model, which is why it is separate from pose: it
still produces useful evidence when the pose model finds nothing, and a dog whose posture
defeats every morphometric can still be described as "mostly black and tan, short coat".

Everything here works on masked pixels only. Background colour is exactly the failure this
stage must not have - a dog on grass is not a green dog.
"""

from __future__ import annotations

import structlog

from app.config import get_settings
from app.cv import coat, colour, pattern
from app.cv.contour_features import ContourFeatures
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.schemas.evidence import Appearance

logger = structlog.get_logger(__name__)


class AppearanceStage(PipelineStage):
    """Populate the ``appearance`` block from the mask and the pixels inside it."""

    name = "appearance"
    label = "Reading the dog's coat and markings"
    version = "1.0"
    requires = ("segmentation",)
    provides = ("appearance",)
    needs_gpu = False

    def run(self, context: PipelineContext) -> PipelineContext:
        image = context.artifacts.get("analysis_image")
        mask = context.artifacts.get("mask")
        if image is None:
            raise RuntimeError("AppearanceStage requires 'analysis_image'")

        if mask is None:
            # No outline means no way to separate dog pixels from background. Describing
            # the coat from the whole frame would describe the sofa.
            context.packet.appearance = Appearance()
            context.warn(
                "The dog's outline could not be traced, so its coat and markings could not "
                "be described."
            )
            return context

        settings = get_settings()
        mask_usable = self._mask_usable(context)

        colour_result = colour.extract(
            image,
            mask,
            clusters=settings.colour_clusters,
            min_coverage=settings.colour_min_coverage,
        )
        coat_result = coat.analyse(image, mask, mask_usable=mask_usable)
        coat_pattern = pattern.classify(colour_result, mask)

        # Ear and tail were computed in the pose stage, where the landmarks live. If pose
        # did not run or found nothing, they stay unknown.
        contours: ContourFeatures = context.artifacts.get(
            "contour_features", ContourFeatures()
        )

        context.packet.appearance = Appearance(
            coat_colours=colour_result.regions,
            colour_confidence=colour_result.confidence or None,
            coat_pattern=coat_pattern,
            coat_length=coat_result.length,
            coat_texture=coat_result.texture,
            ear_shape=contours.ear_shape,
            ear_confidence=contours.ear_confidence,
            tail_carriage=contours.tail_carriage,
        )

        logger.info(
            "appearance.complete",
            analysis_id=str(context.analysis_id),
            colours=[r.name for r in colour_result.regions],
            colour_confidence=colour_result.confidence,
            pattern=coat_pattern.value,
            coat_length=coat_result.length.value,
            coat_texture=coat_result.texture.value,
            boundary_roughness=coat_result.boundary_roughness,
        )
        return context

    def _mask_usable(self, context: PipelineContext) -> bool:
        segmentation = context.packet.segmentation
        if segmentation is None or not segmentation.mask_available:
            return False
        if segmentation.mask_quality is None:
            # A mask reported as available but unscored is not one to measure against.
            # Treating a missing score as "good enough" is exactly the guess this project
            # refuses to make.
            return False
        return segmentation.mask_quality >= get_settings().min_mask_quality


__all__ = ["AppearanceStage"]
