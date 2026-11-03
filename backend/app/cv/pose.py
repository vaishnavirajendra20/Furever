"""Stage F - quadruped pose estimation.

ViTPose+ small, run through ``transformers``, using the **AP-10K** mixture-of-experts head.
The bake-off that chose it is in ``docs/pose_bakeoff.md``.

Two things about this model are worth knowing before changing anything here.

**The keypoint vocabulary depends on the expert.** ViTPose+ is a single backbone with six
dataset-specific expert heads. The checkpoint's ``id2label`` describes COCO *humans* -
wrists and ankles - because COCO is expert 0. Passing ``dataset_index=3`` selects the
AP-10K expert, and the same 17 output channels then mean the animal keypoints in
``AP10K_KEYPOINTS``. The label map in the config is not corrected for this, so trusting it
would silently mislabel every keypoint. The mapping here is asserted against a real dog in
``tests/test_pose.py``.

**Confidence is per-keypoint and it matters.** Quadruped pose models are trained largely on
standing side-views; a sitting or head-on dog yields plausible-looking but wrong landmarks.
Everything downstream gates on these scores, and the project's rule is that an unmeasured
value is ``None`` rather than a guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import structlog
from PIL import Image

from app.config import get_settings
from app.cv.geometry import Box

logger = structlog.get_logger(__name__)

#: AP-10K's 17 keypoints, in the channel order the AP-10K expert emits them.
#: Source: the AP-10K dataset definition. Names are snake_case here because they become
#: ``Keypoint.name`` in the Evidence Packet and the LLM reads them.
AP10K_KEYPOINTS: tuple[str, ...] = (
    "left_eye",
    "right_eye",
    "nose",
    "neck",
    "tail_base",
    "left_shoulder",
    "left_elbow",
    "left_front_paw",
    "right_shoulder",
    "right_elbow",
    "right_front_paw",
    "left_hip",
    "left_knee",
    "left_back_paw",
    "right_hip",
    "right_knee",
    "right_back_paw",
)

#: Index of the AP-10K expert in the ViTPose+ MoE head.
#: Expert order is COCO, AIC, MPII, AP-10K, APT-36K, COCO-WholeBody.
AP10K_DATASET_INDEX = 3

#: Keypoints on the dog's left and right, paired for the asymmetry check.
LATERAL_PAIRS: tuple[tuple[str, str], ...] = (
    ("left_eye", "right_eye"),
    ("left_shoulder", "right_shoulder"),
    ("left_elbow", "right_elbow"),
    ("left_front_paw", "right_front_paw"),
    ("left_hip", "right_hip"),
    ("left_knee", "right_knee"),
    ("left_back_paw", "right_back_paw"),
)


@dataclass(frozen=True)
class PosePoint:
    """One landmark in *pixels of the analysis image*.

    Pixels, not fractions: the packet is normalised on the way out, but morphometrics and
    contour work happen in pixel space alongside the mask, like the rest of the pipeline.
    """

    name: str
    x: float
    y: float
    confidence: float

    @property
    def xy(self) -> tuple[float, float]:
        return self.x, self.y


@dataclass(frozen=True)
class PoseResult:
    """Every landmark the model produced, with the model that produced them."""

    model_name: str
    points: tuple[PosePoint, ...]

    def get(self, name: str) -> PosePoint | None:
        for point in self.points:
            if point.name == name:
                return point
        return None

    def confident(self, name: str, floor: float) -> PosePoint | None:
        """The named point, or ``None`` if it is missing or below ``floor``.

        This is the gate every measurement goes through. Returning ``None`` rather than a
        low-confidence point is what stops a guessed landmark becoming a real-looking
        number in the packet.
        """
        point = self.get(name)
        if point is None or point.confidence < floor:
            return None
        return point

    def mean_confidence(self) -> float:
        if not self.points:
            return 0.0
        return float(np.mean([p.confidence for p in self.points]))

    def count_above(self, floor: float) -> int:
        return sum(1 for p in self.points if p.confidence >= floor)


class PoseEstimator:
    """A loaded ViTPose+ checkpoint. Owned by ``ModelManager``, like the other models."""

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        settings = get_settings()
        self.model_id = model_id or settings.pose_model
        self.dataset_index = settings.pose_dataset_index
        self._cache_dir = str(settings.model_cache_dir)
        self._device = device
        self._model: Any = None
        self._processor: Any = None

    def load(self) -> PoseEstimator:
        import torch
        from transformers import AutoProcessor, VitPoseForPoseEstimation

        settings = get_settings()
        if self._device is None:
            self._device = "cuda" if (settings.prefer_gpu and torch.cuda.is_available()) else "cpu"

        self._processor = AutoProcessor.from_pretrained(self.model_id, cache_dir=self._cache_dir)
        # The transformers torch wrapper has incompatible static overloads for ``to``;
        # the runtime model remains safe behind the optional dependency boundary.
        model: Any = VitPoseForPoseEstimation.from_pretrained(self.model_id, cache_dir=self._cache_dir)
        model.eval()
        model.to(self._device)
        self._model = model
        logger.info("pose.loaded", model=self.model_id, device=self._device)
        return self

    def release(self) -> None:
        self._model = None
        self._processor = None

    @property
    def device(self) -> str:
        return self._device or "cpu"

    def estimate(self, image: Image.Image, box: Box) -> PoseResult:
        """Locate the dog's landmarks inside ``box``.

        ``box`` is the detection box in pixels; ViTPose is a top-down model, so it needs
        one. Returned coordinates are in pixels of ``image``, not of the crop.
        """
        import torch

        if self._model is None or self._processor is None:
            raise RuntimeError("PoseEstimator.load() must be called before estimate()")

        # transformers wants boxes as [x, y, w, h], one list per image.
        boxes = [[[box.x1, box.y1, box.width, box.height]]]
        inputs = self._processor(image, boxes=boxes, return_tensors="pt").to(self._device)

        dataset_index = torch.tensor([self.dataset_index], device=self._device)
        with torch.inference_mode():
            outputs = self._model(**inputs, dataset_index=dataset_index)

        results = self._processor.post_process_pose_estimation(outputs, boxes=boxes)
        if not results or not results[0]:
            logger.warning("pose.no_output", model=self.model_id)
            return PoseResult(model_name=self.model_id, points=())

        pose = results[0][0]
        keypoints = np.asarray(pose["keypoints"], dtype=float)
        scores = np.asarray(pose["scores"], dtype=float)

        if keypoints.shape[0] != len(AP10K_KEYPOINTS):
            # A different expert or a changed checkpoint would land here rather than
            # silently relabelling landmarks.
            raise RuntimeError(
                f"pose model returned {keypoints.shape[0]} keypoints, "
                f"expected {len(AP10K_KEYPOINTS)} for AP-10K"
            )

        points = tuple(
            PosePoint(
                name=name,
                x=float(keypoints[i][0]),
                y=float(keypoints[i][1]),
                confidence=float(np.clip(scores[i], 0.0, 1.0)),
            )
            for i, name in enumerate(AP10K_KEYPOINTS)
        )
        return PoseResult(model_name=self.model_id, points=points)


__all__ = [
    "AP10K_DATASET_INDEX",
    "AP10K_KEYPOINTS",
    "LATERAL_PAIRS",
    "PoseEstimator",
    "PosePoint",
    "PoseResult",
]
