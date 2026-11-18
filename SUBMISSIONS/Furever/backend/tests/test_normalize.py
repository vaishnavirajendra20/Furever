"""Decoding and normalisation tests.

Two of these protect guarantees rather than behaviour:

* **EXIF orientation** - get this wrong and every portrait photo arrives sideways, which
  would corrupt the body-proportion measurements in Part 4 and confuse detection in Part 3.
* **Metadata stripping** - photos carry GPS. The ephemeral, privacy-preserving data policy
  means location must not survive the door.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from app.imaging.normalize import ANALYSIS_LONG_EDGE, has_metadata, normalise
from app.imaging.validation import RejectionCode, UploadRejected, validate_upload

FORMATS_DIR = Path(__file__).parent / "fixtures" / "formats"


def _normalise_file(name: str):
    return normalise(validate_upload((FORMATS_DIR / name).read_bytes()))


# -- EXIF orientation --------------------------------------------------------------------


@pytest.mark.parametrize("orientation", [1, 2, 3, 4, 5, 6, 7, 8])
def test_all_eight_exif_orientations_decode(orientation: int) -> None:
    result = _normalise_file(f"orientation_{orientation}.jpg")
    assert result.working.mode == "RGB"
    assert result.working.width > 0


@pytest.mark.parametrize("orientation", [5, 6, 7, 8])
def test_transposing_orientations_swap_the_axes(orientation: int) -> None:
    """Orientations 5-8 involve a 90 degree rotation, so a landscape source must come out
    portrait. This is the case that silently breaks if exif_transpose is ever dropped."""
    result = _normalise_file(f"orientation_{orientation}.jpg")
    assert result.was_rotated
    assert result.working.height > result.working.width


@pytest.mark.parametrize("orientation", [1, 2, 3, 4])
def test_non_transposing_orientations_keep_the_axes(orientation: int) -> None:
    result = _normalise_file(f"orientation_{orientation}.jpg")
    assert result.working.width > result.working.height


def test_orientation_tag_is_not_carried_forward() -> None:
    """Applying the rotation and keeping the tag would rotate the image twice downstream."""
    result = _normalise_file("orientation_6.jpg")
    assert result.working.getexif().get(0x0112) is None


# -- privacy -----------------------------------------------------------------------------


def test_gps_is_stripped() -> None:
    """The source carries GPS coordinates; the working copy must not."""
    source_bytes = (FORMATS_DIR / "with_gps.jpg").read_bytes()

    with Image.open(FORMATS_DIR / "with_gps.jpg") as original:
        assert original.getexif().get_ifd(0x8825), "fixture should contain GPS - regenerate it"

    result = normalise(validate_upload(source_bytes))
    assert not result.working.getexif().get_ifd(0x8825)
    assert not has_metadata(result.working)
    assert not has_metadata(result.analysis)


def test_camera_make_and_model_are_stripped() -> None:
    """Not just GPS - nothing identifying should survive."""
    result = _normalise_file("with_gps.jpg")
    exif = result.working.getexif()
    assert exif.get(0x010F) is None
    assert exif.get(0x0110) is None


# -- conversion --------------------------------------------------------------------------


def test_cmyk_is_converted_to_rgb() -> None:
    """Print-workflow JPEGs are CMYK. Every later stage assumes three 8-bit channels."""
    result = _normalise_file("cmyk.jpg")
    assert result.working.mode == "RGB"


def test_greyscale_is_converted_to_rgb() -> None:
    result = _normalise_file("greyscale_L.png")
    assert result.working.mode == "RGB"


def test_heic_decodes() -> None:
    result = _normalise_file("photo.heic")
    assert result.working.mode == "RGB"
    assert result.working.width > 0


def test_webp_decodes() -> None:
    assert _normalise_file("photo.webp").working.mode == "RGB"


# -- sizing ------------------------------------------------------------------------------


def test_analysis_copy_is_downscaled() -> None:
    result = _normalise_file("photo.webp")
    assert max(result.analysis.size) <= ANALYSIS_LONG_EDGE


def test_small_images_are_not_upscaled() -> None:
    """Upscaling would invent detail the quality metrics would then measure."""
    result = _normalise_file("orientation_1.jpg")
    assert result.analysis.size == result.working.size


def test_original_dimensions_are_recorded() -> None:
    result = _normalise_file("orientation_1.jpg")
    assert result.original_width == 400
    assert result.original_height == 260


# -- corruption --------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["corrupt_truncated.jpg", "corrupt_body.png"])
def test_corrupt_files_are_rejected_not_crashed(name: str) -> None:
    with pytest.raises(UploadRejected) as exc:
        _normalise_file(name)
    assert exc.value.code is RejectionCode.CORRUPT


def test_decode_bomb_is_rejected() -> None:
    with pytest.raises(UploadRejected) as exc:
        _normalise_file("decode_bomb.png")
    assert exc.value.code is RejectionCode.TOO_MANY_PIXELS


# -- animation ---------------------------------------------------------------------------


def _animated(fmt: str) -> bytes:
    """Three frames in whatever container. Built here rather than committed as a fixture."""
    import io

    frames = [Image.new("RGB", (120, 90), (30, 40, 90 + index * 20)) for index in range(3)]
    buffer = io.BytesIO()
    frames[0].save(
        buffer, format=fmt, save_all=True, append_images=frames[1:], duration=100, loop=0
    )
    return buffer.getvalue()


@pytest.mark.parametrize("fmt", ["WEBP", "PNG"])
def test_animated_uploads_are_rejected_whatever_the_container(fmt: str) -> None:
    """Animation is a property of the file, not of its format.

    Only GIF was refused, at the magic-byte stage. Animated WebP and APNG went straight
    through and were analysed as their first frame - a worse outcome than a refusal,
    because the user is never told why the result describes a fraction of a second.
    """
    with pytest.raises(UploadRejected) as caught:
        normalise(validate_upload(_animated(fmt)))

    assert caught.value.code is RejectionCode.ANIMATED


@pytest.mark.parametrize("fmt", ["WEBP", "PNG"])
def test_a_single_frame_file_in_the_same_container_is_fine(fmt: str) -> None:
    """The animation check must not catch ordinary still WebP and PNG uploads."""
    import io

    buffer = io.BytesIO()
    Image.new("RGB", (120, 90), (200, 180, 160)).save(buffer, format=fmt)

    assert normalise(validate_upload(buffer.getvalue())).working.size == (120, 90)
