"""Stages B and C - is there an animal, and is it a dog.

Both questions come from one RT-DETR pass over the analysis image. Splitting them into
two pipeline stages would mean running the detector twice or passing raw detections
between stages; the packet keeps them separate (``animal_present`` and ``is_dog``)
because the *answers* matter separately to the user.

Every negative outcome here is a result, not an error: a photo of a cat is a successful
analysis that found a cat. Those paths call ``context.abort`` with a message the user can
act on, and name what was actually seen.

Known limitation, unfixable with a COCO detector and therefore documented rather than
hidden: wolves, foxes, coyotes and dingoes have no COCO class and are reported as dogs,
usually with high confidence. The open-set rejection score in Part 6 is the second line
of defence. See docs/part3_detection.md.
"""

from __future__ import annotations

import structlog

from app.config import get_settings
from app.cv import coco
from app.cv.detector import DetectedObject, Detector
from app.cv.subject import rank_candidates
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import model_manager
from app.schemas.evidence import Detection, SpeciesGuess

logger = structlog.get_logger(__name__)

MODEL_KEY = "detector"

#: How much a "teddy bear" box must overlap the chosen dog before we believe they are the
#: same object. Below this they are two things in one photo - a dog beside a toy.
PLUSH_OVERLAP = 0.55


class DetectionStage(PipelineStage):
    """Find the animal, decide whether it is a dog, and choose the subject."""

    name = "detection"
    label = "Looking for a dog"
    version = "1.0"
    requires = ("analysis_image",)
    provides = ("detection", "detections", "subject")
    needs_gpu = True

    def __init__(self) -> None:
        model_manager.ensure_registered(MODEL_KEY, lambda: Detector().load())

    # -- lifecycle ---------------------------------------------------------------------

    def warmup(self) -> None:
        model_manager.get(MODEL_KEY)

    def release(self) -> None:
        model_manager.release(MODEL_KEY)

    # -- the stage ---------------------------------------------------------------------

    def run(self, context: PipelineContext) -> PipelineContext:
        image = context.artifacts.get("analysis_image")
        if image is None:
            raise RuntimeError("DetectionStage requires 'analysis_image' in the context artifacts")

        detector: Detector = model_manager.get(MODEL_KEY)
        detections = detector.detect(image)
        context.artifacts["detections"] = detections

        width, height = image.size
        dogs = [d for d in detections if d.label == coco.DOG]
        animals = [d for d in detections if coco.is_animal(d.label)]
        plush = [d for d in detections if d.label == coco.PLUSH_LABEL]

        logger.info(
            "detection.complete",
            analysis_id=str(context.analysis_id),
            found=[f"{d.label}:{d.score:.2f}" for d in detections[:6]],
            dogs=len(dogs),
        )

        if not dogs:
            return self._no_dog(context, animals, plush, detections)

        return self._subject(context, dogs, plush, width, height)

    # -- outcomes ----------------------------------------------------------------------

    def _no_dog(
        self,
        context: PipelineContext,
        animals: list[DetectedObject],
        plush: list[DetectedObject],
        detections: list[DetectedObject],
    ) -> PipelineContext:
        """No dog. Say what was there instead - a generic failure helps nobody."""
        competing = [
            SpeciesGuess(label=d.label, confidence=round(min(d.score, 1.0), 4))
            for d in (animals or plush or detections)[:4]
        ]
        context.packet.detection = Detection(
            animal_present=bool(animals),
            is_dog=False,
            dog_confidence=None,
            competing_species=competing,
            dog_count=0,
        )

        pending = context.artifacts.get("pending_quality_reason")
        if pending and not detections:
            # The frame-level gate flagged this photo and deferred the call, and the
            # detector then found nothing at all - not one object of any class. That
            # confirms the photo really is too degraded to read, so the quality problem is
            # what to report, because it is the thing the user can fix.
            context.abort(str(pending), code="needs_better_photo")
            return context

        # If the detector recognised *anything*, the picture is legible and the quality
        # complaint was wrong - typically a drawing or a flat-shaded image, where a
        # percentile gradient measure still under-reads for want of texture. Telling
        # someone their picture is "out of focus" and to hold their dog still, when it is
        # a cartoon of a person, is worse than saying nothing. "No dog here" is true.

        people = [d for d in detections if d.label == coco.PERSON]

        if animals:
            best = animals[0]
            reason = (
                f"This looks like {coco.describe(best.label)}, not a dog. "
                "Please upload a photo of the dog you would like identified."
            )
        elif people and people[0] is detections[0]:
            # Naming what was seen beats a bare "no dog", and a picture whose most
            # confident object is a person is the commonest wrong upload there is.
            reason = (
                "This looks like a photo of a person rather than a dog. "
                "Please upload a photo of the dog you would like identified."
            )
        elif plush:
            reason = (
                "This looks like a soft toy rather than a live dog. "
                "Please upload a photo of the dog you would like identified."
            )
        else:
            reason = (
                "We could not find a dog in this photo. Please upload a photo where the "
                "whole dog is visible and reasonably close to the camera."
            )

        context.abort(reason, code="not_a_dog")
        return context

    def _subject(
        self,
        context: PipelineContext,
        dogs: list[DetectedObject],
        plush: list[DetectedObject],
        width: int,
        height: int,
    ) -> PipelineContext:
        """A dog was found. Pick which one, and record why the others were not chosen."""
        candidates = rank_candidates(dogs, width, height)

        # A forced index arrives when the user picked a different dog in the UI. It refers
        # to the ranked order, which is stable for a given photo because the detector is
        # deterministic and the ranking is a total order over its output.
        index = 0
        forced = context.artifacts.get("forced_subject_index")
        if isinstance(forced, int) and 0 <= forced < len(candidates):
            index = forced
        elif forced is not None:
            context.warn("The dog you selected was no longer available, so the main one was used.")

        subject = candidates[index]
        box = subject.detection.box
        context.artifacts["subject"] = subject
        context.artifacts["subject_box"] = box
        context.artifacts["dog_candidates"] = candidates

        context.packet.detection = Detection(
            animal_present=True,
            is_dog=True,
            dog_confidence=round(min(subject.detection.score, 1.0), 4),
            competing_species=[],
            dog_count=len(candidates),
            bbox=box.to_packet(width, height),
            dog_boxes=[c.detection.box.to_packet(width, height) for c in candidates],
            subject_index=index,
            truncated=box.touches_edge(width, height),
            # Occlusion needs the mask; the segmentation stage refines this.
            occluded=False,
        )

        # Never silently analyse one arbitrary dog from an ambiguous frame. The first
        # pass returns the ranked boxes and a machine-readable recovery code; the caller
        # can choose a subject and ``AnalysisService.choose_subject`` reruns the pipeline
        # with that explicit index.
        if len(candidates) > 1 and not (
            isinstance(forced, int) and 0 <= forced < len(candidates)
        ):
            context.abort(
                "This photo contains more than one dog. Choose the dog you want to analyse, "
                "or upload a photo with only one dog.",
                code="multiple_dogs",
            )
            return context

        # No warning for several dogs, deliberately. `dog_count` and `dog_boxes` are
        # structured evidence the reasoning layer can act on, and the overlay caption
        # already tells the user in the one place they are looking. Saying it in prose as
        # well put the same sentence on screen twice.

        if any(p.box.iou(box) >= PLUSH_OVERLAP for p in plush):
            context.warn(
                "This may be a toy rather than a live dog. The result should be treated with care."
            )

        settings = get_settings()
        if subject.detection.score < settings.detector_confidence_threshold + 0.15:
            context.warn("The dog is not clearly visible, so the identification is less certain.")

        return context


__all__ = ["MODEL_KEY", "PLUSH_OVERLAP", "DetectionStage"]
