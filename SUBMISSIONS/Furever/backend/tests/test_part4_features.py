"""Part 4 feature extraction: view, posture, colour, coat, contours, feature vector.

These are behavioural tests over synthetic inputs. The *accuracy* criteria in the roadmap -
85% on view, posture and colour - are measured against labelled photographs by
``scripts/evaluate_part4.py``, not here: a synthetic square dog cannot tell you whether the
colour vocabulary is right on a real fawn coat. What these tests do is pin the contracts,
so a refactor that breaks the gating or the vector layout fails loudly.
"""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from app.cv import coat, colour, contour_features, feature_vector, pattern, view_posture
from app.cv.pose import AP10K_KEYPOINTS, PosePoint, PoseResult
from app.schemas.evidence import (
    Appearance,
    CoatLength,
    CoatPattern,
    ColourRegion,
    Morphometrics,
    Posture,
    ViewAngle,
)

FLOOR = 0.35
MIN_POINTS = 6


def _pose_from(layout: dict[str, tuple[float, float]], confidence: float = 0.9) -> PoseResult:
    return PoseResult(
        model_name="test",
        points=tuple(
            PosePoint(name=name, x=layout[name][0], y=layout[name][1], confidence=confidence)
            for name in AP10K_KEYPOINTS
            if name in layout
        ),
    )


def _standing_profile() -> dict[str, tuple[float, float]]:
    """A dog facing left: nose at low x, shoulders nearly coincident, legs extended."""
    return {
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


# -- view and posture ------------------------------------------------------------------


def test_profile_left_is_recognised_and_permits_measurement() -> None:
    result = view_posture.classify(_pose_from(_standing_profile()), FLOOR, MIN_POINTS)
    assert result.view is ViewAngle.PROFILE_LEFT
    assert result.posture is Posture.STANDING
    assert result.usable_for_measurement


def test_profile_right_is_distinguished_by_head_direction() -> None:
    layout = _standing_profile()
    # Mirror the head to the far side of the tail: same dog, facing the other way.
    layout["nose"] = (240.0, 60.0)
    layout["left_eye"] = (230.0, 52.0)
    layout["right_eye"] = (228.0, 53.0)
    layout["neck"] = (200.0, 60.0)
    layout["tail_base"] = (60.0, 64.0)
    result = view_posture.classify(_pose_from(layout), FLOOR, MIN_POINTS)
    assert result.view is ViewAngle.PROFILE_RIGHT


def test_frontal_view_forbids_measurement() -> None:
    """Shoulders separated across the frame means we are looking down the dog's axis."""
    layout = _standing_profile()
    layout["left_shoulder"] = (40.0, 76.0)
    layout["right_shoulder"] = (140.0, 77.0)
    layout["left_hip"] = (45.0, 80.0)
    layout["right_hip"] = (135.0, 81.0)
    result = view_posture.classify(_pose_from(layout), FLOOR, MIN_POINTS)
    assert result.view is ViewAngle.FRONTAL
    assert not result.usable_for_measurement


def test_lying_posture_forbids_measurement() -> None:
    """Legs folded up against the body: no leg proportion is meaningful."""
    layout = _standing_profile()
    for name in ("left_front_paw", "right_front_paw"):
        layout[name] = (layout[name][0], 84.0)
    for name in ("left_back_paw", "right_back_paw"):
        layout[name] = (layout[name][0], 88.0)
    result = view_posture.classify(_pose_from(layout), FLOOR, MIN_POINTS)
    assert result.posture is Posture.LYING
    assert not result.usable_for_measurement


def test_too_few_confident_landmarks_is_unknown() -> None:
    sparse = _pose_from({"nose": (20.0, 60.0), "neck": (60.0, 60.0)})
    result = view_posture.classify(sparse, FLOOR, MIN_POINTS)
    assert result.view is ViewAngle.UNKNOWN
    assert result.posture is Posture.UNKNOWN
    assert not result.usable_for_measurement


# -- colour ----------------------------------------------------------------------------


def _two_tone(size: int = 120) -> tuple[Image.Image, np.ndarray]:
    """A dog-shaped mask over a black top half and a white bottom half."""
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[: size // 2] = 25
    rgb[size // 2 :] = 235
    mask = np.zeros((size, size), dtype=bool)
    mask[10 : size - 10, 10 : size - 10] = True
    return Image.fromarray(rgb), mask


def test_colour_extraction_finds_both_coat_colours() -> None:
    image, mask = _two_tone()
    result = colour.extract(image, mask, clusters=3)
    names = {region.name for region in result.regions}
    assert "black" in names
    assert "white" in names
    assert abs(sum(r.coverage for r in result.regions) - 1.0) < 0.2


def test_colour_ignores_the_background() -> None:
    """A dog on strongly coloured ground must not take the ground's colour."""
    size = 120
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[:, :] = (20, 160, 40)  # vivid green surroundings
    rgb[30:90, 30:90] = (235, 235, 235)  # a white dog
    mask = np.zeros((size, size), dtype=bool)
    mask[30:90, 30:90] = True

    result = colour.extract(Image.fromarray(rgb), mask, clusters=2)
    assert result.regions
    assert result.regions[0].name in {"white", "silver", "cream"}


def test_colour_returns_nothing_for_a_tiny_subject() -> None:
    image, _ = _two_tone()
    tiny = np.zeros((120, 120), dtype=bool)
    tiny[0:4, 0:4] = True
    result = colour.extract(image, tiny)
    assert result.regions == []
    assert result.confidence == 0.0


def test_colour_accepts_a_uint8_mask() -> None:
    """The pipeline's mask artifact is uint8 0/255, not bool.

    Indexing with the uint8 form is not an error in NumPy - it is integer fancy-indexing,
    which silently returns the wrong pixels. This test exists because that bug was real.
    """
    image, mask = _two_tone()
    as_uint8 = mask.astype(np.uint8) * 255
    result = colour.extract(image, as_uint8, clusters=3)
    assert {r.name for r in result.regions} == {"black", "white"}


def test_shades_of_one_colour_merge_into_a_single_region() -> None:
    """k-means splits a solid coat by shade; the vocabulary must not report it as many.

    Observed on a real fixture: a solid black dog produced three "black" clusters, which
    made the packet read as a three-coloured dog and made the pattern classifier call it
    brindle. Merging by vocabulary term is the fix.
    """
    size = 140
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    # One black dog, lit unevenly - three shades, all unambiguously black.
    rgb[20:60, 20:120] = 18
    rgb[60:100, 20:120] = 30
    rgb[100:120, 20:120] = 42
    mask = np.zeros((size, size), dtype=bool)
    mask[20:120, 20:120] = True

    result = colour.extract(Image.fromarray(rgb), mask, clusters=4)
    names = [r.name for r in result.regions]

    assert names.count("black") <= 1, f"black was reported {names.count('black')} times: {names}"
    assert len(names) == len(set(names)), f"duplicate colour names in {names}"


def test_a_solid_coat_is_not_called_brindle() -> None:
    """The false-brindle regression that the shade-merging bug caused."""
    size = 140
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[20:60, 20:120] = 18
    rgb[60:100, 20:120] = 30
    rgb[100:120, 20:120] = 42
    mask = np.zeros((size, size), dtype=bool)
    mask[20:120, 20:120] = True

    result = colour.extract(Image.fromarray(rgb), mask, clusters=4)
    assert pattern.classify(result, mask) is not CoatPattern.BRINDLE


# -- coat ------------------------------------------------------------------------------


def test_boundary_roughness_increases_as_the_silhouette_softens() -> None:
    """The coat-length signal must be monotone in edge softness.

    This asserts the *ordering*, not the absolute label. The thresholds that turn
    roughness into short/medium/long are provisional and can only be calibrated against
    labelled photographs of real dogs - a synthetic block has no coat, and tuning the
    thresholds to make it come out "short" would be fitting to a fixture rather than to
    the phenomenon. See docs/part4_features.md.
    """
    from PIL import ImageFilter

    size = 160
    rgb = np.full((size, size, 3), 240, dtype=np.uint8)
    rgb[40:120, 40:120] = 40
    mask = np.zeros((size, size), dtype=bool)
    mask[40:120, 40:120] = True

    crisp = coat.analyse(Image.fromarray(rgb), mask)
    soft = coat.analyse(
        Image.fromarray(rgb).filter(ImageFilter.GaussianBlur(3)), mask
    )

    assert crisp.boundary_roughness is not None
    assert soft.boundary_roughness is not None
    assert crisp.boundary_roughness < soft.boundary_roughness


def test_coat_refuses_when_the_mask_is_not_usable() -> None:
    size = 160
    rgb = np.full((size, size, 3), 120, dtype=np.uint8)
    mask = np.zeros((size, size), dtype=bool)
    mask[40:120, 40:120] = True
    result = coat.analyse(Image.fromarray(rgb), mask, mask_usable=False)
    assert result.length is CoatLength.UNKNOWN
    assert result.boundary_roughness is None


# -- pattern ---------------------------------------------------------------------------


def test_a_single_colour_reads_as_solid() -> None:
    size = 120
    rgb = np.full((size, size, 3), 30, dtype=np.uint8)
    mask = np.zeros((size, size), dtype=bool)
    mask[20:100, 20:100] = True
    result = colour.extract(Image.fromarray(rgb), mask, clusters=2)
    assert pattern.classify(result, mask).value in {"solid", "unknown"}


def test_pattern_is_unknown_without_colour_clusters() -> None:
    empty = colour.ColourResult()
    mask = np.ones((40, 40), dtype=bool)
    assert pattern.classify(empty, mask).value == "unknown"


# -- contour features ------------------------------------------------------------------


def test_contour_features_refuse_on_a_frontal_view() -> None:
    mask = np.zeros((240, 240), dtype=bool)
    mask[40:200, 40:200] = True
    result = contour_features.analyse(
        mask, _pose_from(_standing_profile()), ViewAngle.FRONTAL, FLOOR
    )
    assert result.ear_shape.value == "unknown"


def test_contour_features_refuse_on_an_unusable_mask() -> None:
    mask = np.ones((240, 240), dtype=bool)
    result = contour_features.analyse(
        mask, _pose_from(_standing_profile()), ViewAngle.PROFILE_LEFT, FLOOR, mask_usable=False
    )
    assert result.ear_shape.value == "unknown"
    assert result.tail_carriage.value == "unknown"
    assert result.ear_to_head_ratio is None


# -- feature vector --------------------------------------------------------------------


def test_feature_vector_is_fixed_length_even_when_everything_is_missing() -> None:
    empty = feature_vector.build(None, None)
    assert empty.shape == (feature_vector.VECTOR_LENGTH,)
    assert len(feature_vector.FEATURE_NAMES) == feature_vector.VECTOR_LENGTH


def test_feature_vector_distinguishes_missing_from_zero() -> None:
    """The presence flag is the whole point: 0.0 measured and 0.0 absent must differ."""
    absent = feature_vector.build(Morphometrics(), None)
    present = feature_vector.build(Morphometrics(leg_to_body_ratio=0.0), None)

    index = feature_vector.FEATURE_NAMES.index("present.leg_to_body_ratio")
    assert absent[index] == 0.0
    assert present[index] == 1.0
    assert not np.array_equal(absent, present)


def test_feature_vector_carries_colour_coverage_by_name() -> None:
    appearance = Appearance(
        coat_colours=[
            ColourRegion(name="black", coverage=0.6),
            ColourRegion(name="tan", coverage=0.4),
        ],
        colour_confidence=0.8,
    )
    vector = feature_vector.build(None, appearance)
    assert vector[feature_vector.FEATURE_NAMES.index("colour.black")] == pytest.approx(0.6)
    assert vector[feature_vector.FEATURE_NAMES.index("colour.tan")] == pytest.approx(0.4)
    assert vector[feature_vector.FEATURE_NAMES.index("colour.white")] == 0.0


def test_feature_vector_one_hot_encodes_unknown_as_a_real_state() -> None:
    vector = feature_vector.build(None, None)
    index = feature_vector.FEATURE_NAMES.index("view.unknown")
    assert vector[index] == 1.0


def test_an_implausibly_long_tail_is_refused() -> None:
    """A tail cannot be as long as the body; such a measurement is the search going wrong.

    Seen at 1.02 of body length on a real fixture, where the rear window caught something
    that was not the tail. Reporting it would have put a fabricated proportion in the
    packet.
    """
    # A mask with a long spur running well behind the dog - a leg, a shadow, a second
    # animal; the contour cannot tell, which is exactly why the number is refused.
    mask = np.zeros((300, 400), dtype=bool)
    mask[100:200, 40:200] = True
    mask[140:160, 200:395] = True

    pose = _pose_from(
        {
            "nose": (50.0, 120.0),
            "neck": (80.0, 130.0),
            "tail_base": (195.0, 150.0),
            "left_hip": (185.0, 140.0),
            "right_hip": (186.0, 141.0),
            "left_eye": (60.0, 115.0),
            "right_eye": (62.0, 116.0),
        }
    )
    result = contour_features.analyse(mask, pose, ViewAngle.PROFILE_LEFT, FLOOR)
    assert result.tail_to_body_ratio is None
    assert result.tail_carriage.value == "unknown"


def test_a_vertically_two_toned_dog_is_not_called_brindle() -> None:
    """The regression that sorting pixels by x caused.

    A dog that is dark on top and light underneath has colours distributed vertically. The
    old alternation measure sorted every masked pixel by x, interleaving rows, so the label
    flipped constantly and the coat read as striped. Two of three real fixture dogs were
    called brindle before this was fixed.
    """
    size = 200
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[40:110, 30:170] = 22
    rgb[110:170, 30:170] = 232
    mask = np.zeros((size, size), dtype=bool)
    mask[40:170, 30:170] = True

    result = colour.extract(Image.fromarray(rgb), mask, clusters=3)
    assert pattern.classify(result, mask) is not CoatPattern.BRINDLE
