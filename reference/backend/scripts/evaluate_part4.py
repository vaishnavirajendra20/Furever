"""Score Part 4's feature extraction against hand-annotated ground truth.

This is what decides three of Part 4's completion criteria:

* colour vocabulary mapping correct on at least **85%** of the colour fixture set;
* view classification above **85%**;
* posture classification above **85%**.

It needs ``fixtures/part4/annotations.json``, produced by
``backend/scripts/annotate_part4.py``. Without it this script refuses to run rather than
inventing a baseline - a number computed against labels the code generated itself would be
worse than no number, because it would look like evidence.

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_part4.py

Colour is scored as "is the annotated dominant colour among the colours the pipeline
reported", not as an exact set match. A dog genuinely is several colours, and demanding an
exact set would measure the annotator's thoroughness rather than the code's accuracy.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FIXTURE_ROOT = ROOT.parent / "fixtures"
ANNOTATIONS = FIXTURE_ROOT / "part4" / "annotations.json"
IMAGE_DIRS = [
    FIXTURE_ROOT / "real" / "coco" / "images",
    FIXTURE_ROOT / "part4" / "images",
]

#: Part 3's COCO manifest (`fetch_detection_fixtures.py`). It records, per image, whether
#: the photo contains a dog at all and how many - because that fixture set was built to test
#: the *detector's* precision/recall and deliberately includes non-dog distractors (a cat, a
#: bear, a house, a person) and multi-dog scenes. Part 4 needs the opposite: a photo where
#: "the dog" is unambiguous, because the pipeline measures exactly one subject box and a
#: human annotator looking at a 3-dog photo has no way to know which one that was. Without
#: this filter the annotation tool serves 14 images with no dog to describe, and the
#: evaluator can silently score a label the annotator wrote for the wrong dog.
COCO_LABELS = FIXTURE_ROOT / "real" / "labels.json"


def _unambiguous_subjects() -> dict[str, bool]:
    """file name -> True if the manifest confirms exactly one dog in frame.

    A name absent from the manifest (anything hand-added to fixtures/part4/images) is not
    filtered - those are collected specifically for Part 4 and trusted to be single-dog by
    construction.
    """
    if not COCO_LABELS.exists():
        return {}
    manifest = json.loads(COCO_LABELS.read_text(encoding="utf-8")).get("images", {})
    return {
        name: bool(entry.get("expect_dog")) and entry.get("dog_count") == 1
        for name, entry in manifest.items()
    }

#: The bar each criterion must clear, from the roadmap.
TARGET = 0.85


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT.parent / "docs" / "part4_accuracy.json")
    args = parser.parse_args()

    if not ANNOTATIONS.exists():
        print(f"no annotations at {ANNOTATIONS}", file=sys.stderr)
        print(
            "\nRun the annotation tool first:\n"
            "  backend\\.venv\\Scripts\\python.exe backend\\scripts\\annotate_part4.py\n\n"
            "This script deliberately will not fall back to self-generated labels - a score\n"
            "measured against the code's own output is not evidence of anything.",
            file=sys.stderr,
        )
        return 1

    truth: dict[str, dict[str, Any]] = json.loads(ANNOTATIONS.read_text(encoding="utf-8"))
    by_name = {p.name: p for directory in IMAGE_DIRS if directory.is_dir() for p in directory.glob("*")}
    unambiguous = _unambiguous_subjects()

    from PIL import Image

    from app.config import get_settings
    from app.cv import coat, colour, contour_features, pattern, view_posture
    from app.cv.detector import Detector
    from app.cv.masks import postprocess
    from app.cv.pose import PoseEstimator
    from app.cv.segmenter import Segmenter

    settings = get_settings()
    floor = settings.pose_keypoint_confidence_floor

    detector = Detector().load()
    segmenter = Segmenter().load()
    pose_model = PoseEstimator().load()

    scores: dict[str, list[bool]] = {
        "view": [],
        "posture": [],
        "colour": [],
        "coat_length": [],
        "coat_pattern": [],
        "ear_shape": [],
        "tail_carriage": [],
    }
    confusion: dict[str, Counter[str]] = {key: Counter() for key in scores}
    skipped = 0

    for name, labels in sorted(truth.items()):
        path = by_name.get(name)
        if path is None:
            print(f"  {name}: image missing, skipped")
            skipped += 1
            continue
        if name in unambiguous and not unambiguous[name]:
            print(f"  {name}: not a single unambiguous dog per the fixture manifest, skipped")
            skipped += 1
            continue

        with Image.open(path) as handle:
            image = handle.convert("RGB")

        dogs = [d for d in detector.detect(image) if d.label == "dog"]
        if not dogs:
            print(f"  {name}: no dog detected, skipped")
            skipped += 1
            continue
        box = max(dogs, key=lambda d: d.score).box

        raw_mask, _ = segmenter.segment(image, box)
        mask_result = postprocess(raw_mask, box)
        mask = mask_result.mask if mask_result.plausible else None
        if mask is None:
            print(f"  {name}: unusable mask, skipped")
            skipped += 1
            continue

        pose = pose_model.estimate(image, box)
        decision = view_posture.classify(pose, floor, settings.pose_min_confident_keypoints)
        colours = colour.extract(image, mask, clusters=settings.colour_clusters)
        coat_result = coat.analyse(image, mask)
        contours = contour_features.analyse(mask, pose, decision.view, floor)

        predicted = {
            "view": decision.view.value,
            "posture": decision.posture.value,
            "coat_length": coat_result.length.value,
            "coat_pattern": pattern.classify(colours, mask).value,
            "ear_shape": contours.ear_shape.value,
            "tail_carriage": contours.tail_carriage.value,
        }

        for field, value in predicted.items():
            expected = labels.get(field)
            if expected is None or expected == "unknown":
                # An annotator who could not tell either is not a test of the code.
                continue
            correct = value == expected
            scores[field].append(correct)
            if not correct:
                confusion[field][f"{expected} -> {value}"] += 1

        expected_colours = [c for c in labels.get("colours", [])]
        if expected_colours:
            reported = {r.name for r in colours.regions}
            hit = bool(reported & set(expected_colours))
            scores["colour"].append(hit)
            if not hit:
                confusion["colour"][f"{','.join(expected_colours)} -> {','.join(sorted(reported))}"] += 1

    print(f"\nscored {len(truth) - skipped} images ({skipped} skipped)\n")

    report: dict[str, Any] = {"scored": len(truth) - skipped, "skipped": skipped, "target": TARGET}
    criteria = {"view", "posture", "colour"}
    all_pass = True

    for field, results in scores.items():
        if not results:
            print(f"  {field:16s} no labelled examples")
            report[field] = None
            if field in criteria:
                all_pass = False
            continue
        accuracy = sum(results) / len(results)
        gates = field in criteria
        verdict = "" if not gates else ("  PASS" if accuracy >= TARGET else "  FAIL")
        if gates and accuracy < TARGET:
            all_pass = False
        print(f"  {field:16s} {accuracy:6.1%}  (n={len(results)}){verdict}")
        report[field] = {"accuracy": round(accuracy, 4), "n": len(results), "gates": gates}
        for pair, count in confusion[field].most_common(4):
            print(f"      {count:3d}  {pair}")

    report["all_gated_criteria_pass"] = all_pass
    print(f"\nGated criteria (view, posture, colour) at {TARGET:.0%}: "
          f"{'PASS' if all_pass else 'FAIL'}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
