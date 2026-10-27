"""PROTECTED TEST - do not skip, weaken or delete.

This suite enforces the project's central architectural rule: the LLM never receives the
image. Breed identification must come from the computer-vision pipeline so that results
are attributable, calibrated and debuggable. See PROJECT_ROADMAP.md section 1.1 and
PROJECT_STATE.md section 4.5.

If a change here starts failing, the correct response is to fix the calling code. It is
never to relax the guard.
"""

from __future__ import annotations

import base64

import pytest

from app.llm.client import OllamaClient
from app.llm.guard import (
    ImagePayloadError,
    assert_no_image_data,
    assert_text_only_model,
)
from app.schemas.evidence import (
    BreedCandidate,
    BreedDecision,
    BreedPrediction,
    EvidencePacket,
    ImageQuality,
)

pytestmark = pytest.mark.protected


# -- things that must be refused ---------------------------------------------------------


def test_rejects_raw_jpeg_bytes() -> None:
    jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 100
    with pytest.raises(ImagePayloadError, match="raw image bytes"):
        assert_no_image_data({"prompt": "identify this", "data": jpeg})


def test_rejects_raw_png_bytes() -> None:
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
    with pytest.raises(ImagePayloadError, match="raw image bytes"):
        assert_no_image_data(png)


def test_rejects_data_uri() -> None:
    payload = {"prompt": "look at data:image/png;base64,iVBORw0KGgo= and tell me the breed"}
    with pytest.raises(ImagePayloadError, match="data:image/"):
        assert_no_image_data(payload)


def test_rejects_base64_blob() -> None:
    blob = base64.b64encode(b"x" * 2048).decode()
    with pytest.raises(ImagePayloadError, match="base64"):
        assert_no_image_data({"prompt": blob})


@pytest.mark.parametrize(
    "path",
    [
        "uploads/abc123.jpg",
        r"E:\IVP\uploads\dog.png",
        "/tmp/session/photo.heic",
        "the file is at ./data/img_0042.jpeg",
    ],
)
def test_rejects_image_paths(path: str) -> None:
    with pytest.raises(ImagePayloadError, match="path to an image"):
        assert_no_image_data({"prompt": path})


@pytest.mark.parametrize("key", ["images", "image", "image_url", "image_data", "img", "pixels"])
def test_rejects_multimodal_keys(key: str) -> None:
    """Ollama's own multimodal channel. Its presence is an immediate failure."""
    with pytest.raises(ImagePayloadError, match="multimodal key"):
        assert_no_image_data({"model": "qwen2.5:7b", key: ["anything"]})


def test_rejects_nested_violation() -> None:
    """The guard must recurse - a violation three levels down is still a violation."""
    payload = {
        "model": "qwen2.5:7b",
        "options": {"context": {"extra": [{"images": ["x"]}]}},
    }
    with pytest.raises(ImagePayloadError):
        assert_no_image_data(payload)


def test_error_names_the_location() -> None:
    """The message must point at the offending field, or debugging is guesswork."""
    with pytest.raises(ImagePayloadError, match=r"payload\.options\.blob"):
        assert_no_image_data({"options": {"blob": "data:image/png;base64,AAAA"}})


@pytest.mark.parametrize(
    "model",
    ["llava:13b", "bakllava", "llama3.2-vision:11b", "qwen2-vl:7b", "moondream", "minicpm-v"],
)
def test_rejects_vision_models(model: str) -> None:
    with pytest.raises(ImagePayloadError, match="accepts image input"):
        assert_text_only_model(model)


def test_client_refuses_vision_model_at_construction() -> None:
    """Fail when the client is built, not on first request - a later failure could ship."""
    with pytest.raises(ImagePayloadError):
        OllamaClient(model="llava:13b")


# -- things that must be allowed ---------------------------------------------------------


def test_allows_a_normal_evidence_packet() -> None:
    """The real payload shape must pass cleanly, or the guard is useless in practice."""
    packet = EvidencePacket(
        image_quality=ImageQuality(usable=True, width=1920, height=1080, blur_score=142.3),
        breed_prediction=BreedPrediction(
            model_version="convnext_tiny_v1",
            top_1=BreedCandidate(breed="beagle", probability=0.68),
            alternatives=[BreedCandidate(breed="harrier", probability=0.14)],
            calibrated=True,
            decision=BreedDecision.CONFIDENT,
        ),
    )
    payload = {
        "model": "qwen2.5:7b-instruct-q4_K_M",
        "prompt": "Verify this prediction.",
        "evidence": packet.model_dump(mode="json"),
    }
    assert_no_image_data(payload)  # must not raise


@pytest.mark.parametrize(
    "model", ["qwen2.5:7b-instruct-q4_K_M", "llama3.1:8b-instruct-q4_K_M", "qwen2.5:3b"]
)
def test_allows_text_models(model: str) -> None:
    assert_text_only_model(model)


def test_allows_uuids_and_hashes() -> None:
    """Guard against false positives - these look base64-ish but are legitimate."""
    assert_no_image_data(
        {
            "analysis_id": "3f2a1b4c-9d8e-4f7a-b6c5-1e2d3c4b5a69",
            "model_version": "convnext_tiny_stanforddogs_v3",
            "checksum": "a" * 64,
        }
    )


def test_allows_breed_words_containing_image_like_text() -> None:
    """'...jpeg' inside prose is not a path. Real evidence text must survive."""
    assert_no_image_data({"prompt": "The coat is short. Photo quality was acceptable."})


# -- the packet itself carries no pixels -------------------------------------------------


def test_evidence_packet_has_no_image_fields() -> None:
    """A structural check on the schema, not just on one instance.

    If someone adds an ``image_path`` or ``thumbnail`` field to the packet, this fails
    before any payload is ever built.
    """
    forbidden = {"image", "images", "image_path", "image_bytes", "source_path", "thumbnail", "pixels", "photo"}
    fields = set(EvidencePacket.model_fields)
    assert not (fields & forbidden), f"Evidence packet gained an image-bearing field: {fields & forbidden}"


def test_serialised_packet_passes_the_guard() -> None:
    """Whatever the packet serialises to must always be safe to send."""
    packet = EvidencePacket(image_quality=ImageQuality(usable=True))
    assert_no_image_data(packet.model_dump(mode="json"))
