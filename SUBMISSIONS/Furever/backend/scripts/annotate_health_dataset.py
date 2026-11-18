"""Small, local-only CLI for turning an image queue into a Part 8 manifest.

The queue may contain local image paths and is never used for evaluation. The output is
metadata-only JSONL: paths are deliberately omitted so private source locations cannot
leak into a frozen manifest. This keeps annotation possible without adding a web service
or uploading images anywhere.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from health_dataset import SIGNS, validate_record

QUALITY_FIELDS = ("lighting", "blur", "occlusion", "coat_visibility", "view_quality", "street_condition")


def _ask(prompt: str, default: str = "") -> str:
    answer = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
    return answer or default


def _annotate(item: dict[str, Any]) -> dict[str, Any]:
    path = Path(item["image_path"])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    quality = {field: _ask(field) for field in QUALITY_FIELDS}
    healthy = _ask("healthy negative? (y/n)", "n").lower() in {"y", "yes"}
    signs: list[dict[str, Any]] = []
    if not healthy:
        raw = _ask(f"visible signs, comma-separated ({', '.join(sorted(SIGNS))})")
        for sign in (value.strip() for value in raw.split(",")):
            if sign:
                confidence = float(_ask(f"confidence for {sign}", "0.5"))
                annotation: dict[str, Any] = {"sign": sign, "present": True, "confidence": confidence}
                region = _ask("normalized region x,y,width,height (optional)")
                if region:
                    values = [float(value.strip()) for value in region.split(",")]
                    if len(values) != 4:
                        raise ValueError("region must contain four comma-separated values")
                    annotation["region"] = dict(zip(("x", "y", "width", "height"), values, strict=True))
                note = _ask("neutral note (optional)")
                if note:
                    annotation["neutral_note"] = note
                signs.append(annotation)
    record = {
        "image_id": str(item["image_id"]),
        "content_sha256": digest,
        "source_id": str(item["source_id"]),
        "license": str(item["license"]),
        "license_reference": str(item["license_reference"]),
        "subject_group_id": str(item["subject_group_id"]),
        "private": bool(item.get("private", True)),
        "quality": quality,
        "healthy_negative": healthy,
        "signs": signs,
    }
    validate_record(record)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path, help="JSONL queue with local image_path and provenance fields")
    parser.add_argument("output", type=Path, help="metadata-only JSONL manifest")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.queue.read_text(encoding="utf-8").splitlines() if line.strip()]
    with args.output.open("w", encoding="utf-8") as handle:
        for index, row in enumerate(rows, 1):
            print(f"\n[{index}/{len(rows)}] {row['image_id']}")
            record = _annotate(row)
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            handle.flush()
    print(f"wrote metadata-only manifest: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
