"""Diagnose OCR + running-backend health. Read-only."""
import hashlib
import hmac
import sys
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "backend"))

# --- 1. OCR direct test ----------------------------------------------------------
print("=== OCR direct test ===")
try:
    from app.scans import ocr

    print("ocr_available:", ocr.ocr_available())
    # Use an existing scan page image (read-only) to test the actual inference path.
    sample = sorted((REPO / "documents").rglob("*"))[0]
    samples = [p for p in (REPO / "documents").rglob("*") if p.is_file() and p.stat().st_size > 100]
    if samples:
        p = samples[0]
        data = p.read_bytes()
        print(f"testing OCR on {p.relative_to(REPO)} ({len(data)} bytes)")
        try:
            r = ocr.ocr_document(data)
            print("  -> unreadable:", r.unreadable, "| text len:", len(r.text or ""), "| conf:", r.confidence)
        except Exception:
            print("  OCR RAISED:")
            traceback.print_exc()
    else:
        print("  (no sample images found)")
except Exception:
    print("  import/ocr_available failed:")
    traceback.print_exc()

# --- 2. Forge a token for the dog ------------------------------------------------
print("\n=== token / running backend ===")
dog_id = "df0df70b10284f8589a3066d2d05417a"
secret = "dev-insecure-secret-change-me"
sig = hmac.new(secret.encode(), dog_id.encode(), hashlib.sha256).hexdigest()
token = f"{dog_id}.{sig}"
print("token:", token)
