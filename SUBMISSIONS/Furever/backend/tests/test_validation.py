"""Upload validation tests.

Everything here runs on untrusted input, so the tests are adversarial by design: files that
lie about their type, files that are truncated, and files engineered to exhaust memory.
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image

from app.imaging.validation import (
    ImageFormat,
    RejectionCode,
    UploadRejected,
    guard_pixel_count,
    sniff_format,
    validate_upload,
)

FORMATS_DIR = Path(__file__).parent / "fixtures" / "formats"


def _encode(fmt: str, size: tuple[int, int] = (64, 48)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 90, 60)).save(buffer, format=fmt)
    return buffer.getvalue()


# -- format sniffing ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fmt", "expected"),
    [("JPEG", ImageFormat.JPEG), ("PNG", ImageFormat.PNG), ("WEBP", ImageFormat.WEBP)],
)
def test_sniffs_common_formats(fmt: str, expected: ImageFormat) -> None:
    assert sniff_format(_encode(fmt)) is expected


def test_sniffs_heic_fixture() -> None:
    """iPhones default to HEIC, so this is a large share of real uploads."""
    data = (FORMATS_DIR / "photo.heic").read_bytes()
    assert sniff_format(data) is ImageFormat.HEIF


def test_sniffs_gif() -> None:
    assert sniff_format((FORMATS_DIR / "animated.gif").read_bytes()) is ImageFormat.GIF


def test_unrecognised_data_returns_none() -> None:
    assert sniff_format(b"this is not an image at all, not even close") is None


def test_short_input_returns_none() -> None:
    assert sniff_format(b"\xff\xd8") is None


# -- validation --------------------------------------------------------------------------


def test_accepts_jpeg() -> None:
    result = validate_upload(_encode("JPEG"))
    assert result.format is ImageFormat.JPEG
    assert result.size_bytes > 0


def test_rejects_empty() -> None:
    with pytest.raises(UploadRejected) as exc:
        validate_upload(b"")
    assert exc.value.code is RejectionCode.EMPTY


def test_rejects_oversized() -> None:
    with pytest.raises(UploadRejected) as exc:
        validate_upload(b"\xff\xd8\xff" + b"\x00" * 5000, max_bytes=1000)
    assert exc.value.code is RejectionCode.TOO_LARGE


def test_rejects_non_image() -> None:
    """A text file with a .jpg extension. The declared type is never trusted."""
    data = (FORMATS_DIR / "not_an_image.jpg").read_bytes()
    with pytest.raises(UploadRejected) as exc:
        validate_upload(data)
    assert exc.value.code is RejectionCode.UNKNOWN_FORMAT


def test_rejects_animated_gif_with_its_own_message() -> None:
    """An animated GIF is a plausible honest mistake and deserves a specific message."""
    data = (FORMATS_DIR / "animated.gif").read_bytes()
    with pytest.raises(UploadRejected) as exc:
        validate_upload(data)
    assert exc.value.code is RejectionCode.ANIMATED
    assert "animation" in exc.value.message.lower()


def test_every_rejection_has_actionable_text() -> None:
    """UI_SPEC section 7: 'Something went wrong' is not acceptable copy anywhere."""
    for code in RejectionCode:
        message = UploadRejected(code).message
        assert message
        assert message[0].isupper()
        assert message.rstrip().endswith((".", "!"))
        assert "something went wrong" not in message.lower()


# -- decode bomb -------------------------------------------------------------------------


def test_pixel_guard_rejects_a_bomb() -> None:
    """A small file declaring an enormous canvas must not be decoded."""
    with (
        Image.open(FORMATS_DIR / "decode_bomb.png") as img,
        pytest.raises(UploadRejected) as exc,
    ):
        guard_pixel_count(img, max_pixels=1_000_000)
    assert exc.value.code is RejectionCode.TOO_MANY_PIXELS


def test_pixel_guard_allows_a_normal_photo() -> None:
    with Image.open(FORMATS_DIR / "orientation_1.jpg") as img:
        guard_pixel_count(img)  # must not raise
