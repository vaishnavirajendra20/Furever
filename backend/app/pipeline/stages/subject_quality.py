"""The subject-region quality re-check promised at the end of Part 2.

Stage A measures the whole frame, which is the only thing it can do before anything has
been located. That answers the wrong question: what matters is whether *the dog* is sharp
and correctly exposed, not whether the photograph is. A dog in focus against a motion-
blurred background scores badly on the frame and perfectly on the subject; a sharp fence
in front of a blurred dog does the opposite, and it is the second case that produces
confident nonsense downstream.

So the metrics are re-run on the dog crop and the packet is updated with those figures.
The same ``edge_sharpness`` metric is used, for the reason in CLAUDE.md: mean gradient
energy measures texture density, so it calls a sharp photo of a smooth-coated dog on a
plain wall out of focus.
"""

from __future__ import annotations

import structlog

from app.imaging import metrics as metrics_module
from app.imaging import thresholds
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.schemas.evidence import QualityIssue

logger = structlog.get_logger(__name__)

#: Issues that can end a run when measured on the dog itself. Resolution is absent by
#: design: a small crop means a distant dog, which is a caveat, not a hopeless photo.
_SUBJECT_REJECTS = frozenset(
    {
        QualityIssue.BLURRY,
        QualityIssue.MOTION_BLUR,
        QualityIssue.UNDEREXPOSED,
        QualityIssue.OVEREXPOSED,
        QualityIssue.LOW_CONTRAST,
    }
)


class SubjectQualityStage(PipelineStage):
    """Re-measure quality on the dog itself and update the packet."""

    name = "subject_quality"
    label = "Checking the dog is clear enough"
    version = "1.0"
    requires = ("dog_crop",)
    provides = ("subject_quality",)
    needs_gpu = False

    def run(self, context: PipelineContext) -> PipelineContext:
        crop = context.artifacts.get("dog_crop")
        if crop is None:
            # No mask, no crop. The frame-level numbers stand and say so.
            return context

        measured = metrics_module.measure(crop)
        verdict = thresholds.assess(measured)
        context.artifacts["subject_quality"] = measured

        quality = context.packet.image_quality
        frame_blur = quality.blur_score

        # The subject figures replace the frame figures, because from here on every
        # consumer of the packet cares about the dog and not the photograph.
        quality.blur_score = round(measured.edge_sharpness, 2)
        quality.exposure = verdict.exposure
        quality.contrast = round(measured.contrast, 2)
        quality.noise_estimate = round(measured.noise_sigma, 3)

        # Issues are re-derived rather than merged: a frame-level complaint about
        # exposure that does not apply to the dog is noise, and keeping both would let a
        # stale issue outlive the measurement that produced it.
        #
        # TOO_SMALL is the exception and must not survive the re-derivation. On a crop it
        # fires for a completely different reason than it does on a photo - the crop is
        # small because the dog is far away, not because the camera was low-resolution -
        # and that meaning already has its own issue, set from mask coverage in Stage D.
        reissued: list[QualityIssue] = [
            i for i in verdict.issues if i is not QualityIssue.TOO_SMALL
        ]
        reissued += [i for i in quality.issues if i is QualityIssue.SUBJECT_TOO_SMALL]
        quality.issues = reissued
        quality.degraded = quality.degraded or verdict.degraded

        logger.info(
            "subject_quality.remeasured",
            analysis_id=str(context.analysis_id),
            frame_blur=frame_blur,
            subject_blur=quality.blur_score,
            issues=[str(i) for i in verdict.issues],
        )

        # Note what changed rather than silently overwriting: a photo that passed on the
        # frame and fails on the dog is exactly the case Part 2 could not catch.
        if QualityIssue.BLURRY in verdict.issues:
            context.warn(
                "The dog itself is less sharp than the rest of the photo, so fine details "
                "such as coat texture may be unreliable."
            )

        # A rejection here is rare and deliberate: it means the frame-level gate deferred
        # its decision, and the dog itself turns out to be as bad as the frame suggested.
        # Without the deferral this photo would already have been rejected, so this is not
        # a new way to turn users away - it is the deferred decision being made properly,
        # on the right subject.
        # TOO_SMALL is excluded for the reason above - a small crop means a distant dog,
        # not a low-resolution camera, and it must not be what ends the run.
        fatal = [i for i in verdict.rejecting_issues if i in _SUBJECT_REJECTS]
        pending = context.artifacts.get("pending_quality_reason")
        if pending and not verdict.usable and fatal:
            problem = " and ".join(verdict.reasons[:2]) if verdict.reasons else "not clear enough"
            message = f"The dog in this photo is {problem}."
            if verdict.guidance:
                message = f"{message} {verdict.guidance}"
            context.abort(message, code="needs_better_photo")
            return context

        # Otherwise the deferred concern is answered: the dog measures acceptably even
        # though the frame did not. Drop the pending reason so nothing later re-raises it.
        context.artifacts.pop("pending_quality_reason", None)

        # The run is not aborted for a merely poor subject. A dog has been found and
        # outlined, and a hedged result is more useful than a rejection - Part 6's
        # calibration is what keeps a poor input from reading as a confident answer.
        return context


__all__ = ["SubjectQualityStage"]
