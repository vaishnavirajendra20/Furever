"""View and posture classification from keypoint geometry.

These two labels are *gates*, not decoration. You cannot measure body length on a dog
facing the camera, or leg proportions on a dog lying down - the projection destroys the
very quantity being measured. Deciding view and posture first is what lets
``morphometrics`` return ``None`` honestly instead of a number that looks fine and is
wrong.

Both are geometric rules over landmarks rather than learned classifiers. That is a
deliberate choice: with no labelled view/posture corpus for dogs, a learned model would be
trained on labels we invented anyway, and a rule that can be read and argued with is worth
more here than an unexplainable one. The rules are calibrated against
``fixtures/part4/view_posture.json`` and the accuracy is recorded in
``docs/part4_features.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from app.cv.pose import PoseResult
from app.schemas.evidence import Posture, ViewAngle


@dataclass(frozen=True)
class ViewPostureResult:
    view: ViewAngle
    posture: Posture
    #: False when the view or posture makes proportion measurement meaningless.
    usable_for_measurement: bool
    #: How much of the reasoning could actually be grounded in confident landmarks.
    confidence: float
    #: Why it landed here. Goes into the logs and the debug panel, never the packet.
    reasons: tuple[str, ...] = ()


#: Views where a side-on length measurement is meaningful.
_LATERAL_VIEWS = (ViewAngle.PROFILE_LEFT, ViewAngle.PROFILE_RIGHT)

#: Postures where leg and body proportions mean what they normally mean.
_UPRIGHT_POSTURES = (Posture.STANDING,)


def classify(pose: PoseResult, floor: float, min_points: int) -> ViewPostureResult:
    """Decide view and posture, and whether anything may be measured from them."""
    confident = pose.count_above(floor)
    if confident < min_points:
        return ViewPostureResult(
            view=ViewAngle.UNKNOWN,
            posture=Posture.UNKNOWN,
            usable_for_measurement=False,
            confidence=0.0,
            reasons=(f"only {confident} confident landmarks, need {min_points}",),
        )

    view, view_conf, view_why = _classify_view(pose, floor)
    posture, posture_conf, posture_why = _classify_posture(pose, floor)

    usable = view in _LATERAL_VIEWS and posture in _UPRIGHT_POSTURES
    return ViewPostureResult(
        view=view,
        posture=posture,
        usable_for_measurement=usable,
        confidence=round(min(view_conf, posture_conf), 3),
        reasons=view_why + posture_why,
    )


def _classify_view(pose: PoseResult, floor: float) -> tuple[ViewAngle, float, tuple[str, ...]]:
    """Infer which way the dog is facing from lateral landmark separation.

    The signal is simple and robust: in profile the two shoulders (and the two hips)
    project almost on top of each other, while head-on they separate to nearly the width
    of the chest. Normalising that separation by body length makes it scale-invariant.
    """
    left_sh = pose.confident("left_shoulder", floor)
    right_sh = pose.confident("right_shoulder", floor)
    left_hip = pose.confident("left_hip", floor)
    right_hip = pose.confident("right_hip", floor)
    nose = pose.confident("nose", floor)
    neck = pose.confident("neck", floor)
    tail = pose.confident("tail_base", floor)

    # Body length is the neck-to-tail span; it is the only length available before the
    # view is known, and it is the natural scale for everything else here.
    span = _distance(neck, tail)
    if span is None or span < 1e-6:
        return ViewAngle.UNKNOWN, 0.0, ("no neck-to-tail span",)

    separations = [s for s in (_x_separation(left_sh, right_sh), _x_separation(left_hip, right_hip))
                   if s is not None]
    if not separations:
        return ViewAngle.UNKNOWN, 0.0, ("no paired shoulder or hip landmarks",)

    spread = float(np.mean(separations)) / span
    reasons = (f"lateral spread {spread:.2f} of body span",)

    if spread > 0.55:
        # Shoulders far apart across the image: we are looking along the dog's axis.
        # Nose ahead of the tail in depth cannot be measured, so front and rear are
        # separated by whether the face is visible at all.
        if nose is not None:
            return ViewAngle.FRONTAL, 0.75, reasons + ("nose visible",)
        return ViewAngle.REAR, 0.6, reasons + ("no confident nose",)

    if spread > 0.25:
        return ViewAngle.THREE_QUARTER, 0.7, reasons

    # Profile. Which profile depends on where the head is relative to the tail: a dog
    # facing left in the image has its nose at a smaller x than its tail base.
    if nose is not None and tail is not None:
        if nose.x < tail.x:
            return ViewAngle.PROFILE_LEFT, 0.85, reasons + ("nose left of tail",)
        return ViewAngle.PROFILE_RIGHT, 0.85, reasons + ("nose right of tail",)
    return ViewAngle.THREE_QUARTER, 0.4, reasons + ("profile-like but no nose to orient",)


def _classify_posture(pose: PoseResult, floor: float) -> tuple[Posture, float, tuple[str, ...]]:
    """Infer posture from limb folding and the body axis.

    Standing: hocks and elbows sit well below hips and shoulders, and the spine is roughly
    horizontal. Sitting: the rear collapses while the front stays extended. Lying: the
    whole body is low and the spine is near the ground line. Running and jumping are only
    claimed when the front paws are clearly airborne relative to the rear, which is the one
    cue available from a single frame.
    """
    shoulder = _midpoint(pose.confident("left_shoulder", floor), pose.confident("right_shoulder", floor))
    hip = _midpoint(pose.confident("left_hip", floor), pose.confident("right_hip", floor))
    front_paw = _midpoint(pose.confident("left_front_paw", floor), pose.confident("right_front_paw", floor))
    back_paw = _midpoint(pose.confident("left_back_paw", floor), pose.confident("right_back_paw", floor))
    neck = pose.confident("neck", floor)
    tail = pose.confident("tail_base", floor)

    if shoulder is None or hip is None:
        return Posture.UNKNOWN, 0.0, ("no shoulder or hip midpoint",)

    span = _distance(neck, tail)
    if span is None or span < 1e-6:
        span = math.dist(shoulder, hip)
    if span < 1e-6:
        return Posture.UNKNOWN, 0.0, ("no usable body span",)

    # Spine tilt: |dy| / |dx| between shoulder and hip. Near zero is horizontal.
    dx = abs(shoulder[0] - hip[0])
    dy = abs(shoulder[1] - hip[1])
    tilt = dy / max(dx, 1e-6)

    front_drop = (front_paw[1] - shoulder[1]) / span if front_paw is not None else None
    rear_drop = (back_paw[1] - hip[1]) / span if back_paw is not None else None
    reasons: tuple[str, ...] = (f"tilt {tilt:.2f}",)

    if front_drop is not None:
        reasons += (f"front drop {front_drop:.2f}",)
    if rear_drop is not None:
        reasons += (f"rear drop {rear_drop:.2f}",)

    # Lying: the body axis is horizontal and the legs are not extended below it.
    if front_drop is not None and rear_drop is not None:
        if front_drop < 0.25 and rear_drop < 0.25:
            return Posture.LYING, 0.75, reasons
        # Sitting: rear folded, front still extended.
        if rear_drop < 0.45 <= front_drop:
            return Posture.SITTING, 0.7, reasons
        if front_drop >= 0.45 and rear_drop >= 0.45:
            # Both legs extended. A steep spine means the dog is mid-stride or airborne;
            # a level one means it is standing. A single frame cannot separate running
            # from jumping reliably, so neither is claimed with confidence.
            if tilt > 0.5:
                return Posture.RUNNING, 0.45, reasons + ("steep spine",)
            return Posture.STANDING, 0.8, reasons

    if tilt < 0.35:
        return Posture.STANDING, 0.5, reasons + ("level spine, incomplete legs",)
    return Posture.UNKNOWN, 0.2, reasons + ("insufficient limb landmarks",)


# -- small geometric helpers -----------------------------------------------------------


def _distance(a: object, b: object) -> float | None:
    if a is None or b is None:
        return None
    return math.dist((a.x, a.y), (b.x, b.y))  # type: ignore[attr-defined]


def _x_separation(a: object, b: object) -> float | None:
    if a is None or b is None:
        return None
    return abs(a.x - b.x)  # type: ignore[attr-defined]


def _midpoint(a: object, b: object) -> tuple[float, float] | None:
    """Midpoint of a lateral pair, or the single point if only one is confident.

    Falling back to one side is deliberate: in profile the far-side landmarks are
    genuinely occluded, and refusing to work with one shoulder would make posture
    unknown on exactly the views that measure best.
    """
    if a is None and b is None:
        return None
    if a is None:
        return (b.x, b.y)  # type: ignore[attr-defined]
    if b is None:
        return (a.x, a.y)  # type: ignore[attr-defined]
    return ((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)  # type: ignore[attr-defined]


__all__ = ["ViewPostureResult", "classify"]
