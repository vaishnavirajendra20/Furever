from __future__ import annotations

import pytest

from app.cv.health_screening import HealthDecision, HealthThresholds, decide


def test_threshold_rules_are_conservative() -> None:
    assert decide(0.95, quality=0.4, unknown=0.0) is HealthDecision.INSUFFICIENT_EVIDENCE
    assert decide(0.95, quality=0.9, unknown=0.8) is HealthDecision.UNCERTAIN
    assert decide(0.85, quality=0.9, unknown=0.1) is HealthDecision.VISIBLE_SIGN_DETECTED
    assert decide(0.65, quality=0.9, unknown=0.1) is HealthDecision.UNCERTAIN


def test_thresholds_and_scores_are_bounded() -> None:
    with pytest.raises(ValueError):
        HealthThresholds(positive=0.4, uncertain=0.5)
    with pytest.raises(ValueError):
        decide(1.1, quality=0.9, unknown=0.0)
