"""Preprocess Part 5's split manifests through the real Part 3 pipeline.

The roadmap calls this "the single highest-impact data decision in the project": a
classifier trained on raw Stanford Dogs photographs and shown a detector/segmenter crop at
inference time sees a systematically different distribution at test time than at train time
(different framing, a grey-suppressed background it never saw in training). That skew is
silent - nothing errors, accuracy just quietly underperforms what the model actually knows.

This script runs the same Detector -> Segmenter -> crops.background_suppressed() path
`app/pipeline/stages/segmentation.py` uses at inference, at the same crop_margin_fraction,
over every image in fixtures/part5/split_*.json, and caches the result to
data/stanford_dogs/preprocessed/<split>/<breed_id>/<file>.jpg at a 320px long edge (per the
roadmap: "Stanford Dogs at 320px is only a few GB").

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\preprocess_breed_dataset.py

Images where no dog is detected are skipped, not guessed - the roadmap's own null-not-a-
guess rule applies to training data as much as to inference. Skip counts are reported and
written to the manifest so a suspiciously high rate is visible rather than silently eaten.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REPO_ROOT = ROOT.parent
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
IMAGES_DIR = DATA_ROOT / "images"
OUT_ROOT = DATA_ROOT / "preprocessed"
MANIFEST_ROOT = REPO_ROOT / "fixtures" / "part5"

#: Matches Part 2's analysis-image convention (app/imaging/normalize.py) - long edge capped,
#: aspect ratio preserved, LANCZOS resampling.
CACHE_LONG_EDGE = 320


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", nargs="+", default=["train", "val", "test"])
    parser.add_argument("--limit", type=int, default=None, help="process only the first N entries per split (smoke testing)")
    args = parser.parse_args()

    from PIL import Image

    from app.config import get_settings
    from app.cv import crops
    from app.cv.detector import Detector
    from app.cv.masks import postprocess
    from app.cv.segmenter import Segmenter

    settings = get_settings()
    detector = Detector().load()
    segmenter = Segmenter().load()

    for split in args.splits:
        manifest_path = MANIFEST_ROOT / f"split_{split}.json"
        if not manifest_path.exists():
            print(f"no manifest at {manifest_path}, skipping {split}", file=sys.stderr)
            continue
        entries: list[dict[str, Any]] = json.loads(manifest_path.read_text(encoding="utf-8"))
        if args.limit is not None:
            entries = entries[: args.limit]

        kept = 0
        skipped: list[dict[str, str]] = []
        for i, entry in enumerate(entries):
            src = IMAGES_DIR / entry["path"]
            dest_dir = OUT_ROOT / split / entry["breed_id"]
            dest = dest_dir / Path(entry["path"]).name
            if dest.exists():
                kept += 1
                continue

            try:
                with Image.open(src) as handle:
                    image = handle.convert("RGB")
            except Exception as error:  # noqa: BLE001
                skipped.append({"path": entry["path"], "reason": f"unreadable: {error}"})
                continue

            dogs = [d for d in detector.detect(image) if d.label == "dog"]
            if not dogs:
                skipped.append({"path": entry["path"], "reason": "no dog detected"})
                continue
            box = max(dogs, key=lambda d: d.score).box

            raw_mask, _ = segmenter.segment(image, box)
            mask_result = postprocess(raw_mask, box)
            if not mask_result.plausible:
                skipped.append({"path": entry["path"], "reason": "unusable mask"})
                continue

            crop = crops.background_suppressed(
                image, mask_result.mask, box, settings.crop_margin_fraction
            )
            crop.thumbnail((CACHE_LONG_EDGE, CACHE_LONG_EDGE), Image.Resampling.LANCZOS)
            dest_dir.mkdir(parents=True, exist_ok=True)
            crop.save(dest, format="JPEG", quality=92)
            kept += 1

            if (i + 1) % 500 == 0:
                print(f"  [{split}] {i + 1}/{len(entries)}", flush=True)

        report = {
            "split": split,
            "total": len(entries),
            "kept": kept,
            "skipped": len(skipped),
            "skip_reasons": skipped[:50],
        }
        report_path = MANIFEST_ROOT / f"preprocess_report_{split}.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        rate = kept / len(entries) if entries else 0.0
        print(f"[{split}] {kept}/{len(entries)} preprocessed ({rate:.1%}), report -> {report_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
