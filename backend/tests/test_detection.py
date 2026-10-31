"""Stages B and C - detection, dog discrimination and subject selection.

These tests use a stub detector rather than RT-DETR. What is being tested is the
*decision* logic - which outcome the pipeline reaches and what it tells the user - and
that logic must be verifiable without a GPU, a download or a two-second model load. The
model itself is measured separately by ``backend/scripts/evaluate_detection.py``, which
reports against the labelled fixture set.
"""

from __future__ import annotations

import pytest
from PIL import Image

from app.cv import coco
from app.cv.detector import DetectedObject
from app.cv.geometry import Box
from app.cv.subject import deduplicate, rank_candidates
from app.pipeline.context import PipelineContext
from app.pipeline.stages import detection as detection_stage
from app.schemas.evidence import ImageQuality

WIDTH, HEIGHT = 800, 600


def _image() -> Image.Image:
    return Image.new("RGB", (WIDTH, HEIGHT), (120, 120, 120))


def _context(**artifacts: object) -> PipelineContext:
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True)
    context.artifacts["analysis_image"] = _image()
    context.artifacts.update(artifacts)
    return context


def _detected(label: str, score: float, box: tuple[float, float, float, float]) -> DetectedObject:
    return DetectedObject(label=label, score=score, box=Box(*box))


class _StubDetector:
    def __init__(self, detections: list[DetectedObject]) -> None:
        self._detections = detections

    def detect(self, image: Image.Image, threshold: float | None = None) -> list[DetectedObject]:
        return list(self._detections)


class _FakeManager:
    """Stands in for the whole ModelManager, not just its ``get``.

    Patching the manager *instance*'s method leaks: monkeypatch restores it as an instance
    attribute, which then shadows the class permanently and quietly disables the stubbing
    conftest applies to every other test. Replacing the module-level name reverts cleanly.
    """

    def __init__(self, model: object) -> None:
        self._model = model

    def get(self, key: str) -> object:
        return self._model

    def release(self, key: str) -> None:
        pass


@pytest.fixture
def stage(monkeypatch: pytest.MonkeyPatch):
    """A DetectionStage whose model is whatever the test hands it."""
    created = detection_stage.DetectionStage()

    def use(detections: list[DetectedObject]) -> detection_stage.DetectionStage:
        monkeypatch.setattr(
            detection_stage, "model_manager", _FakeManager(_StubDetector(detections))
        )
        return created

    return use


# -- geometry ----------------------------------------------------------------------------


def test_box_converts_to_normalised_packet_coordinates() -> None:
    packet_box = Box(100, 150, 500, 450).to_packet(WIDTH, HEIGHT)
    assert packet_box.x == pytest.approx(0.125)
    assert packet_box.y == pytest.approx(0.25)
    assert packet_box.width == pytest.approx(0.5)
    assert packet_box.height == pytest.approx(0.5)


def test_expanded_box_is_clipped_to_the_frame() -> None:
    """A margin near the edge must not produce a crop outside the image."""
    grown = Box(0, 0, 200, 200).expanded(0.5, WIDTH, HEIGHT)
    assert grown.x1 == 0
    assert grown.y1 == 0
    assert grown.x2 == 300


def test_touches_edge_detects_truncation() -> None:
    assert Box(0, 100, 400, 500).touches_edge(WIDTH, HEIGHT)
    assert not Box(100, 100, 400, 500).touches_edge(WIDTH, HEIGHT)


# -- subject selection -------------------------------------------------------------------


def test_duplicate_boxes_collapse_to_one_dog() -> None:
    """RT-DETR emits near-identical queries for a prominent subject; two boxes, one dog."""
    dogs = [
        _detected("dog", 0.75, (10, 10, 600, 400)),
        _detected("dog", 0.54, (12, 8, 598, 402)),
    ]
    assert len(deduplicate(dogs)) == 1
    assert deduplicate(dogs)[0].score == 0.75


def test_distinct_dogs_are_kept_apart() -> None:
    dogs = [
        _detected("dog", 0.9, (10, 10, 200, 300)),
        _detected("dog", 0.8, (500, 200, 700, 500)),
    ]
    assert len(deduplicate(dogs)) == 2


def test_central_dog_outranks_a_marginally_more_confident_edge_dog() -> None:
    """The composite score is why: confidence alone would pick the bystander."""
    edge = _detected("dog", 0.92, (0, 0, 120, 120))
    centre = _detected("dog", 0.88, (300, 200, 500, 400))
    ranked = rank_candidates([edge, centre], WIDTH, HEIGHT)
    assert ranked[0].detection is centre


# -- outcomes ----------------------------------------------------------------------------


def test_a_dog_populates_the_detection_block(stage) -> None:
    context = stage([_detected("dog", 0.91, (200, 150, 600, 450))]).run(_context())
    packet_detection = context.packet.detection

    assert not context.aborted
    assert packet_detection is not None
    assert packet_detection.animal_present and packet_detection.is_dog
    assert packet_detection.dog_count == 1
    assert packet_detection.subject_index == 0
    assert packet_detection.bbox is not None
    assert context.artifacts["subject_box"].x1 == 200


def test_a_cat_is_reported_as_a_cat_not_as_a_failure(stage) -> None:
    """Naming what was actually seen is the whole point - a generic error helps nobody."""
    context = stage([_detected("cat", 0.88, (200, 150, 600, 450))]).run(_context())

    assert context.aborted
    assert "cat" in (context.abort_reason or "")
    assert context.packet.detection is not None
    assert context.packet.detection.animal_present
    assert not context.packet.detection.is_dog
    assert context.packet.detection.competing_species[0].label == "cat"


def test_an_empty_room_says_no_dog_was_found(stage) -> None:
    context = stage([_detected("chair", 0.9, (0, 0, 300, 300))]).run(_context())
    assert context.aborted
    assert "could not find a dog" in (context.abort_reason or "")
    assert context.packet.detection is not None
    assert not context.packet.detection.animal_present


def test_a_plush_toy_alone_is_named_as_a_toy(stage) -> None:
    context = stage([_detected(coco.PLUSH_LABEL, 0.8, (100, 100, 400, 400))]).run(_context())
    assert context.aborted
    assert "soft toy" in (context.abort_reason or "")


def test_a_dog_overlapping_a_teddy_bear_warns_rather_than_rejecting(stage) -> None:
    """A plush dog fires both classes. Warning beats refusing to analyse a real dog."""
    box = (200, 150, 600, 450)
    context = stage([_detected("dog", 0.9, box), _detected(coco.PLUSH_LABEL, 0.7, box)]).run(
        _context()
    )

    assert not context.aborted
    assert any("toy" in w for w in context.packet.warnings)


def test_several_dogs_are_all_reported_in_the_packet(stage) -> None:
    context = stage(
        [
            _detected("dog", 0.9, (300, 200, 500, 400)),
            _detected("dog", 0.85, (50, 50, 200, 250)),
        ]
    ).run(_context())

    packet_detection = context.packet.detection
    assert packet_detection is not None
    assert packet_detection.dog_count == 2
    assert len(packet_detection.dog_boxes) == 2
    # The first pass must not silently choose one dog. The packet still carries every box
    # so the UI can offer an explicit subject choice and rerun the analysis.
    assert context.aborted
    assert context.rejection_code == "multiple_dogs"


def test_the_user_can_force_a_different_subject(stage) -> None:
    detections = [
        _detected("dog", 0.9, (300, 200, 500, 400)),
        _detected("dog", 0.85, (50, 50, 200, 250)),
    ]
    context = stage(detections).run(_context(forced_subject_index=1))

    packet_detection = context.packet.detection
    assert packet_detection is not None
    assert packet_detection.subject_index == 1
    assert context.artifacts["subject_box"].x1 == 50
    assert not context.aborted


def test_an_out_of_range_forced_index_falls_back_and_says_so(stage) -> None:
    context = stage([_detected("dog", 0.9, (300, 200, 500, 400))]).run(
        _context(forced_subject_index=7)
    )
    assert context.packet.detection is not None
    assert context.packet.detection.subject_index == 0
    assert any("no longer available" in w for w in context.packet.warnings)


def test_truncation_is_flagged_when_the_dog_runs_off_the_frame(stage) -> None:
    context = stage([_detected("dog", 0.9, (0, 100, 400, 600))]).run(_context())
    assert context.packet.detection is not None
    assert context.packet.detection.truncated


# -- the deferred quality decision -------------------------------------------------------


def test_a_deferred_quality_reason_wins_when_nothing_is_found(stage) -> None:
    """A photo too dark to analyse must say so, not claim it contains no dog.

    Frame-level quality rejections are provisional (app/imaging/thresholds.py): the
    pipeline looks for the dog before deciding. When it finds nothing, the original
    quality problem is the useful thing to report, because that is what the user can fix.
    """
    reason = "This photo cannot be analysed because it is too dark."
    # Nothing detected at all - not one object of any class - which confirms the frame
    # gate was right. Contrast with the test below, where something *was* recognised.
    context = stage([]).run(_context(pending_quality_reason=reason))

    assert context.aborted
    assert context.abort_reason == reason


def test_a_deferred_quality_reason_does_not_override_finding_a_cat(stage) -> None:
    context = stage([_detected("cat", 0.9, (200, 150, 600, 450))]).run(
        _context(pending_quality_reason="This photo cannot be analysed because it is too dark.")
    )
    assert "cat" in (context.abort_reason or "")


def test_a_picture_of_a_person_says_so(stage) -> None:
    """A drawing or photo of a person is the commonest wrong upload. Name it."""
    context = stage([_detected("person", 0.94, (200, 100, 600, 500))]).run(_context())

    assert context.aborted
    assert "a person" in (context.abort_reason or "")


def test_the_detector_overrides_a_deferred_quality_complaint(stage) -> None:
    """If anything at all was recognised, the photo is legible and "blurry" was wrong.

    This is the drawing case. A flat-shaded picture under-reads on any gradient measure
    for want of texture, so the frame gate calls it out of focus. Telling someone their
    cartoon is out of focus and to hold their dog still is worse than saying nothing -
    "there is no dog here" is both true and actionable.
    """
    context = stage([_detected("toilet", 0.53, (100, 100, 400, 400))]).run(
        _context(pending_quality_reason="This photo cannot be analysed because it is out of focus.")
    )

    assert context.aborted
    assert "out of focus" not in (context.abort_reason or "")
    assert "could not find a dog" in (context.abort_reason or "")
