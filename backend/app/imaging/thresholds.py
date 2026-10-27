"""Turning measurements into a verdict.

Kept separate from ``metrics.py`` because thresholds are calibrated data, not logic. They
change when the evidence changes; the metrics do not.

## The two-tier design

The roadmap is explicit that **rejecting too aggressively is worse than analysing a
mediocre photo** - a user turned away simply leaves, whereas a warned user still gets a
result. So there are two tiers:

* **REJECT** - the photo is genuinely hopeless. Analysis would produce confident nonsense.
* **DEGRADED** - flawed but workable. Analysis proceeds and the result carries a visible
  warning, and the Evidence Packet records the caveat so the reasoning layer can discount
  accordingly.

Reject thresholds are therefore set well beyond "not great", at the point where a human
would agree the photo is unusable.

## Provenance of these numbers

**Calibrated 2026-08-28 against the synthetic fixture set** (60 generated images with known
degradations), via ``backend/scripts/calibrate_thresholds.py``. Confusion matrix in
``docs/quality_calibration.md``.

**These are provisional.** No real photographs were available when Part 2 was built
(``fixtures/real/`` was empty), and synthetic blur is not the same distribution as camera
shake and missed focus. PROJECT_ROADMAP.md Part 3 re-measures quality on the detected dog
rather than the whole frame, which is the natural point to recalibrate against real images.
Drop photos into ``fixtures/real/`` and re-run the calibration script.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.imaging.metrics import QualityMetrics
from app.schemas.evidence import Exposure, QualityIssue

# --- Resolution -----------------------------------------------------------------------
# The roadmap suggested a 224 px floor, matching the classifier's input size. Calibration
# lowered it: a 260x195 photo still carries identifiable breed detail, and turning it away
# is the expensive error. Below 160 the dog occupies too few pixels to survive the crop
# and resize in Part 6, whatever else is true of the photo.
MIN_SHORT_EDGE_REJECT = 160
MIN_SHORT_EDGE_DEGRADED = 400

# --- Sharpness ------------------------------------------------------------------------
# Rejection rides on `edge_sharpness` (99th-percentile gradient magnitude, contrast
# normalised). See metrics._edge_sharpness for the full reasoning; the short version is
# that mean-based measures really measure *texture density*, so a sharp photo of a
# smooth-coated dog against a plain wall gets called blurred.
#
# Measured separation, fixture set plus flat-texture cases:
#
#   usable            4.13 - 9.87     (includes a flat-shaded but perfectly sharp image)
#   genuinely blurred 1.72 - 3.70
#
# The reject line sits in that gap. The degrade line sits below the lowest well-exposed
# photo (6.48) so an ordinary good photo is never warned about.
EDGE_SHARPNESS_REJECT = 3.9
EDGE_SHARPNESS_DEGRADED = 5.7

# `blur_normalised` and `tenengrad_normalised` are still computed and reported in the
# packet as diagnostics, but they deliberately take no part in the blur decision any more.
#
# They measure texture density, not focus. Leaving them in the degrade rule meant a
# flat-shaded but perfectly sharp image was labelled "out of focus" - not a rejection, but
# still a false statement to the user, and the sort of inaccuracy that erodes trust in
# every other thing the system says. edge_sharpness is the authority on sharpness in both
# tiers; a metric that answers a different question does not get a vote.

# Known limitation, accepted rather than hidden: these measures are isotropic, so
# directional motion blur retains gradient energy perpendicular to the smear and scores
# higher than an equally unusable defocus. On the fixture set a 15 px motion blur passes as
# *degraded* rather than rejected. Tightening enough to catch it also rejects mildly soft
# but usable photos, which is the more expensive error - so it stands. A directionally
# aware measure would fix it properly; revisit if real photographs show it matters.

# --- Exposure -------------------------------------------------------------------------
MEAN_LUMINANCE_DARK_REJECT = 22.0
MEAN_LUMINANCE_DARK_DEGRADED = 55.0
MEAN_LUMINANCE_BRIGHT_REJECT = 236.0
MEAN_LUMINANCE_BRIGHT_DEGRADED = 205.0

SHADOW_CLIPPING_REJECT = 0.60
SHADOW_CLIPPING_DEGRADED = 0.28
HIGHLIGHT_CLIPPING_REJECT = 0.50
HIGHLIGHT_CLIPPING_DEGRADED = 0.22

# --- Contrast -------------------------------------------------------------------------
# Only near-uniform images reject. Calibration measured a genuinely washed-out fixture at
# 1.5 and a flat-but-readable one at 7, so the line sits between them rather than at the
# 9 originally guessed, which was turning away a usable photo.
CONTRAST_REJECT = 5.0
CONTRAST_DEGRADED = 22.0

# --- The hard floor -------------------------------------------------------------------
# Below these values a photo is hopeless in a way no later stage can rescue: there is not
# enough signal for a detector to find anything, so running one would waste GPU time and
# still end in a rejection.
#
# They exist because the *frame*-level reject thresholds above turned out to be too blunt
# on real photographs. Measured on the 45-image COCO fixture set: a sharp, well-lit
# dachshund photographed against a dark room scored 3.62 sharpness with 60%+ shadow
# clipping - frame metrics dominated by the background - and was rejected, while the dog
# itself was perfectly analysable (docs/part3_measurements.md).
#
# So a frame-level sharpness, exposure or contrast rejection between these floors and the
# thresholds above is now *provisional*: the pipeline goes on to look for the dog and
# re-measures quality on the dog itself. If no dog is found, the original quality reason
# is what the user is told - a photo too dark to analyse should say so, not claim there is
# no dog in it. Resolution is never provisional; missing pixels stay missing.
HARD_EDGE_SHARPNESS = 2.0
HARD_MEAN_LUMINANCE_DARK = 12.0
HARD_MEAN_LUMINANCE_BRIGHT = 246.0
HARD_SHADOW_CLIPPING = 0.80
HARD_HIGHLIGHT_CLIPPING = 0.70
HARD_CONTRAST = 3.0

# --- Noise and colour -----------------------------------------------------------------
# Noise and colour cast never reject on their own. Heavy grain still leaves shape and
# proportion intact, and a colour cast only damages coat-colour extraction - both are
# caveats for the reasoning layer, not reasons to refuse the photo.
NOISE_SIGMA_DEGRADED = 11.0
COLOUR_CAST_DEGRADED = 24.0
SATURATION_GREYSCALE = 12.0


@dataclass
class QualityVerdict:
    """The outcome of the quality gate."""

    usable: bool
    degraded: bool
    issues: list[QualityIssue] = field(default_factory=list)
    rejecting_issues: list[QualityIssue] = field(default_factory=list)
    """The subset of ``issues`` that caused rejection, most important first.

    Kept separate because "why is this unusable" and "what is wrong with it" are
    different questions, and a caller that conflates them will act on a warning.
    """

    exposure: Exposure = Exposure.OK
    reasons: list[str] = field(default_factory=list)
    """User-facing explanations. Present whenever usable is False or degraded is True."""

    guidance: str | None = None
    """One actionable sentence on how to take a better photo."""

    provisional: bool = False
    """The rejection is frame-level and marginal - re-decide once the dog is located.

    Only meaningful when ``usable`` is False. See the hard-floor note above.
    """


#: Guidance keyed by the issue that triggered rejection. Specific beats generic - "hold the
#: camera steady" is useful; "improve the image quality" is not (UI_SPEC.md section 7).
_GUIDANCE: dict[QualityIssue, str] = {
    QualityIssue.TOO_SMALL: "Try a photo taken at a higher resolution, or crop less.",
    QualityIssue.BLURRY: "Try again with the dog holding still, and tap to focus before taking the photo.",
    QualityIssue.MOTION_BLUR: "Try again when the dog is still, or in brighter light so the shutter is faster.",
    QualityIssue.UNDEREXPOSED: "Try again in brighter light, or move the dog away from a dark background.",
    QualityIssue.OVEREXPOSED: "Try again out of direct sunlight, or with the sun behind you.",
    QualityIssue.LOW_CONTRAST: "Try again in more even light - the photo looks flat or hazy.",
    QualityIssue.NOISY: "Try again in brighter light; the photo is very grainy.",
    QualityIssue.COLOUR_CAST: "Try again in daylight if you can - the colours look strongly tinted.",
}

#: Adjectival fragments, so they read naturally when joined: "it is too dark and very flat".
#: Repeating "the photo is..." for each one produced sentences nobody would write by hand.
_REASONS: dict[QualityIssue, str] = {
    QualityIssue.TOO_SMALL: "too small to analyse",
    QualityIssue.BLURRY: "out of focus",
    QualityIssue.MOTION_BLUR: "blurred by movement",
    QualityIssue.UNDEREXPOSED: "too dark",
    QualityIssue.OVEREXPOSED: "too bright",
    QualityIssue.LOW_CONTRAST: "very flat or hazy",
    QualityIssue.NOISY: "very grainy",
    QualityIssue.COLOUR_CAST: "strongly colour-tinted",
    QualityIssue.SUBJECT_TOO_SMALL: "showing the dog very small in the frame",
}

#: Which problem to lead with when several fire at once.
#:
#: Not the order the checks happen to run in - that produced actively misleading advice. A
#: near-black photo trips the blur check too (there is no light, so there are no gradients),
#: and leading with "out of focus - tap to focus before taking the photo" sends the user to
#: fix the wrong thing. Exposure is the causal problem, so it outranks the symptoms it
#: creates. Resolution outranks everything because no amount of relighting fixes it.
_PRIORITY: list[QualityIssue] = [
    QualityIssue.TOO_SMALL,
    QualityIssue.UNDEREXPOSED,
    QualityIssue.OVEREXPOSED,
    QualityIssue.LOW_CONTRAST,
    QualityIssue.MOTION_BLUR,
    QualityIssue.BLURRY,
    QualityIssue.NOISY,
    QualityIssue.COLOUR_CAST,
    QualityIssue.SUBJECT_TOO_SMALL,
]

#: Nobody reads a list of five problems. Two is enough to be specific without nagging.
_MAX_REASONS = 2


def _by_priority(issues: list[QualityIssue]) -> list[QualityIssue]:
    order = {issue: index for index, issue in enumerate(_PRIORITY)}
    return sorted(issues, key=lambda i: order.get(i, len(_PRIORITY)))


def _beyond_hard_floor(metrics: QualityMetrics, rejects: list[QualityIssue]) -> bool:
    """True when the photo is hopeless outright rather than merely marginal."""
    if QualityIssue.TOO_SMALL in rejects:
        # Resolution cannot be argued with by looking more closely.
        return True
    return (
        metrics.edge_sharpness < HARD_EDGE_SHARPNESS
        or metrics.mean_luminance < HARD_MEAN_LUMINANCE_DARK
        or metrics.mean_luminance > HARD_MEAN_LUMINANCE_BRIGHT
        or metrics.shadow_clipping > HARD_SHADOW_CLIPPING
        or metrics.highlight_clipping > HARD_HIGHLIGHT_CLIPPING
        or metrics.contrast < HARD_CONTRAST
    )


def assess(metrics: QualityMetrics) -> QualityVerdict:
    """Apply the thresholds and produce a verdict.

    Ordering note: rejection reasons are collected in severity order so the first one is
    the most useful thing to tell the user. Nobody reads a list of five problems.
    """
    rejects: list[QualityIssue] = []
    degrades: list[QualityIssue] = []

    # -- resolution --------------------------------------------------------------------
    if metrics.short_edge < MIN_SHORT_EDGE_REJECT:
        rejects.append(QualityIssue.TOO_SMALL)
    elif metrics.short_edge < MIN_SHORT_EDGE_DEGRADED:
        degrades.append(QualityIssue.TOO_SMALL)

    # -- sharpness ---------------------------------------------------------------------
    # edge_sharpness alone, in both tiers. It is the only one of the three measures that
    # answers "is this in focus" rather than "how much texture is there".
    if metrics.edge_sharpness < EDGE_SHARPNESS_REJECT:
        rejects.append(QualityIssue.BLURRY)
    elif metrics.edge_sharpness < EDGE_SHARPNESS_DEGRADED:
        degrades.append(QualityIssue.BLURRY)

    # -- exposure ----------------------------------------------------------------------
    exposure = Exposure.OK

    too_dark = (
        metrics.mean_luminance < MEAN_LUMINANCE_DARK_REJECT
        or metrics.shadow_clipping > SHADOW_CLIPPING_REJECT
    )
    too_bright = (
        metrics.mean_luminance > MEAN_LUMINANCE_BRIGHT_REJECT
        or metrics.highlight_clipping > HIGHLIGHT_CLIPPING_REJECT
    )

    if too_dark:
        rejects.append(QualityIssue.UNDEREXPOSED)
        exposure = Exposure.UNDEREXPOSED
    elif too_bright:
        rejects.append(QualityIssue.OVEREXPOSED)
        exposure = Exposure.OVEREXPOSED
    elif (
        metrics.mean_luminance < MEAN_LUMINANCE_DARK_DEGRADED
        or metrics.shadow_clipping > SHADOW_CLIPPING_DEGRADED
    ):
        degrades.append(QualityIssue.UNDEREXPOSED)
        exposure = Exposure.UNDEREXPOSED
    elif (
        metrics.mean_luminance > MEAN_LUMINANCE_BRIGHT_DEGRADED
        or metrics.highlight_clipping > HIGHLIGHT_CLIPPING_DEGRADED
    ):
        degrades.append(QualityIssue.OVEREXPOSED)
        exposure = Exposure.OVEREXPOSED

    # -- contrast ----------------------------------------------------------------------
    if metrics.contrast < CONTRAST_REJECT:
        rejects.append(QualityIssue.LOW_CONTRAST)
    elif metrics.contrast < CONTRAST_DEGRADED:
        degrades.append(QualityIssue.LOW_CONTRAST)

    # -- noise and colour (never reject on their own) ----------------------------------
    if metrics.noise_sigma > NOISE_SIGMA_DEGRADED:
        degrades.append(QualityIssue.NOISY)

    if metrics.colour_cast > COLOUR_CAST_DEGRADED and metrics.saturation > SATURATION_GREYSCALE:
        # A greyscale photo has near-zero saturation and no meaningful cast, so exclude it
        # rather than reporting a tint that is not there.
        degrades.append(QualityIssue.COLOUR_CAST)

    usable = not rejects
    ranked_rejects = _by_priority(rejects)
    provisional = bool(rejects) and not _beyond_hard_floor(metrics, rejects)
    issues = ranked_rejects + _by_priority([d for d in degrades if d not in rejects])

    # Reasons describe whichever tier decided the outcome, most important first.
    deciding = ranked_rejects if ranked_rejects else _by_priority(degrades)
    reasons = [_REASONS[i] for i in deciding[:_MAX_REASONS] if i in _REASONS]

    # Guidance addresses the leading problem, which is now the causal one rather than
    # whichever check happened to run first.
    guidance = _GUIDANCE.get(ranked_rejects[0]) if ranked_rejects else None

    return QualityVerdict(
        usable=usable,
        degraded=bool(degrades) and usable,
        issues=issues,
        rejecting_issues=ranked_rejects,
        exposure=exposure,
        reasons=reasons,
        guidance=guidance,
        provisional=provisional,
    )


def describe(verdict: QualityVerdict) -> str:
    """A single user-facing sentence summarising the verdict."""
    if not verdict.reasons:
        return "This photo looks good."

    if len(verdict.reasons) == 1:
        problem = verdict.reasons[0]
    else:
        problem = f"{', '.join(verdict.reasons[:-1])} and {verdict.reasons[-1]}"

    if verdict.usable:
        return f"This photo can be analysed, but it is {problem}. The result may be less reliable."
    return f"This photo cannot be analysed because it is {problem}."


__all__ = ["QualityVerdict", "assess", "describe"]
