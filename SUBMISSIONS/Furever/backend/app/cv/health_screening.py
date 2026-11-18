"""Conservative decision rules for a future visible-sign health model.

This module contains no learned weights. It makes the threshold and open-set boundary
explicit so a checkpoint cannot be added without calibrated validation data.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class HealthDecision(StrEnum):
    VISIBLE_SIGN_DETECTED = "visible_sign_detected"
    UNCERTAIN = "uncertain"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


@dataclass(frozen=True)
class HealthThresholds:
    """Thresholds are intentionally conservative until Part 8 data is approved."""

    positive: float = 0.80
    uncertain: float = 0.50
    minimum_quality: float = 0.70
    maximum_unknown: float = 0.35

    def __post_init__(self) -> None:
        if not 0 <= self.uncertain < self.positive <= 1:
            raise ValueError("thresholds must satisfy 0 <= uncertain < positive <= 1")
        if not 0 <= self.minimum_quality <= 1 or not 0 <= self.maximum_unknown <= 1:
            raise ValueError("quality and unknown thresholds must be between 0 and 1")


def decide(score: float, *, quality: float, unknown: float,
           thresholds: HealthThresholds = HealthThresholds()) -> HealthDecision:
    """Convert a model score into a safe decision without naming a disease."""
    if not 0 <= score <= 1 or not 0 <= quality <= 1 or not 0 <= unknown <= 1:
        raise ValueError("score, quality, and unknown must be between 0 and 1")
    if quality < thresholds.minimum_quality:
        return HealthDecision.INSUFFICIENT_EVIDENCE
    if unknown > thresholds.maximum_unknown:
        return HealthDecision.UNCERTAIN
    if score >= thresholds.positive:
        return HealthDecision.VISIBLE_SIGN_DETECTED
    return HealthDecision.UNCERTAIN


__all__ = ["HealthDecision", "HealthThresholds", "decide"]
