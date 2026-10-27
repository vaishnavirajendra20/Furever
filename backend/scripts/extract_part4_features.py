"""Part 6 task 10 (fusion experiment), step 1: cache Part 4's fixed-length feature vector
for every breed-dataset image, so the fusion training run does not re-run the CV stack on
every epoch.

Part 5's `preprocess_breed_dataset.py` already ran Detector -> Segmenter over every image
to produce the training crops, but it did not keep the mask - it only needed one to draw
the crop. Part 4's features (pose, view/posture, morphometrics, colour, coat, pattern, ear
and tail) all need the mask and the pose result themselves, so this script re-runs
Detector -> Segmenter -> Pose -> Appearance over the *original* images (not the
preprocessed crops - Part 4 expects an unmodified photo, the same input the live pipeline
gives it), for every entry that has a preprocessed crop (this fusion experiment can only
ever help rows the CNN also trains on).

Every image gets a fixed-length `app.cv.feature_vector` row, even when Part 4 measures
nothing - a dog whose posture defeats every gate still gets an all-absent vector (every
presence flag 0.0), the same "missing is a feature, not a zero" contract the vector module
documents. Nothing here decides whether fusion helps; `train_breed_fusion.py` measures
that by actually training with and without this vector concatenated.

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\extract_part4_features.py --limit 50   # timing trial
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\extract_part4_features.py --splits train val
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REPO_ROOT = ROOT.parent
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
IMAGES_DIR = DATA_ROOT / "images"
PREPROC_ROOT = DATA_ROOT / "preprocessed"
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "part5"
OUT_DIR = ROOT / ".cache" / "part4_features"


def _load_split(split: str) -> list[dict[str, Any]]:
    path = FIXTURE_ROOT / f"split_{split}.json"
    if not path.exists():
        print(f"no manifest at {path} - run fetch_breed_dataset.py first", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--splits", nargs="+", default=["train", "val"])
    parser.add_argument("--limit", type=int, default=None, help="process only the first N entries per split")
    args = parser.parse_args()

    from PIL import Image

    from app.config import get_settings
    from app.cv import (
        coat,
        colour,
        contour_features,
        feature_vector,
        morphometrics,
        pattern,
        view_posture,
    )
    from app.cv.detector import Detector
    from app.cv.masks import postprocess
    from app.cv.pose import PoseEstimator
    from app.cv.segmenter import Segmenter
    from app.schemas.evidence import Appearance

    settings = get_settings()
    floor = settings.pose_keypoint_confidence_floor

    print("Loading Detector, Segmenter, PoseEstimator...")
    detector = Detector().load()
    segmenter = Segmenter().load()
    pose_estimator = PoseEstimator().load()

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for split in args.splits:
        entries = _load_split(split)
        if args.limit is not None:
            entries = entries[: args.limit]

        preproc_dir = PREPROC_ROOT / split
        keys: list[str] = []
        vectors: list[np.ndarray] = []
        measured_counts: dict[str, int] = {}
        no_dog = 0
        no_mask = 0
        start = time.time()

        for i, entry in enumerate(entries):
            filename = Path(entry["path"]).name
            crop_path = preproc_dir / entry["breed_id"] / filename
            if not crop_path.exists():
                continue  # this row is not in the training set the CNN sees either

            key = f"{entry['breed_id']}/{filename}"
            src = IMAGES_DIR / entry["path"]

            try:
                with Image.open(src) as handle:
                    image = handle.convert("RGB")
            except Exception:  # noqa: BLE001
                keys.append(key)
                vectors.append(feature_vector.build(None, None))
                continue

            dogs = [d for d in detector.detect(image) if d.label == "dog"]
            if not dogs:
                no_dog += 1
                keys.append(key)
                vectors.append(feature_vector.build(None, None))
                continue
            box = max(dogs, key=lambda d: d.score).box

            raw_mask, _ = segmenter.segment(image, box)
            mask_result = postprocess(raw_mask, box)
            mask_usable = mask_result.quality >= settings.min_mask_quality
            if not mask_usable:
                no_mask += 1

            pose_result = pose_estimator.estimate(image, box)
            decision = view_posture.classify(pose_result, floor=floor, min_points=settings.pose_min_confident_keypoints)
            measured = morphometrics.measure(
                pose_result, decision, floor=floor, mask=mask_result.mask,
                mask_usable=mask_usable, asymmetry_threshold=settings.asymmetry_threshold,
            )
            contours = contour_features.analyse(mask_result.mask, pose_result, decision.view, floor, mask_usable)
            if contours.ear_to_head_ratio is not None:
                measured.ratios["ear_to_head_ratio"] = contours.ear_to_head_ratio
            if contours.tail_to_body_ratio is not None:
                measured.ratios["tail_to_body_ratio"] = contours.tail_to_body_ratio

            colour_result = colour.extract(
                image, mask_result.mask, clusters=settings.colour_clusters, min_coverage=settings.colour_min_coverage
            )
            coat_result = coat.analyse(image, mask_result.mask, mask_usable=mask_usable)
            coat_pattern = pattern.classify(colour_result, mask_result.mask)
            appearance = Appearance(
                coat_colours=colour_result.regions,
                colour_confidence=colour_result.confidence or None,
                coat_pattern=coat_pattern,
                coat_length=coat_result.length,
                coat_texture=coat_result.texture,
                ear_shape=contours.ear_shape,
                ear_confidence=contours.ear_confidence,
                tail_carriage=contours.tail_carriage,
            )

            vector = feature_vector.build(
                measured.to_packet(), appearance, view=decision.view, posture=decision.posture
            )
            keys.append(key)
            vectors.append(vector)
            for name in measured.ratios:
                measured_counts[name] = measured_counts.get(name, 0) + 1

            if (i + 1) % 250 == 0:
                elapsed = time.time() - start
                print(f"  [{split}] {i + 1}/{len(entries)}  ({elapsed / (i + 1):.3f}s/image)", flush=True)

        matrix = np.stack(vectors) if vectors else np.zeros((0, feature_vector.VECTOR_LENGTH), dtype=np.float32)
        out_path = OUT_DIR / f"{split}.npz"
        np.savez_compressed(out_path, keys=np.array(keys), vectors=matrix)

        elapsed = time.time() - start
        n = len(keys)
        report = {
            "split": split,
            "n": n,
            "no_dog_detected": no_dog,
            "mask_below_quality_floor": no_mask,
            "ratio_measured_counts": measured_counts,
            "ratio_measured_rate": {k: round(v / n, 4) for k, v in measured_counts.items()} if n else {},
            "seconds_elapsed": round(elapsed, 1),
            "seconds_per_image": round(elapsed / n, 4) if n else None,
        }
        report_path = OUT_DIR / f"{split}_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"[{split}] {n} feature vectors -> {out_path}")
        print(f"  {elapsed:.0f}s total, {elapsed / n:.3f}s/image" if n else "  no rows")
        print(f"  no dog detected: {no_dog}, mask below quality floor: {no_mask}")
        print(f"  ratio measured rates: {report['ratio_measured_rate']}")
        print(f"  report -> {report_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
