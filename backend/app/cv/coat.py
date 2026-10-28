"""Coat length and texture.

The roadmap is specific about the method, and the reason is worth restating because it is
counter-intuitive: **coat length is read from the silhouette boundary, not from interior
texture.** A long coat makes the outline ragged and soft - individual hairs break the
contour - while a smooth coat gives a crisp, near-continuous edge. Interior texture, by
contrast, is dominated by markings and by lighting: a black dog has almost no measurable
interior texture whatever its coat length, and a dappled short-coated dog has plenty.

Texture uses Local Binary Patterns over the interior, which *is* the right tool for
curly-versus-straight, but it is reported with lower confidence and returns ``UNKNOWN``
freely. Distinguishing wiry from double from silky in a single photograph is beyond what
this evidence supports, and inventing a label would put a fabricated attribute in front of
the LLM.

This module follows the project's sharpness convention: it measures the boundary against
the image's own sharpness, so that an out-of-focus photo of a short-coated dog is not
called long-coated. Without that normalisation blur and coat length are the same signal.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from app.schemas.evidence import CoatLength, CoatTexture

#: Boundary roughness thresholds, as a fraction of the image's own edge sharpness.
#:
#: PROVISIONAL. The metric is monotone in edge softness - that much is tested - but these
#: cut points are not yet calibrated against labelled photographs of real dogs, so the
#: short/medium/long *labels* are less trustworthy than the underlying number. Calibrate
#: with scripts/evaluate_part4.py once the coat-length fixtures are annotated, and record
#: the result in docs/part4_features.md.
_SHORT_MAX = 0.30
_MEDIUM_MAX = 0.55

#: Below this the subject is too small for boundary statistics to mean anything.
_MIN_BOUNDARY_PIXELS = 200


@dataclass(frozen=True)
class CoatResult:
    length: CoatLength
    texture: CoatTexture
    #: Raw boundary roughness, kept for the bake-off and the debug panel.
    boundary_roughness: float | None
    confidence: float


def analyse(image: Image.Image, mask: np.ndarray, mask_usable: bool = True) -> CoatResult:
    """Estimate coat length and texture from the dog's outline and interior."""
    from app.cv.masks import as_bool

    mask = as_bool(mask)
    if not mask_usable or not mask.any():
        # A poor outline makes boundary roughness meaningless - the raggedness would be
        # the segmenter's error, not the dog's coat.
        return CoatResult(CoatLength.UNKNOWN, CoatTexture.UNKNOWN, None, 0.0)

    import cv2

    grey = np.asarray(image.convert("L"), dtype=np.float32) / 255.0
    if grey.shape != mask.shape:
        raise ValueError("mask shape does not match image shape")

    band = _boundary_band(mask, cv2)
    if np.count_nonzero(band) < _MIN_BOUNDARY_PIXELS:
        return CoatResult(CoatLength.UNKNOWN, CoatTexture.UNKNOWN, None, 0.0)

    roughness = _boundary_roughness(grey, band, mask, cv2)
    if roughness is None:
        return CoatResult(CoatLength.UNKNOWN, CoatTexture.UNKNOWN, None, 0.0)

    length = _length_from_roughness(roughness)
    texture, texture_confidence = _texture(grey, mask)

    # Confidence tracks how much boundary there was to measure. A dog filling the frame
    # gives thousands of boundary pixels; a distant one gives a few hundred and a much
    # noisier estimate.
    coverage = float(np.count_nonzero(band))
    confidence = float(np.clip(coverage / 4000.0, 0.0, 1.0))
    return CoatResult(
        length=length,
        texture=texture if confidence > 0.4 else CoatTexture.UNKNOWN,
        boundary_roughness=round(roughness, 4),
        confidence=round(min(confidence, texture_confidence + 0.4), 3),
    )


def _boundary_band(mask: np.ndarray, cv2: object) -> np.ndarray:
    """A few pixels either side of the outline - where coat hairs actually live."""
    solid = mask.astype(np.uint8)
    kernel = np.ones((3, 3), np.uint8)
    dilated = cv2.dilate(solid, kernel, iterations=2)  # type: ignore[attr-defined]
    eroded = cv2.erode(solid, kernel, iterations=2)  # type: ignore[attr-defined]
    return (dilated - eroded).astype(bool)


def _boundary_roughness(
    grey: np.ndarray, band: np.ndarray, mask: np.ndarray, cv2: object
) -> float | None:
    """Gradient energy along the outline, normalised by the image's own sharpness.

    The normaliser is the 99th-percentile gradient magnitude over the dog, which is this
    project's ``edge_sharpness`` convention from Part 2. Dividing by it means the result
    answers "is this edge soft *for this photograph*" rather than "is this photograph
    sharp", which is the distinction that separates a long coat from a blurry picture.
    """
    gx = cv2.Sobel(grey, cv2.CV_32F, 1, 0, ksize=3)  # type: ignore[attr-defined]
    gy = cv2.Sobel(grey, cv2.CV_32F, 0, 1, ksize=3)  # type: ignore[attr-defined]
    magnitude = np.sqrt(gx * gx + gy * gy)

    interior = mask & ~band
    if np.count_nonzero(interior) < 100:
        return None

    reference = float(np.percentile(magnitude[mask], 99))
    if reference < 1e-6:
        return None

    # A crisp silhouette concentrates its gradient in a thin, strong line; a coated one
    # smears it across the band. The ratio of mean band gradient to the peak captures that
    # spreading without depending on absolute contrast.
    band_mean = float(np.mean(magnitude[band]))
    return float(np.clip(band_mean / reference, 0.0, 4.0))


def _length_from_roughness(roughness: float) -> CoatLength:
    """Map normalised boundary roughness to the coat-length vocabulary.

    ``HAIRLESS`` is never claimed. Separating a truly hairless breed from a very short
    smooth coat needs skin texture this measurement does not see, and a wrong hairless
    label would be a striking error in front of the user.
    """
    if roughness < _SHORT_MAX:
        return CoatLength.SHORT
    if roughness < _MEDIUM_MAX:
        return CoatLength.MEDIUM
    return CoatLength.LONG


def _texture(grey: np.ndarray, mask: np.ndarray) -> tuple[CoatTexture, float]:
    """Local Binary Patterns over the coat interior.

    LBP is rotation-invariant and contrast-invariant, which is what makes it usable across
    lighting. It still cannot separate the full vocabulary, so only the two distinctions
    the statistic genuinely supports are made - a repeating, high-uniformity micro-pattern
    reads as curly or wavy, a flat one as smooth - and everything else is ``UNKNOWN``.
    """
    from skimage.feature import local_binary_pattern

    interior = np.argwhere(mask)
    if interior.shape[0] < 1000:
        return CoatTexture.UNKNOWN, 0.0

    r0, r1 = interior[:, 0].min(), interior[:, 0].max()
    c0, c1 = interior[:, 1].min(), interior[:, 1].max()
    patch = grey[r0 : r1 + 1, c0 : c1 + 1]
    patch_mask = mask[r0 : r1 + 1, c0 : c1 + 1]
    if patch.size < 1000:
        return CoatTexture.UNKNOWN, 0.0

    radius = 3
    points = 8 * radius
    # skimage warns that LBP on floating-point input gives unexpected results where
    # adjacent pixels differ by tiny amounts - the comparison is exact, so float noise
    # becomes texture. Quantising to 8-bit first is what the warning asks for.
    quantised = (np.clip(patch, 0.0, 1.0) * 255.0).astype(np.uint8)
    lbp = local_binary_pattern(quantised, points, radius, method="uniform")
    values = lbp[patch_mask]
    if values.size < 500:
        return CoatTexture.UNKNOWN, 0.0

    histogram, _ = np.histogram(values, bins=points + 2, range=(0, points + 2), density=True)
    # The last uniform bin collects flat, edgeless neighbourhoods; a high share of it means
    # a visually smooth coat. Energy spread across the rotational bins means a repeating
    # directional micro-structure, which is what curl and wave look like to LBP.
    flat_share = float(histogram[-1] + histogram[0])
    entropy = float(-np.sum(histogram[histogram > 0] * np.log2(histogram[histogram > 0])))

    if flat_share > 0.45:
        return CoatTexture.SMOOTH, 0.6
    if entropy > 3.6:
        return CoatTexture.CURLY, 0.45
    if entropy > 3.2:
        return CoatTexture.WAVY, 0.4
    return CoatTexture.UNKNOWN, 0.2


__all__ = ["CoatResult", "analyse"]
