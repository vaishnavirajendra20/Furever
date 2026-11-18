"""Coat colour: CIELAB clustering mapped to a controlled vocabulary.

Three decisions shape this module.

**CIELAB, not RGB.** Euclidean distance in Lab approximates perceptual difference, so
k-means clusters there split colours the way a person would. In RGB it splits by
brightness and calls a shadowed fawn flank a separate colour from the lit one.

**Grey-world white balance first.** Indoor tungsten and late sun shift a whole coat
warm; without normalisation a white dog under tungsten clusters as cream and the
vocabulary lies. Grey-world assumes the average of a scene is neutral, which is wrong for
a close crop of a single-coloured dog - so the estimate is taken from the *whole frame*
and applied to the masked pixels, and its strength is capped.

**The vocabulary is closed, and ``unknown`` is allowed.** Cluster centres are matched to
named reference colours in Lab; a centre too far from every reference is reported as
unknown rather than forced to the nearest name. Forcing produces confident nonsense on
exactly the dogs that are hardest - and the roadmap's rule is that a missing value beats a
wrong one.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from app.schemas.evidence import ColourRegion

#: The controlled vocabulary, as CIELAB reference points.
#:
#: These are authored for this project from sampled coat pixels, not copied from any breed
#: standard - see the licensing note in CLAUDE.md. They describe *coat* colours as
#: photographed, which is why "white" sits below L=100 and "black" above L=0: a real coat
#: in a real photograph never reaches either extreme.
COLOUR_VOCABULARY: dict[str, tuple[float, float, float]] = {
    "black": (18.0, 0.5, -0.5),
    "white": (92.0, -0.5, 1.5),
    "cream": (86.0, 2.0, 14.0),
    "fawn": (66.0, 8.0, 26.0),
    "red": (48.0, 26.0, 34.0),
    "gold": (72.0, 10.0, 40.0),
    "tan": (58.0, 14.0, 28.0),
    "chocolate": (32.0, 14.0, 18.0),
    "liver": (38.0, 18.0, 22.0),
    "grey": (58.0, 0.0, 0.5),
    "blue": (46.0, -1.0, -4.0),
    "silver": (75.0, -0.5, 1.0),
    "sable": (42.0, 10.0, 22.0),
    "brindle_base": (36.0, 12.0, 20.0),
}

#: Maximum Lab distance from a reference before a cluster is called ``unknown``.
#: Roughly the point at which two names become equally defensible.
_MAX_VOCABULARY_DISTANCE = 26.0

#: How far grey-world correction may push a channel. Beyond this the estimate is being
#: driven by a strongly coloured background rather than by the illuminant.
_MAX_WB_GAIN = 1.35

#: A pixel this unsaturated is plausibly a neutral surface lit by the scene's illuminant,
#: so it carries information about the light rather than about an object's own colour.
_NEUTRAL_SATURATION = 0.12

#: Reported shift when no neutral reference exists. Large on purpose: it is the signal
#: that the colour naming had to proceed without a white-balance estimate.
_NO_REFERENCE_SHIFT = 0.2


@dataclass
class ColourResult:
    regions: list[ColourRegion] = field(default_factory=list)
    #: How much to trust the naming: driven by pixel count, cluster separation and how
    #: far the white-balance estimate had to move.
    confidence: float = 0.0
    #: Per-cluster pixel labels over the masked pixels, for the pattern classifier.
    labels: np.ndarray | None = None
    #: Lab values of the masked pixels, in the same order as ``labels``.
    lab_pixels: np.ndarray | None = None
    #: Pixel coordinates (row, col) of each masked pixel, for spatial pattern analysis.
    coords: np.ndarray | None = None


def extract(
    image: Image.Image,
    mask: np.ndarray,
    clusters: int = 4,
    min_coverage: float = 0.06,
    seed: int = 42,
) -> ColourResult:
    """Cluster the dog's pixels and name the clusters.

    ``image`` is the full analysis image and ``mask`` a boolean array the same size. The
    white-balance estimate deliberately uses the whole image while only masked pixels are
    clustered.
    """
    from skimage.color import rgb2lab
    from sklearn.cluster import KMeans

    from app.cv.masks import as_bool

    mask = as_bool(mask)
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    if rgb.shape[:2] != mask.shape:
        raise ValueError("mask shape does not match image shape")

    balanced, wb_shift = _grey_world(rgb)
    lab = rgb2lab(balanced)

    coords = np.argwhere(mask)
    if coords.shape[0] < 64:
        # Too few pixels to cluster meaningfully. Silence beats a colour named from a
        # handful of pixels.
        return ColourResult(regions=[], confidence=0.0)

    pixels = lab[mask]
    k = int(min(clusters, max(1, coords.shape[0] // 32)))

    kmeans = KMeans(n_clusters=k, n_init=4, random_state=seed).fit(pixels)
    labels = kmeans.labels_
    centres = kmeans.cluster_centers_

    regions, labels = _merge_by_name(labels, centres, k, min_coverage)
    confidence = _confidence(centres, labels, wb_shift, coords.shape[0])
    return ColourResult(
        regions=regions,
        confidence=confidence,
        labels=labels,
        lab_pixels=pixels,
        coords=coords,
    )


def _merge_by_name(
    labels: np.ndarray, centres: np.ndarray, k: int, min_coverage: float
) -> tuple[list[ColourRegion], np.ndarray]:
    """Collapse clusters that map to the same vocabulary term into one region.

    k-means splits a single-coloured coat into several clusters by *shade* - lit flank,
    shadowed flank, deepest shadow - and all of them then name to "black". Reporting three
    black regions is wrong twice over: the packet reads as though the dog has three
    colours, and ``pattern`` sees the labels alternating along the body and calls a solid
    black dog brindle. That was observed on a real fixture, not hypothesised.

    Merging by name is the right level to fix it: two clusters the vocabulary cannot tell
    apart are, as far as everything downstream is concerned, the same colour.

    Returns the merged regions and a relabelled pixel array whose ids index into them, so
    the pattern classifier reasons over merged colours rather than shades.
    """
    total = float(labels.size)

    groups: dict[str, list[int]] = {}
    for index in range(k):
        name, _ = _nearest_name(centres[index])
        groups.setdefault(name, []).append(index)

    merged: list[tuple[str, float, np.ndarray]] = []
    for name, members in groups.items():
        pixel_count = sum(int(np.count_nonzero(labels == m)) for m in members)
        coverage = pixel_count / total
        if coverage < min_coverage:
            continue
        # Coverage-weighted centroid: the merged colour should sit where most of its
        # pixels actually are, not midway between a highlight and a deep shadow.
        weights = np.array([float(np.count_nonzero(labels == m)) for m in members])
        centroid = np.average(centres[members], axis=0, weights=weights)
        merged.append((name, coverage, centroid))

    merged.sort(key=lambda item: item[1], reverse=True)

    # Relabel pixels to the merged group they belong to. Anything that fell below
    # min_coverage keeps a distinct id so it is never silently folded into a real colour.
    remap = np.full(k, -1, dtype=int)
    for new_index, (name, _, _) in enumerate(merged):
        for member in groups[name]:
            remap[member] = new_index
    relabelled = remap[labels]

    regions = [
        ColourRegion(
            name=name,
            coverage=round(coverage, 4),
            lab=[round(float(v), 2) for v in centroid],
        )
        for name, coverage, centroid in merged
    ]
    return regions, relabelled


def _grey_world(rgb: np.ndarray) -> tuple[np.ndarray, float]:
    """Normalise the illuminant, and report how far it had to move.

    Plain grey-world averages every pixel, which fails badly on the photographs this
    application actually receives: a dog on vivid grass makes the frame average green, and
    "correcting" that pushes a white dog magenta. The illuminant is therefore estimated
    from *low-saturation pixels only* - a strongly coloured pixel is evidence about the
    grass, not about the light falling on it.

    The returned shift is used to discount colour confidence: a photograph that needed a
    large correction is one where the true coat colour is genuinely less certain.
    """
    flat = rgb.reshape(-1, 3)

    # Saturation as max-minus-min per pixel. Cheap, and enough to separate "roughly grey"
    # from "vividly coloured" without converting the whole frame to HSV.
    #
    # The cut is absolute rather than a percentile. A percentile always admits some
    # fraction of the frame, so a photo that is three-quarters vivid grass would still be
    # judged mostly by the grass - which is the exact failure this is here to prevent.
    saturation = flat.max(axis=1) - flat.min(axis=1)
    neutral = flat[saturation <= _NEUTRAL_SATURATION]
    if neutral.shape[0] < flat.shape[0] * 0.02:
        # No neutral surface anywhere in the frame, so there is nothing to estimate the
        # illuminant from. Correcting anyway would invent a cast. Leave the pixels alone
        # and report a large shift, which drops colour confidence downstream.
        return rgb, _NO_REFERENCE_SHIFT

    means = neutral.mean(axis=0)
    if np.any(means < 1e-5):
        return rgb, 0.0

    grey = float(means.mean())
    gains = np.clip(grey / means, 1.0 / _MAX_WB_GAIN, _MAX_WB_GAIN)
    corrected = np.clip(rgb * gains, 0.0, 1.0)
    shift = float(np.abs(np.log(gains)).mean())
    return corrected, shift


def _nearest_name(centre: np.ndarray) -> tuple[str, float]:
    """Match a Lab centre to the vocabulary, or return ``unknown``.

    Lightness is weighted below chroma. Two photographs of the same fawn dog differ mostly
    in L - exposure and shade - while a and b carry the hue that actually names the coat.
    """
    best_name = "unknown"
    best_distance = float("inf")
    for name, reference in COLOUR_VOCABULARY.items():
        dl = (centre[0] - reference[0]) * 0.6
        da = centre[1] - reference[1]
        db = centre[2] - reference[2]
        distance = float(np.sqrt(dl * dl + da * da + db * db))
        if distance < best_distance:
            best_distance = distance
            best_name = name

    if best_distance > _MAX_VOCABULARY_DISTANCE:
        return "unknown", best_distance
    return best_name, best_distance


def _confidence(
    centres: np.ndarray, labels: np.ndarray, wb_shift: float, pixel_count: int
) -> float:
    """Trust in the colour naming.

    Three things reduce it: clusters that sit on top of each other (the split is arbitrary),
    a small subject (few pixels, noisy centres), and a large white-balance correction (the
    illuminant was strongly coloured, so the true coat colour is uncertain).
    """
    if centres.shape[0] < 2:
        separation = 1.0
    else:
        distances = [
            float(np.linalg.norm(centres[i] - centres[j]))
            for i in range(centres.shape[0])
            for j in range(i + 1, centres.shape[0])
        ]
        separation = float(np.clip(min(distances) / 30.0, 0.0, 1.0))

    size_term = float(np.clip(pixel_count / 20000.0, 0.0, 1.0))
    wb_term = float(np.clip(1.0 - wb_shift * 3.0, 0.0, 1.0))
    return round(float(np.clip(0.5 * separation + 0.25 * size_term + 0.25 * wb_term, 0.0, 1.0)), 3)


__all__ = ["COLOUR_VOCABULARY", "ColourResult", "extract"]
