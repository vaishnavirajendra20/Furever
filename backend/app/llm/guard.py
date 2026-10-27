"""Runtime enforcement of the project's central architectural rule: the LLM never sees the image.

Breed identification is the computer-vision pipeline's job. The reasoning layer receives an
``EvidencePacket`` and nothing else. This module is the runtime half of that guarantee - it
inspects every outbound LLM payload and refuses anything that could carry pixels.

The other two halves:

* **Type level** - ``app.llm.client.OllamaClient`` accepts prompts built from an
  ``EvidencePacket``; there is no code path from image storage to the prompt builder.
* **Test level** - ``tests/test_llm_guard.py`` is a protected test. It must never be
  skipped or deleted. See PROJECT_STATE.md section 4.5.

Why this is enforced in code rather than trusted to convention: the rule is easy to break
by accident (someone adds a debug field, someone passes the whole pipeline context) and the
breakage would be silent - the system would still produce answers, just architecturally
worthless ones that cannot be attributed or calibrated.
"""

from __future__ import annotations

import re
from typing import Any

# Ollama's own multimodal channel. Its presence in a payload is an immediate failure.
MULTIMODAL_KEYS = frozenset({"images", "image", "image_url", "image_data", "img", "pixels"})

# Model tags known to accept image input. Substring match, case-insensitive.
VISION_MODEL_MARKERS = (
    "llava",
    "bakllava",
    "moondream",
    "vision",
    "-vl",
    "vl-",
    "minicpm-v",
    "pixtral",
    "internvl",
    "cogvlm",
    "idefics",
)

_DATA_URI = re.compile(r"data:image/[a-z0-9.+-]+;base64,", re.IGNORECASE)

# A long unbroken base64-ish run. Real evidence text does not look like this; encoded
# image bytes do. The threshold is deliberately generous to avoid false positives on
# UUIDs, hashes and model version strings.
_BASE64_BLOB = re.compile(r"[A-Za-z0-9+/=]{512,}")

# Common image file extensions appearing in a path-like string.
_IMAGE_PATH = re.compile(
    r"[\w./\\:-]+\.(?:jpe?g|png|webp|heic|heif|bmp|tiff?|gif|avif)(?:[\"'\s]|$)",
    re.IGNORECASE,
)

# Magic bytes for the formats the upload layer accepts.
_MAGIC_PREFIXES = (
    b"\xff\xd8\xff",  # JPEG
    b"\x89PNG\r\n\x1a\n",  # PNG
    b"RIFF",  # WebP container
    b"GIF8",  # GIF
    b"BM",  # BMP
)


class ImagePayloadError(RuntimeError):
    """Raised when an outbound LLM payload contains, or might contain, image data.

    This is never recoverable by retrying. It means a caller has violated the
    architecture and the calling code must be fixed.
    """


def _fail(reason: str, where: str) -> None:
    raise ImagePayloadError(
        f"Refusing to send this payload to the LLM: {reason} (at {where}). "
        "The reasoning layer must receive an EvidencePacket only - never image data. "
        "See PROJECT_ROADMAP.md section 1.1."
    )


def _check_bytes(value: bytes, where: str) -> None:
    if any(value.startswith(p) for p in _MAGIC_PREFIXES):
        _fail("raw image bytes detected", where)
    _fail("binary payload - the LLM interface is text only", where)


def _check_str(value: str, where: str) -> None:
    if _DATA_URI.search(value):
        _fail("a data:image/ URI", where)
    if _BASE64_BLOB.search(value):
        _fail("a long base64 blob that may be encoded image data", where)
    if _IMAGE_PATH.search(value):
        _fail("a path to an image file", where)


def assert_no_image_data(payload: Any, *, path: str = "payload") -> None:
    """Recursively verify that ``payload`` carries no image data.

    Raises:
        ImagePayloadError: on the first violation found.
    """
    if isinstance(payload, (bytes, bytearray, memoryview)):
        _check_bytes(bytes(payload), path)

    elif isinstance(payload, str):
        _check_str(payload, path)

    elif isinstance(payload, dict):
        for key, value in payload.items():
            key_str = str(key)
            if key_str.lower() in MULTIMODAL_KEYS:
                _fail(f"the multimodal key {key_str!r}", path)
            assert_no_image_data(value, path=f"{path}.{key_str}")

    elif isinstance(payload, (list, tuple, set)):
        for index, item in enumerate(payload):
            assert_no_image_data(item, path=f"{path}[{index}]")

    # Numbers, booleans and None cannot carry an image.


def assert_text_only_model(model: str) -> None:
    """Refuse model tags known to accept image input.

    Using a vision model would not by itself leak the photograph, but it signals that
    someone intends to - and it removes the structural guarantee that they cannot.
    """
    lowered = model.lower()
    for marker in VISION_MODEL_MARKERS:
        if marker in lowered:
            raise ImagePayloadError(
                f"Refusing to use model {model!r}: it accepts image input. "
                "This project requires a text-only model so that breed identification "
                "provably comes from the CV pipeline. See PROJECT_ROADMAP.md section 1.1."
            )


__all__ = [
    "ImagePayloadError",
    "assert_no_image_data",
    "assert_text_only_model",
]
