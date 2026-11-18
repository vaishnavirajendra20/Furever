"""Scale-invariant body proportions, and the rule that they may be absent.

These are the measurements breed standards are actually written in - height to length, leg
to body, muzzle to skull - and they are the reason pose estimation is in this project at
all. They are also the easiest thing in the pipeline to get quietly, confidently wrong.

**The governing rule: every ratio is ``None`` unless it was genuinely measured.** Not zero,
not a fallback, not a value carried over from a lower-confidence landmark. The Evidence
Packet must be able to distinguish "measured 2.1" from "could not measure", because Part 8
reasons over the difference and a fabricated proportion would be laundered into a
confident-sounding breed argument.

A ratio is refused when any of these hold:

* a landmark it needs is missing or below the confidence floor;
* the view forbids it - length in a frontal view is foreshortened to nonsense;
* the posture forbids it - a lying dog has no meaningful leg-to-body ratio;
* the mask it would be measured against is too poor to trust.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from app.cv.pose import LATERAL_PAIRS, PosePoint, PoseResult
from app.cv.view_posture import ViewPostureResult
from app.schemas.evidence import Morphometrics, Posture, ViewAngle

#: Views in which a length along the dog's body axis is not foreshortened.
_LENGTH_SAFE_VIEWS = (ViewAngle.PROFILE_LEFT, ViewAngle.PROFILE_RIGHT)

#: Postures in which limb proportions mean what a breed standard means by them.
_LEG_SAFE_POSTURES = (Posture.STANDING,)


@dataclass
class MorphometricResult:
    ratios: dict[str, float] = field(default_factory=dict)
    confidence: dict[str, float] = field(default_factory=dict)
    asymmetry_flags: list[str] = field(default_factory=list)
    #: Ratios that were deliberately refused, and why. Logged, not packeted.
    refusals: dict[str, str] = field(default_factory=dict)

    def to_packet(self) -> Morphometrics:
        return Morphometrics(
            height_to_length_ratio=self.ratios.get("height_to_length_ratio"),
            leg_to_body_ratio=self.ratios.get("leg_to_body_ratio"),
            muzzle_to_skull_ratio=self.ratios.get("muzzle_to_skull_ratio"),
            chest_depth_ratio=self.ratios.get("chest_depth_ratio"),
            ear_to_head_ratio=self.ratios.get("ear_to_head_ratio"),
            tail_to_body_ratio=self.ratios.get("tail_to_body_ratio"),
            confidence={k: round(v, 3) for k, v in self.confidence.items()},
        )


def measure(
    pose: PoseResult,
    view_posture: ViewPostureResult,
    floor: float,
    mask: np.ndarray | None = None,
    mask_usable: bool = True,
    asymmetry_threshold: float = 0.12,
) -> MorphometricResult:
    """Compute what can be measured and refuse the rest, with a reason for each refusal."""
    result = MorphometricResult()

    if not view_posture.usable_for_measurement:
        reason = f"view {view_posture.view.value}, posture {view_posture.posture.value}"
        for name in (
            "height_to_length_ratio",
            "leg_to_body_ratio",
            "muzzle_to_skull_ratio",
            "chest_depth_ratio",
            "ear_to_head_ratio",
            "tail_to_body_ratio",
        ):
            result.refusals[name] = reason
        # Asymmetry is still reported: it is a lateral comparison, not a length, so an
        # awkward view degrades it without making it meaningless.
        result.asymmetry_flags = _asymmetry(
            pose, floor, asymmetry_threshold, view_posture.view, view_posture.posture
        )
        return result

    body_length = _body_length(pose, floor)
    if body_length is None or body_length < 1e-6:
        for name in ("height_to_length_ratio", "leg_to_body_ratio", "tail_to_body_ratio"):
            result.refusals[name] = "no confident neck-to-tail span"
    else:
        _height_to_length(pose, floor, body_length, mask, mask_usable, result)
        _leg_to_body(pose, floor, body_length, view_posture, result)
        _tail_to_body(pose, floor, body_length, mask, mask_usable, result)
        _chest_depth(pose, floor, body_length, result)

    _muzzle_to_skull(pose, floor, result)
    _ear_to_head(pose, floor, result)

    result.asymmetry_flags = _asymmetry(
        pose, floor, asymmetry_threshold, view_posture.view, view_posture.posture
    )
    return result


# -- the six ratios --------------------------------------------------------------------


def _height_to_length(
    pose: PoseResult,
    floor: float,
    body_length: float,
    mask: np.ndarray | None,
    mask_usable: bool,
    out: MorphometricResult,
) -> None:
    """Withers height over body length - the classic square-vs-rectangular distinction.

    Withers height is measured from the shoulder down to the ground, and the ground is
    where the paws are. The mask is not required, but when it is trustworthy the lowest
    masked row is a better ground line than a paw landmark that may be mid-stride.
    """
    shoulder = _lateral_mid(pose, "left_shoulder", "right_shoulder", floor)
    if shoulder is None:
        out.refusals["height_to_length_ratio"] = "no confident shoulder"
        return

    ground = _ground_line(pose, floor, mask, mask_usable)
    if ground is None:
        out.refusals["height_to_length_ratio"] = "no ground reference"
        return

    height = ground - shoulder[1]
    if height <= 0:
        out.refusals["height_to_length_ratio"] = "shoulder below ground line"
        return

    out.ratios["height_to_length_ratio"] = round(height / body_length, 4)
    out.confidence["height_to_length_ratio"] = _pair_confidence(
        pose, floor, ("left_shoulder", "right_shoulder", "neck", "tail_base")
    )


def _leg_to_body(
    pose: PoseResult,
    floor: float,
    body_length: float,
    view_posture: ViewPostureResult,
    out: MorphometricResult,
) -> None:
    """Front-leg length over body length. Standing only - the roadmap is explicit."""
    if view_posture.posture not in _LEG_SAFE_POSTURES:
        out.refusals["leg_to_body_ratio"] = f"posture {view_posture.posture.value}"
        return

    shoulder = _lateral_mid(pose, "left_shoulder", "right_shoulder", floor)
    paw = _lateral_mid(pose, "left_front_paw", "right_front_paw", floor)
    if shoulder is None or paw is None:
        out.refusals["leg_to_body_ratio"] = "no confident shoulder-to-paw chain"
        return

    leg = math.dist(shoulder, paw)
    out.ratios["leg_to_body_ratio"] = round(leg / body_length, 4)
    out.confidence["leg_to_body_ratio"] = _pair_confidence(
        pose, floor, ("left_shoulder", "right_shoulder", "left_front_paw", "right_front_paw")
    )


def _chest_depth(
    pose: PoseResult, floor: float, body_length: float, out: MorphometricResult
) -> None:
    """Shoulder-to-elbow drop over body length - a proxy for chest depth.

    The true measurement is brisket to withers, and AP-10K has no brisket landmark. The
    elbow sits at roughly the bottom of the ribcage on most breeds, so this tracks chest
    depth without pretending to be the anatomical figure.
    """
    shoulder = _lateral_mid(pose, "left_shoulder", "right_shoulder", floor)
    elbow = _lateral_mid(pose, "left_elbow", "right_elbow", floor)
    if shoulder is None or elbow is None:
        out.refusals["chest_depth_ratio"] = "no confident shoulder or elbow"
        return

    depth = abs(elbow[1] - shoulder[1])
    out.ratios["chest_depth_ratio"] = round(depth / body_length, 4)
    out.confidence["chest_depth_ratio"] = _pair_confidence(
        pose, floor, ("left_shoulder", "right_shoulder", "left_elbow", "right_elbow")
    )


def _muzzle_to_skull(pose: PoseResult, floor: float, out: MorphometricResult) -> None:
    """Nose-to-eye over eye-to-neck - brachycephalic against dolichocephalic.

    Both segments come from head landmarks only, so unlike the body ratios this one
    survives a three-quarter view. It is refused when the eyes are not both placed,
    because a single eye makes the skull segment a guess.
    """
    nose = pose.confident("nose", floor)
    eye_mid = _lateral_mid(pose, "left_eye", "right_eye", floor)
    neck = pose.confident("neck", floor)
    if nose is None or eye_mid is None or neck is None:
        out.refusals["muzzle_to_skull_ratio"] = "no confident nose, eyes and neck"
        return

    muzzle = math.dist((nose.x, nose.y), eye_mid)
    skull = math.dist(eye_mid, (neck.x, neck.y))
    if skull < 1e-6:
        out.refusals["muzzle_to_skull_ratio"] = "degenerate skull segment"
        return

    out.ratios["muzzle_to_skull_ratio"] = round(muzzle / skull, 4)
    out.confidence["muzzle_to_skull_ratio"] = _pair_confidence(
        pose, floor, ("nose", "left_eye", "right_eye", "neck")
    )


def _ear_to_head(pose: PoseResult, floor: float, out: MorphometricResult) -> None:
    """Refused: AP-10K has no ear landmarks.

    Recorded explicitly rather than silently omitted, so the gap is visible in the logs
    and in this file. ``app.cv.contour_features`` measures ear size from the mask contour
    instead, and writes ``ear_to_head_ratio`` when that succeeds.
    """
    out.refusals["ear_to_head_ratio"] = "AP-10K has no ear keypoints; measured from contour"


def _tail_to_body(
    pose: PoseResult,
    floor: float,
    body_length: float,
    mask: np.ndarray | None,
    mask_usable: bool,
    out: MorphometricResult,
) -> None:
    """Refused here for the same reason: AP-10K gives a tail *base* and no tip.

    ``contour_features`` recovers the tail from the mask when the outline is good enough.
    """
    out.refusals["tail_to_body_ratio"] = "AP-10K has no tail tip; measured from contour"


# -- asymmetry -------------------------------------------------------------------------


def _asymmetry(
    pose: PoseResult,
    floor: float,
    threshold: float,
    view: ViewAngle = ViewAngle.UNKNOWN,
    posture: Posture = Posture.UNKNOWN,
) -> list[str]:
    """Compare left and right landmarks and report differences as *observations*.

    These are never findings and never diagnoses. A dog can stand oddly for a photograph,
    and the camera angle alone produces apparent asymmetry. The wording here is carried
    into the packet verbatim and Part 9 must treat it as context only - a limp is not
    diagnosed from one still photograph.

    **Only assessed on a standing dog in a lateral view.** Running this on a frontal or three-quarter photo
    flagged all seven landmark pairs on a perfectly ordinary dog: head-on, the near and far
    limbs genuinely project to different heights, and that is the camera, not the animal. A
    signal that fires on everything is worse than no signal, and this one is read by the
    triage layer.
    """
    flags: list[str] = []
    if view not in (ViewAngle.PROFILE_LEFT, ViewAngle.PROFILE_RIGHT):
        return flags
    if posture is not Posture.STANDING:
        # A lying, sitting or mid-stride dog has its limbs at genuinely different heights,
        # and a truncated dog's landmarks are partly guesses. A truncated fixture produced
        # all seven flags with only the view gate in place.
        return flags

    body_length = _body_length(pose, floor)
    if body_length is None or body_length < 1e-6:
        return flags

    for left_name, right_name in LATERAL_PAIRS:
        left = pose.confident(left_name, floor)
        right = pose.confident(right_name, floor)
        if left is None or right is None:
            continue
        # Vertical displacement only. Horizontal separation is dominated by the viewing
        # angle and says nothing about the dog.
        drop = abs(left.y - right.y) / body_length
        if drop > threshold:
            joint = left_name.removeprefix("left_")
            flags.append(
                f"the left and right {joint.replace('_', ' ')} sit at noticeably different "
                f"heights in this photo"
            )
    return flags


# -- helpers ---------------------------------------------------------------------------


def _body_length(pose: PoseResult, floor: float) -> float | None:
    neck = pose.confident("neck", floor)
    tail = pose.confident("tail_base", floor)
    if neck is None or tail is None:
        return None
    return math.dist((neck.x, neck.y), (tail.x, tail.y))


def _lateral_mid(
    pose: PoseResult, left_name: str, right_name: str, floor: float
) -> tuple[float, float] | None:
    """Midpoint of a lateral pair, or the visible one alone.

    In profile - the view these ratios are gated to - the far-side landmark is genuinely
    occluded. Requiring both would refuse every measurement on exactly the photos that
    measure best.
    """
    left = pose.confident(left_name, floor)
    right = pose.confident(right_name, floor)
    points = [p for p in (left, right) if p is not None]
    if not points:
        return None
    return (
        float(np.mean([p.x for p in points])),
        float(np.mean([p.y for p in points])),
    )


def _ground_line(
    pose: PoseResult, floor: float, mask: np.ndarray | None, mask_usable: bool
) -> float | None:
    """The y of the ground the dog stands on.

    Prefers the bottom of the mask, which is where the dog actually meets the floor, and
    falls back to the lowest confident paw. A mask below the quality floor is not used:
    a leaked mask's lowest row can be the shadow or the carpet.
    """
    if mask is not None and mask_usable and mask.any():
        from app.cv.masks import as_bool

        rows = np.flatnonzero(as_bool(mask).any(axis=1))
        if rows.size:
            return float(rows[-1])

    paws = [
        p
        for name in ("left_front_paw", "right_front_paw", "left_back_paw", "right_back_paw")
        if (p := pose.confident(name, floor)) is not None
    ]
    if not paws:
        return None
    return max(p.y for p in paws)


def _pair_confidence(pose: PoseResult, floor: float, names: tuple[str, ...]) -> float:
    """Confidence of a ratio: the mean over the landmarks that actually contributed.

    Landmarks below the floor did not contribute - they were excluded upstream - so
    averaging them in would understate a measurement that is genuinely well grounded.
    """
    used: list[PosePoint] = [p for n in names if (p := pose.confident(n, floor)) is not None]
    if not used:
        return 0.0
    return float(np.clip(np.mean([p.confidence for p in used]), 0.0, 1.0))


__all__ = ["MorphometricResult", "measure"]
