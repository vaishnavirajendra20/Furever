"""No-reference image quality metrics.

"No-reference" means judging a photo without a clean original to compare against, which is
all we ever have. Every metric here is a heuristic; none is a ground truth. They are chosen
for being cheap, well understood, and interpretable - when the system tells a user their
photo is too blurry, the number behind that claim should be one a developer can reason
about.

All metrics run on the **analysis copy** (1024 px long edge, RGB). Fixing the input size
matters: Laplacian variance scales with resolution, so measuring a 12 MP photo and a 0.5 MP
photo on the same threshold would be meaningless.

Thresholds live in ``thresholds.py``, deliberately separate, because they are calibrated
data rather than logic.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class QualityMetrics:
    """Raw measurements. Interpretation happens in ``thresholds.py``."""

    width: int
    height: int
    short_edge: int

    blur_laplacian: float
    """Variance of the Laplacian. Higher is sharper. Typical range 20 (very blurry) to
    2000+ (sharp, textured)."""

    blur_tenengrad: float
    """Mean squared Sobel gradient magnitude. A second opinion on sharpness, less sensitive
    to isolated noise spikes than the Laplacian."""

    blur_normalised: float
    """Laplacian variance divided by contrast squared. A texture-density measure - retained
    as a secondary signal. See ``_normalise_blur``."""

    tenengrad_normalised: float
    """Tenengrad divided by contrast squared. Same reasoning."""

    edge_sharpness: float
    """**The primary sharpness measure.** 99th-percentile gradient magnitude, normalised by
    contrast. See ``_edge_sharpness`` for why the mean-based measures are not enough."""

    mean_luminance: float
    """0-255."""

    shadow_clipping: float
    """Fraction of pixels crushed to near-black."""

    highlight_clipping: float
    """Fraction of pixels blown to near-white."""

    contrast: float
    """Standard deviation of luminance. Low means flat, foggy or hazy."""

    noise_sigma: float
    """Estimated Gaussian noise standard deviation, via Immerkaer's method."""

    colour_cast: float
    """Distance of the mean chroma from neutral in CIELAB. High means a strong colour
    tint, which corrupts coat-colour extraction in Part 4."""

    saturation: float
    """Mean HSV saturation, 0-255. Near zero means the photo is effectively greyscale."""


def _to_arrays(image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """Return (BGR uint8, greyscale uint8). OpenCV expects BGR."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return bgr, grey


def _blur_laplacian(grey: np.ndarray) -> float:
    """Variance of the Laplacian - the standard cheap focus measure.

    A sharp image has strong second derivatives at edges, so their variance is high. Note
    the known weakness, documented in the roadmap: a smooth-coated black dog against a
    plain background legitimately scores low. This is why the verdict never rests on this
    metric alone, and why Part 3 re-measures on the dog rather than the whole frame.
    """
    return float(cv2.Laplacian(grey, cv2.CV_64F).var())


def _blur_tenengrad(grey: np.ndarray) -> float:
    """Mean squared Sobel gradient magnitude.

    Cross-checks the Laplacian. Because it uses first derivatives over a 3x3 window it is
    less excited by single noisy pixels, so a noisy-but-blurry photo that fools the
    Laplacian into looking sharp tends not to fool this.
    """
    gx = cv2.Sobel(grey, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(grey, cv2.CV_64F, 0, 1, ksize=3)
    return float(np.mean(gx**2 + gy**2))


def _normalise_blur(raw: float, contrast: float) -> float:
    """Divide a gradient-energy measure by contrast squared.

    Both the Laplacian and Tenengrad are derivative operators, so their output scales with
    the amplitude of the intensity variation they are differentiating. A sharp but flat
    photo - haze, fog, heavy overcast - produces small derivatives and is misread as
    blurred. The calibration run for Part 2 caught exactly this: a sharp fixture at
    contrast 7 scored a Laplacian variance of 72 and was rejected as out of focus, while a
    genuinely hopeless defocus at contrast 33 scored 3.

    Dividing by contrast squared (derivatives scale linearly with amplitude, variance with
    its square) makes the measure a statement about *structure* rather than about
    structure-times-amplitude. On the fixture set the two cases above separate as 1.47 and
    0.003 - which is the distinction the threshold needs to make.

    The floor on contrast avoids dividing by ~0 for a genuinely uniform image; such images
    are rejected by the contrast threshold anyway.
    """
    return raw / max(contrast, 3.0) ** 2


def _edge_sharpness(grey: np.ndarray, contrast: float) -> float:
    """How sharp are the sharpest edges present, regardless of how much texture there is.

    This is the metric the reject threshold uses, and it exists because the mean-based
    measures answer the wrong question. ``Laplacian.var()`` and Tenengrad both average over
    the whole frame, so they really measure *texture density*. An image with large flat
    regions and a few hard edges - a smooth-coated dog against a plain wall, say - is
    perfectly in focus but has low average gradient energy, and gets called blurred.

    That is not hypothetical: driving the finished UI with a flat-shaded test image had it
    rejected as "out of focus" while every fixture passed, because every generated fixture
    carried heavy fine grain. The fixture set simply had no sharp-but-low-texture case in it.

    Taking a high percentile instead asks "does this image contain any genuinely sharp
    edge?", which survives flat backgrounds. Measured separation on the fixture set plus
    flat-texture cases: usable images score 4.13 and above, genuinely blurred ones 3.70 and
    below. The mean-based measures put the flat-but-sharp case at 0.057 against a reject
    threshold of 0.12 - deep in the wrong bucket.

    Normalised by contrast (not its square) because this is a first-derivative magnitude,
    so it scales linearly with amplitude.
    """
    gx = cv2.Sobel(grey, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(grey, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = np.sqrt(gx**2 + gy**2)
    return float(np.percentile(magnitude, 99)) / max(contrast, 3.0)


def _exposure(grey: np.ndarray) -> tuple[float, float, float, float]:
    """Return (mean luminance, shadow clipping, highlight clipping, contrast).

    Clipping is measured as the share of pixels in the extreme bins. Clipped pixels carry
    no recoverable detail, so a large fraction means real information is gone rather than
    merely dim.
    """
    total = grey.size
    shadow = float(np.count_nonzero(grey <= 8) / total)
    highlight = float(np.count_nonzero(grey >= 247) / total)
    return float(grey.mean()), shadow, highlight, float(grey.std())


def _noise_sigma(grey: np.ndarray) -> float:
    """Estimate Gaussian noise via Immerkaer's method.

    Convolving with this kernel annihilates locally linear intensity (real image
    structure) while responding strongly to independent per-pixel noise. Scaling the mean
    absolute response gives a usable sigma estimate from a single image.

    Reference: J. Immerkaer, "Fast Noise Variance Estimation" (1996).
    """
    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], dtype=np.float64)
    response = cv2.filter2D(grey.astype(np.float64), -1, kernel)
    height, width = grey.shape
    return float(
        np.sum(np.abs(response))
        * np.sqrt(0.5 * np.pi)
        / (6.0 * max(1, (width - 2)) * max(1, (height - 2)))
    )


def _colour(bgr: np.ndarray) -> tuple[float, float]:
    """Return (colour cast, mean saturation).

    Cast is the distance of the mean (a, b) chroma from neutral in CIELAB. A well-balanced
    photo of a mixed scene averages close to grey; a strong tungsten or sunset cast pushes
    the mean away, and that shift will be misread as coat colour in Part 4 unless flagged.
    """
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    # OpenCV stores a and b offset by 128 in uint8.
    mean_a = float(lab[:, :, 1].mean()) - 128.0
    mean_b = float(lab[:, :, 2].mean()) - 128.0
    cast = float(np.hypot(mean_a, mean_b))

    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    saturation = float(hsv[:, :, 1].mean())
    return cast, saturation


def measure(image: Image.Image) -> QualityMetrics:
    """Compute every quality metric for an analysis-sized image."""
    bgr, grey = _to_arrays(image)
    width, height = image.size

    mean_luminance, shadow, highlight, contrast = _exposure(grey)
    cast, saturation = _colour(bgr)

    laplacian = _blur_laplacian(grey)
    tenengrad = _blur_tenengrad(grey)

    return QualityMetrics(
        width=width,
        height=height,
        short_edge=min(width, height),
        blur_laplacian=laplacian,
        blur_tenengrad=tenengrad,
        blur_normalised=_normalise_blur(laplacian, contrast),
        tenengrad_normalised=_normalise_blur(tenengrad, contrast),
        edge_sharpness=_edge_sharpness(grey, contrast),
        mean_luminance=mean_luminance,
        shadow_clipping=shadow,
        highlight_clipping=highlight,
        contrast=contrast,
        noise_sigma=_noise_sigma(grey),
        colour_cast=cast,
        saturation=saturation,
    )


__all__ = ["QualityMetrics", "measure"]
