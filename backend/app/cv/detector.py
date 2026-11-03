"""RT-DETR object detection.

RT-DETR (Apache-2.0, via HF Transformers) rather than Ultralytics YOLO, which is AGPL-3.0
and would oblige releasing this application's source once it is hosted publicly. See
PROJECT_STATE.md section 4.4.

It is a plain COCO detector, so one forward pass answers both questions Part 3 asks: is
there an animal, and is it a dog. It is also end-to-end - no NMS to tune.

Torch and transformers are imported inside the methods so that the API, the schemas and
most of the test suite keep working on a machine without them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import structlog
from PIL import Image

from app.config import get_settings
from app.cv.geometry import Box

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class DetectedObject:
    """One detection, in analysis-image pixel coordinates."""

    label: str
    score: float
    box: Box


class Detector:
    """A loaded RT-DETR checkpoint.

    Construct through ``ModelManager`` so the GPU lease governs its lifetime; never hold
    one across the CV/LLM phase boundary.
    """

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        settings = get_settings()
        self.model_id = model_id or settings.detector_model
        self._cache_dir = str(settings.model_cache_dir)
        self._device = device
        self._model: Any = None
        self._processor: Any = None

    # -- lifecycle ---------------------------------------------------------------------

    def load(self) -> Detector:
        import torch
        from transformers import AutoImageProcessor, RTDetrForObjectDetection

        settings = get_settings()
        if self._device is None:
            self._device = "cuda" if (settings.prefer_gpu and torch.cuda.is_available()) else "cpu"

        self._processor = AutoImageProcessor.from_pretrained(
            self.model_id, cache_dir=self._cache_dir
        )
        # The installed transformers stubs expose ``to`` through a torch wrapper with
        # an incompatible overload; the runtime object is still the concrete model.
        model: Any = RTDetrForObjectDetection.from_pretrained(self.model_id, cache_dir=self._cache_dir)
        model.eval()
        model.to(self._device)
        self._model = model
        logger.info("detector.loaded", model=self.model_id, device=self._device)
        return self

    def release(self) -> None:
        self._model = None
        self._processor = None

    @property
    def device(self) -> str:
        return self._device or "cpu"

    # -- inference ---------------------------------------------------------------------

    def detect(self, image: Image.Image, threshold: float | None = None) -> list[DetectedObject]:
        """Detect every COCO object above ``threshold``, best score first."""
        import torch

        if self._model is None or self._processor is None:
            self.load()
        assert self._model is not None and self._processor is not None  # noqa: S101 - post-load

        settings = get_settings()
        cutoff = threshold if threshold is not None else settings.detector_confidence_threshold

        rgb = image.convert("RGB")
        inputs = self._processor(images=rgb, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self._model(**inputs)

        # target_sizes is (height, width) - transposing it silently produces boxes that
        # are plausible but wrong on any non-square image.
        results = self._processor.post_process_object_detection(
            outputs,
            target_sizes=torch.tensor([(rgb.height, rgb.width)]),
            threshold=cutoff,
        )[0]

        id2label = self._model.config.id2label
        detections = [
            DetectedObject(
                label=str(id2label[int(label)]),
                score=float(score),
                box=Box(*(float(v) for v in box)).clipped(rgb.width, rgb.height),
            )
            for score, label, box in zip(
                results["scores"].tolist(),
                results["labels"].tolist(),
                results["boxes"].tolist(),
                strict=True,
            )
        ]
        detections.sort(key=lambda d: d.score, reverse=True)
        return detections


__all__ = ["DetectedObject", "Detector"]
