from PIL import Image

from app.registry.matching import embedding, similarity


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
