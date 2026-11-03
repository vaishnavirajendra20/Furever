"""SAM 2.1 box-prompted segmentation.

Apache-2.0, and the *tiny* checkpoint deliberately: with 6 GB of VRAM shared with the
detector (and later the classifier) the larger hierarchies buy little and cost a lot. The
tiny model is ~31 M parameters - measured, see docs/part3_measurements.md.

Prompted with the detector's box rather than a point, because a box is what we actually
have and point prompts on a four-legged animal frequently return "the head" or "the
collar" instead of the whole dog.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import structlog
from PIL import Image

from app.config import get_settings
from app.cv.geometry import Box

logger = structlog.get_logger(__name__)


class Segmenter:
    """A loaded SAM 2.1 checkpoint. Owned by ``ModelManager``, like the detector."""

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        settings = get_settings()
        self.model_id = model_id or settings.segmenter_model
        self._cache_dir = str(settings.model_cache_dir)
        self._device = device
        self._model: Any = None
        self._processor: Any = None

    def load(self) -> Segmenter:
        import torch
        from transformers import Sam2Model, Sam2Processor

        settings = get_settings()
        if self._device is None:
            self._device = "cuda" if (settings.prefer_gpu and torch.cuda.is_available()) else "cpu"

        self._processor = Sam2Processor.from_pretrained(self.model_id, cache_dir=self._cache_dir)
        # Keep the runtime model flexible across the installed transformers/torch stub
        # versions; inference is already guarded by the optional dependency boundary.
        model: Any = Sam2Model.from_pretrained(self.model_id, cache_dir=self._cache_dir)
        model.eval()
        model.to(self._device)
        self._model = model
        logger.info("segmenter.loaded", model=self.model_id, device=self._device)
        return self

    def release(self) -> None:
        self._model = None
        self._processor = None

    @property
    def device(self) -> str:
        return self._device or "cpu"

    def segment(self, image: Image.Image, box: Box) -> tuple[np.ndarray, float]:
        """Return the best mask for ``box`` and the model's own IoU estimate for it.

        The mask is a boolean array the size of ``image``. The IoU estimate is SAM's
        prediction of its own accuracy - useful as a prior, but not trusted on its own:
        ``app.cv.masks`` measures the result independently.
        """
        import torch

        if self._model is None or self._processor is None:
            self.load()
        assert self._model is not None and self._processor is not None  # noqa: S101 - post-load

        rgb = image.convert("RGB")
        inputs = self._processor(
            images=rgb,
            input_boxes=[[[box.x1, box.y1, box.x2, box.y2]]],
            return_tensors="pt",
        ).to(self.device)

        with torch.no_grad():
            outputs = self._model(**inputs, multimask_output=True)

        masks = self._processor.post_process_masks(
            outputs.pred_masks.cpu(), inputs["original_sizes"]
        )[0]
        scores = outputs.iou_scores.detach().cpu().reshape(-1)

        # multimask_output returns three nested hypotheses (roughly: part, subpart,
        # whole). SAM's own IoU estimate is the documented way to choose between them.
        best = int(torch.argmax(scores))
        mask = masks.reshape(-1, masks.shape[-2], masks.shape[-1])[best]
        return np.asarray(mask.numpy() > 0), float(scores[best])


__all__ = ["Segmenter"]
