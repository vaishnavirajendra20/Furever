"""Decode and normalise an uploaded photo.

Produces two copies:

* **working** - full resolution, orientation applied, metadata stripped. What later parts
  crop and segment from.
* **analysis** - downscaled to a 1024 px long edge. What the quality metrics and, later,
  the detector run on. Fixed-size input keeps metric thresholds comparable across photos
  of wildly different resolutions.

Two things here are load-bearing rather than cosmetic:

**EXIF orientation.** Phone cameras write the sensor image plus a rotation tag rather than
rotating the pixels. Ignore the tag and a portrait photo arrives sideways - which would
wreck body-proportion measurements in Part 4 and confuse the detector in Part 3.

**Metadata stripping.** Photos routinely carry GPS coordinates. The project's data policy
is ephemeral and privacy-preserving (PROJECT_STATE.md section 4.1), so location data is
removed at the door rather than trusted to be ignored later. Pillow's ``save`` drops EXIF
unless explicitly asked to keep it, but relying on a default for a privacy guarantee is
exactly the kind of thing that silently regresses - so it is asserted in the tests.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

import pillow_heif
from PIL import Image, ImageOps

from app.imaging.validation import (
    RejectionCode,
    UploadRejected,
    ValidatedUpload,
    guard_pixel_count,
)

# Teaches Pillow to open HEIC/HEIF. iPhones default to it, so without this a large share
# of real uploads would fail at decode.
pillow_heif.register_heif_opener()

#: Long-edge size for the analysis copy.
ANALYSIS_LONG_EDGE = 1024


@dataclass
class NormalisedImage:
    """A decoded, oriented, metadata-free photo in two sizes."""

    working: Image.Image
    analysis: Image.Image
    original_width: int
    original_height: int
    was_rotated: bool

    @property
    def analysis_scale(self) -> float:
        """Analysis pixels per working pixel. Needed to map coordinates back in Part 3."""
        return self.analysis.width / self.working.width


def _strip_metadata(image: Image.Image) -> Image.Image:
    """Return a copy carrying no EXIF, GPS, XMP or ICC payload.

    Rebuilding from raw pixel data is deliberate. Deleting known keys leaves whatever
    Pillow does not know about, and the point is to guarantee nothing survives rather than
    to remove the tags we happened to think of.
    """
    clean = Image.new(image.mode, image.size)
    clean.putdata(list(image.getdata()))
    return clean


def normalise(upload: ValidatedUpload) -> NormalisedImage:
    """Decode and normalise a validated upload.

    Raises:
        UploadRejected: if the file cannot be decoded or is implausibly large.
    """
    try:
        source = Image.open(io.BytesIO(upload.data))
        # Cheap: reads the header only, before any pixel data is allocated.
        guard_pixel_count(source)
        source.load()
    except UploadRejected:
        raise
    except Image.DecompressionBombError as exc:
        raise UploadRejected(RejectionCode.TOO_MANY_PIXELS) from exc
    except Exception as exc:
        # Pillow raises a wide variety of things on damaged files; they all mean the same
        # thing to the user.
        raise UploadRejected(RejectionCode.CORRUPT) from exc

    # Animation is a property of the file, not of its format. Rejecting only GIF let
    # animated WebP and APNG through, and they were silently analysed as their first
    # frame - a worse outcome than a clear refusal, because the user never learns why the
    # result describes half a second of a video.
    if getattr(source, "is_animated", False):
        raise UploadRejected(RejectionCode.ANIMATED)

    original_width, original_height = source.size

    # exif_transpose applies the orientation tag and returns an image without it.
    oriented = ImageOps.exif_transpose(source) or source
    was_rotated = oriented.size != source.size

    # Convert after transposing: paletted and CMYK images can behave oddly if converted
    # first. RGB throughout means every downstream stage sees three 8-bit channels.
    if oriented.mode != "RGB":
        oriented = oriented.convert("RGB")

    working = _strip_metadata(oriented)

    analysis = working.copy()
    analysis.thumbnail((ANALYSIS_LONG_EDGE, ANALYSIS_LONG_EDGE), Image.Resampling.LANCZOS)

    return NormalisedImage(
        working=working,
        analysis=analysis,
        original_width=original_width,
        original_height=original_height,
        was_rotated=was_rotated,
    )


def has_metadata(image: Image.Image) -> bool:
    """True if the image carries EXIF or an embedded colour profile.

    Used by the privacy test. A working copy must always return False.
    """
    exif = image.getexif()
    return bool(exif) or "icc_profile" in image.info or "exif" in image.info


__all__ = [
    "ANALYSIS_LONG_EDGE",
    "NormalisedImage",
    "has_metadata",
    "normalise",
]
