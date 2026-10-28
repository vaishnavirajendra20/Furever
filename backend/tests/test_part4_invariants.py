"""Part 4's load-bearing invariant: an unmeasurable dog yields no measurement.

**These tests are ``@pytest.mark.protected`` and must never be skipped, relaxed or
deleted.** They enforce the rule the whole feature layer rests on: a measurement that could
not be taken is ``None``, never zero, never a fallback, never a value carried over from a
lower-confidence landmark.

The reason is not tidiness. Part 8 hands these numbers to an LLM as evidence, and the
Evidence Packet has to distinguish "measured 2.1" from "could not measure". A fabricated
0.0 would be laundered into a confident-sounding breed argument, and the user would see a
claim that traces back to nothing. If one of these fails, fix the measurement code - do not
loosen the assertion.
"""

from __future__ import annotations

import numpy as np
import pytest

from app.cv import morphometrics
from app.cv.pose import AP10K_KEYPOINTS, PosePoint, PoseResult
from app.cv.view_posture import ViewPostureResult
from app.schemas.evidence import Posture, ViewAngle

FLOOR = 0.35

_RATIO_FIELDS = (
    "height_to_length_ratio",
    "leg_to_body_ratio",
    "muzzle_to_skull_ratio",
    "chest_depth_ratio",
    "ear_to_head_ratio",
    "tail_to_body_ratio",
)


def _pose(confidence: float = 0.9, **overrides: tuple[float, float]) -> PoseResult:
    """A standing profile dog, unless a caller moves landmarks or drops confidence."""
    layout: dict[str, tuple[float, float]] = {
        "nose": (20.0, 60.0),
        "left_eye": (30.0, 52.0),
        "right_eye": (32.0, 53.0),
        "neck": (60.0, 60.0),
        "tail_base": (200.0, 64.0),
        "left_shoulder": (72.0, 76.0),
        "right_shoulder": (74.0, 77.0),
        "left_elbow": (72.0, 124.0),
        "right_elbow": (74.0, 125.0),
        "left_front_paw": (70.0, 192.0),
        "right_front_paw": (76.0, 193.0),
        "left_hip": (186.0, 80.0),
        "right_hip": (188.0, 81.0),
        "left_knee": (186.0, 128.0),
        "right_knee": (188.0, 129.0),
        "left_back_paw": (184.0, 192.0),
        "right_back_paw": (190.0, 193.0),
    }
    layout.update(overrides)
    return PoseResult(
        model_name="test",
        points=tuple(
            PosePoint(name=name, x=layout[name][0], y=layout[name][1], confidence=confidence)
            for name in AP10K_KEYPOINTS
        ),
    )


def _unusable(view: ViewAngle, posture: Posture) -> ViewPostureResult:
    return ViewPostureResult(
        view=view, posture=posture, usable_for_measurement=False, confidence=0.5
    )


@pytest.mark.protected
@pytest.mark.parametrize(
    ("view", "posture"),
    [
        (ViewAngle.PROFILE_LEFT, Posture.LYING),
        (ViewAngle.PROFILE_LEFT, Posture.RUNNING),
        (ViewAngle.FRONTAL, Posture.STANDING),
        (ViewAngle.REAR, Posture.STANDING),
        (ViewAngle.UNKNOWN, Posture.UNKNOWN),
    ],
)
def test_unmeasurable_poses_return_none_not_zero(view: ViewAngle, posture: Posture) -> None:
    """Lying, running and head-on dogs produce no ratios at all - and no zeros."""
    result = morphometrics.measure(_pose(), _unusable(view, posture), floor=FLOOR)
    packet = result.to_packet()

    for field in _RATIO_FIELDS:
        value = getattr(packet, field)
        assert value is None, f"{field} was {value!r} for {view.value}/{posture.value}; expected None"

    # Every refusal must be explained. A silent omission is indistinguishable from a bug.
    for field in _RATIO_FIELDS:
        assert field in result.refusals


@pytest.mark.protected
def test_low_confidence_landmarks_produce_no_measurements() -> None:
    """A pose the model is unsure of measures nothing, however plausible the geometry.

    The landmark positions here are the same well-formed standing dog as the happy path.
    Only the confidence changes, so a failure means confidence is being ignored somewhere.
    """
    usable = ViewPostureResult(
        view=ViewAngle.PROFILE_LEFT,
        posture=Posture.STANDING,
        usable_for_measurement=True,
        confidence=0.9,
    )
    result = morphometrics.measure(_pose(confidence=0.05), usable, floor=FLOOR)
    packet = result.to_packet()

    for field in _RATIO_FIELDS:
        assert getattr(packet, field) is None, f"{field} was measured from unconfident landmarks"


@pytest.mark.protected
def test_measured_ratios_are_never_silently_zero() -> None:
    """On a good pose, whatever *is* measured must be a real positive number.

    Zero is the value a bug produces - a subtraction that cancelled, a missing landmark
    treated as the origin. No genuine body proportion is zero, so a zero here means a
    fabricated measurement got through.
    """
    usable = ViewPostureResult(
        view=ViewAngle.PROFILE_LEFT,
        posture=Posture.STANDING,
        usable_for_measurement=True,
        confidence=0.9,
    )
    result = morphometrics.measure(_pose(), usable, floor=FLOOR)

    assert result.ratios, "a clean standing profile dog should measure at least one ratio"
    for name, value in result.ratios.items():
        assert value > 0.0, f"{name} measured exactly {value}, which is not a real proportion"
        assert np.isfinite(value), f"{name} is not finite"

    # Anything measured carries a confidence; anything refused does not appear.
    for name in result.ratios:
        assert name in result.confidence
        assert 0.0 <= result.confidence[name] <= 1.0


@pytest.mark.protected
def test_missing_landmarks_refuse_rather_than_extrapolate() -> None:
    """Dropping the tail base removes exactly the ratios that depend on it."""
    pose = PoseResult(
        model_name="test",
        points=tuple(
            p for p in _pose().points if p.name not in {"tail_base", "neck"}
        ),
    )
    usable = ViewPostureResult(
        view=ViewAngle.PROFILE_LEFT,
        posture=Posture.STANDING,
        usable_for_measurement=True,
        confidence=0.9,
    )
    result = morphometrics.measure(pose, usable, floor=FLOOR)

    assert result.to_packet().height_to_length_ratio is None
    assert result.to_packet().leg_to_body_ratio is None
    assert "no confident neck-to-tail span" in result.refusals["height_to_length_ratio"]


@pytest.mark.protected
def test_asymmetry_flags_are_worded_as_observations() -> None:
    """Asymmetry is context for triage, never a finding, and the wording must show it.

    Part 9 consumes these strings. If they ever read as diagnoses, a still photograph
    becomes the basis of a clinical claim - which section 5.5 forbids.
    """
    pose = _pose(left_front_paw=(70.0, 140.0))
    usable = ViewPostureResult(
        view=ViewAngle.PROFILE_LEFT,
        posture=Posture.STANDING,
        usable_for_measurement=True,
        confidence=0.9,
    )
    flags = morphometrics.measure(pose, usable, floor=FLOOR).asymmetry_flags

    assert flags, "a clearly displaced paw should raise an observation"
    forbidden = ("lame", "lameness", "limp", "injury", "injured", "diagnos", "fracture", "pain")
    for flag in flags:
        lowered = flag.lower()
        for word in forbidden:
            assert word not in lowered, f"asymmetry flag reads as a finding: {flag!r}"
        assert "photo" in lowered, f"flag should be hedged to this photograph: {flag!r}"


@pytest.mark.protected
def test_asymmetry_is_not_reported_from_a_non_lateral_view() -> None:
    """Head-on, left and right limbs genuinely project to different heights.

    Reporting that as an observation flagged all seven landmark pairs on an ordinary dog
    when this was first run against real photographs. The triage layer reads these flags,
    so a signal that fires on every frontal photo is actively harmful.
    """
    displaced = _pose(left_front_paw=(70.0, 140.0), left_hip=(186.0, 130.0))
    for view in (ViewAngle.FRONTAL, ViewAngle.REAR, ViewAngle.THREE_QUARTER, ViewAngle.UNKNOWN):
        result = morphometrics.measure(displaced, _unusable(view, Posture.STANDING), floor=FLOOR)
        assert result.asymmetry_flags == [], f"asymmetry reported for {view.value}"


@pytest.mark.protected
def test_asymmetry_is_still_reported_in_profile() -> None:
    """The gate must not silence the signal where it is genuinely meaningful."""
    displaced = _pose(left_front_paw=(70.0, 140.0))
    usable = ViewPostureResult(
        view=ViewAngle.PROFILE_LEFT,
        posture=Posture.STANDING,
        usable_for_measurement=True,
        confidence=0.9,
    )
    assert morphometrics.measure(displaced, usable, floor=FLOOR).asymmetry_flags
