"""Bounding-box arithmetic in pixel space.

The Evidence Packet stores boxes as *fractions of the analysis image* so the packet stays
resolution-independent. Inside the pipeline we work in pixels, because masks, crops and
the detector all do. ``Box.to_packet`` is the one place the conversion happens.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.schemas.evidence import BoundingBox


@dataclass(frozen=True)
class Box:
    """An axis-aligned box in pixels, x1/y1 inclusive, x2/y2 exclusive."""

    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def centre(self) -> tuple[float, float]:
        return (self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0

    def clipped(self, width: int, height: int) -> Box:
        return Box(
            x1=max(0.0, min(self.x1, width)),
            y1=max(0.0, min(self.y1, height)),
            x2=max(0.0, min(self.x2, width)),
            y2=max(0.0, min(self.y2, height)),
        )

    def expanded(self, margin_fraction: float, width: int, height: int) -> Box:
        """Grow the box by a fraction of its own size, then clip to the frame.

        Cropping exactly to the detection loses the silhouette context the classifier in
        Part 6 depends on - ear tips and tail carriage sit right at the boundary.
        """
        dx = self.width * margin_fraction
        dy = self.height * margin_fraction
        return Box(self.x1 - dx, self.y1 - dy, self.x2 + dx, self.y2 + dy).clipped(width, height)

    def to_pixels(self) -> tuple[int, int, int, int]:
        """Integer crop bounds, always at least one pixel wide and tall."""
        x1 = int(round(self.x1))
        y1 = int(round(self.y1))
        x2 = max(x1 + 1, int(round(self.x2)))
        y2 = max(y1 + 1, int(round(self.y2)))
        return x1, y1, x2, y2

    def touches_edge(self, width: int, height: int, tolerance_px: float = 2.0) -> bool:
        """True when the box runs up against the frame - the truncation signal."""
        return (
            self.x1 <= tolerance_px
            or self.y1 <= tolerance_px
            or self.x2 >= width - tolerance_px
            or self.y2 >= height - tolerance_px
        )

    def iou(self, other: Box) -> float:
        ix1, iy1 = max(self.x1, other.x1), max(self.y1, other.y1)
        ix2, iy2 = min(self.x2, other.x2), min(self.y2, other.y2)
        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        union = self.area + other.area - inter
        return inter / union if union > 0 else 0.0

    def to_packet(self, width: int, height: int) -> BoundingBox:
        """Convert to the packet's normalised representation."""
        return BoundingBox(
            x=round(self.x1 / width, 5),
            y=round(self.y1 / height, 5),
            width=round(self.width / width, 5),
            height=round(self.height / height, 5),
        )


__all__ = ["Box"]
