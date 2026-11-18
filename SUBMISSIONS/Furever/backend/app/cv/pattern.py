"""Coat pattern from the spatial distribution of colour clusters.

Colour extraction says *which* colours are present. Pattern is about *how they are
arranged*: two dogs with identical black-and-tan proportions can be a saddled shepherd, a
bicolour, or a brindle, and only the spatial layout separates them.

The roadmap's instruction is to start heuristic and treat a learned head as the fallback,
and to allow ``unknown`` rather than forcing a label. Brindle and merle in particular are
genuinely hard to tell from shadow and from each other, so the rules here are deliberately
conservative: they claim a pattern only when the evidence is structural, and fall back to
counting colours otherwise.

The features are computed over masked pixels only, in the dog's own normalised frame, so
they do not depend on where in the photo the dog stands or how large it is.
"""

from __future__ import annotations

import numpy as np

from app.cv.colour import ColourResult
from app.schemas.evidence import CoatPattern

#: Coverage below which a colour is trim rather than a component of the pattern.
_TRIM_COVERAGE = 0.10

#: Sustained colour runs per 100 px of dog width, along one scanline, above which the coat
#: is striped rather than patched. A bicolour dog gives 2-3 runs across its whole width;
#: brindle gives many narrow ones.
#:
#: PROVISIONAL and deliberately conservative. The roadmap is explicit that brindle and
#: merle are genuinely hard to separate from shadow and from each other, and that
#: ``unknown`` must be allowed rather than a label forced. This is tuned to *under*-detect:
#: missing a brindle coat costs one attribute, while calling a solid dog brindle puts a
#: wrong claim in front of the LLM and the user.
_BRINDLE_RUNS_PER_100PX = 8.0

#: Pixels a colour run must span to count as a stripe rather than clustering speckle.
_MIN_STRIPE_PX = 4

#: Fraction of the dog's upper back a colour must cover to read as a saddle.
_SADDLE_DORSAL_SHARE = 0.55

#: How concentrated in the face a dark cluster must be to read as a mask.
_FACE_MASK_SHARE = 0.45


def classify(colour: ColourResult, mask: np.ndarray) -> CoatPattern:
    """Name the pattern, or return ``UNKNOWN``.

    ``mask`` is the dog's boolean outline, used to build the normalised body frame that
    "dorsal", "ventral" and "face" are defined in.
    """
    from app.cv.masks import as_bool

    mask = as_bool(mask)
    if colour.labels is None or colour.coords is None or not colour.regions:
        return CoatPattern.UNKNOWN

    significant = [r for r in colour.regions if r.coverage >= _TRIM_COVERAGE]
    if not significant:
        return CoatPattern.UNKNOWN

    frame = _body_frame(colour.coords, mask)
    if frame is None:
        return CoatPattern.UNKNOWN
    norm_y, norm_x = frame

    # Structural patterns are checked before the plain colour count, because a saddled or
    # brindled dog would otherwise be described only as "bicolour" and lose the cue that
    # actually distinguishes breeds.
    if _looks_brindle(colour, colour.coords, mask):
        return CoatPattern.BRINDLE

    if len(significant) >= 2 and _looks_saddled(colour, significant, norm_y):
        return CoatPattern.SADDLE

    if len(significant) >= 2 and _looks_masked(colour, significant, norm_y, norm_x):
        return CoatPattern.MASKED

    if _looks_ticked(colour, norm_x, norm_y):
        return CoatPattern.TICKED

    # Nothing structural. Fall back to how many distinct colours the coat carries, which
    # is honest and useful even when the arrangement is unremarkable.
    if len(significant) == 1:
        return CoatPattern.SOLID
    if len(significant) == 2:
        return CoatPattern.BICOLOUR
    if len(significant) == 3:
        return CoatPattern.TRICOLOUR
    return CoatPattern.UNKNOWN


def _body_frame(coords: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """Normalise pixel positions into the dog's own bounding frame, both axes in [0, 1].

    y runs 0 at the dog's topline to 1 at its feet; x runs 0 to 1 across the mask. Without
    this every threshold below would depend on image resolution and framing.
    """
    if coords.size == 0 or not mask.any():
        return None
    rows, cols = coords[:, 0].astype(float), coords[:, 1].astype(float)
    r0, r1 = rows.min(), rows.max()
    c0, c1 = cols.min(), cols.max()
    if r1 - r0 < 1e-6 or c1 - c0 < 1e-6:
        return None
    return (rows - r0) / (r1 - r0), (cols - c0) / (c1 - c0)


def _looks_brindle(colour: ColourResult, coords: np.ndarray, mask: np.ndarray) -> bool:
    """Brindle is fine striping: along a horizontal cut, colour alternates many times.

    The obvious implementation - sort every masked pixel by x and count label changes -
    is wrong, and was wrong here. Sorting by x interleaves pixels from every row at that
    x, so the label flips constantly for *any* dog whose colours are distributed
    vertically. It called two of three ordinary fixture dogs brindle.

    What actually distinguishes brindle is many narrow runs **along a single scanline**.
    So the measurement walks a handful of individual rows across the body and counts how
    many colour runs each contains, normalised by the width of the dog at that row.
    Brindle is claimed only when several independent scanlines agree, because the roadmap
    is explicit that brindle and merle are hard, that shadow mimics them, and that
    ``unknown`` is preferable to a forced label.
    """
    labels = colour.labels
    if labels is None or labels.size < 500 or coords.size == 0:
        return False

    # Rebuild a label image so rows can be read directly. -1 marks "not the dog".
    label_image = np.full(mask.shape, -1, dtype=int)
    label_image[coords[:, 0], coords[:, 1]] = labels

    rows = coords[:, 0]
    top, bottom = int(rows.min()), int(rows.max())
    if bottom - top < 20:
        return False

    # Sample the middle of the body: the flank is where brindle shows, while the head and
    # feet carry markings that are not the coat pattern.
    sample_rows = np.linspace(top + (bottom - top) * 0.3, top + (bottom - top) * 0.7, 7)
    striped = 0
    counted = 0

    for row in sample_rows.astype(int):
        line = label_image[row]
        on_dog = line[line >= 0]
        if on_dog.size < 30:
            continue
        counted += 1
        # Count only *sustained* runs. k-means over a real photograph speckles: adjacent
        # pixels flip cluster constantly from shading and sensor noise, and counting every
        # flip made three of five ordinary fixture dogs read as brindle. A stripe is a run
        # of consistent colour several pixels wide; anything narrower is noise.
        boundaries = np.flatnonzero(np.diff(on_dog) != 0)
        run_lengths = np.diff(np.concatenate(([0], boundaries + 1, [on_dog.size])))
        sustained = int(np.count_nonzero(run_lengths >= _MIN_STRIPE_PX))
        density = sustained / (on_dog.size / 100.0)
        if density > _BRINDLE_RUNS_PER_100PX:
            striped += 1

    if counted < 3:
        return False
    return striped >= counted - 1


def _looks_saddled(colour: ColourResult, significant: list, norm_y: np.ndarray) -> bool:
    """A saddle is one colour occupying the back while another holds the legs and face.

    Checked as a strong vertical split: the darker cluster concentrated in the upper
    body, the lighter one below it.
    """
    labels = colour.labels
    if labels is None:
        return False

    dorsal = norm_y < 0.45
    if np.count_nonzero(dorsal) < 100:
        return False

    darkest = _darkest_cluster(colour, significant)
    if darkest is None:
        return False

    in_dorsal = np.count_nonzero((labels == darkest) & dorsal)
    dorsal_total = np.count_nonzero(dorsal)
    dark_total = np.count_nonzero(labels == darkest)
    if dark_total == 0 or dorsal_total == 0:
        return False

    share_of_back = in_dorsal / dorsal_total
    concentration = in_dorsal / dark_total
    # Both conditions matter: the dark colour must cover most of the back *and* most of
    # the dark colour must be on the back. A mostly-black dog satisfies the first alone.
    return bool(share_of_back > _SADDLE_DORSAL_SHARE and concentration > 0.6)


def _looks_masked(
    colour: ColourResult, significant: list, norm_y: np.ndarray, norm_x: np.ndarray
) -> bool:
    """A mask is dark pigment concentrated on the muzzle while the body stays lighter.

    The face is taken as the upper quarter of the body frame at whichever end the dark
    cluster favours - the dog may face either way, and pattern runs before pose is
    consulted.
    """
    labels = colour.labels
    if labels is None:
        return False

    darkest = _darkest_cluster(colour, significant)
    if darkest is None:
        return False

    dark = labels == darkest
    dark_total = np.count_nonzero(dark)
    if dark_total < 100:
        return False

    head_band = norm_y < 0.35
    left_end = norm_x < 0.25
    right_end = norm_x > 0.75
    for end in (left_end, right_end):
        region = head_band & end
        if np.count_nonzero(region) < 50:
            continue
        if np.count_nonzero(dark & region) / dark_total > _FACE_MASK_SHARE:
            return True
    return False


def _looks_ticked(colour: ColourResult, norm_x: np.ndarray, norm_y: np.ndarray) -> bool:
    """Ticking is small flecks scattered widely rather than a contiguous region.

    Detected as a minority cluster whose pixels are spread across the whole body instead
    of forming one patch: high spatial variance with low coverage.
    """
    labels = colour.labels
    if labels is None or not colour.regions:
        return False

    minority = min(colour.regions, key=lambda r: r.coverage)
    if not (0.03 <= minority.coverage <= 0.2):
        return False

    index = colour.regions.index(minority)
    member = labels == index
    if np.count_nonzero(member) < 200:
        return False

    spread = float(np.std(norm_x[member]) + np.std(norm_y[member]))
    return spread > 0.55


def _darkest_cluster(colour: ColourResult, significant: list) -> int | None:
    """Index of the significant cluster with the lowest Lab lightness."""
    best_index: int | None = None
    best_l = float("inf")
    for region in significant:
        if region.lab is None:
            continue
        if region.lab[0] < best_l:
            best_l = region.lab[0]
            best_index = colour.regions.index(region)
    return best_index


__all__ = ["classify"]
