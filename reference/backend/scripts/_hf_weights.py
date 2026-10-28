"""Shared helper: download a `timm`/Hugging-Face-hosted `.safetensors` checkpoint via
PowerShell instead of `huggingface_hub`'s own downloader.

See CLAUDE.md's environment traps section: `huggingface_hub` now uses `httpx`, whose SSL
verification fails `CERTIFICATE_VERIFY_FAILED` against Norton's TLS interception on this
machine - confirmed not fixable via `SSL_CERT_FILE` or a patched `certifi` bundle, only
Windows' own trust store (which PowerShell's `Invoke-WebRequest` uses) works. Used by every
Part 6 training script that pulls a pretrained backbone through `timm`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def ensure_safetensors(hf_hub_id: str, dest: Path) -> Path:
    """Downloads `https://huggingface.co/{hf_hub_id}/resolve/main/model.safetensors` to
    `dest` via PowerShell if it isn't already cached there. Returns `dest`."""
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{hf_hub_id}/resolve/main/model.safetensors"
    print(f"Downloading {hf_hub_id} weights via PowerShell (see CLAUDE.md's environment traps)...")
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            f"Invoke-WebRequest -Uri '{url}' -OutFile '{dest}' -UseBasicParsing",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not dest.exists():
        print(result.stdout, result.stderr, file=sys.stderr)
        print(f"download of {hf_hub_id} failed", file=sys.stderr)
        raise SystemExit(1)
    print(f"  -> {dest} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


__all__ = ["ensure_safetensors"]
