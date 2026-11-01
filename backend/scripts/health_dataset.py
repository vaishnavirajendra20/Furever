"""Validate and split the Part 8 visible-health annotation manifest.

The script intentionally uses only the standard library so manifest checks can run before
the model environment is installed. Input is JSON Lines; output manifests contain metadata,
never image bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

SIGNS = {
    "hair_loss", "redness", "crusting", "scaling", "wound", "swelling", "discharge",
    "eye_change", "ear_change", "visible_parasite", "body_condition_concern",
    "mobility_posture",
}
REQUIRED = {"image_id", "content_sha256", "source_id", "license", "license_reference",
            "subject_group_id", "private", "quality", "healthy_negative", "signs"}
QUALITY_FIELDS = {"lighting", "blur", "occlusion", "coat_visibility", "view_quality", "street_condition"}
FORBIDDEN_FIELDS = {
    "gps", "latitude", "longitude", "raw_gps", "face_metadata", "person_metadata",
    "image_path", "source_path", "local_path",
}


def read_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        validate_record(record, line_number)
        records.append(record)
    validate_manifest(records)
    return records


def validate_record(record: dict[str, Any], line_number: int = 0) -> None:
    if not isinstance(record, dict):
        raise ValueError(f"line {line_number}: each record must be an object")
    missing = REQUIRED - record.keys()
    if missing:
        raise ValueError(f"line {line_number}: missing fields {sorted(missing)}")
    forbidden = FORBIDDEN_FIELDS.intersection(record)
    if forbidden:
        raise ValueError(f"line {line_number}: privacy-sensitive fields are not allowed: {sorted(forbidden)}")
    if not isinstance(record["private"], bool) or not isinstance(record["healthy_negative"], bool):
        raise ValueError(f"line {line_number}: private and healthy_negative must be booleans")
    for field in ("image_id", "source_id", "license_reference", "subject_group_id"):
        if not isinstance(record[field], str) or not record[field].strip():
            raise ValueError(f"line {line_number}: {field} must be a non-empty string")
    if not isinstance(record["quality"], dict):
        raise ValueError(f"line {line_number}: quality must be an object")
    missing_quality = QUALITY_FIELDS - record["quality"].keys()
    if missing_quality:
        raise ValueError(f"line {line_number}: quality is missing {sorted(missing_quality)}")
    if record["license"] in {"", "unknown", "UNLICENSED"} or not record["license_reference"]:
        raise ValueError(f"line {line_number}: a usable license and proof reference are required")
    digest = record["content_sha256"]
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError(f"line {line_number}: content_sha256 must be a lowercase SHA-256")
    if not isinstance(record["signs"], list):
        raise ValueError(f"line {line_number}: signs must be a list")
    if not record["healthy_negative"] and not record["signs"]:
        raise ValueError(f"line {line_number}: non-negative records need at least one sign annotation")
    for sign in record["signs"]:
        if not isinstance(sign, dict):
            raise ValueError(f"line {line_number}: each sign annotation must be an object")
        if sign.get("sign") not in SIGNS:
            raise ValueError(f"line {line_number}: unknown visible sign")
        if not isinstance(sign.get("present"), bool):
            raise ValueError(f"line {line_number}: sign present must be a boolean")
        confidence = sign.get("confidence")
        if confidence is not None and (
            not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1
        ):
            raise ValueError(f"line {line_number}: confidence must be between 0 and 1")
    if record["healthy_negative"] and record["signs"]:
        raise ValueError(f"line {line_number}: healthy negatives cannot have positive signs")


def validate_manifest(records: list[dict[str, Any]]) -> None:
    """Reject duplicate content and IDs before a split can leak or overwrite data."""
    image_ids = [record["image_id"] for record in records]
    content_hashes = [record["content_sha256"] for record in records]
    if len(image_ids) != len(set(image_ids)):
        raise ValueError("manifest contains duplicate image_id values")
    if len(content_hashes) != len(set(content_hashes)):
        raise ValueError("manifest contains duplicate content_sha256 values")


def split_records(records: list[dict[str, Any]], seed: int = 7) -> dict[str, list[dict[str, Any]]]:
    """Assign complete subject groups deterministically to 70/15/15 splits."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(record["subject_group_id"], []).append(record)
    ordered = sorted(groups, key=lambda key: hashlib.sha256(f"{seed}:{key}".encode()).hexdigest())
    totals = {"train": 0, "val": 0, "test": 0}
    result = {"train": [], "val": [], "test": []}
    target = len(records)
    for group in ordered:
        remaining = {name: target * fraction - totals[name] for name, fraction in
                     (("train", .70), ("val", .15), ("test", .15))}
        destination = max(remaining, key=remaining.get)
        result[destination].extend(groups[group])
        totals[destination] += len(groups[group])
    return result


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter("healthy_negative" if r["healthy_negative"] else s["sign"]
                     for r in records for s in (r["signs"] or [{"sign": "healthy_negative"}]))
    quality = {
        field: dict(sorted(Counter(r["quality"].get(field, "unknown") for r in records).items()))
        for field in sorted(QUALITY_FIELDS)
    }
    return {"records": len(records), "subject_groups": len({r["subject_group_id"] for r in records}),
            "labels": dict(sorted(counts.items())), "quality": quality,
            "sources": dict(sorted(Counter(r["source_id"] for r in records).items()))}


def annotator_agreement(overlap: list[dict[str, Any]]) -> float:
    """Return exact agreement for reviewed pairs; refuse an empty overlap sample."""
    if not overlap:
        raise ValueError("annotator overlap sample is empty")
    matches = 0
    for row in overlap:
        if row.get("annotator_a") is None or row.get("annotator_b") is None:
            raise ValueError("annotator overlap rows need both annotations")
        matches += row["annotator_a"] == row["annotator_b"]
    return matches / len(overlap)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--split", type=Path)
    args = parser.parse_args()
    records = read_records(args.manifest)
    print(json.dumps(summarize(records), indent=2, sort_keys=True))
    if args.split:
        args.split.mkdir(parents=True, exist_ok=True)
        for name, entries in split_records(records).items():
            (args.split / f"split_{name}.jsonl").write_text(
                "".join(json.dumps(entry, sort_keys=True) + "\n" for entry in entries), encoding="utf-8"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
