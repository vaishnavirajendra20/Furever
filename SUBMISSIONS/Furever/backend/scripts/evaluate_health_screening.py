"""Evaluate visible-sign predictions without inventing a result.

Input is metadata-only JSONL with ``image_id``, boolean ``actual``, and probability
``score``. The script refuses missing, duplicate, or mismatched rows and reports basic
held-out metrics plus Brier score. It does not download data or claim medical accuracy.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(path: Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("evaluation manifest is empty")
    ids = [row.get("image_id") for row in rows]
    if any(not isinstance(value, str) or not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError("image_id values must be unique non-empty strings")
    for row in rows:
        if not isinstance(row.get("actual"), bool):
            raise ValueError("actual must be boolean")
        if not isinstance(row.get("score"), (int, float)) or not 0 <= row["score"] <= 1:
            raise ValueError("score must be between 0 and 1")
    return rows


def evaluate(rows: list[dict[str, Any]], threshold: float = 0.8) -> dict[str, float | int]:
    if not rows:
        raise ValueError("cannot evaluate an empty manifest")
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")
    predicted = [row["score"] >= threshold for row in rows]
    actual = [row["actual"] for row in rows]
    tp = sum(p and a for p, a in zip(predicted, actual, strict=True))
    tn = sum(not p and not a for p, a in zip(predicted, actual, strict=True))
    fp = sum(p and not a for p, a in zip(predicted, actual, strict=True))
    fn = sum(not p and a for p, a in zip(predicted, actual, strict=True))
    bins = {index: [] for index in range(10)}
    for row in rows:
        bins[min(int(row["score"] * 10), 9)].append(row)
    calibration_error = sum(
        len(bucket) / len(rows) * abs(
            sum(item["score"] for item in bucket) / len(bucket)
            - sum(item["actual"] for item in bucket) / len(bucket)
        )
        for bucket in bins.values() if bucket
    )
    return {
        "n": len(rows),
        "threshold": threshold,
        "sensitivity": tp / (tp + fn) if tp + fn else 0.0,
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "brier_score": sum((row["score"] - row["actual"]) ** 2 for row in rows) / len(rows),
        "expected_calibration_error": calibration_error,
        "false_positives": fp,
        "false_negatives": fn,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--threshold", type=float, default=0.8)
    args = parser.parse_args()
    print(json.dumps(evaluate(load(args.manifest), args.threshold), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
