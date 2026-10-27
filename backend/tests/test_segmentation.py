"""Stage D - mask post-processing, the derived crops, and the subject quality re-check.

As with detection, SAM itself is not loaded here. Masks are synthesised so that each
property being measured - fragmentation, concavity, leakage, edge contact - is present by
construction and the expected verdict is unambiguous. Real-mask quality is measured by
``backend/scripts/evaluate_detection.py`` against COCO's ground-truth polygons.
"""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from app.cv import crops
from app.cv.geometry import Box
from app.cv.masks import postprocess
from app.imaging import thresholds
from app.pipeline.context import PipelineContext
from app.pipeline.stages import segmentation as segmentation_stage
from app.pipeline.stages.subject_quality import SubjectQualityStage
from app.schemas.evidence import ImageQuality, QualityIssue

WIDTH, HEIGHT = 400, 300
BOX = Box(100, 60, 300, 240)


def _blank_mask() -> np.ndarray:
    return np.zeros((HEIGHT, WIDTH), dtype=np.uint8)


def _filled_box_mask(fill: float = 0.62) -> np.ndarray:
    """A mask covering ``fill`` of the box, centred inside it."""
    mask = _blank_mask()
    height = int(BOX.height * fill**0.5)
    width = int(BOX.width * fill**0.5)
    cx, cy = BOX.centre
    mask[
        int(cy - height / 2) : int(cy + height / 2),
        int(cx - width / 2) : int(cx + width / 2),
    ] = 255
    return mask


# -- post-processing ---------------------------------------------------------------------


def test_a_solid_mask_measures_as_plausible_and_usable() -> None:
    result = postprocess(_filled_box_mask(), BOX)
    assert result.plausible
    assert result.quality > 0.5
    assert result.area_px > 0
    assert not result.occluded


def test_speckle_outside_the_subject_is_discarded() -> None:
    """Only the largest component survives - a few stray pixels are not a second dog."""
    mask = _filled_box_mask()
    mask[5:8, 5:8] = 255
    result = postprocess(mask, BOX)
    assert result.plausible
    assert not result.fragmented


def test_a_second_large_component_reads_as_occlusion() -> None:
    """A fence or a person across the dog splits the mask; the packet must say so."""
    mask = _filled_box_mask(0.35)
    mask[70:220, 260:295] = 255
    result = postprocess(mask, BOX)
    assert result.fragmented
    assert result.occluded


def test_a_fragment_of_the_box_is_rejected_as_implausible() -> None:
    """SAM latching onto a collar rather than the dog must not pass as an outline."""
    mask = _blank_mask()
    mask[100:115, 150:170] = 255
    result = postprocess(mask, BOX)
    assert not result.plausible
    assert result.quality == 0.0


def test_a_mask_covering_the_whole_frame_is_rejected_as_leakage() -> None:
    mask = np.full((HEIGHT, WIDTH), 255, dtype=np.uint8)
    result = postprocess(mask, BOX)
    assert not result.plausible


def test_a_mask_running_off_the_frame_records_edge_contact() -> None:
    mask = _blank_mask()
    mask[60:300, 100:300] = 255
    result = postprocess(mask, Box(100, 60, 300, 300))
    assert result.edge_contact > 0.1


def test_interior_holes_are_filled() -> None:
    """A collar or a highlight punching through the dog is not a hole in the dog."""
    mask = _filled_box_mask()
    solid = int(np.count_nonzero(mask))
    mask[150:160, 190:210] = 0
    result = postprocess(mask, BOX)
    assert result.area_px == pytest.approx(solid, rel=0.02)


# -- derived images ----------------------------------------------------------------------


def test_the_crop_keeps_a_margin_around_the_dog() -> None:
    """Cropping tight to the box loses the silhouette context Part 6 classifies on."""
    image = Image.new("RGB", (WIDTH, HEIGHT), (10, 20, 30))
    crop, used = crops.tight_crop(image, BOX, 0.08)
    assert crop.width > BOX.width
    assert used.x1 < BOX.x1


def test_background_suppression_replaces_everything_outside_the_mask() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), (255, 0, 0))
    mask = _filled_box_mask()
    clean = crops.background_suppressed(image, mask, BOX, 0.08)
    pixels = np.asarray(clean)

    # The corner of the crop is outside the mask, so it must be the neutral fill.
    assert tuple(pixels[0, 0]) == pytest.approx(crops.BACKGROUND_FILL, abs=2)
    # The centre is inside it, so the photograph survives.
    assert pixels[pixels.shape[0] // 2, pixels.shape[1] // 2][0] > 200


def test_the_overlay_is_the_same_size_as_the_photo() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), (60, 60, 60))
    composed = crops.overlay(image, _filled_box_mask(), BOX, [])
    assert composed.size == (WIDTH, HEIGHT)


# -- the stage ---------------------------------------------------------------------------


class _StubSegmenter:
    def __init__(self, mask: np.ndarray) -> None:
        self._mask = mask

    def segment(self, image: Image.Image, box: Box) -> tuple[np.ndarray, float]:
        return self._mask > 0, 0.9


def _context_with_subject() -> PipelineContext:
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True)
    context.artifacts["analysis_image"] = Image.new("RGB", (WIDTH, HEIGHT), (90, 90, 90))
    context.artifacts["subject_box"] = BOX
    return context


def _run_segmentation(
    monkeypatch: pytest.MonkeyPatch, mask: np.ndarray, context: PipelineContext
) -> PipelineContext:
    from tests.test_detection import _FakeManager

    stage = segmentation_stage.SegmentationStage()
    # The module-level name, not the manager's method - see _FakeManager's docstring.
    monkeypatch.setattr(segmentation_stage, "model_manager", _FakeManager(_StubSegmenter(mask)))
    # The overlay is written to the session store, which these tests do not exercise.
    monkeypatch.setattr(stage, "_save_overlay", lambda *args, **kwargs: None)
    return stage.run(context)


def test_a_good_mask_populates_segmentation_and_subject_coverage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context = _run_segmentation(monkeypatch, _filled_box_mask(), _context_with_subject())

    assert context.packet.segmentation is not None
    assert context.packet.segmentation.mask_available
    assert context.packet.segmentation.mask_area_px
    assert context.packet.image_quality.subject_coverage is not None
    assert "dog_crop" in context.artifacts
    assert "dog_crop_clean" in context.artifacts


def test_an_unusable_mask_does_not_end_the_analysis(monkeypatch: pytest.MonkeyPatch) -> None:
    """Detection is not in doubt just because the outline failed - carry on without it."""
    mask = _blank_mask()
    mask[100:112, 150:165] = 255
    context = _run_segmentation(monkeypatch, mask, _context_with_subject())

    assert not context.aborted
    assert context.packet.segmentation is not None
    assert not context.packet.segmentation.mask_available
    assert "dog_crop" not in context.artifacts


def test_a_small_dog_in_a_large_frame_is_flagged(monkeypatch: pytest.MonkeyPatch) -> None:
    small_box = Box(10, 10, 60, 50)
    mask = _blank_mask()
    mask[15:45, 15:55] = 255

    context = _context_with_subject()
    context.artifacts["subject_box"] = small_box
    context = _run_segmentation(monkeypatch, mask, context)

    assert QualityIssue.SUBJECT_TOO_SMALL in context.packet.image_quality.issues


# -- subject quality ---------------------------------------------------------------------


def _sharp_crop() -> Image.Image:
    """A well-exposed, high-contrast pattern - sharp by any measure."""
    array = np.zeros((240, 240, 3), dtype=np.uint8)
    array[:, ::8] = 235
    array[::8, :] = 235
    array[array.sum(axis=2) == 0] = 40
    return Image.fromarray(array)


def test_subject_metrics_replace_the_frame_metrics() -> None:
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True, blur_score=3.0, degraded=True)
    context.artifacts["dog_crop"] = _sharp_crop()

    context = SubjectQualityStage().run(context)

    assert context.packet.image_quality.blur_score != 3.0
    assert "subject_quality" in context.artifacts


def test_a_small_crop_is_never_called_too_small_a_photo() -> None:
    """A 90 px crop means a distant dog, not a low-resolution camera.

    TOO_SMALL on the crop would be a false statement about the photograph, and it would
    reach the user as advice to re-shoot at a higher resolution, which would not help.
    """
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True)
    context.artifacts["dog_crop"] = _sharp_crop().resize((90, 90))

    context = SubjectQualityStage().run(context)

    assert QualityIssue.TOO_SMALL not in context.packet.image_quality.issues


def test_a_deferred_rejection_is_settled_on_the_dog_not_the_frame() -> None:
    """The dog measures fine, so the frame-level concern is answered and dropped."""
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True)
    context.artifacts["dog_crop"] = _sharp_crop()
    context.artifacts["pending_quality_reason"] = "This photo cannot be analysed."

    context = SubjectQualityStage().run(context)

    assert not context.aborted
    assert "pending_quality_reason" not in context.artifacts


def test_a_deferred_rejection_stands_when_the_dog_is_also_unusable() -> None:
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True)
    context.artifacts["dog_crop"] = Image.new("RGB", (240, 240), (4, 4, 4))
    context.artifacts["pending_quality_reason"] = "This photo cannot be analysed."

    context = SubjectQualityStage().run(context)

    assert context.aborted
    assert "The dog in this photo" in (context.abort_reason or "")


# -- the provisional rule itself ---------------------------------------------------------


def test_a_marginally_dark_photo_is_provisional_not_rejected() -> None:
    """The case that motivated the rule: a sharp dog against a dark room.

    Frame metrics are dominated by the background, so the photograph fails while the dog
    is perfectly analysable. Measured on fixture 000000082807.jpg - see
    docs/part3_measurements.md.
    """
    from PIL import ImageFilter

    from app.imaging.metrics import measure

    # Tuned to land on the real fixture's measurements: mean luminance 75, edge sharpness
    # 3.6 - a bright subject filling a third of an otherwise very dark frame.
    dark = np.full((400, 400, 3), 6, dtype=np.uint8)
    dark[80:340, 80:340] = 170
    image = Image.fromarray(dark).filter(ImageFilter.GaussianBlur(1.6))
    measured = measure(image)
    verdict = thresholds.assess(measured)

    assert measured.mean_luminance == pytest.approx(75, abs=6)
    assert not verdict.usable
    assert verdict.provisional


def test_a_photo_below_the_hard_floor_is_rejected_outright() -> None:
    """Nothing later can rescue a frame with no signal in it, so do not spend GPU time."""
    from app.imaging.metrics import measure

    black = Image.fromarray(np.full((400, 400, 3), 2, dtype=np.uint8))
    verdict = thresholds.assess(measure(black))

    assert not verdict.usable
    assert not verdict.provisional
