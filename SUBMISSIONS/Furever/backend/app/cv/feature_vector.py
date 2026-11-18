"""Assemble Part 4's features into a fixed-length vector for Part 6.

Part 6 task 10 is an *optional* fusion experiment: concatenate this vector before the
classifier's head and measure whether it helps. The roadmap's own prediction is that it
will not, because the CNN already sees the same pixels. Building the vector now costs
little and makes that experiment a one-line change later; the honest outcome is recorded
either way.

Two properties matter for a vector that feeds a network:

**Fixed length and fixed order.** A classifier head cannot cope with a vector that changes
shape when a measurement is missing. ``FEATURE_NAMES`` is the contract, and
``VECTOR_LENGTH`` never changes without a model version bump.

**Missingness is a feature, not a zero.** Every real-valued slot is paired with a presence
flag. Writing 0.0 for "could not measure" would teach the network that an unmeasurable dog
has a leg-to-body ratio of zero - the exact confusion the project's ``None``-not-zero rule
exists to prevent. The flag lets the network learn "this was unavailable" separately from
any value.
"""

from __future__ import annotations

from enum import StrEnum

import numpy as np

from app.schemas.evidence import (
    Appearance,
    CoatLength,
    CoatPattern,
    CoatTexture,
    EarShape,
    Morphometrics,
    Posture,
    TailCarriage,
    ViewAngle,
)

#: The six morphometric ratios, in a fixed order. Each contributes two slots: the value
#: (0.0 when absent) and a presence flag.
_RATIO_FIELDS: tuple[str, ...] = (
    "height_to_length_ratio",
    "leg_to_body_ratio",
    "muzzle_to_skull_ratio",
    "chest_depth_ratio",
    "ear_to_head_ratio",
    "tail_to_body_ratio",
)

#: Categorical fields are one-hot encoded over their full enum, ``unknown`` included, so
#: "not determined" is a state the network can represent rather than an absence of signal.
_CATEGORICALS: tuple[tuple[str, type[StrEnum]], ...] = (
    ("view", ViewAngle),
    ("posture", Posture),
    ("coat_length", CoatLength),
    ("coat_texture", CoatTexture),
    ("coat_pattern", CoatPattern),
    ("ear_shape", EarShape),
    ("tail_carriage", TailCarriage),
)

#: Colour vocabulary slots. Coverage per named colour, so the vector carries "40% black,
#: 35% white" rather than only the dominant name.
_COLOUR_SLOTS: tuple[str, ...] = (
    "black",
    "white",
    "cream",
    "fawn",
    "red",
    "gold",
    "tan",
    "chocolate",
    "liver",
    "grey",
    "blue",
    "silver",
    "sable",
    "brindle_base",
)


def _build_names() -> tuple[str, ...]:
    names: list[str] = []
    for field in _RATIO_FIELDS:
        names.append(f"ratio.{field}")
        names.append(f"present.{field}")
    for name, enum in _CATEGORICALS:
        names.extend(f"{name}.{member.value}" for member in enum)
    names.extend(f"colour.{slot}" for slot in _COLOUR_SLOTS)
    names.append("colour_confidence")
    names.append("present.colour_confidence")
    return tuple(names)


FEATURE_NAMES: tuple[str, ...] = _build_names()
VECTOR_LENGTH: int = len(FEATURE_NAMES)


def build(
    morphometrics: Morphometrics | None,
    appearance: Appearance | None,
    view: ViewAngle = ViewAngle.UNKNOWN,
    posture: Posture = Posture.UNKNOWN,
) -> np.ndarray:
    """Build the fixed-length feature vector. Always ``VECTOR_LENGTH`` floats."""
    values: list[float] = []

    for field in _RATIO_FIELDS:
        raw = getattr(morphometrics, field, None) if morphometrics else None
        if raw is None:
            values.extend((0.0, 0.0))
        else:
            values.extend((float(raw), 1.0))

    lookup: dict[str, object] = {
        "view": view,
        "posture": posture,
        "coat_length": appearance.coat_length if appearance else CoatLength.UNKNOWN,
        "coat_texture": appearance.coat_texture if appearance else CoatTexture.UNKNOWN,
        "coat_pattern": appearance.coat_pattern if appearance else CoatPattern.UNKNOWN,
        "ear_shape": appearance.ear_shape if appearance else EarShape.UNKNOWN,
        "tail_carriage": appearance.tail_carriage if appearance else TailCarriage.UNKNOWN,
    }
    for name, enum in _CATEGORICALS:
        current = lookup[name]
        values.extend(1.0 if member == current else 0.0 for member in enum)

    coverage = {slot: 0.0 for slot in _COLOUR_SLOTS}
    if appearance:
        for region in appearance.coat_colours:
            if region.name in coverage:
                coverage[region.name] = float(region.coverage)
    values.extend(coverage[slot] for slot in _COLOUR_SLOTS)

    colour_confidence = appearance.colour_confidence if appearance else None
    if colour_confidence is None:
        values.extend((0.0, 0.0))
    else:
        values.extend((float(colour_confidence), 1.0))

    vector = np.asarray(values, dtype=np.float32)
    if vector.size != VECTOR_LENGTH:
        raise RuntimeError(
            f"feature vector is {vector.size} long, expected {VECTOR_LENGTH}. "
            "FEATURE_NAMES and build() have drifted apart."
        )
    return vector


__all__ = ["FEATURE_NAMES", "VECTOR_LENGTH", "build"]
