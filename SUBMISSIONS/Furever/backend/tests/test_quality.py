"""Quality metric and threshold tests.

The important test here is ``test_no_usable_photo_is_rejected``: it runs the whole labelled
fixture set through the real thresholds and fails if any usable photo is turned away. That
is the expensive error - a rejected user simply leaves, whereas a warned user still gets a
result - so it is asserted rather than merely reported.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image, ImageEnhance, ImageFilter

from app.imaging.metrics import measure
from app.imaging.normalize import ANALYSIS_LONG_EDGE
from app.imaging.thresholds import assess, describe
from app.schemas.evidence import Exposure, QualityIssue

FIXTURES = Path(__file__).parent / "fixtures" / "generated"
MANIFEST = FIXTURES / "manifest.json"


def _analysis_copy(path: Path) -> Image.Image:
    with Image.open(path) as img:
        image = img.convert("RGB")
    image.thumbnail((ANALYSIS_LONG_EDGE, ANALYSIS_LONG_EDGE), Image.Resampling.LANCZOS)
    return image


def _cases() -> list[tuple[str, bool, str]]:
    if not MANIFEST.exists():
        return []
    return [
        (str(e["file"]), bool(e["expected_usable"]), str(e["category"]))
        for e in json.loads(MANIFEST.read_text(encoding="utf-8"))
    ]


CASES = _cases()

pytestmark = pytest.mark.skipif(
    not CASES, reason="fixtures not generated - run scripts/generate_fixtures.py"
)


# -- metric behaviour --------------------------------------------------------------------


def test_tenengrad_decreases_monotonically_with_blur() -> None:
    """Sanity check on the metric itself, independent of any threshold."""
    base = _analysis_copy(FIXTURES / "good_00.png")
    scores = [
        measure(base.filter(ImageFilter.GaussianBlur(r))).tenengrad_normalised
        for r in (0, 1, 3, 6)
    ]
    assert scores == sorted(scores, reverse=True), scores


def test_laplacian_collapses_then_floors() -> None:
    """The normalised Laplacian falls sharply, then flattens into a noise floor.

    Measured on the fixture: 1.59 -> 0.030 -> 0.0044 -> 0.0050. The final tick upward is
    real rather than a defect: once the image is thoroughly blurred the Laplacian is
    measuring sensor noise, while contrast keeps falling, so the ratio stops being
    meaningful. This is precisely why rejection requires *both* blur metrics to agree -
    Tenengrad stays monotonic where this one bottoms out.
    """
    base = _analysis_copy(FIXTURES / "good_00.png")
    sharp = measure(base).blur_normalised
    slight = measure(base.filter(ImageFilter.GaussianBlur(1))).blur_normalised
    heavy = measure(base.filter(ImageFilter.GaussianBlur(6))).blur_normalised

    assert sharp > slight > heavy
    assert sharp > heavy * 100


def test_contrast_normalisation_separates_flat_from_blurred() -> None:
    """The bug the first calibration run exposed.

    A sharp but low-contrast image and a genuinely defocused one both have small raw
    gradients. Only the normalised metric tells them apart, and getting this wrong meant
    rejecting a usable photo as out of focus.
    """
    base = _analysis_copy(FIXTURES / "good_00.png")
    flat = ImageEnhance.Contrast(base).enhance(0.2)
    blurred = base.filter(ImageFilter.GaussianBlur(6))

    flat_metrics = measure(flat)
    blur_metrics = measure(blurred)

    # Raw Laplacian variance puts both in the same low range, which is what caused the
    # original misclassification.
    assert flat_metrics.blur_laplacian < 500
    assert blur_metrics.blur_laplacian < 500

    # Normalised by contrast, the flat image is unambiguously the sharper of the two.
    assert flat_metrics.blur_normalised > blur_metrics.blur_normalised * 10


def test_flat_but_sharp_image_is_not_called_blurry() -> None:
    """Regression test for a false reject found by driving the real UI.

    Mean-based sharpness measures (Laplacian variance, Tenengrad) average over the whole
    frame, so they really measure *texture density*. An image with large flat regions and
    hard edges - a smooth-coated dog against a plain wall - is perfectly in focus but has
    low average gradient energy.

    Every generated fixture carried heavy fine grain, so the whole calibration set scored
    high and this case simply was not represented. The finished UI rejected a flat-shaded
    test image as "out of focus" while all 40 fixtures passed.

    The fix was to reject on the 99th-percentile gradient magnitude instead - "is there any
    genuinely sharp edge here" rather than "how much texture is there".
    """
    verdict = assess(measure(_analysis_copy(FIXTURES / "texture_flat_sharp.png")))
    assert verdict.usable, f"a sharp flat-shaded image was rejected: {verdict.reasons}"
    # Nor should it be *warned about* as blurry. Telling a user their sharp photo is out of
    # focus is a false statement, even when it does not block the analysis.
    assert QualityIssue.BLURRY not in verdict.issues


def test_flat_and_blurred_is_still_rejected() -> None:
    """The fix must not simply accept everything - a blurred flat image is still unusable."""
    verdict = assess(measure(_analysis_copy(FIXTURES / "texture_flat_blurred.png")))
    assert not verdict.usable
    assert QualityIssue.BLURRY in verdict.issues


def test_edge_sharpness_survives_flat_backgrounds() -> None:
    """The metric itself, independent of thresholds.

    A flat-shaded sharp image and a grainy sharp image should score comparably on
    edge_sharpness, even though their texture density differs by orders of magnitude.
    """
    flat = measure(_analysis_copy(FIXTURES / "texture_flat_sharp.png"))
    grainy = measure(_analysis_copy(FIXTURES / "good_00.png"))

    # Texture density differs enormously...
    assert grainy.blur_normalised > flat.blur_normalised * 10
    # ...but both clearly contain sharp edges.
    assert flat.edge_sharpness > 4.0
    assert grainy.edge_sharpness > 4.0


def test_darkening_lowers_mean_luminance() -> None:
    base = _analysis_copy(FIXTURES / "good_00.png")
    bright = measure(base).mean_luminance
    dark = measure(ImageEnhance.Brightness(base).enhance(0.2)).mean_luminance
    assert dark < bright


def test_greyscale_has_near_zero_saturation() -> None:
    grey = _analysis_copy(FIXTURES / "greyscale.png")
    assert measure(grey).saturation < 5.0


# -- the labelled set --------------------------------------------------------------------


@pytest.mark.parametrize(("name", "expected_usable", "category"), CASES)
def test_no_usable_photo_is_rejected(name: str, expected_usable: bool, category: str) -> None:
    """Zero false rejects across the fixture set.

    False *accepts* are tolerated - a poor photo analysed anyway yields a low-confidence
    result carrying a visible warning. A false reject yields nothing at all.
    """
    verdict = assess(measure(_analysis_copy(FIXTURES / name)))
    if expected_usable:
        assert verdict.usable, f"{name} ({category}) is usable but was rejected: {verdict.reasons}"


def test_clearly_unusable_photos_are_caught() -> None:
    """Not every negative must be caught, but the hopeless ones must be."""
    hopeless = ["blur_defocus_r9.png", "exposure_near_black.png", "size_thumbnail.png"]
    for name in hopeless:
        verdict = assess(measure(_analysis_copy(FIXTURES / name)))
        assert not verdict.usable, f"{name} should have been rejected"


@pytest.mark.parametrize(("name", "expected_usable", "category"), CASES)
def test_every_fixture_produces_a_verdict_without_crashing(
    name: str, expected_usable: bool, category: str
) -> None:
    verdict = assess(measure(_analysis_copy(FIXTURES / name)))
    assert isinstance(verdict.usable, bool)


@pytest.mark.parametrize(("name", "expected_usable", "category"), CASES)
def test_rejections_always_carry_a_reason_and_guidance(
    name: str, expected_usable: bool, category: str
) -> None:
    """A refusal with no explanation is useless to the user."""
    verdict = assess(measure(_analysis_copy(FIXTURES / name)))
    if not verdict.usable:
        assert verdict.reasons, f"{name} was rejected with no reason"
        assert verdict.guidance, f"{name} was rejected with no guidance"
        assert verdict.issues


@pytest.mark.parametrize(
    "name", [c[0] for c in CASES if c[2] == "good"] or ["good_00.png"]
)
def test_good_photos_are_not_warned_about(name: str) -> None:
    """A warning that fires on every photo is worse than no warning at all.

    Regression test. The first threshold pass put the Tenengrad degrade limit at 6.0, which
    sits *inside* the range sharp photos occupy (4.6-12.2), so every well-exposed photo came
    back saying it might be blurry. Pass/fail accuracy was 92.5% and hid it completely,
    because the photo was still accepted - the damage was to the credibility of the warning.
    """
    verdict = assess(measure(_analysis_copy(FIXTURES / name)))
    assert verdict.usable
    assert not verdict.degraded, f"{name} is a good photo but was warned: {verdict.issues}"
    assert not verdict.issues


def test_degraded_photos_carry_a_reason_too() -> None:
    verdict = assess(measure(_analysis_copy(FIXTURES / "blur_defocus_r2.png")))
    assert verdict.usable
    assert verdict.degraded
    assert verdict.reasons


# -- specific categories -----------------------------------------------------------------


def test_dark_photo_is_flagged_underexposed() -> None:
    verdict = assess(measure(_analysis_copy(FIXTURES / "exposure_near_black.png")))
    assert not verdict.usable
    assert QualityIssue.UNDEREXPOSED in verdict.issues
    assert verdict.exposure is Exposure.UNDEREXPOSED


def test_dark_photo_leads_with_exposure_not_blur() -> None:
    """Regression test: the guidance must address the cause, not a symptom.

    A near-black photo trips the blur check too - there is no light, so there are no
    gradients to measure. Leading with "out of focus - tap to focus before taking the
    photo" sends the user to fix entirely the wrong thing, and the photo comes back just
    as dark. Exposure outranks the symptoms it produces.
    """
    verdict = assess(measure(_analysis_copy(FIXTURES / "exposure_near_black.png")))
    assert verdict.issues[0] is QualityIssue.UNDEREXPOSED
    assert verdict.reasons[0] == "too dark"
    assert verdict.guidance is not None
    assert "brighter light" in verdict.guidance
    assert "focus" not in verdict.guidance


def test_at_most_two_reasons_are_reported() -> None:
    """Nobody reads a list of five problems."""
    for name, _usable, _category in CASES:
        verdict = assess(measure(_analysis_copy(FIXTURES / name)))
        assert len(verdict.reasons) <= 2, f"{name} reported {verdict.reasons}"


def test_blown_photo_is_flagged_overexposed() -> None:
    verdict = assess(measure(_analysis_copy(FIXTURES / "exposure_blown.png")))
    assert QualityIssue.OVEREXPOSED in verdict.issues
    assert verdict.exposure is Exposure.OVEREXPOSED


def test_noise_alone_never_rejects() -> None:
    """Grain leaves shape and proportion intact - a caveat, not a refusal."""
    verdict = assess(measure(_analysis_copy(FIXTURES / "noise_s48.png")))
    assert verdict.usable


def test_colour_cast_alone_never_rejects() -> None:
    """A cast damages coat-colour extraction in Part 4, nothing more."""
    verdict = assess(measure(_analysis_copy(FIXTURES / "cast_tungsten.png")))
    assert verdict.usable


def test_greyscale_is_not_reported_as_having_a_colour_cast() -> None:
    verdict = assess(measure(_analysis_copy(FIXTURES / "greyscale.png")))
    assert QualityIssue.COLOUR_CAST not in verdict.issues


# -- user-facing text --------------------------------------------------------------------


def test_describe_reads_as_a_sentence() -> None:
    good = describe(assess(measure(_analysis_copy(FIXTURES / "good_00.png"))))
    assert good.endswith(".")

    bad = describe(assess(measure(_analysis_copy(FIXTURES / "exposure_near_black.png"))))
    assert "cannot be analysed" in bad
    assert bad.endswith(".")


def test_degraded_text_says_it_still_works() -> None:
    text = describe(assess(measure(_analysis_copy(FIXTURES / "blur_defocus_r2.png"))))
    assert "can be analysed" in text
