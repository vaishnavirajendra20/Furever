"""Part 6 task 12: load the trained, calibrated checkpoint and run it at inference time.

Mirrors `app/cv/pose.py`'s shape - a thin class the pipeline stage loads once through
`ModelManager` and calls per image - but the model itself, the temperature and the OOD
threshold all come from one checkpoint file (see `backend/scripts/evaluate_breed_classifier.py`'s
docstring for the checkpoint contract), not from settings: swapping the checkpoint is how
this project replaces the classifier, never a code change.

The image handed to `predict()` must be the same background-suppressed, margin-cropped
image the checkpoint was trained on (`app/cv/crops.background_suppressed` -
`SegmentationStage` already produces this as ``dog_crop_clean``) - a raw uncropped photo is
a distribution shift training never saw, exactly the failure `preprocess_breed_dataset.py`
exists to avoid.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from app.cv.breed_decision import ClassifierOutput
from app.cv.energy import energy_score
from app.schemas.evidence import BreedCandidate

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def logits_to_output(
    logits: np.ndarray,
    classes: list[str],
    temperature: float,
    ood_threshold: float,
    top_k_alternatives: int,
) -> ClassifierOutput:
    """Pure function from raw logits to a `ClassifierOutput` - separated from
    `BreedClassifier` so this can be unit-tested without loading a real model.
    """
    scaled = logits / temperature
    shifted = scaled - scaled.max()
    exp = np.exp(shifted)
    probs = exp / exp.sum()

    order = np.argsort(-probs)
    top_index = int(order[0])
    alt_indices = [int(i) for i in order[1 : 1 + top_k_alternatives]]

    top_1 = BreedCandidate(breed=classes[top_index], probability=round(float(probs[top_index]), 4))
    alternatives = tuple(
        BreedCandidate(breed=classes[i], probability=round(float(probs[i]), 4)) for i in alt_indices
    )
    # tune_ood_rejection.py chose ood_energy_threshold using energy_score(logits,
    # temperature) - the checkpoint's own calibration temperature, not raw logits - so
    # scoring here must match exactly or the stored threshold means something else.
    ood = float(energy_score(logits, temperature))

    return ClassifierOutput(top_1=top_1, alternatives=alternatives, ood_score=ood, ood_threshold=ood_threshold)


class BreedClassifier:
    """Loads one checkpoint; ``predict()`` turns a crop into a `ClassifierOutput`."""

    def __init__(self, checkpoint_path: Path, top_k_alternatives: int = 4) -> None:
        self._checkpoint_path = checkpoint_path
        self._top_k_alternatives = top_k_alternatives
        self._model: object | None = None
        self._classes: list[str] = []
        self._temperature = 1.0
        self._ood_threshold = float("inf")
        self._version = "unloaded"
        self._transform: object | None = None
        self._device = "cpu"

    def load(self) -> BreedClassifier:
        import timm
        import torch
        from torchvision import transforms

        if not self._checkpoint_path.exists():
            raise FileNotFoundError(
                f"no breed classifier checkpoint at {self._checkpoint_path} - "
                "train one (backend/scripts/train_breed_finetune.py) or set "
                "IVP_BREED_CHECKPOINT_PATH"
            )

        device = "cuda" if torch.cuda.is_available() else "cpu"
        ckpt = torch.load(self._checkpoint_path, map_location=device, weights_only=False)
        self._classes = ckpt["classes"]
        self._temperature = float(ckpt.get("temperature", 1.0))
        self._ood_threshold = float(ckpt.get("ood_energy_threshold", float("inf")))
        self._version = str(ckpt.get("version", "unknown"))

        model = timm.create_model(ckpt["arch"], num_classes=len(self._classes))
        model.load_state_dict(ckpt["state_dict"])
        model.to(device).eval()

        size = int(ckpt.get("input_size", 224))
        self._transform = transforms.Compose(
            [
                transforms.Resize((size, size)),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ]
        )
        self._model = model
        self._device = device
        return self

    def release(self) -> None:
        import torch

        self._model = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    @property
    def version(self) -> str:
        return self._version

    @property
    def calibrated(self) -> bool:
        return self._temperature != 1.0

    def predict(self, image: Image.Image) -> ClassifierOutput:
        import torch

        if self._model is None or self._transform is None:
            raise RuntimeError("BreedClassifier.load() must be called before predict()")

        tensor = self._transform(image.convert("RGB")).unsqueeze(0).to(self._device)  # type: ignore[operator]
        with torch.no_grad():
            logits = self._model(tensor).cpu().numpy()[0]  # type: ignore[operator]
        return logits_to_output(
            logits, self._classes, self._temperature, self._ood_threshold, self._top_k_alternatives
        )


__all__ = ["BreedClassifier", "logits_to_output"]
