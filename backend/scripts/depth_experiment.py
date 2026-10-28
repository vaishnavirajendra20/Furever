"""The depth go/no-go experiment. PROJECT_ROADMAP.md section 5.4.

Section 5.4 sets two independent tests, and they are **not** both answerable in Part 4:

1. **Ship depth as a trust signal** if foreshortening flags correlate with measurement
   error - concretely, if flagging reduces the variance of the proportion features.
   *Answerable now.* This script answers it.

2. **Ship depth into the classifier** only if depth-derived features improve validation
   top-1 by at least 1.0 percentage point. *Not answerable now* - there is no classifier
   until Part 6. This is deferred to Part 6's fusion experiment and recorded as such.

Test 1 works like this. Photographs of the same kind of subject, measured well, should give
a *tight* distribution of body proportions - a dog is a dog, and height-to-length does not
vary wildly across a well-photographed set. Foreshortening inflates that spread by
compressing lengths along the camera axis. So if the depth flag is doing real work, the
photographs it marks trustworthy will have visibly lower variance in their ratios than the
set as a whole. If they do not, depth is not earning its VRAM, and the honest outcome is to
cut it.

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\depth_experiment.py

A negative result here is a legitimate deliverable. Write it into
``docs/part4_depth_gate.md`` either way, and do not enable ``depth_enabled`` unless the
numbers justify it.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.cv import morphometrics, view_posture  # noqa: E402
from app.cv.depth import DepthEstimator, foreshortening  # noqa: E402
from app.cv.detector import Detector  # noqa: E402
from app.cv.masks import postprocess  # noqa: E402
from app.cv.pose import PoseEstimator  # noqa: E402
from app.cv.segmenter import Segmenter  # noqa: E402
from app.pipeline.model_manager import device_summary, vram_used_mb  # noqa: E402

FIXTURES = ROOT.parent / "fixtures" / "real" / "coco" / "images"

#: The ratios whose spread the flag is supposed to reduce.
RATIOS = ("height_to_length_ratio", "leg_to_body_ratio", "chest_depth_ratio")

#: The improvement in spread below which depth is not worth its VRAM as a trust signal.
#: Chosen before running: a flag that tightens the distribution by less than a tenth is
#: not telling us anything a coin flip would not.
MIN_VARIANCE_REDUCTION = 0.10


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", type=Path, default=ROOT.parent / "docs" / "part4_depth_gate.json")
    args = parser.parse_args()

    images = sorted(p for p in FIXTURES.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if args.limit:
        images = images[: args.limit]
    if not images:
        print(f"no fixture images under {FIXTURES}", file=sys.stderr)
        return 1

    print(f"device: {device_summary()}")
    print(f"images: {len(images)}\n")

    settings = get_settings()
    floor = settings.pose_keypoint_confidence_floor

    detector = Detector().load()
    segmenter = Segmenter().load()
    pose_model = PoseEstimator().load()

    before_depth = vram_used_mb() or 0.0
    depth_model = DepthEstimator().load()
    depth_vram = (vram_used_mb() or 0.0) - before_depth

    rows: list[dict[str, Any]] = []
    depth_latencies: list[float] = []

    from PIL import Image

    for path in images:
        with Image.open(path) as handle:
            image = handle.convert("RGB")

        dogs = [d for d in detector.detect(image) if d.label == "dog"]
        if not dogs:
            continue
        box = max(dogs, key=lambda d: d.score).box

        raw_mask, _ = segmenter.segment(image, box)
        mask_result = postprocess(raw_mask, box)
        if not mask_result.plausible:
            continue

        pose = pose_model.estimate(image, box)
        decision = view_posture.classify(pose, floor, settings.pose_min_confident_keypoints)
        measured = morphometrics.measure(
            pose, decision, floor=floor, mask=mask_result.mask, mask_usable=True
        )
        if not measured.ratios:
            continue

        started = time.perf_counter()
        depth_map = depth_model.predict(image)
        depth_latencies.append((time.perf_counter() - started) * 1000)

        result = foreshortening(
            depth_map,
            mask_result.mask,
            pose,
            floor=floor,
            threshold=settings.foreshortening_threshold,
        )

        rows.append(
            {
                "image": path.name,
                "trustworthy": result.measurements_trustworthy,
                "foreshortening": result.foreshortening_score,
                "ratios": measured.ratios,
            }
        )
        print(
            f"  {path.name:36s} foreshortening="
            f"{result.foreshortening_score if result.foreshortening_score is not None else '   -'} "
            f"trustworthy={result.measurements_trustworthy}"
        )

    if len(rows) < 8:
        print(
            f"\nonly {len(rows)} measurable images - too few to conclude anything. "
            "Add fixtures before treating this as a result.",
            file=sys.stderr,
        )

    report = _score(rows)
    report["depth_vram_mb"] = round(depth_vram, 1)
    report["depth_latency_ms_median"] = (
        round(statistics.median(depth_latencies), 1) if depth_latencies else None
    )
    report["min_variance_reduction_required"] = MIN_VARIANCE_REDUCTION
    report["samples"] = len(rows)

    print("\n--- result ---")
    for key, value in report.items():
        print(f"  {key:36s} {value}")

    verdict = report.get("verdict")
    print(f"\nVERDICT: {verdict}")
    print("Record this in docs/part4_depth_gate.md and the roadmap, whichever way it went.")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"rows": rows, "report": report}, indent=2), encoding="utf-8")
    return 0


def _score(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Does keeping only the trustworthy photographs tighten the ratio distributions?"""
    report: dict[str, Any] = {}
    reductions: list[float] = []

    for ratio in RATIOS:
        everything = [r["ratios"][ratio] for r in rows if ratio in r["ratios"]]
        trusted = [
            r["ratios"][ratio]
            for r in rows
            if ratio in r["ratios"] and r["trustworthy"] is True
        ]
        if len(everything) < 4 or len(trusted) < 4:
            report[f"{ratio}.spread_all"] = None
            report[f"{ratio}.spread_trusted"] = None
            continue

        spread_all = statistics.pstdev(everything)
        spread_trusted = statistics.pstdev(trusted)
        report[f"{ratio}.spread_all"] = round(spread_all, 4)
        report[f"{ratio}.spread_trusted"] = round(spread_trusted, 4)
        if spread_all > 1e-9:
            reduction = (spread_all - spread_trusted) / spread_all
            report[f"{ratio}.reduction"] = round(reduction, 4)
            reductions.append(reduction)

    if not reductions:
        report["verdict"] = "INCONCLUSIVE - not enough measurable images"
        return report

    mean_reduction = statistics.fmean(reductions)
    report["mean_variance_reduction"] = round(mean_reduction, 4)
    if mean_reduction >= MIN_VARIANCE_REDUCTION:
        report["verdict"] = "SHIP as a trust signal - set depth_enabled = True"
    else:
        report["verdict"] = "CUT - depth does not reduce measurement spread enough"
    return report


if __name__ == "__main__":
    raise SystemExit(main())
