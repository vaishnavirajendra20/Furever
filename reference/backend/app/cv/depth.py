"""Stage G - monocular depth, and the foreshortening score it exists for.

**This stage is gated and off by default.** PROJECT_ROADMAP.md section 5.4 sets out why:
monocular depth is *relative and scale-invariant*, so it cannot recover "55 cm at the
withers", which is the only thing that would genuinely discriminate a Miniature from a
Standard Poodle. The classifier's own RGB features already encode shape better than a
noisy depth map does.

Depth's honest use is **trust-scoring the proportions, not identifying the breed.** If the
depth gradient along the dog's body axis is steep, the dog is angled toward the camera and
every length-based ratio is foreshortened. Knowing that lets the packet down-weight those
measurements and lets the Part 8 agent say "send a side-on photo" for a principled reason
rather than a guessed one.

Enabling this stage requires passing the experiment in ``scripts/depth_experiment.py``.
Do not turn ``depth_enabled`` on because the code exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import structlog
from PIL import Image

from app.config import get_settings
from app.cv.pose import PoseResult

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class DepthResult:
    #: Relative depth over the dog, normalised to [0, 1]. Never metric.
    foreshortening_score: float | None
    measurements_trustworthy: bool | None
    #: Mean relative depth range across the body axis, for the experiment write-up.
    axis_depth_range: float | None = None


class DepthEstimator:
    """A loaded Depth Anything V2 Small checkpoint. Owned by ``ModelManager``."""

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        settings = get_settings()
        self.model_id = model_id or settings.depth_model
        self._cache_dir = str(settings.model_cache_dir)
        self._device = device
        self._model: Any = None
        self._processor: Any = None

    def load(self) -> DepthEstimator:
        import torch
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation

        settings = get_settings()
        if self._device is None:
            self._device = "cuda" if (settings.prefer_gpu and torch.cuda.is_available()) else "cpu"

        self._processor = AutoImageProcessor.from_pretrained(
            self.model_id, cache_dir=self._cache_dir
        )
        model = AutoModelForDepthEstimation.from_pretrained(
            self.model_id, cache_dir=self._cache_dir
        )
        model.eval()
        model.to(self._device)
        self._model = model
        logger.info("depth.loaded", model=self.model_id, device=self._device)
        return self

    def release(self) -> None:
        self._model = None
        self._processor = None

    @property
    def device(self) -> str:
        return self._device or "cpu"

    def predict(self, image: Image.Image) -> np.ndarray:
        """Relative depth for the whole frame, normalised to [0, 1]. Larger is nearer."""
        import torch

        if self._model is None or self._processor is None:
            raise RuntimeError("DepthEstimator.load() must be called before predict()")

        inputs = self._processor(images=image, return_tensors="pt").to(self._device)
        with torch.inference_mode():
            outputs = self._model(**inputs)

        depth = outputs.predicted_depth
        depth = torch.nn.functional.interpolate(
            depth.unsqueeze(1),
            size=(image.height, image.width),
            mode="bicubic",
            align_corners=False,
        ).squeeze()

        array = depth.detach().float().cpu().numpy()
        span = float(array.max() - array.min())
        if span < 1e-6:
            return np.zeros_like(array)
        return (array - array.min()) / span


def foreshortening(
    depth_map: np.ndarray,
    mask: np.ndarray,
    pose: PoseResult,
    floor: float,
    threshold: float,
) -> DepthResult:
    """Score how much the dog is angled toward the camera.

    Measured along the dog's own body axis - neck to tail base - because that is the
    direction the length ratios are taken in. A dog standing perfectly side-on has almost
    no depth change from nose to tail; one facing the camera has a large one.

    Returns ``None`` rather than a number whenever the axis cannot be established. A
    foreshortening score computed from guessed landmarks would be worse than none: it
    would mark good measurements untrustworthy, or bad ones trustworthy.
    """
    from app.cv.masks import as_bool

    mask = as_bool(mask)
    neck = pose.confident("neck", floor)
    tail = pose.confident("tail_base", floor)
    if neck is None or tail is None or not mask.any():
        return DepthResult(foreshortening_score=None, measurements_trustworthy=None)

    if depth_map.shape != mask.shape:
        return DepthResult(foreshortening_score=None, measurements_trustworthy=None)

    samples = _sample_axis(depth_map, mask, (neck.x, neck.y), (tail.x, tail.y))
    if samples is None or samples.size < 5:
        return DepthResult(foreshortening_score=None, measurements_trustworthy=None)

    axis_range = float(np.percentile(samples, 90) - np.percentile(samples, 10))

    # Normalise by the depth spread across the whole dog. A dog photographed at distance
    # occupies a narrow depth band overall, and an absolute range would call every such
    # photo well-posed.
    body_spread = float(np.percentile(depth_map[mask], 95) - np.percentile(depth_map[mask], 5))
    if body_spread < 1e-6:
        return DepthResult(foreshortening_score=None, measurements_trustworthy=None)

    score = float(np.clip(axis_range / body_spread, 0.0, 1.0))
    return DepthResult(
        foreshortening_score=round(score, 4),
        measurements_trustworthy=bool(score < threshold),
        axis_depth_range=round(axis_range, 4),
    )


def _sample_axis(
    depth_map: np.ndarray,
    mask: np.ndarray,
    start: tuple[float, float],
    end: tuple[float, float],
) -> np.ndarray | None:
    """Depth values along the neck-to-tail line, masked to the dog."""
    length = float(np.hypot(end[0] - start[0], end[1] - start[1]))
    if length < 4.0:
        return None

    steps = int(min(200, max(10, length)))
    xs = np.linspace(start[0], end[0], steps)
    ys = np.linspace(start[1], end[1], steps)
    cols = np.clip(np.round(xs).astype(int), 0, depth_map.shape[1] - 1)
    rows = np.clip(np.round(ys).astype(int), 0, depth_map.shape[0] - 1)

    on_dog = mask[rows, cols]
    if not on_dog.any():
        return None
    return depth_map[rows, cols][on_dog]


__all__ = ["DepthEstimator", "DepthResult", "foreshortening"]
