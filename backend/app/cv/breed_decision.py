"""Part 6 tasks 8-9: the breed decision rule and the mixed-breed heuristic.

Combines the classifier's own calibrated confidence with independent evidence about
whether to trust it at all - an explicit, readable, unit-tested function, not a threshold
buried inside the model (the roadmap's own words for this task). Four questions, answered
in order, each only able to make the result *more* cautious than the one before it - there
is no path back up to `CONFIDENT` once an earlier check has ruled it out:

1. **Does the OOD/energy score say this doesn't look like any of the known breeds at
   all?** -> `INSUFFICIENT_EVIDENCE`, no matter how confident the softmax looks. The model
   itself is not the OOD gate; the checkpoint's own measured rejection threshold
   (`backend/scripts/tune_ood_rejection.py`, Part 6 task 7) is.
2. **Is the calibrated top-1 probability itself too low to act on?**
3. **Is the margin to the runner-up breed too thin to call a winner?** A close two-way tie
   between visually similar breeds (Husky/Malamute, German Shepherd/Malinois, Whippet/
   Italian Greyhound) is the *correct*, expected outcome here, not a bug to threshold
   away - PROJECT_ROADMAP.md Part 6's own Potential Problems section says so explicitly:
   surface them as alternatives with close probabilities rather than forcing a winner.
4. **Was the photo itself degraded in a way Parts 2/3 already flagged?** A breed call from
   a flawed photo or a poor segmentation mask is capped at `PROVISIONAL` even when the
   model is confident, because the confidence number reflects the model's certainty in
   what it saw - not whether what it saw was trustworthy.

Thresholds below are named constants, not magic numbers scattered through the function,
and are this project's own calibration choice, not derived from the checkpoint or any
external source - they can be retuned without retraining anything.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.schemas.evidence import BreedCandidate, BreedDecision, ImageQuality, Segmentation

#: Calibrated top-1 probability floor for CONFIDENT.
CONFIDENT_PROBABILITY = 0.70
#: Calibrated top-1 probability floor for PROVISIONAL - below this, INSUFFICIENT_EVIDENCE
#: regardless of margin, since a low-confidence top-1 isn't a real answer either way.
PROVISIONAL_PROBABILITY = 0.35
#: Minimum gap to the runner-up breed for CONFIDENT. Below this, two breeds are close
#: enough that picking a "winner" would misrepresent genuine ambiguity as certainty.
CONFIDENT_MARGIN = 0.15
#: Below this mask quality, a breed call is capped at PROVISIONAL even if the model
#: itself is confident - the crop the classifier saw may not represent the whole dog well.
MIN_MASK_QUALITY_FOR_CONFIDENT = 0.5


@dataclass(frozen=True)
class ClassifierOutput:
    """What Part 6's classifier produces for one image, before this module's rule runs.

    Deliberately separate from `app.schemas.evidence.BreedPrediction` - this is the raw
    material the decision rule reads (calibrated probabilities, the checkpoint's own OOD
    threshold), not the decision itself.
    """

    top_1: BreedCandidate
    alternatives: tuple[BreedCandidate, ...]
    ood_score: float
    ood_threshold: float


def decide(
    classifier_output: ClassifierOutput | None,
    image_quality: ImageQuality | None = None,
    segmentation: Segmentation | None = None,
) -> BreedDecision:
    """The single function anything is allowed to use to turn raw classifier output into
    a `BreedDecision`. See the module docstring for the four questions this answers, in
    order.
    """
    if classifier_output is None:
        return BreedDecision.INSUFFICIENT_EVIDENCE

    if classifier_output.ood_score >= classifier_output.ood_threshold:
        return BreedDecision.INSUFFICIENT_EVIDENCE

    probability = classifier_output.top_1.probability
    if probability < PROVISIONAL_PROBABILITY:
        return BreedDecision.INSUFFICIENT_EVIDENCE

    runner_up = classifier_output.alternatives[0].probability if classifier_output.alternatives else 0.0
    margin = probability - runner_up

    meets_confident_bar = probability >= CONFIDENT_PROBABILITY and margin >= CONFIDENT_MARGIN
    if meets_confident_bar and _quality_allows_confident(image_quality, segmentation):
        return BreedDecision.CONFIDENT
    return BreedDecision.PROVISIONAL


def _quality_allows_confident(image_quality: ImageQuality | None, segmentation: Segmentation | None) -> bool:
    degraded = image_quality is not None and image_quality.degraded
    poor_mask = (
        segmentation is not None
        and segmentation.mask_quality is not None
        and segmentation.mask_quality < MIN_MASK_QUALITY_FOR_CONFIDENT
    )
    return not degraded and not poor_mask


#: A candidate below this probability is noise, not evidence either way - excluded from
#: the mixed-breed group count so a long tail of near-zero alternatives can't manufacture
#: false diversity.
MIXED_BREED_MIN_CANDIDATE_PROBABILITY = 0.05
#: Above this top-1 probability, treat the call as clearly purebred regardless of group
#: spread - a dominant winner is real evidence on its own, not something group-counting
#: should be allowed to override.
MIXED_BREED_MAX_TOP1_PROBABILITY = 0.60
#: Distinct FCI groups required among the meaningful candidates to flag possible_mixed_breed.
MIXED_BREED_MIN_GROUPS = 2


def is_possible_mixed_breed(
    top_1: BreedCandidate,
    alternatives: Sequence[BreedCandidate],
    breed_to_fci_group: Mapping[str, str],
) -> bool:
    """Task 9's heuristic: a flat probability distribution spread across breeds from
    *different* FCI groups is weak evidence the dog isn't a clean purebred match for any
    single one of them - most real dogs are mixed, and no public training dataset contains
    them, so the classifier can only ever report "closest purebred match", never "mixed".
    This flags when that match looks uncertain in a specific, structured way (spanning
    groups), not just low-confidence in general - task 8's own `decide()` already handles
    plain low confidence.

    **Explicitly a heuristic, never a finding** - the roadmap's own words. Must always be
    surfaced to the user as a caveat alongside the breed call, never used to suppress it.

    `breed_to_fci_group` (breed_id -> FCI group name) is a genuine data dependency this
    function does not fabricate: Stanford Dogs' 120 breeds have real FCI groupings, but
    authoring that mapping accurately is Part 7's job ("Breed feature database &
    evidence assembly"), not something to guess under Part 6's time pressure. A breed_id
    missing from the mapping is simply excluded from the group count, the same
    unmeasured-is-None-not-a-guess rule this project applies everywhere else - so this
    function is correct (if conservative) even before Part 7 supplies the full mapping,
    and needs no changes once it does.
    """
    candidates = [top_1, *alternatives]
    meaningful = [c for c in candidates if c.probability >= MIXED_BREED_MIN_CANDIDATE_PROBABILITY]

    if top_1.probability > MIXED_BREED_MAX_TOP1_PROBABILITY:
        return False

    groups = {breed_to_fci_group[c.breed] for c in meaningful if c.breed in breed_to_fci_group}
    return len(groups) >= MIXED_BREED_MIN_GROUPS


__all__ = [
    "CONFIDENT_MARGIN",
    "CONFIDENT_PROBABILITY",
    "MIN_MASK_QUALITY_FOR_CONFIDENT",
    "MIXED_BREED_MAX_TOP1_PROBABILITY",
    "MIXED_BREED_MIN_CANDIDATE_PROBABILITY",
    "MIXED_BREED_MIN_GROUPS",
    "ClassifierOutput",
    "decide",
    "is_possible_mixed_breed",
]
