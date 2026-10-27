"""Local OCR for scanned documents. Master prompt Task 3.2, requirement 6.

OCR converts a document image into text, on-device, using RapidOCR (the ONNX-Runtime port
of PaddleOCR's PP-OCR models) - see ``ARCHITECTURE.md`` section 6.1 for the selection and
the test result.

The import is lazy: ``rapidocr``/``onnxruntime`` are heavyweight and only needed when a
document is actually scanned, and the test suite stubs this module rather than loading the
models. If the library is missing, ``ocr_available()`` reports False and callers return a
clear error instead of crashing. Before recognition, a second, contrast-enhanced image
variant is tried as well; this helps with phone photos, faint print, and uneven lighting
without sending anything outside the local backend.

Handwriting is NOT claimed reliable. PP-OCR models are trained primarily on printed text;
low-confidence or empty reads are surfaced (``unreadable`` / ``confidence``) so the owner
can review them, and nothing here turns a machine read into a verified fact (master prompt
Rule 6: extraction is not verification).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from functools import lru_cache


@dataclass
class OcrResult:
    text: str | None
    confidence: float | None
    unreadable: bool


class OcrUnavailableError(RuntimeError):
    """RapidOCR is not installed. Distinct from a per-document read failure."""


@lru_cache(maxsize=1)
def _engine():
    from rapidocr import RapidOCR  # noqa: PLC0415 - lazy, heavyweight optional dependency

    return RapidOCR()


def ocr_available() -> bool:
    """True if the OCR engine can be constructed (rapidocr is installed)."""
    try:
        _engine()
        return True
    except ImportError:
        return False


def ocr_document(image_bytes: bytes) -> OcrResult:
    """Run OCR over a single page image and return the recovered text and confidence.

    ``confidence`` is the mean of the per-line recognition scores (``None`` when no text was
    recovered). ``unreadable`` is True when OCR recovered no text at all - a genuinely blank
    image, an unsupported encoding, or a failure to find any characters.

    Raises:
        OcrUnavailableError: if rapidocr is not installed.
    """
    try:
        engine = _engine()
    except ImportError as exc:
        raise OcrUnavailableError(
            "OCR is not available on this device: rapidocr is not installed."
        ) from exc

    import numpy as np  # noqa: PLC0415 - only needed when actually scanning
    from PIL import Image  # noqa: PLC0415

    with Image.open(io.BytesIO(image_bytes)) as image:
        array = np.asarray(image.convert("RGB"))

    # Keep the original as the first pass: enhancement is a fallback, not a replacement,
    # because thresholding can erase coloured stamps or fine handwriting.
    variants = [array]
    try:
        import cv2  # noqa: PLC0415 - optional at import time, required by the project runtime
        gray = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
        # OCR engines generally perform better when small phone photos are enlarged.
        if min(gray.shape[:2]) < 1400:
            gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        # Local contrast handles shadows and yellow/grey paper better than global thresholding.
        enhanced = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        variants.append(enhanced)
    except ImportError:
        pass
    except (cv2.error, ValueError):
        # OCR remains usable if an optional image operation cannot process an unusual image.
        pass

    results = [_recognize(engine, variant) for variant in variants]
    readable = [result for result in results if not result.unreadable]
    if not readable:
        return OcrResult(text=None, confidence=None, unreadable=True)
    # Confidence is the primary signal; text length breaks ties in favour of a fuller read.
    return max(readable, key=lambda result: (result.confidence or 0.0, len(result.text or "")))


def _recognize(engine, image) -> OcrResult:
    output = engine(image)
    texts = list(output.txts) if output is not None and output.txts is not None else []
    if not texts:
        return OcrResult(text=None, confidence=None, unreadable=True)

    text = "\n".join(str(t).strip() for t in texts if str(t).strip())
    scores = [float(s) for s in output.scores] if output.scores is not None else []
    confidence = (sum(scores) / len(scores)) if scores else None
    return OcrResult(text=text or None, confidence=confidence, unreadable=not bool(text))


__all__ = ["OcrResult", "OcrUnavailableError", "ocr_available", "ocr_document"]
