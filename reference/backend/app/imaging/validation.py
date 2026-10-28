"""Upload validation - the first line of defence, before anything is decoded.

Everything here runs on untrusted input, so the ordering matters: cheap structural checks
first, decode last, and never trust anything the client tells us.

In particular the declared ``Content-Type`` is ignored entirely. A browser will happily
send ``image/jpeg`` for a file that is not one, and an attacker will do so deliberately.
The magic bytes are what decide.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from PIL import Image

# Pillow refuses to decode images beyond this many pixels, raising DecompressionBombError.
# A "decompression bomb" is a small file that expands to an enormous bitmap - a 10 KB PNG
# can declare 50000x50000, which is 10 GB of RAM once decoded.
#
# 80 MP is generous: a 100 MP phone camera is beyond anything this application needs, and
# the analysis copy is downscaled to a 1024 px long edge regardless.
MAX_DECODED_PIXELS = 80_000_000

MAX_UPLOAD_BYTES = 15 * 1024 * 1024


class ImageFormat(StrEnum):
    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    HEIF = "heif"
    GIF = "gif"
    BMP = "bmp"
    TIFF = "tiff"


class RejectionCode(StrEnum):
    """Why an upload was refused. Each maps to user-facing copy in ``REJECTION_MESSAGES``."""

    EMPTY = "empty"
    TOO_LARGE = "too_large"
    UNKNOWN_FORMAT = "unknown_format"
    UNSUPPORTED_FORMAT = "unsupported_format"
    CORRUPT = "corrupt"
    TOO_MANY_PIXELS = "too_many_pixels"
    ANIMATED = "animated"


#: User-facing text. Specific and actionable - "Something went wrong" is not acceptable
#: copy anywhere in this application (UI_SPEC.md section 7).
REJECTION_MESSAGES: dict[RejectionCode, str] = {
    RejectionCode.EMPTY: "That file is empty. Please choose a photo.",
    RejectionCode.TOO_LARGE: (
        f"That photo is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB. "
        "Try a smaller version, or one taken at a lower resolution."
    ),
    RejectionCode.UNKNOWN_FORMAT: (
        "That does not look like an image file. Please upload a JPG, PNG, WebP or HEIC photo."
    ),
    RejectionCode.UNSUPPORTED_FORMAT: (
        "That image format is not supported. Please upload a JPG, PNG, WebP or HEIC photo."
    ),
    RejectionCode.CORRUPT: (
        "That photo could not be opened - the file may be damaged. "
        "Try saving it again, or use a different photo."
    ),
    RejectionCode.TOO_MANY_PIXELS: (
        "That photo is too large to process. Please use a smaller version."
    ),
    RejectionCode.ANIMATED: (
        "That looks like an animation. Please upload a still photo instead."
    ),
}

#: Formats we accept for analysis. GIF, BMP and TIFF are recognised by the sniffer so we
#: can give a precise message, but are not accepted - they are essentially never what a
#: phone produces, and supporting them widens the decode surface for no benefit.
ACCEPTED_FORMATS = frozenset({ImageFormat.JPEG, ImageFormat.PNG, ImageFormat.WEBP, ImageFormat.HEIF})

# (offset, signature, format). Checked in order.
_MAGIC: tuple[tuple[int, bytes, ImageFormat], ...] = (
    (0, b"\xff\xd8\xff", ImageFormat.JPEG),
    (0, b"\x89PNG\r\n\x1a\n", ImageFormat.PNG),
    (0, b"GIF87a", ImageFormat.GIF),
    (0, b"GIF89a", ImageFormat.GIF),
    (0, b"BM", ImageFormat.BMP),
    (0, b"II*\x00", ImageFormat.TIFF),
    (0, b"MM\x00*", ImageFormat.TIFF),
)

# RIFF....WEBP and ....ftypheic / ftypmif1 need a second check at offset 8.
_RIFF = b"RIFF"
_WEBP = b"WEBP"
_HEIF_BRANDS = (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypmsf1", b"ftypheim", b"ftypavif")


class UploadRejected(Exception):
    """An upload failed validation. Carries a code and user-facing message."""

    def __init__(self, code: RejectionCode) -> None:
        self.code = code
        self.message = REJECTION_MESSAGES[code]
        super().__init__(self.message)


@dataclass(frozen=True)
class ValidatedUpload:
    data: bytes
    format: ImageFormat
    size_bytes: int


def sniff_format(data: bytes) -> ImageFormat | None:
    """Identify the format from its magic bytes. Returns None if unrecognised."""
    if len(data) < 12:
        return None

    for offset, signature, fmt in _MAGIC:
        if data[offset : offset + len(signature)] == signature:
            return fmt

    if data[0:4] == _RIFF and data[8:12] == _WEBP:
        return ImageFormat.WEBP

    # HEIC/AVIF: a box-structured file whose brand sits at offset 4.
    if any(data[4:12].startswith(brand) for brand in _HEIF_BRANDS):
        return ImageFormat.HEIF

    return None


def validate_upload(data: bytes, *, max_bytes: int = MAX_UPLOAD_BYTES) -> ValidatedUpload:
    """Check an uploaded file without fully decoding it.

    Args:
        data: The raw uploaded bytes.
        max_bytes: Size ceiling.

    Returns:
        The validated upload with its detected format.

    Raises:
        UploadRejected: with a specific code and user-facing message.
    """
    if not data:
        raise UploadRejected(RejectionCode.EMPTY)

    if len(data) > max_bytes:
        raise UploadRejected(RejectionCode.TOO_LARGE)

    fmt = sniff_format(data)
    if fmt is None:
        raise UploadRejected(RejectionCode.UNKNOWN_FORMAT)

    if fmt not in ACCEPTED_FORMATS:
        # GIF gets its own message - an animated GIF is a plausible honest mistake,
        # unlike a BMP.
        raise UploadRejected(
            RejectionCode.ANIMATED if fmt is ImageFormat.GIF else RejectionCode.UNSUPPORTED_FORMAT
        )

    return ValidatedUpload(data=data, format=fmt, size_bytes=len(data))


def guard_pixel_count(image: Image.Image, *, max_pixels: int = MAX_DECODED_PIXELS) -> None:
    """Reject an image whose dimensions would consume an unreasonable amount of memory.

    Pillow has its own bomb protection, but it only warns by default and its threshold is
    not ours. Checking explicitly against ``image.size`` costs nothing, because the header
    is parsed lazily before any pixel data is read.
    """
    width, height = image.size
    if width * height > max_pixels:
        raise UploadRejected(RejectionCode.TOO_MANY_PIXELS)


__all__ = [
    "ACCEPTED_FORMATS",
    "MAX_DECODED_PIXELS",
    "MAX_UPLOAD_BYTES",
    "REJECTION_MESSAGES",
    "ImageFormat",
    "RejectionCode",
    "UploadRejected",
    "ValidatedUpload",
    "guard_pixel_count",
    "sniff_format",
    "validate_upload",
]
