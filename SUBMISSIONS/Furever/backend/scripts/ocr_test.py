"""Task 3.1 — OCR selection test.

Generate a synthetic *printed* veterinary prescription image, run RapidOCR (the ONNX-runtime
port of PaddleOCR's PP-OCRv4 models) over it, and print what text is recovered. This is the
"OCR implementation selected and tested" evidence for Task 3.1.

The sample is synthetic and clearly printed — it tests printed-text recognition only.
Handwritten-text capability is a separate question that must NOT be claimed from this test
(see the master prompt Task 3.2 handwriting rules).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rapidocr import RapidOCR

FONT_DIR = Path("C:/Windows/Fonts")


def _font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("arial.ttf", "calibri.ttf", "segoeui.ttf", "times.ttf"):
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    raise RuntimeError("no usable font found")


def make_prescription() -> Path:
    lines = [
        "SUNNYVALE VETERINARY CLINIC",
        "12 Maple Street, Sunnyvale",
        "Phone: (555) 014-8823",
        "",
        "Veterinarian: Dr. Priya Sharma",
        "Date: 14 October 2026",
        "",
        "Patient: Buddy  (Labrador Retriever, 4 yrs)",
        "Diagnosis: Otitis externa (left ear)",
        "",
        "Rx:",
        "1. Amoxicillin-clavulanate 250 mg",
        "   One tablet twice daily for 10 days",
        "2. Ear cleaner (Epi-Otic) 120 ml",
        "   Apply twice daily for 7 days",
        "",
        "Follow-up: 24 October 2026",
    ]
    img = Image.new("RGB", (900, 720), "white")
    draw = ImageDraw.Draw(img)
    f_big = _font(34)
    f = _font(26)
    y = 24
    for i, line in enumerate(lines):
        if i == 0:
            draw.text((24, y), line, fill="black", font=f_big)
            y += 46
        else:
            draw.text((24, y), line, fill="black", font=f)
            y += 36
    out = Path(__file__).with_name("sample_prescription.png")
    img.save(out)
    return out


def main() -> None:
    image = make_prescription()
    engine = RapidOCR()
    output = engine(str(image))
    print("=== OCR TEXT (RapidOCR / PP-OCRv4) ===")
    if not output or not output.txts:
        print("(no text detected)")
        return
    for text, score in zip(output.txts, output.scores, strict=False):
        print(f"[{float(score):.3f}] {text}")


if __name__ == "__main__":
    main()
