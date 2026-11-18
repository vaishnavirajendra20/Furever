"""Prepare a private Part 8 annotation queue from the Mendeley archive.

The source disease label is retained only as provenance context. It is never copied
into the Part 8 visible-sign annotations. The output is a local queue and must stay
outside Git; the interactive annotator emits the metadata-only manifest.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _source_labels(root: Path) -> dict[str, str]:
    labels_path = root / "image_label.txt"
    if not labels_path.exists():
        return {}
    labels: dict[str, str] = {}
    for line in labels_path.read_text(encoding="utf-8").splitlines():
        value = line.strip().split(maxsplit=1)
        if len(value) == 2:
            labels[value[0]] = value[1]
    return labels


def build_queue(root: Path, source_id: str, license_name: str, license_reference: str) -> list[dict[str, object]]:
    labels = _source_labels(root)
    rows: list[dict[str, object]] = []
    for image in sorted(root.glob("**/*.jpg")):
        subject_group_id = image.parent.name
        rows.append(
            {
                "image_id": f"mendeley-{subject_group_id}-{image.stem}",
                "image_path": str(image.resolve()),
                "source_id": source_id,
                "license": license_name,
                "license_reference": license_reference,
                "subject_group_id": subject_group_id,
                "private": True,
                "source_label_context": labels.get(subject_group_id),
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-id", default="mendeley-5dbht54kw7-v1")
    parser.add_argument("--license", default="CC BY 4.0")
    parser.add_argument(
        "--license-reference",
        default="https://data.mendeley.com/datasets/5dbht54kw7/1",
    )
    args = parser.parse_args()
    rows = build_queue(args.source_root, args.source_id, args.license, args.license_reference)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    print(f"wrote private annotation queue: {args.output} ({len(rows)} images)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
