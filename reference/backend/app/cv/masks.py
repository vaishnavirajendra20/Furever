"""Mask post-processing and mask quality measurement.

SAM returns a plausible mask for almost any prompt, including a wrong one. These
functions clean up what it returns and, more importantly, produce an honest score for how
much the mask should be trusted - because Part 4 measures body proportions off this
outline, and a mask that leaked into the background silently corrupts every one of them.

Every number here is measured. Anything that cannot be measured stays ``None``.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from app.cv.geometry import Box

#: A mask covering less of its box than this is a fragment, not a dog - SAM has latched
#: onto a collar, a patch of fur, or the background behind the animal.
MIN_BOX_FILL = 0.12
#: More than this and the mask has leaked past the detection into the background.
MAX_BOX_FILL = 1.05
#: Below this solidity the outline is deeply concave - legs and gaps, or something in
#: front of the dog. Treated as the occlusion signal.
OCCLUSION_SOLIDITY = 0.72
#: A second connected component at least this large relative to the main one means the
#: subject is split - typically a fence or a person crossing in front of it.
FRAGMENT_RATIO = 0.10


@dataclass(frozen=True)
class MaskResult:
    """A cleaned binary mask and everything measured about it."""

    mask: np.ndarray
    """uint8, 0 or 255, same size as the analysis image."""

    area_px: int
    box_fill: float
    """Mask area as a fraction of the detection box area."""
    edge_contact: float
    """Share of the mask's own boundary that lies on the frame edge."""
    solidity: float
    """Mask area over convex-hull area. Low means concave - legs, gaps, occlusion."""
    boundary_smoothness: float
    """Convex-hull perimeter over mask perimeter. Low means a ragged, noisy outline."""
    fragmented: bool
    occluded: bool
    plausible: bool
    """False when the mask is too small or too large for its box to be the dog."""
    quality: float
    """0-1 composite. What downstream stages should gate on."""


def _largest_component(binary: np.ndarray) -> tuple[np.ndarray, bool]:
    """Keep only the biggest blob. Returns the mask and whether something was discarded."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if count <= 1:
        return binary, False

    areas = stats[1:, cv2.CC_STAT_AREA]
    largest = int(np.argmax(areas)) + 1
    main_area = int(areas.max())
    others = [int(a) for i, a in enumerate(areas, start=1) if i != largest]
    fragmented = any(a >= main_area * FRAGMENT_RATIO for a in others)
    return np.where(labels == largest, 255, 0).astype(np.uint8), fragmented


def _fill_holes(binary: np.ndarray) -> np.ndarray:
    """Fill interior holes - a collar or a highlight punching through the dog."""
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(binary)
    cv2.drawContours(filled, contours, -1, 255, thickness=cv2.FILLED)
    return filled


def _edge_contact(binary: np.ndarray) -> float:
    """Fraction of boundary pixels sitting on the frame edge.

    This is the truncation proxy: a dog that runs out of the picture has a long straight
    section of "outline" that is really just the edge of the photograph.
    """
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return 0.0
    points = np.vstack(contours).reshape(-1, 2)
    height, width = binary.shape[:2]
    on_edge = (
        (points[:, 0] <= 1)
        | (points[:, 1] <= 1)
        | (points[:, 0] >= width - 2)
        | (points[:, 1] >= height - 2)
    )
    return float(on_edge.mean())


def _shape_stats(binary: np.ndarray) -> tuple[float, float]:
    """Solidity and boundary smoothness, both 0-1 and both 0.0 when unmeasurable."""
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0.0, 0.0
    contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(contour)
    hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(hull)
    perimeter = cv2.arcLength(contour, closed=True)
    hull_perimeter = cv2.arcLength(hull, closed=True)

    solidity = float(area / hull_area) if hull_area > 0 else 0.0
    smoothness = float(hull_perimeter / perimeter) if perimeter > 0 else 0.0
    return min(solidity, 1.0), min(smoothness, 1.0)


def postprocess(raw_mask: np.ndarray, box: Box) -> MaskResult:
    """Clean a raw SAM mask and measure it against the detection box.

    ``raw_mask`` is any boolean or 0/1/255 array the size of the analysis image.
    """
    binary = (np.asarray(raw_mask) > 0).astype(np.uint8) * 255

    # Order matters: smooth away speckle first, so a few stray pixels cannot be mistaken
    # for a second component, then keep the main blob, then close its interior.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel).astype(np.uint8)
    binary, fragmented = _largest_component(binary)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel).astype(np.uint8)
    binary = _fill_holes(binary)

    area_px = int(np.count_nonzero(binary))
    box_area = box.area
    box_fill = float(area_px / box_area) if box_area > 0 else 0.0
    edge_contact = _edge_contact(binary)
    solidity, smoothness = _shape_stats(binary)

    plausible = MIN_BOX_FILL <= box_fill <= MAX_BOX_FILL and area_px > 0
    occluded = fragmented or (plausible and solidity < OCCLUSION_SOLIDITY)

    return MaskResult(
        mask=binary,
        area_px=area_px,
        box_fill=round(box_fill, 4),
        edge_contact=round(edge_contact, 4),
        solidity=round(solidity, 4),
        boundary_smoothness=round(smoothness, 4),
        fragmented=fragmented,
        occluded=occluded,
        plausible=plausible,
        quality=_quality_score(
            plausible=plausible,
            box_fill=box_fill,
            solidity=solidity,
            smoothness=smoothness,
            edge_contact=edge_contact,
        ),
    )


def _quality_score(
    *,
    plausible: bool,
    box_fill: float,
    solidity: float,
    smoothness: float,
    edge_contact: float,
) -> float:
    """Combine the shape measurements into one 0-1 trust score.

    Deliberately conservative and deliberately simple: it exists to let later stages say
    "this outline is not good enough to measure proportions from", not to rank masks
    finely. The weights are a starting point to be recalibrated in Part 4 against the
    hand-annotated fixtures, once we know which failures actually hurt morphometrics.
    """
    if not plausible:
        return 0.0

    # A dog fills roughly half to three-quarters of its own bounding box. Much less and
    # the mask missed part of it; much more and it took background with it.
    fill_term = 1.0 - min(abs(box_fill - 0.62) / 0.45, 1.0)
    # Legs and ears make a real dog genuinely concave, so solidity is rescaled rather
    # than used raw - 0.72 upwards is normal, not suspicious.
    solidity_term = min(max((solidity - 0.45) / 0.35, 0.0), 1.0)
    smoothness_term = min(max((smoothness - 0.70) / 0.25, 0.0), 1.0)
    # Touching the frame is not itself a defect, but it caps how much of the outline is
    # real, so it caps the score rather than entering the average.
    edge_penalty = 1.0 - min(edge_contact, 0.5)

    score = (0.4 * fill_term + 0.35 * solidity_term + 0.25 * smoothness_term) * edge_penalty
    return round(min(max(score, 0.0), 1.0), 4)


def as_bool(mask: np.ndarray) -> np.ndarray:
    """Coerce a mask to boolean, whatever form it arrived in.

    ``MaskResult.mask`` is uint8 0/255 because that is what OpenCV's morphology wants, but
    every consumer that *indexes pixels* with it needs a boolean array. Indexing with the
    uint8 form is not an error - NumPy reads it as integer fancy-indexing and quietly
    returns the wrong pixels - so the conversion happens here, once, rather than being
    remembered at each call site.
    """
    if mask.dtype == bool:
        return mask
    return mask > 0


__all__ = [
    "FRAGMENT_RATIO",
    "MAX_BOX_FILL",
    "MIN_BOX_FILL",
    "OCCLUSION_SOLIDITY",
    "MaskResult",
    "as_bool",
    "postprocess",
]
