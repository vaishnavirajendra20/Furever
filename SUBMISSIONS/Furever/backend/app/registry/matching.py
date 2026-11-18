"""Dog-aware visual retrieval for the shared street-dog registry.

The registry compares the dog, not the scene around the dog. RT-DETR confirms that the
upload contains a dog and crops it away from the background; a local ConvNeXt descriptor
then represents the crop. Matching remains retrieval only and never silently merges an
identity.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from threading import Lock
from typing import Any, Protocol, cast

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from app.config import get_settings
from app.cv import coco
from app.cv.detector import Detector
from app.imaging import metrics as metrics_module
from app.imaging import thresholds

ENCODER_VERSION = "convnext-tiny-dog-reid-v1"
MATCH_THRESHOLD = 0.72
MATCH_MARGIN = 0.06


class DogImageRejected(ValueError):
    """The upload cannot be used for dog identity retrieval."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class IdentificationModelUnavailable(RuntimeError):
    """The machine is missing the local weights needed for production matching."""


class _EmbeddingEncoder(Protocol):
    def forward_features(self, batch: Any) -> Any: ...

    def forward_head(self, features: Any, *, pre_logits: bool = False) -> Any: ...


@dataclass(frozen=True)
class PreparedDogImage:
    crop: Image.Image
    dog_confidence: float


_detector: Detector | None = None
_detector_lock = Lock()
_encoder: _EmbeddingEncoder | None = None
_encoder_device: str | None = None
_encoder_lock = Lock()


def _get_detector() -> Detector:
    global _detector
    if _detector is None:
        with _detector_lock:
            if _detector is None:
                try:
                    _detector = Detector().load()
                except Exception as exc:  # pragma: no cover - machine/model dependent
                    raise IdentificationModelUnavailable(
                        "The dog detector is not ready. Run the model setup before using the registry."
                    ) from exc
    return _detector


def prepare_dog_image(image: Image.Image) -> PreparedDogImage:
    """Validate the subject and return a background-reduced dog crop."""
    detector = _get_detector()
    rgb = image.convert("RGB")
    detections = detector.detect(rgb)
    dogs = [item for item in detections if item.label == coco.DOG]
    if not dogs:
        raise DogImageRejected(
            "not_a_dog",
            "We could not find a dog in that photo. Upload a clear photo where the dog is visible.",
        )

    dogs.sort(key=lambda item: item.score, reverse=True)
    best = dogs[0]
    if len(dogs) > 1:
        second = dogs[1]
        # A second similarly sized dog makes automatic identity unsafe. A tiny dog in the
        # far background is allowed when the primary subject is clearly dominant.
        if second.score >= best.score - 0.08 and second.box.area >= best.box.area * 0.24:
            raise DogImageRejected(
                "multiple_dogs",
                "This photo contains more than one prominent dog. Crop the dog you want to identify and try again.",
            )

    settings = get_settings()
    frame_area = float(rgb.width * rgb.height)
    if frame_area and best.box.area / frame_area < settings.min_subject_coverage:
        raise DogImageRejected(
            "subject_too_small",
            "The dog is too small in this photo to identify safely. Move closer or crop less and try again.",
        )

    used = best.box.expanded(0.12, rgb.width, rgb.height)
    crop = rgb.crop(used.to_pixels())
    verdict = thresholds.assess(metrics_module.measure(crop))
    if not verdict.usable:
        reason = thresholds.describe(verdict)
        if verdict.guidance:
            reason = f"{reason} {verdict.guidance}"
        raise DogImageRejected("needs_better_photo", f"The dog photo is not clear enough. {reason}")
    return PreparedDogImage(crop=crop, dog_confidence=round(best.score, 4))


def _load_encoder() -> tuple[_EmbeddingEncoder, str]:
    global _encoder, _encoder_device
    if _encoder is not None and _encoder_device is not None:
        return _encoder, _encoder_device
    with _encoder_lock:
        if _encoder is not None and _encoder_device is not None:
            return _encoder, _encoder_device
        settings = get_settings()
        checkpoint = settings.breed_checkpoint_path
        if not checkpoint.exists():
            raise IdentificationModelUnavailable(
                "The dog identification model is not installed. Run the project model setup first."
            )
        try:
            import timm
            import torch
        except Exception as exc:  # pragma: no cover - dependency dependent
            raise IdentificationModelUnavailable(
                "The dog identification runtime is not installed. Re-run project setup."
            ) from exc

        device = "cuda" if settings.prefer_gpu and torch.cuda.is_available() else "cpu"
        checkpoint_data = torch.load(checkpoint, map_location=device, weights_only=False)
        model = timm.create_model(
            checkpoint_data["arch"], num_classes=len(checkpoint_data["classes"]), pretrained=False
        )
        model.load_state_dict(checkpoint_data["state_dict"])
        model.to(device).eval()
        encoder = cast(_EmbeddingEncoder, model)
        _encoder = encoder
        _encoder_device = device
        return encoder, device


def _deep_embedding(image: Image.Image) -> list[float]:
    try:
        import torch
        import torch.nn.functional as functional
        from torchvision import transforms
    except Exception as exc:  # pragma: no cover - dependency dependent
        raise IdentificationModelUnavailable(
            "The dog identification runtime is not installed. Re-run project setup."
        ) from exc

    model, device = _load_encoder()
    transform = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        ]
    )
    source = image.convert("RGB")
    batch = torch.stack([transform(source), transform(ImageOps.mirror(source))]).to(device)
    with torch.inference_mode():
        features = model.forward_head(model.forward_features(batch), pre_logits=True)
        features = functional.normalize(features, dim=1).mean(dim=0)
        features = functional.normalize(features, dim=0).detach().cpu().tolist()
    return [round(float(value), 6) for value in features]


def _classical_embedding(image: Image.Image) -> list[float]:
    """Deterministic fallback used only when the neural checkpoint is unavailable."""
    resized = image.convert("RGB").resize((16, 16))
    pixels = [
        cast(tuple[int, int, int], resized.getpixel((x, y)))
        for y in range(16)
        for x in range(16)
    ]
    values = [p[channel] / 255.0 for channel in range(3) for p in pixels]
    edges = resized.convert("L").filter(ImageFilter.FIND_EDGES)
    values.extend(
        cast(int, edges.getpixel((x, y))) / 255.0 for y in range(16) for x in range(16)
    )
    return [round(v, 4) for v in values]


def embedding(image: Image.Image) -> list[float]:
    """Return a normalized dog descriptor, with a deterministic fallback for tests."""
    try:
        return _deep_embedding(image)
    except IdentificationModelUnavailable:
        return _classical_embedding(image)


def production_embedding(image: Image.Image) -> list[float]:
    """Return the neural descriptor required by the public registry API."""
    return _deep_embedding(image)


def serialise(vector: list[float]) -> str:
    return json.dumps(vector, separators=(",", ":"))


def similarity(left: list[float], right: list[float]) -> float:
    """Cosine similarity for normalized descriptors, clamped to [0, 1]."""
    if len(left) != len(right) or not left:
        return 0.0
    left_array = np.asarray(left, dtype=np.float32)
    right_array = np.asarray(right, dtype=np.float32)
    left_norm = float(np.linalg.norm(left_array))
    right_norm = float(np.linalg.norm(right_array))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    score = float(np.dot(left_array, right_array) / (left_norm * right_norm))
    return round(max(0.0, min(1.0, score)), 6)


__all__ = [
    "ENCODER_VERSION",
    "IdentificationModelUnavailable",
    "MATCH_MARGIN",
    "MATCH_THRESHOLD",
    "DogImageRejected",
    "PreparedDogImage",
    "embedding",
    "production_embedding",
    "prepare_dog_image",
    "serialise",
    "similarity",
]
