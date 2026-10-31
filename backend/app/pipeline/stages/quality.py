"""Stage A - the image quality gate.

The first real pipeline stage, and the cheapest accuracy improvement in the project: it
removes the inputs that would otherwise produce confident nonsense, before any GPU time is
spent on them.

Runs on the analysis copy (1024 px long edge), never the original, so thresholds stay
comparable across photos of very different resolutions.
"""

from __future__ import annotations

import structlog

from app.imaging import metrics as metrics_module
from app.imaging import thresholds
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.schemas.evidence import ImageQuality

logger = structlog.get_logger(__name__)


class QualityStage(PipelineStage):
    """Measure image quality and decide whether analysis should proceed."""

    name = "quality"
    label = "Checking photo quality"
    version = "1.0"
    requires = ("analysis_image",)
    provides = ("quality_metrics", "pending_quality_reason")
    needs_gpu = False

    def run(self, context: PipelineContext) -> PipelineContext:
        image = context.artifacts.get("analysis_image")
        if image is None:
            raise RuntimeError("QualityStage requires 'analysis_image' in the context artifacts")

        measured = metrics_module.measure(image)
        verdict = thresholds.assess(measured)

        # Keep the raw numbers for the calibration script and for debugging. They are not
        # part of the Evidence Packet - the packet carries the interpreted result, and the
        # reasoning layer should not be second-guessing thresholds.
        context.artifacts["quality_metrics"] = measured

        context.packet.image_quality = ImageQuality(
            usable=verdict.usable,
            degraded=verdict.degraded,
            width=context.artifacts.get("original_width"),
            height=context.artifacts.get("original_height"),
            # edge_sharpness, not the raw Laplacian: it is the number the decision is
            # actually made on, and the only one that means the same thing across photos
            # with different amounts of texture.
            blur_score=round(measured.edge_sharpness, 2),
            exposure=verdict.exposure,
            contrast=round(measured.contrast, 2),
            noise_estimate=round(measured.noise_sigma, 3),
            # subject_coverage needs the dog located - populated in Part 3.
            subject_coverage=None,
            issues=verdict.issues,
        )

        if not verdict.usable:
            # An unusable photo is an outcome, not an error. Abort cleanly so later stages
            # skip themselves and the user gets a specific reason.
            message = thresholds.describe(verdict)
            if verdict.guidance:
                message = f"{message} {verdict.guidance}"

            if verdict.provisional:
                # Marginal, and measured on the whole frame - which is the wrong subject.
                # A sharp dog against a dark room fails here and passes on the dog itself.
                # Carry the reason forward: whichever later stage decides the run is over
                # uses it, so the user still hears about the exposure rather than being
                # told, misleadingly, that their photo contains no dog.
                context.artifacts["pending_quality_reason"] = message
                logger.info(
                    "quality.provisional",
                    analysis_id=str(context.analysis_id),
                    issues=[str(i) for i in verdict.issues],
                )
                return context

            context.abort(message, code="needs_better_photo")
            logger.info(
                "quality.rejected",
                analysis_id=str(context.analysis_id),
                issues=[str(i) for i in verdict.issues],
            )
        elif verdict.degraded:
            context.warn(thresholds.describe(verdict))
            logger.info(
                "quality.degraded",
                analysis_id=str(context.analysis_id),
                issues=[str(i) for i in verdict.issues],
            )

        return context


__all__ = ["QualityStage"]
