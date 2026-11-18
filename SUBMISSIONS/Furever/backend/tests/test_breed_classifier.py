"""Part 6 task 12: `app.cv.breed_classifier.logits_to_output` - the pure logits-to-
`ClassifierOutput` conversion, tested without loading a real checkpoint."""

from __future__ import annotations

import numpy as np
import pytest

from app.cv.breed_classifier import logits_to_output


def test_top_1_is_the_largest_logit() -> None:
    logits = np.array([1.0, 5.0, 2.0], dtype=np.float32)
    output = logits_to_output(logits, ["a", "b", "c"], temperature=1.0, ood_threshold=100.0, top_k_alternatives=2)
    assert output.top_1.breed == "b"
    assert output.alternatives[0].breed == "c"
    assert output.alternatives[1].breed == "a"


def test_probabilities_sum_to_one_across_top_1_and_alternatives_and_the_rest() -> None:
    rng = np.random.default_rng(0)
    logits = rng.normal(size=10).astype(np.float32)
    output = logits_to_output(logits, [str(i) for i in range(10)], temperature=1.0, ood_threshold=100.0, top_k_alternatives=9)
    total = output.top_1.probability + sum(a.probability for a in output.alternatives)
    assert total == pytest.approx(1.0, abs=1e-3)


def test_temperature_reshapes_confidence_without_changing_the_winner() -> None:
    logits = np.array([1.0, 4.0, 0.5], dtype=np.float32)
    sharp = logits_to_output(logits, ["a", "b", "c"], temperature=0.5, ood_threshold=100.0, top_k_alternatives=2)
    flat = logits_to_output(logits, ["a", "b", "c"], temperature=5.0, ood_threshold=100.0, top_k_alternatives=2)
    assert sharp.top_1.breed == flat.top_1.breed == "b"
    # A lower temperature sharpens the winning class's probability, a higher one flattens it.
    assert sharp.top_1.probability > flat.top_1.probability


def test_top_k_alternatives_is_respected() -> None:
    logits = np.array([5.0, 4.0, 3.0, 2.0, 1.0], dtype=np.float32)
    output = logits_to_output(
        logits, ["a", "b", "c", "d", "e"], temperature=1.0, ood_threshold=100.0, top_k_alternatives=2
    )
    assert len(output.alternatives) == 2
    assert [a.breed for a in output.alternatives] == ["b", "c"]


def test_ood_score_matches_the_shared_energy_score_function() -> None:
    from app.cv.energy import energy_score

    logits = np.array([1.0, 2.0, 3.0], dtype=np.float32)
    output = logits_to_output(logits, ["a", "b", "c"], temperature=0.8, ood_threshold=100.0, top_k_alternatives=1)
    assert output.ood_score == pytest.approx(float(energy_score(logits, 0.8)))


def test_ood_threshold_is_carried_through_unchanged() -> None:
    logits = np.array([1.0, 2.0], dtype=np.float32)
    output = logits_to_output(logits, ["a", "b"], temperature=1.0, ood_threshold=-3.5, top_k_alternatives=1)
    assert output.ood_threshold == -3.5
