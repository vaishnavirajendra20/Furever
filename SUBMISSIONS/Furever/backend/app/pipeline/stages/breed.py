"""Stage H - identify the breed (PROJECT_ROADMAP.md Part 6, task 12).

Reads pixels directly: unlike appearance and pose, this stage does not depend on Part 4's
output at all (PROJECT_STATE.md section 3 explains why deferring Part 4 never blocked
this). It needs exactly one artifact - the background-suppressed, margin-cropped image
`SegmentationStage` already produced for the frontend overlay - because that is the
distribution the checkpoint was trained on (`preprocess_breed_dataset.py`). Handing the
classifier the raw uncropped photo instead would be the exact silent train/inference skew
that script exists to avoid.

A missing crop (no dog, or segmentation failed) is not this stage's problem to diagnose -
`AppearanceStage` already warns about it - so this stage just leaves `breed_prediction` at
its schema default (`INSUFFICIENT_EVIDENCE`, no candidates) rather than raising or
repeating the warning.
"""

from __future__ import annotations

import structlog

from app.config import get_settings
from app.cv.breed_classifier import BreedClassifier
from app.cv.breed_decision import ClassifierOutput, decide, is_possible_mixed_breed
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import model_manager
from app.schemas.evidence import BreedPrediction

logger = structlog.get_logger(__name__)

MODEL_KEY = "breed"

#: breed_id -> FCI group name. Empty until Part 7 ("Breed Feature Database") supplies the
#: real 120-breed mapping - a breed missing from this dict is excluded from the mixed-breed
#: group count rather than guessed, so `possible_mixed_breed` is conservative (never set)
#: until then, and needs no code change once Part 7 fills it in. See
#: app/cv/breed_decision.py's own docstring for why this is a data dependency, not a
#: Part 6 shortcut.
BREED_TO_FCI_GROUP: dict[str, str] = {}


class BreedStage(PipelineStage):
    """Populate `breed_prediction` from the classifier's calibrated output."""

    name = "breed"
    label = "Identifying breed"
    version = "1.0"
    requires = ("segmentation",)
    provides = ("breed_prediction",)
    needs_gpu = True

    def __init__(self) -> None:
        settings = get_settings()
        model_manager.ensure_registered(
            MODEL_KEY,
            lambda: BreedClassifier(
                settings.breed_checkpoint_path, top_k_alternatives=settings.breed_top_k_alternatives
            ).load(),
        )

    def warmup(self) -> None:
        model_manager.get(MODEL_KEY)

    def release(self) -> None:
        model_manager.release(MODEL_KEY)

    def run(self, context: PipelineContext) -> PipelineContext:
        crop = context.artifacts.get("dog_crop_clean")
        if crop is None:
            context.packet.breed_prediction = BreedPrediction()
            return context

        classifier: BreedClassifier = model_manager.get(MODEL_KEY)
        output: ClassifierOutput = classifier.predict(crop)

        decision = decide(
            output,
            image_quality=context.packet.image_quality,
            segmentation=context.packet.segmentation,
        )
        mixed = is_possible_mixed_breed(output.top_1, output.alternatives, BREED_TO_FCI_GROUP)

        context.packet.breed_prediction = BreedPrediction(
            model_version=classifier.version,
            top_1=output.top_1,
            alternatives=list(output.alternatives),
            calibrated=classifier.calibrated,
            ood_score=round(output.ood_score, 4),
            decision=decision,
            possible_mixed_breed=mixed,
        )

        logger.info(
            "breed.complete",
            analysis_id=str(context.analysis_id),
            top_1=output.top_1.breed,
            probability=output.top_1.probability,
            decision=decision.value,
            ood_score=round(output.ood_score, 4),
            possible_mixed_breed=mixed,
        )
        return context


__all__ = ["BREED_TO_FCI_GROUP", "MODEL_KEY", "BreedStage"]
