"""Choosing which dog the analysis is about.

A photo with several dogs must not be analysed as if it contained one arbitrary dog, and
the choice must not be silent. The policy (recorded in PROJECT_STATE.md section 4.2) is a
composite score - confidence, size and centrality together - with every candidate kept so
the user can switch subject in the UI.

Why all three factors: confidence alone picks the clearest dog even when it is a distant
bystander; size alone picks whichever dog stood closest to the lens; centrality alone
picks whatever happens to sit mid-frame. The dog a person photographed deliberately is
usually well detected, reasonably large *and* near the middle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.cv.detector import DetectedObject

#: Exponents applied to each normalised factor. Confidence dominates; size and centrality
#: break ties. Chosen to be gentle - they reorder near-equal candidates, not clear ones.
CONFIDENCE_WEIGHT = 1.0
AREA_WEIGHT = 0.5
CENTRALITY_WEIGHT = 0.5


#: Two dog boxes overlapping by more than this are the same dog seen twice. RT-DETR is
#: end-to-end and needs no NMS, but it still emits near-duplicate queries for a large,
#: prominent subject - measured on the fixture set, where one photo of a single dog
#: produced two boxes at IoU 0.96 and made ``dog_count`` say 2.
DUPLICATE_IOU = 0.75


@dataclass(frozen=True)
class SubjectCandidate:
    detection: DetectedObject
    area_fraction: float
    centrality: float
    score: float


def _centrality(detection: DetectedObject, width: int, height: int) -> float:
    """1.0 at the frame centre, falling to 0.0 at the corners."""
    cx, cy = detection.box.centre
    dx = (cx - width / 2.0) / (width / 2.0)
    dy = (cy - height / 2.0) / (height / 2.0)
    distance = math.hypot(dx, dy) / math.sqrt(2.0)
    return max(0.0, 1.0 - distance)


def deduplicate(dogs: list[DetectedObject]) -> list[DetectedObject]:
    """Drop near-duplicate boxes, keeping the highest-scoring of each group.

    Counting one dog twice is not a cosmetic problem: it makes the UI offer the user a
    choice between the same animal and itself, and it puts a wrong ``dog_count`` into the
    Evidence Packet, which the reasoning layer has no way to check.
    """
    kept: list[DetectedObject] = []
    for candidate in sorted(dogs, key=lambda d: d.score, reverse=True):
        if not any(candidate.box.iou(k.box) >= DUPLICATE_IOU for k in kept):
            kept.append(candidate)
    return kept


def rank_candidates(dogs: list[DetectedObject], width: int, height: int) -> list[SubjectCandidate]:
    """Score every detected dog and return them best-first."""
    frame_area = float(width * height)
    candidates = []
    for detection in deduplicate(dogs):
        area_fraction = detection.box.area / frame_area if frame_area else 0.0
        centrality = _centrality(detection, width, height)
        score = (
            max(detection.score, 1e-6) ** CONFIDENCE_WEIGHT
            * max(area_fraction, 1e-6) ** AREA_WEIGHT
            * max(centrality, 1e-6) ** CENTRALITY_WEIGHT
        )
        candidates.append(
            SubjectCandidate(
                detection=detection,
                area_fraction=area_fraction,
                centrality=centrality,
                score=score,
            )
        )
    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates


__all__ = [
    "AREA_WEIGHT",
    "DUPLICATE_IOU",
    "CENTRALITY_WEIGHT",
    "CONFIDENCE_WEIGHT",
    "SubjectCandidate",
    "deduplicate",
    "rank_candidates",
]
