"""Ear shape and tail carriage from the mask contour.

AP-10K gives no ear or tail-tip landmarks, so these come from the outline instead. The
method is to find the head and rear regions using the pose landmarks that *do* exist, then
look at what the contour does there - ears are protrusions above the skull, the tail is a
protrusion behind the hips.

This is the least certain part of Part 4 and the code is written to say so. Both features
return ``UNKNOWN`` unless the view cooperates, the mask is good, and the protrusion is
unambiguous. Cropped ears in particular are never claimed: a cropped ear and a naturally
erect ear differ in ways a silhouette cannot settle, and guessing at a surgical alteration
would be an unpleasant error to show a user.

This module also supplies the two morphometric ratios AP-10K cannot: ``ear_to_head_ratio``
and ``tail_to_body_ratio``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.cv.pose import PoseResult
from app.schemas.evidence import EarShape, TailCarriage, ViewAngle

#: Views where the head silhouette shows ear outline rather than ear front.
_EAR_VIEWS = (ViewAngle.PROFILE_LEFT, ViewAngle.PROFILE_RIGHT, ViewAngle.THREE_QUARTER)

#: A protrusion smaller than this share of head height is noise or fur, not an ear.
_MIN_EAR_SHARE = 0.12

#: Longest believable tail, as a fraction of the neck-to-tail-base span. Beyond this the
#: contour search has found something that is not the tail.
#:
#: PROVISIONAL, and deliberately on the strict side. The rear search window already caps
#: reach at 0.8 of body length along a straight line, so a looser bound would only ever
#: fire on diagonal outliers and would let obvious errors through. Refusing a genuinely
#: long-tailed breed costs one feature; reporting a leg as a tail puts a fabricated
#: proportion in front of the LLM, which is the worse failure. Calibrate with
#: scripts/evaluate_part4.py once tails are annotated.
_MAX_PLAUSIBLE_TAIL = 0.7


@dataclass(frozen=True)
class ContourFeatures:
    ear_shape: EarShape = EarShape.UNKNOWN
    ear_confidence: float | None = None
    tail_carriage: TailCarriage = TailCarriage.UNKNOWN
    #: Ear height over head height, when both could be measured.
    ear_to_head_ratio: float | None = None
    #: Tail length over body length, when the tail could be traced.
    tail_to_body_ratio: float | None = None


def analyse(
    mask: np.ndarray,
    pose: PoseResult,
    view: ViewAngle,
    floor: float,
    mask_usable: bool = True,
) -> ContourFeatures:
    """Read ear shape and tail carriage off the outline, refusing when unsupported."""
    from app.cv.masks import as_bool

    mask = as_bool(mask)
    if not mask_usable or not mask.any():
        return ContourFeatures()

    ear_shape, ear_confidence, ear_ratio = _ears(mask, pose, view, floor)
    tail_carriage, tail_ratio = _tail(mask, pose, floor)

    return ContourFeatures(
        ear_shape=ear_shape,
        ear_confidence=ear_confidence,
        tail_carriage=tail_carriage,
        ear_to_head_ratio=ear_ratio,
        tail_to_body_ratio=tail_ratio,
    )


def _ears(
    mask: np.ndarray, pose: PoseResult, view: ViewAngle, floor: float
) -> tuple[EarShape, float | None, float | None]:
    """Classify the ear from the silhouette above the eye line.

    Erect ears rise above the skull as a narrow peak; drop ears hang beside it and widen
    the head outline below the eye line instead. The discriminator is where the mask's
    topmost extent sits relative to the eyes, and how wide it is there.
    """
    if view not in _EAR_VIEWS:
        return EarShape.UNKNOWN, None, None

    eye = _lateral_mid(pose, "left_eye", "right_eye", floor)
    nose = pose.confident("nose", floor)
    neck = pose.confident("neck", floor)
    if eye is None or nose is None or neck is None:
        return EarShape.UNKNOWN, None, None

    # Head height: eye line to neck. Everything is normalised by this so the result does
    # not depend on how large the dog is in the frame.
    head_height = abs(neck.y - eye[1])
    if head_height < 8.0:
        return EarShape.UNKNOWN, None, None

    # Restrict to the head: a horizontal window around the eye-nose span.
    half_width = max(abs(nose.x - eye[0]), head_height) * 1.1
    centre_x = (nose.x + eye[0]) / 2.0
    c0 = int(max(0, centre_x - half_width))
    c1 = int(min(mask.shape[1], centre_x + half_width))
    r0 = int(max(0, eye[1] - head_height * 1.6))
    r1 = int(min(mask.shape[0], eye[1] + head_height * 0.4))
    if c1 - c0 < 4 or r1 - r0 < 4:
        return EarShape.UNKNOWN, None, None

    window = mask[r0:r1, c0:c1]
    if not window.any():
        return EarShape.UNKNOWN, None, None

    rows = np.flatnonzero(window.any(axis=1))
    top = float(rows[0]) + r0
    rise = (eye[1] - top) / head_height
    if rise < _MIN_EAR_SHARE:
        # Nothing meaningful above the eyes. Could be a cropped ear, could be the angle,
        # could be a poor mask - none of which the silhouette can separate.
        return EarShape.UNKNOWN, None, None

    ratio = round(float(rise), 4)

    # Width of the mask at the peak, relative to the head. A narrow peak is an erect ear;
    # a broad one is the skull itself with the ears hanging beside it.
    peak_band = window[: max(1, int(head_height * 0.25)), :]
    peak_width = float(np.count_nonzero(peak_band.any(axis=0))) / max(1.0, head_height)

    if rise > 0.55 and peak_width < 0.9:
        return EarShape.ERECT, 0.6, ratio
    if rise > 0.3 and peak_width < 1.2:
        return EarShape.SEMI_ERECT, 0.45, ratio
    if rise <= 0.3:
        return EarShape.DROP, 0.55, ratio
    return EarShape.UNKNOWN, None, ratio


def _tail(
    mask: np.ndarray, pose: PoseResult, floor: float
) -> tuple[TailCarriage, float | None]:
    """Classify tail carriage from the outline behind the hips.

    The tail base is a real AP-10K landmark; the tip is not. The tip is taken as the
    farthest mask pixel from the base within a rear window, and carriage follows from
    where that tip sits relative to the base.
    """
    tail_base = pose.confident("tail_base", floor)
    neck = pose.confident("neck", floor)
    hip = _lateral_mid(pose, "left_hip", "right_hip", floor)
    if tail_base is None or neck is None or hip is None:
        return TailCarriage.UNKNOWN, None

    body_length = float(np.hypot(neck.x - tail_base.x, neck.y - tail_base.y))
    if body_length < 8.0:
        return TailCarriage.UNKNOWN, None

    # The tail lies away from the head. Search a disc behind the tail base, on the
    # opposite side from the neck.
    direction = np.sign(tail_base.x - neck.x) or 1.0
    radius = body_length * 0.8
    r0 = int(max(0, tail_base.y - radius))
    r1 = int(min(mask.shape[0], tail_base.y + radius))
    if direction > 0:
        c0, c1 = int(tail_base.x), int(min(mask.shape[1], tail_base.x + radius))
    else:
        c0, c1 = int(max(0, tail_base.x - radius)), int(tail_base.x)
    if c1 - c0 < 4 or r1 - r0 < 4:
        return TailCarriage.UNKNOWN, None

    window = mask[r0:r1, c0:c1]
    if not window.any():
        return TailCarriage.UNKNOWN, None

    coords = np.argwhere(window)
    ys = coords[:, 0] + r0
    xs = coords[:, 1] + c0
    distances = np.hypot(xs - tail_base.x, ys - tail_base.y)
    tip_index = int(np.argmax(distances))
    tail_length = float(distances[tip_index])

    if tail_length < body_length * 0.12:
        # Almost nothing behind the hips. Docked and naturally bobtailed look identical
        # here, and both are also what a rear-occluded dog looks like, so neither is
        # claimed.
        return TailCarriage.UNKNOWN, None

    if tail_length > body_length * _MAX_PLAUSIBLE_TAIL:
        # No dog's tail is as long as its body. A measurement this large means the search
        # found something else inside the rear window - a hind leg, a second animal, or a
        # mask that leaked into the background - so it is refused rather than reported.
        # Observed on a real fixture at 1.02 of body length before this check existed.
        return TailCarriage.UNKNOWN, None

    ratio = round(tail_length / body_length, 4)
    tip_y = float(ys[tip_index])
    # Positive rise means the tip is above the base in image coordinates.
    rise = (tail_base.y - tip_y) / body_length

    if rise > 0.28:
        return TailCarriage.UPRIGHT, ratio
    if rise > 0.10:
        return TailCarriage.SICKLE, ratio
    if rise > -0.10:
        return TailCarriage.STRAIGHT_HORIZONTAL, ratio
    return TailCarriage.LOW_HANGING, ratio


def _lateral_mid(
    pose: PoseResult, left_name: str, right_name: str, floor: float
) -> tuple[float, float] | None:
    left = pose.confident(left_name, floor)
    right = pose.confident(right_name, floor)
    points = [p for p in (left, right) if p is not None]
    if not points:
        return None
    return (
        float(np.mean([p.x for p in points])),
        float(np.mean([p.y for p in points])),
    )


__all__ = ["ContourFeatures", "analyse"]
