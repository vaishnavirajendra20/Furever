"""Reproducible fixed-size visual retrieval descriptor for registry photos."""
from __future__ import annotations

import json
import math

from PIL import Image, ImageFilter


def embedding(image: Image.Image) -> list[float]:
    image = image.convert("RGB").resize((16, 16))
    pixels = list(image.getdata())
    values = [p[channel] / 255.0 for channel in range(3) for p in pixels]
    values.extend(p / 255.0 for p in image.convert("L").filter(ImageFilter.FIND_EDGES).getdata())
    return [round(v, 4) for v in values]

def serialise(vector: list[float]) -> str:
    return json.dumps(vector, separators=(",", ":"))

def similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=False))
    denom = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return round(dot / denom, 6) if denom else 0.0
