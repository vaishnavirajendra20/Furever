"""Generate the synthetic image fixture set.

Part 2 needs roughly 60 images with known properties to calibrate quality thresholds
against and to prove the upload path handles every format and failure mode.

**These are synthetic, and that is a real limitation.** Gaussian blur is not camera shake;
a synthetic dark image is not a backlit dog at dusk. The thresholds derived from them are
provisional. Drop real photographs into ``fixtures/real/`` and re-run
``calibrate_thresholds.py`` - PROJECT_ROADMAP.md Part 3 is the planned point to redo this
against real images, measured on the detected dog rather than the whole frame.

What the synthetic set *is* good for: proving the metrics respond monotonically to a known
degradation, that the format handling works, and that nothing crashes.

Run::

    backend/.venv/Scripts/python.exe backend/scripts/generate_fixtures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pillow_heif
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

# Needed to *write* the HEIC fixture as well as read it. iPhones default to HEIC, so a
# large share of real uploads will be this format and it must be covered.
pillow_heif.register_heif_opener()

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "backend" / "tests" / "fixtures" / "generated"
FORMAT_DIR = REPO_ROOT / "backend" / "tests" / "fixtures" / "formats"
MANIFEST = OUT_DIR / "manifest.json"

BASE_SIZE = (1400, 1050)


def _texture(rng: np.random.Generator, size: tuple[int, int]) -> np.ndarray:
    """Build a photo-like base: smooth low-frequency colour plus fine detail.

    Real photographs have energy across many spatial frequencies. Flat colour or pure
    white noise would make the blur metrics behave nothing like they do on real images, so
    the base combines a blurred random field (broad shapes) with fine grain (detail that
    blurring can destroy).
    """
    width, height = size
    coarse = rng.random((height // 16, width // 16, 3), dtype=np.float32)
    coarse_img = Image.fromarray((coarse * 255).astype(np.uint8)).resize(
        size, Image.Resampling.BICUBIC
    )
    coarse_arr = np.asarray(coarse_img, dtype=np.float32)

    fine = rng.normal(0.0, 26.0, (height, width, 3)).astype(np.float32)
    combined = np.clip(coarse_arr * 0.75 + 64.0 + fine, 0, 255)
    return combined.astype(np.uint8)


def make_base(seed: int, size: tuple[int, int] = BASE_SIZE) -> Image.Image:
    """A sharp, well-exposed synthetic 'photograph' with clear edges."""
    rng = np.random.default_rng(seed)
    image = Image.fromarray(_texture(rng, size))

    # Hard-edged shapes give the sharpness metrics something unambiguous to measure -
    # without real edges, "sharp" and "blurred" are hard to tell apart.
    #
    # Sizes are expressed as fractions of the image so the small fixtures get
    # proportionally sized detail. A fixed 200px shape on a 96px thumbnail would be
    # meaningless, and the resolution fixtures must differ only in resolution.
    draw = ImageDraw.Draw(image)
    width, height = size
    unit = max(8, min(width, height) // 8)

    for _ in range(9):
        x0 = int(rng.integers(0, max(1, width - unit)))
        y0 = int(rng.integers(0, max(1, height - unit)))
        colour = tuple(int(c) for c in rng.integers(20, 236, 3))
        if rng.random() < 0.5:
            w = int(rng.integers(unit // 2, unit * 2))
            h = int(rng.integers(unit // 2, unit * 2))
            draw.rectangle([x0, y0, x0 + w, y0 + h], fill=colour)
        else:
            r = int(rng.integers(max(3, unit // 3), unit))
            draw.ellipse([x0, y0, x0 + 2 * r, y0 + 2 * r], fill=colour)

    for _ in range(14):
        draw.line(
            [
                int(rng.integers(0, width)),
                int(rng.integers(0, height)),
                int(rng.integers(0, width)),
                int(rng.integers(0, height)),
            ],
            fill=tuple(int(c) for c in rng.integers(0, 256, 3)),
            width=max(1, unit // 24),
        )

    return image


def motion_blur(image: Image.Image, length: int) -> Image.Image:
    """Directional blur, which is what camera shake actually looks like."""
    arr = np.asarray(image, dtype=np.float32)
    kernel = np.zeros(length, dtype=np.float32)
    kernel[:] = 1.0 / length
    blurred = np.empty_like(arr)
    for channel in range(3):
        padded = np.pad(arr[:, :, channel], ((0, 0), (length // 2, length // 2)), mode="edge")
        blurred[:, :, channel] = np.apply_along_axis(
            lambda row: np.convolve(row, kernel, mode="valid")[: arr.shape[1]], 1, padded
        )
    return Image.fromarray(np.clip(blurred, 0, 255).astype(np.uint8))


def add_noise(image: Image.Image, sigma: float) -> Image.Image:
    rng = np.random.default_rng(99)
    arr = np.asarray(image, dtype=np.float32)
    noisy = arr + rng.normal(0, sigma, arr.shape)
    return Image.fromarray(np.clip(noisy, 0, 255).astype(np.uint8))


def colour_cast(image: Image.Image, factors: tuple[float, float, float]) -> Image.Image:
    arr = np.asarray(image, dtype=np.float32)
    for channel, factor in enumerate(factors):
        arr[:, :, channel] *= factor
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def build() -> list[dict[str, object]]:
    """Create every fixture. Returns the manifest entries.

    ``expected_usable`` is the hand-assigned label the calibration scores against. It is a
    judgement about whether a human would consider the photo analysable, not a prediction
    of what the code currently does.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, object]] = []

    def save(
        name: str,
        image: Image.Image,
        *,
        usable: bool,
        category: str,
        fmt: str = "PNG",
        note: str = "",
    ) -> None:
        suffix = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}[fmt]
        path = OUT_DIR / f"{name}{suffix}"
        image.save(path, format=fmt, **({"quality": 92} if fmt == "JPEG" else {}))
        entries.append(
            {
                "file": path.name,
                "expected_usable": usable,
                "category": category,
                "note": note,
            }
        )

    # -- sharp, well-exposed: the clear positives ------------------------------------
    for i in range(6):
        save(f"good_{i:02d}", make_base(100 + i), usable=True, category="good")

    save("good_jpeg", make_base(200), usable=True, category="good", fmt="JPEG")
    save("good_webp", make_base(201), usable=True, category="good", fmt="WEBP")

    # -- defocus blur, increasing ------------------------------------------------------
    # Radius 1-2 is a slightly soft but perfectly usable photo; 6+ is hopeless.
    for radius, usable in [(1, True), (2, True), (4, False), (6, False), (9, False)]:
        save(
            f"blur_defocus_r{radius}",
            make_base(300).filter(ImageFilter.GaussianBlur(radius)),
            usable=usable,
            category="defocus",
            note=f"gaussian radius {radius}",
        )

    # -- motion blur -------------------------------------------------------------------
    for length, usable in [(7, True), (15, False), (27, False)]:
        save(
            f"blur_motion_{length}",
            motion_blur(make_base(400), length),
            usable=usable,
            category="motion",
            note=f"length {length}px",
        )

    # -- exposure ----------------------------------------------------------------------
    for factor, usable, label in [
        (0.55, True, "dim"),
        (0.28, True, "dark"),
        (0.10, False, "very_dark"),
        (0.04, False, "near_black"),
    ]:
        save(
            f"exposure_{label}",
            ImageEnhance.Brightness(make_base(500)).enhance(factor),
            usable=usable,
            category="underexposed",
            note=f"brightness x{factor}",
        )

    for factor, usable, label in [
        (1.6, True, "bright"),
        (2.4, False, "very_bright"),
        (4.0, False, "blown"),
    ]:
        save(
            f"exposure_{label}",
            ImageEnhance.Brightness(make_base(510)).enhance(factor),
            usable=usable,
            category="overexposed",
            note=f"brightness x{factor}",
        )

    # -- contrast ----------------------------------------------------------------------
    for factor, usable, label in [(0.5, True, "soft"), (0.2, True, "flat"), (0.05, False, "washed")]:
        save(
            f"contrast_{label}",
            ImageEnhance.Contrast(make_base(600)).enhance(factor),
            usable=usable,
            category="low_contrast",
            note=f"contrast x{factor}",
        )

    # -- noise -------------------------------------------------------------------------
    for sigma, usable in [(8, True), (22, True), (48, True)]:
        # Noise alone never rejects - grain leaves shape and proportion intact.
        save(
            f"noise_s{sigma}",
            add_noise(make_base(700), sigma),
            usable=usable,
            category="noisy",
            note=f"sigma {sigma}",
        )

    # -- colour cast -------------------------------------------------------------------
    for name, factors in [
        ("tungsten", (1.35, 1.0, 0.62)),
        ("cool", (0.68, 0.92, 1.32)),
        ("green", (0.8, 1.3, 0.8)),
    ]:
        save(
            f"cast_{name}",
            colour_cast(make_base(800), factors),
            usable=True,
            category="colour_cast",
            note=str(factors),
        )

    # -- resolution --------------------------------------------------------------------
    for size, usable, label in [
        ((900, 675), True, "medium"),
        ((420, 315), True, "small"),
        ((260, 195), True, "tiny"),
        ((180, 135), False, "too_small"),
        ((96, 72), False, "thumbnail"),
    ]:
        save(
            f"size_{label}",
            make_base(900, size),
            usable=usable,
            category="resolution",
            note=f"{size[0]}x{size[1]}",
        )

    # -- greyscale ---------------------------------------------------------------------
    # Usable for shape, but coat colour will be meaningless - a Part 4 caveat, not a
    # reason to refuse the photo.
    save(
        "greyscale",
        make_base(1000).convert("L").convert("RGB"),
        usable=True,
        category="greyscale",
    )

    # -- flat texture, sharp edges -----------------------------------------------------
    # The gap that let a false reject through. Every fixture above carries heavy fine
    # grain, so the mean-based sharpness measures scored them all high and the set
    # contained no sharp-but-low-texture case at all. A smooth-coated dog against a plain
    # wall is exactly this shape, and it was being rejected as "out of focus".
    def flat_shaded(blur: float = 0.0) -> Image.Image:
        width, height = BASE_SIZE
        arr = np.zeros((height, width, 3), dtype=np.uint8)
        for y in range(height):
            t = y / height
            arr[y, :] = (
                int(122 * (1 - t) + 201 * t),
                int(143 * (1 - t) + 180 * t),
                int(106 * (1 - t) + 135 * t),
            )
        image = Image.fromarray(arr)
        draw = ImageDraw.Draw(image)
        rng = np.random.default_rng(7)
        for _ in range(40):
            x = int(rng.integers(0, width - 240))
            y = int(rng.integers(0, height - 240))
            colour = tuple(int(c) for c in rng.integers(20, 236, 3))
            draw.rectangle(
                [x, y, x + int(rng.integers(60, 240)), y + int(rng.integers(60, 240))],
                fill=colour,
            )
        return image.filter(ImageFilter.GaussianBlur(blur)) if blur else image

    save(
        "texture_flat_sharp",
        flat_shaded(),
        usable=True,
        category="flat_texture",
        note="sharp edges, almost no fine texture - must NOT be called blurry",
    )
    save(
        "texture_flat_soft",
        flat_shaded(1.5),
        usable=True,
        category="flat_texture",
        note="slightly soft, still usable",
    )
    save(
        "texture_flat_blurred",
        flat_shaded(6),
        usable=False,
        category="flat_texture",
        note="genuinely unusable",
    )

    # -- combined degradations ---------------------------------------------------------
    save(
        "combo_dark_blurry",
        ImageEnhance.Brightness(make_base(1100).filter(ImageFilter.GaussianBlur(5))).enhance(0.2),
        usable=False,
        category="combined",
        note="dark and out of focus",
    )
    save(
        "combo_dim_soft",
        ImageEnhance.Brightness(make_base(1101).filter(ImageFilter.GaussianBlur(1.5))).enhance(0.6),
        usable=True,
        category="combined",
        note="slightly dim and slightly soft",
    )

    return entries


def build_format_fixtures() -> int:
    """Fixtures for the upload path rather than the quality gate.

    These exercise decoding, orientation, metadata stripping and the failure modes -
    formats and malformed files. They carry no usable/unusable label because they are not
    about image quality.
    """
    out = FORMAT_DIR
    out.mkdir(parents=True, exist_ok=True)
    count = 0

    # -- the eight EXIF orientations ---------------------------------------------------
    # A portrait phone photo is stored as landscape plus a rotation tag. Ignore the tag and
    # the dog arrives sideways, which would wreck the Part 4 proportion measurements.
    # An asymmetric image is essential here: a symmetric one cannot reveal a wrong flip.
    base = Image.new("RGB", (400, 260), (30, 40, 60))
    draw = ImageDraw.Draw(base)
    draw.rectangle([0, 0, 130, 60], fill=(240, 80, 40))       # marker: top-left
    draw.ellipse([330, 190, 390, 250], fill=(80, 220, 120))   # marker: bottom-right
    draw.line([0, 259, 399, 259], fill=(255, 255, 0), width=6)

    for orientation in range(1, 9):
        exif = Image.Exif()
        exif[0x0112] = orientation  # Orientation tag
        path = out / f"orientation_{orientation}.jpg"
        base.save(path, format="JPEG", exif=exif, quality=95)
        count += 1

    # -- GPS metadata, for the privacy test --------------------------------------------
    # Photos routinely carry location. The working copy must never retain it.
    gps_exif = Image.Exif()
    # Pillow wants rationals as numbers here, not (numerator, denominator) tuples.
    gps_ifd = {
        1: "N", 2: (51.0, 30.0, 0.0),   # latitude
        3: "W", 4: (0.0, 7.0, 0.0),     # longitude
    }
    gps_exif[0x8825] = gps_ifd
    gps_exif[0x010F] = "TestCamera"
    gps_exif[0x0110] = "TestModel"
    base.save(out / "with_gps.jpg", format="JPEG", exif=gps_exif, quality=95)
    count += 1

    # -- HEIC, what iPhones actually produce -------------------------------------------
    try:
        make_base(1200, (600, 450)).save(out / "photo.heic", format="HEIF", quality=88)
        count += 1
    except Exception as exc:  # noqa: BLE001
        print(f"  ! HEIC encoding unavailable ({exc}) - skipping heic fixture")

    # -- other formats and failure modes -----------------------------------------------
    make_base(1300, (600, 450)).convert("CMYK").save(out / "cmyk.jpg", format="JPEG")
    count += 1

    grey = make_base(1301, (600, 450)).convert("L")
    grey.save(out / "greyscale_L.png", format="PNG")
    count += 1

    frames = [make_base(1400 + i, (200, 150)) for i in range(3)]
    frames[0].save(
        out / "animated.gif", format="GIF", save_all=True, append_images=frames[1:], duration=120
    )
    count += 1

    make_base(1500, (600, 450)).save(out / "photo.webp", format="WEBP", quality=90)
    count += 1

    # Truncated JPEG - a real and common form of corruption.
    good = (out / "orientation_1.jpg").read_bytes()
    (out / "corrupt_truncated.jpg").write_bytes(good[: len(good) // 3])
    count += 1

    # Valid header, garbage body.
    (out / "corrupt_body.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 512)
    count += 1

    # Not an image at all, despite the extension.
    (out / "not_an_image.jpg").write_bytes(b"This is a text file pretending to be a photo.\n" * 20)
    count += 1

    # Decompression bomb: a tiny PNG declaring an enormous canvas. Fully decoded this
    # would allocate gigabytes, which is what the pixel guard prevents.
    #
    # 12000x12000 (144 MP) is deliberate. Pillow has its own bomb protection that raises
    # outright above roughly 356 MP, and we want this fixture to sail past *Pillow's*
    # check so it actually exercises *our* guard. Both paths are covered: normalise()
    # also handles Pillow's DecompressionBombError.
    bomb = Image.new("L", (12000, 12000), 0)
    bomb.save(out / "decode_bomb.png", format="PNG", optimize=True)
    count += 1

    return count


def main() -> int:
    entries = build()
    MANIFEST.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")

    usable = sum(1 for e in entries if e["expected_usable"])
    print(f"Generated {len(entries)} quality fixtures in {OUT_DIR}")
    print(f"  expected usable:   {usable}")
    print(f"  expected unusable: {len(entries) - usable}")

    formats = build_format_fixtures()
    print(f"Generated {formats} format/failure fixtures in {FORMAT_DIR}")
    print(f"Total: {len(entries) + formats}")
    print(f"Manifest: {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
