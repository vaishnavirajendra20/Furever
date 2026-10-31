import pytest
from PIL import Image

from app.cv.detector import DetectedObject
from app.cv.geometry import Box
from app.registry import matching
from app.registry.matching import DogImageRejected, embedding, prepare_dog_image, similarity


def test_embedding_is_fixed_and_reproducible() -> None:
    image = Image.new("RGB", (40, 20), (120, 80, 40))
    first = embedding(image)
    assert len(first) >= 768
    assert first == embedding(image)


def test_similarity_is_one_for_same_photo_and_low_for_different_colour() -> None:
    dog = Image.new("RGB", (20, 20), (180, 120, 60))
    other = Image.new("RGB", (20, 20), (5, 220, 240))
    assert similarity(embedding(dog), embedding(dog)) == 1.0
    assert similarity(embedding(dog), embedding(other)) < 0.75


def test_dramatically_different_images_do_not_reach_match_threshold() -> None:
    warm_dog_photo = Image.new("RGB", (80, 80), (180, 120, 60))
    blue_sky_photo = Image.new("RGB", (80, 80), (5, 220, 240))
    assert similarity(embedding(warm_dog_photo), embedding(blue_sky_photo)) < 0.75


def test_old_descriptor_length_cannot_match_neural_descriptor() -> None:
    assert similarity([0.5] * 1024, [0.5] * 768) == 0.0


class _Detector:
    def __init__(self, detections: list[DetectedObject]) -> None:
        self.detections = detections

    def detect(self, image: Image.Image) -> list[DetectedObject]:
        return self.detections


def test_registry_rejects_multiple_prominent_dogs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        matching,
        "_get_detector",
        lambda: _Detector(
            [
                DetectedObject("dog", 0.90, Box(10, 10, 190, 190)),
                DetectedObject("dog", 0.86, Box(210, 10, 390, 190)),
            ]
        ),
    )
    with pytest.raises(DogImageRejected, match="more than one prominent dog") as exc:
        prepare_dog_image(Image.new("RGB", (400, 200), "orange"))
    assert exc.value.code == "multiple_dogs"


def test_registry_rejects_a_dog_that_is_too_small_in_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        matching,
        "_get_detector",
        lambda: _Detector([DetectedObject("dog", 0.90, Box(0, 0, 20, 20))]),
    )
    with pytest.raises(DogImageRejected) as exc:
        prepare_dog_image(Image.new("RGB", (400, 400), "orange"))
    assert exc.value.code == "subject_too_small"


def test_registry_rejects_a_clear_detection_with_unusable_crop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        matching,
        "_get_detector",
        lambda: _Detector([DetectedObject("dog", 0.90, Box(20, 20, 380, 180))]),
    )
    with pytest.raises(DogImageRejected) as exc:
        prepare_dog_image(Image.new("RGB", (400, 200), "black"))
    assert exc.value.code == "needs_better_photo"
