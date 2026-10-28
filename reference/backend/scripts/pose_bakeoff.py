"""Measure the pose candidates on real photographs, so the choice is made by numbers.

PROJECT_ROADMAP.md Part 4 task 1 requires a bake-off between SuperAnimal-Quadruped
(DeepLabCut) and ViTPose + AP-10K (MMPose), scored on keypoint completeness, confidence
under non-standard postures, inference latency, VRAM, installation friction on Windows,
and licence.

What this script measures is the *runtime* half of that: completeness, confidence, latency
and VRAM, over the fixture photographs. Installation friction is measured separately - by
attempting the installs - and written up in docs/pose_bakeoff.md, because it is a property
of the environment rather than of an image.

Run it after Part 3's fixtures exist:

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\pose_bakeoff.py

It loads the real models, so set SSL_CERT_FILE first (see CLAUDE.md).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.cv.detector import Detector  # noqa: E402
from app.cv.pose import PoseEstimator  # noqa: E402
from app.cv.view_posture import classify  # noqa: E402
from app.pipeline.model_manager import device_summary, vram_used_mb  # noqa: E402

FIXTURES = ROOT.parent / "fixtures" / "real" / "coco" / "images"


def _candidates() -> dict[str, dict[str, object]]:
    """The models this script can actually run.

    DeepLabCut and MMPose are absent from this list rather than failing at import: neither
    installs into this venv without a dependency tree that conflicts with torch 2.13, and
    that finding *is* the install-friction score. See docs/pose_bakeoff.md for what was
    attempted and what broke.
    """
    return {
        "vitpose-plus-small": {"model_id": "usyd-community/vitpose-plus-small", "index": 3},
        "vitpose-base-simple": {"model_id": "usyd-community/vitpose-base-simple", "index": 0},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="cap the number of images")
    parser.add_argument("--out", type=Path, default=ROOT.parent / "docs" / "pose_bakeoff.json")
    args = parser.parse_args()

    images = sorted(p for p in FIXTURES.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if args.limit:
        images = images[: args.limit]
    if not images:
        print(f"no fixture images under {FIXTURES}", file=sys.stderr)
        print("run backend/scripts/fetch_detection_fixtures.py first", file=sys.stderr)
        return 1

    print(f"device: {device_summary()}")
    print(f"images: {len(images)}\n")

    settings = get_settings()
    floor = settings.pose_keypoint_confidence_floor

    detector = Detector().load()
    report: dict[str, object] = {"images": len(images), "candidates": {}}

    for name, spec in _candidates().items():
        print(f"--- {name} ---")
        estimator = PoseEstimator(model_id=str(spec["model_id"]))
        estimator.dataset_index = int(spec["index"])  # type: ignore[assignment]
        estimator.load()

        baseline_vram = vram_used_mb() or 0.0
        latencies: list[float] = []
        completeness: list[float] = []
        confidences: list[float] = []
        usable = 0
        analysed = 0

        for path in images:
            from PIL import Image

            with Image.open(path) as handle:
                image = handle.convert("RGB")

            detections = [d for d in detector.detect(image) if d.label == "dog"]
            if not detections:
                continue
            box = max(detections, key=lambda d: d.score).box

            started = time.perf_counter()
            pose = estimator.estimate(image, box)
            latencies.append((time.perf_counter() - started) * 1000)

            analysed += 1
            completeness.append(pose.count_above(floor) / max(1, len(pose.points)))
            confidences.append(pose.mean_confidence())
            if classify(pose, floor, settings.pose_min_confident_keypoints).usable_for_measurement:
                usable += 1

        peak_vram = (vram_used_mb() or 0.0) - baseline_vram
        estimator.release()

        if not analysed:
            print("  no dogs detected in the fixture set; nothing to score\n")
            continue

        result = {
            "analysed": analysed,
            "keypoint_completeness_mean": round(statistics.fmean(completeness), 4),
            "confidence_mean": round(statistics.fmean(confidences), 4),
            "measurable_fraction": round(usable / analysed, 4),
            "latency_ms_median": round(statistics.median(latencies), 1),
            "latency_ms_p90": round(sorted(latencies)[int(len(latencies) * 0.9) - 1], 1),
            "vram_mb": round(peak_vram, 1),
        }
        report["candidates"][name] = result  # type: ignore[index]

        for key, value in result.items():
            print(f"  {key:32s} {value}")
        print()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
