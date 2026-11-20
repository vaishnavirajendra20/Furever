"""Download and exercise the real model loaders before the judge opens the website."""

from __future__ import annotations

import argparse
import gc
import importlib.util
import json
import sys
import time
from pathlib import Path


def report(message):
    print(message, flush=True)


def prepare(state: Path):
    import truststore

    truststore.inject_into_ssl()
    # Imports use the packaged application through PYTHONPATH, never a developer checkout.
    import torch
    from app.config import get_settings
    from app.cv.breed_classifier import BreedClassifier
    from app.cv.detector import Detector
    from app.cv.geometry import Box
    from app.cv.pose import PoseEstimator
    from app.cv.segmenter import Segmenter
    from app.registry import matching
    from PIL import Image

    settings = get_settings()
    image = Image.new("RGB", (320, 320), (155, 145, 130))
    box = Box(40, 40, 280, 280)
    steps = [
        (
            "dog detection",
            lambda: Detector(device="cpu").load(),
            lambda m: m.detect(image),
        ),
        (
            "segmentation",
            lambda: Segmenter(device="cpu").load(),
            lambda m: m.segment(image, box),
        ),
        (
            "pose",
            lambda: PoseEstimator(device="cpu").load(),
            lambda m: m.estimate(image, box),
        ),
        (
            "trained breed classifier",
            lambda: BreedClassifier(settings.breed_checkpoint_path).load(),
            lambda m: m.predict(image),
        ),
    ]
    for label, load, run in steps:
        report(
            "Preparing and testing "
            + label
            + " (download happens automatically if needed)..."
        )
        started = time.monotonic()
        model = load()
        output = run(model)
        if output is None:
            raise RuntimeError(label + " returned no result")
        model.release()
        del model, output
        gc.collect()
        report(
            label
            + " passed in "
            + str(round(time.monotonic() - started, 1))
            + " seconds"
        )
    vector = matching.production_embedding(image)
    if not vector or not all(isinstance(x, (int, float)) for x in vector):
        raise RuntimeError("Identity encoder smoke check failed")
    matching._encoder = None
    matching._encoder_device = None
    gc.collect()
    report("Identity encoder passed. No health predictor is enabled.")
    report("Preparing document OCR models...")
    from app.scans.ocr import _engine

    engine = _engine()
    if engine is None:
        raise RuntimeError("OCR initialization returned no engine")
    del engine
    gc.collect()
    # Save the exact prepared cache files/sizes. Retry validates these before skipping work.
    roots = [settings.model_cache_dir]
    rapidocr = importlib.util.find_spec("rapidocr")
    if rapidocr and rapidocr.origin:
        roots.append(Path(rapidocr.origin).parent / "models")
    files = []
    for root in roots:
        if root.is_dir():
            for p in root.rglob("*"):
                if p.is_file() and p.suffix not in (".lock", ".incomplete"):
                    files.append({"path": str(p.resolve()), "size": p.stat().st_size})
    if not files:
        raise RuntimeError("No prepared model files were recorded")
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps(
            {
                "files": files,
                "checkpoint": str(settings.breed_checkpoint_path),
                "torch": torch.__version__,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    report("All enabled vision and OCR loaders completed their smoke checks.")


def validate(state: Path):
    try:
        obj = json.loads(state.read_text(encoding="utf-8"))
        return bool(obj["files"]) and all(
            Path(x["path"]).is_file() and Path(x["path"]).stat().st_size == x["size"]
            for x in obj["files"]
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False


def ollama_smoke(url: str):
    import httpx

    report("Testing the assistant model...")
    with httpx.Client(timeout=240) as client:
        response = client.post(
            url + "/api/generate",
            json={
                "model": "qwen2.5:3b-instruct-q4_K_M",
                "prompt": "Reply with READY.",
                "stream": False,
                "keep_alive": 0,
                "options": {"num_predict": 12, "temperature": 0},
            },
        )
        response.raise_for_status()
        if not response.json().get("response"):
            raise RuntimeError("Assistant generation returned no text")
        report("Assistant generation passed. Testing semantic embeddings...")
        response = client.post(
            url + "/api/embeddings",
            json={
                "model": "nomic-embed-text",
                "prompt": "Furever setup check",
                "keep_alive": 0,
            },
        )
        response.raise_for_status()
        if not response.json().get("embedding"):
            raise RuntimeError("Embedding model returned no vector")
    report("Assistant and embedding smoke checks passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["prepare", "validate", "ollama", "runtime"])
    p.add_argument("--state", type=Path)
    p.add_argument("--url", default="http://127.0.0.1:11434")
    a = p.parse_args()
    if a.action == "runtime":
        import torch
        import torchvision

        report(
            json.dumps(
                {
                    "torch": torch.__version__,
                    "torchvision": torchvision.__version__,
                    "cuda": torch.cuda.is_available(),
                    "python": sys.version.split()[0],
                }
            )
        )
    elif a.action == "validate":
        raise SystemExit(0 if a.state and validate(a.state) else 1)
    elif a.action == "ollama":
        ollama_smoke(a.url)
    else:
        if not a.state:
            p.error("--state is required")
        prepare(a.state)
