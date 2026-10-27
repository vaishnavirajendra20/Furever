"""The three derived images every later stage works from.

Part 4 measures proportions from the mask, Part 6 classifies the background-suppressed
crop, and the overlay is what the user sees. Producing them in one place keeps the margin
and the fill colour consistent - a classifier trained on one background and shown another
loses accuracy for no visible reason.
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

from app.cv.geometry import Box

#: Neutral grey rather than black or white: it is the least likely to be mistaken for
#: coat colour by the Part 4 colour clustering, and the least disruptive to a classifier
#: trained on natural photographs.
BACKGROUND_FILL = (128, 128, 128)

#: How far the mask is feathered into the background, in pixels. A hard cut leaves a
#: high-contrast outline that reads as an edge feature to the classifier.
FEATHER_PX = 3


def tight_crop(image: Image.Image, box: Box, margin_fraction: float) -> tuple[Image.Image, Box]:
    """Crop to the subject with a margin. Returns the crop and the box actually used."""
    expanded = box.expanded(margin_fraction, image.width, image.height)
    x1, y1, x2, y2 = expanded.to_pixels()
    return image.crop((x1, y1, x2, y2)), Box(x1, y1, x2, y2)


def background_suppressed(
    image: Image.Image, mask: np.ndarray, box: Box, margin_fraction: float
) -> Image.Image:
    """Crop to the subject and replace everything outside the mask with flat grey."""
    crop, used = tight_crop(image, box, margin_fraction)
    x1, y1, x2, y2 = used.to_pixels()

    window = mask[y1:y2, x1:x2]
    alpha = cv2.GaussianBlur(window.astype(np.float32) / 255.0, (0, 0), FEATHER_PX)
    alpha = np.clip(alpha, 0.0, 1.0)[..., None]

    pixels = np.asarray(crop.convert("RGB"), dtype=np.float32)
    background = np.empty_like(pixels)
    background[:] = BACKGROUND_FILL
    blended = pixels * alpha + background * (1.0 - alpha)
    return Image.fromarray(blended.astype(np.uint8), mode="RGB")


def overlay(
    image: Image.Image,
    mask: np.ndarray | None,
    subject: Box,
    others: list[Box],
    *,
    tint: tuple[int, int, int] = (56, 132, 255),
    strength: float = 0.35,
) -> Image.Image:
    """Draw what was analysed: the mask tinted, the subject boxed, the rest outlined.

    This is a trust feature, not decoration - it is the only way a user can tell that the
    system looked at their dog rather than at the sofa behind it.
    """
    canvas = np.asarray(image.convert("RGB"), dtype=np.float32).copy()

    if mask is not None:
        selection = mask > 0
        colour = np.array(tint, dtype=np.float32)
        canvas[selection] = canvas[selection] * (1.0 - strength) + colour * strength

    result = canvas.astype(np.uint8)

    # Two-tone outlines for the dogs that were not chosen: a single grey line vanishes
    # against a pale background, and an unselected dog the user cannot see is an
    # unselected dog they cannot switch to.
    for box in others:
        x1, y1, x2, y2 = box.to_pixels()
        cv2.rectangle(result, (x1, y1), (x2, y2), (30, 34, 38), 4)
        cv2.rectangle(result, (x1, y1), (x2, y2), (245, 246, 247), 2)

    x1, y1, x2, y2 = subject.to_pixels()
    cv2.rectangle(result, (x1, y1), (x2, y2), (30, 34, 38), 5)
    cv2.rectangle(result, (x1, y1), (x2, y2), tint, 3)
    return Image.fromarray(result, mode="RGB")


__all__ = ["BACKGROUND_FILL", "FEATHER_PX", "background_suppressed", "overlay", "tight_crop"]
