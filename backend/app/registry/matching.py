"""Reproducible fixed-size visual descriptor for conservative registry retrieval.

The first MVP used cosine similarity over raw RGB values. Because RGB values are all
positive, unrelated photos could receive an artificially high score from similar average
brightness or background colour. The score below is deliberately distance-based and
bounded: identical pixels score 1, while large colour/edge differences reduce the score.
It remains an advisory retrieval signal, never an identity decision.
"""
from __future__ import annotations

import json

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
    rgb_size = min(16 * 16 * 3, len(left))
    rgb_distance = sum(abs(a - b) for a, b in zip(left[:rgb_size], right[:rgb_size], strict=False)) / rgb_size
    edge_left = left[rgb_size:]
    edge_right = right[rgb_size:]
    if edge_left:
        edge_distance = sum(abs(a - b) for a, b in zip(edge_left, edge_right, strict=False)) / len(edge_left)
    else:
        edge_distance = 0.0
    score = (1.0 - rgb_distance) * 0.8 + (1.0 - edge_distance) * 0.2
    return round(max(0.0, min(1.0, score)), 6)
