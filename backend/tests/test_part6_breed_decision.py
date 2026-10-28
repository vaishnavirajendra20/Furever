"""Tests for the breed decision rule and mixed-breed heuristic (PROJECT_ROADMAP.md Part 6,
tasks 8-9).
"""

from __future__ import annotations

from app.cv.breed_decision import (
    CONFIDENT_MARGIN,
    CONFIDENT_PROBABILITY,
    MIN_MASK_QUALITY_FOR_CONFIDENT,
    ClassifierOutput,
    decide,
    is_possible_mixed_breed,
)
from app.schemas.evidence import BreedCandidate, BreedDecision, ImageQuality, Segmentation


def _candidate(breed: str, probability: float) -> BreedCandidate:
    return BreedCandidate(breed=breed, probability=probability)


def _output(
    top1_prob: float, runner_up_prob: float = 0.0, ood_score: float = -10.0, ood_threshold: float = -5.0
) -> ClassifierOutput:
    alternatives = (_candidate("runner_up", runner_up_prob),) if runner_up_prob else ()
    return ClassifierOutput(
        top_1=_candidate("beagle", top1_prob),
        alternatives=alternatives,
        ood_score=ood_score,
        ood_threshold=ood_threshold,
    )


# -- task 8: decide() ------------------------------------------------------------------------


def test_no_classifier_output_is_insufficient_evidence() -> None:
    assert decide(None) == BreedDecision.INSUFFICIENT_EVIDENCE


def test_ood_score_above_threshold_forces_insufficient_evidence() -> None:
    """The model saying "beagle, 99% sure" must not matter once the OOD gate has already
    said this doesn't look like a known breed at all."""
    output = _output(top1_prob=0.99, runner_up_prob=0.0, ood_score=-3.0, ood_threshold=-5.0)
    assert decide(output) == BreedDecision.INSUFFICIENT_EVIDENCE


def test_ood_score_exactly_at_threshold_is_rejected() -> None:
    output = _output(top1_prob=0.99, ood_score=-5.0, ood_threshold=-5.0)
    assert decide(output) == BreedDecision.INSUFFICIENT_EVIDENCE


def test_low_probability_is_insufficient_evidence() -> None:
    output = _output(top1_prob=0.10)
    assert decide(output) == BreedDecision.INSUFFICIENT_EVIDENCE


def test_high_probability_with_thin_margin_is_provisional_not_confident() -> None:
    """A close two-way tie between visually similar breeds is the correct behaviour, not
    a bug - PROJECT_ROADMAP.md Part 6's own Potential Problems section says so."""
    output = _output(top1_prob=0.75, runner_up_prob=0.70)  # margin 0.05 < CONFIDENT_MARGIN
    assert decide(output) == BreedDecision.PROVISIONAL


def test_high_probability_with_wide_margin_is_confident() -> None:
    output = _output(top1_prob=CONFIDENT_PROBABILITY, runner_up_prob=CONFIDENT_PROBABILITY - CONFIDENT_MARGIN)
    assert decide(output) == BreedDecision.CONFIDENT


def test_moderate_probability_is_provisional() -> None:
    output = _output(top1_prob=0.5, runner_up_prob=0.05)
    assert decide(output) == BreedDecision.PROVISIONAL


def test_degraded_image_caps_an_otherwise_confident_call_at_provisional() -> None:
    output = _output(top1_prob=0.95, runner_up_prob=0.0)
    quality = ImageQuality(usable=True, degraded=True)
    assert decide(output, image_quality=quality) == BreedDecision.PROVISIONAL


def test_poor_mask_quality_caps_an_otherwise_confident_call_at_provisional() -> None:
    output = _output(top1_prob=0.95, runner_up_prob=0.0)
    segmentation = Segmentation(mask_available=True, mask_quality=MIN_MASK_QUALITY_FOR_CONFIDENT - 0.01)
    assert decide(output, segmentation=segmentation) == BreedDecision.PROVISIONAL


def test_good_quality_does_not_prevent_confident() -> None:
    output = _output(top1_prob=0.95, runner_up_prob=0.0)
    quality = ImageQuality(usable=True, degraded=False)
    segmentation = Segmentation(mask_available=True, mask_quality=0.9)
    assert decide(output, image_quality=quality, segmentation=segmentation) == BreedDecision.CONFIDENT


def test_missing_quality_signals_do_not_block_confident() -> None:
    """No Part 2/3 signal passed at all (e.g. a caller that hasn't wired them yet) should
    not silently downgrade every result - absence of a quality signal is not evidence of
    poor quality."""
    output = _output(top1_prob=0.95, runner_up_prob=0.0)
    assert decide(output) == BreedDecision.CONFIDENT


# -- task 9: is_possible_mixed_breed() --------------------------------------------------------

_GROUPS = {
    "beagle": "hound",
    "basset_hound": "hound",
    "harrier": "hound",
    "labrador_retriever": "gundog",
    "poodle": "companion",
    "chihuahua": "companion",
}


def test_dominant_top1_is_not_flagged_regardless_of_spread() -> None:
    top1 = _candidate("beagle", 0.85)
    alts = (_candidate("labrador_retriever", 0.10),)
    assert is_possible_mixed_breed(top1, alts, _GROUPS) is False


def test_flat_distribution_within_one_group_is_not_flagged() -> None:
    """Beagle/basset/harrier are all hounds - a flat distribution among them is normal
    breed-confusion, not evidence of a mixed dog."""
    top1 = _candidate("beagle", 0.40)
    alts = (_candidate("basset_hound", 0.35), _candidate("harrier", 0.20))
    assert is_possible_mixed_breed(top1, alts, _GROUPS) is False


def test_flat_distribution_across_groups_is_flagged() -> None:
    top1 = _candidate("beagle", 0.40)
    alts = (_candidate("labrador_retriever", 0.35),)
    assert is_possible_mixed_breed(top1, alts, _GROUPS) is True


def test_tail_candidates_below_the_probability_floor_are_ignored() -> None:
    """A near-zero-probability alternative from a different group is noise, not evidence -
    it shouldn't be enough to flag a dominant, clearly purebred call."""
    top1 = _candidate("beagle", 0.40)
    alts = (_candidate("basset_hound", 0.35), _candidate("chihuahua", 0.01))
    assert is_possible_mixed_breed(top1, alts, _GROUPS) is False


def test_unknown_breed_ids_are_excluded_not_guessed() -> None:
    """A breed missing from the group mapping (e.g. Part 7's data doesn't exist yet)
    contributes nothing to the group count, rather than crashing or being guessed into a
    group - the same unmeasured-is-None rule this project applies everywhere else."""
    top1 = _candidate("beagle", 0.40)
    alts = (_candidate("some_breed_not_in_the_mapping", 0.35),)
    assert is_possible_mixed_breed(top1, alts, _GROUPS) is False


def test_empty_mapping_never_flags_anything() -> None:
    top1 = _candidate("beagle", 0.40)
    alts = (_candidate("labrador_retriever", 0.35),)
    assert is_possible_mixed_breed(top1, alts, {}) is False
