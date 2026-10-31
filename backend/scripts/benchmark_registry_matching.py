"""Evaluate registry re-identification from a small, approved manifest.

Manifest format (JSONL): one image per line::

    {"image": "photos/dog-a-1.jpg", "dog_id": "dog-a", "photographer": "p1", "split": "query"}

Unknown/new-dog queries use ``"dog_id": null`` and are reported separately as rejection rate.

Reference rows use ``split=reference``.  Queries are compared with every reference,
then reduced to one best score per dog, matching the production search behavior.
No manifest means no benchmark: this script never invents labels or metrics.
"""

from __future__ import annotations

import argparse
import json
from time import perf_counter
from pathlib import Path
from statistics import mean

from PIL import Image

from app.registry.matching import MATCH_MARGIN, MATCH_THRESHOLD, embedding, similarity


def load_manifest(path: Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not {"image", "dog_id", "split", "photographer"}.issubset(row):
            raise ValueError(
                f"line {line_number}: image, dog_id, split, and photographer are required"
            )
        if row["split"] not in {"reference", "query"}:
            raise ValueError(f"line {line_number}: split must be reference or query")
        rows.append(row)
    if not any(row["split"] == "reference" for row in rows):
        raise ValueError("manifest has no reference rows")
    if not any(row["split"] == "query" for row in rows):
        raise ValueError("manifest has no query rows")
    reference_dogs = {row["dog_id"] for row in rows if row["split"] == "reference"}
    query_dogs = {
        row["dog_id"] for row in rows if row["split"] == "query" and row["dog_id"] is not None
    }
    missing = sorted(query_dogs - reference_dogs)
    if missing:
        raise ValueError(f"query dogs without references: {', '.join(missing)}")
    if len({row["photographer"] for row in rows}) < 2:
        raise ValueError("manifest must contain at least two photographers")
    return rows


def evaluate(rows: list[dict], root: Path, threshold: float, margin: float) -> dict:
    references = []
    for row in rows:
        if row["split"] == "reference":
            with Image.open(root / row["image"]) as image:
                references.append((row["dog_id"], embedding(image.copy())))

    results = []
    timings_ms = []
    for row in rows:
        if row["split"] != "query":
            continue
        started = perf_counter()
        with Image.open(root / row["image"]) as image:
            query = embedding(image.copy())
        best_by_dog: dict[str, float] = {}
        for dog_id, vector in references:
            score = similarity(query, vector)
            best_by_dog[dog_id] = max(score, best_by_dog.get(dog_id, 0.0))
        ranked = sorted(best_by_dog.items(), key=lambda item: item[1], reverse=True)
        top_score = ranked[0][1] if ranked else 0.0
        runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
        accepted = top_score >= threshold and top_score - runner_up >= margin
        results.append(
            {
                "dog_id": row["dog_id"],
                "top1": ranked[0][0] if ranked else None,
                "top5": [dog_id for dog_id, _ in ranked[:5]],
                "top_score": top_score,
                "margin": round(top_score - runner_up, 6),
                "accepted": accepted,
            }
        )
        timings_ms.append((perf_counter() - started) * 1000)

    known = [item for item in results if item["dog_id"] is not None]
    known_in_top5 = [item for item in known if item["dog_id"] in item["top5"]]
    accepted_known = [item for item in results if item["accepted"] and item["dog_id"] == item["top1"]]
    false_matches = [item for item in results if item["accepted"] and item["dog_id"] != item["top1"]]
    rejected_known = [item for item in known if not item["accepted"] and item["dog_id"] in item["top5"]]
    unknown = [item for item in results if item["dog_id"] is None]
    unknown_rejected = [item for item in unknown if not item["accepted"]]
    return {
        "queries": len(results),
        "rank1_accuracy": round(sum(item["top1"] == item["dog_id"] for item in known) / len(known), 4) if known else 0.0,
        "rank5_accuracy": round(len(known_in_top5) / len(known), 4) if known else 0.0,
        "accepted_correct": len(accepted_known),
        "false_matches": len(false_matches),
        "abstentions": sum(not item["accepted"] for item in results),
        "known_rejection_rate": round(len(rejected_known) / len(known), 4) if known else 0.0,
        "known_retrieval_abstentions": len(rejected_known),
        "new_dog_queries": len(unknown),
        "new_dog_rejection_rate": round(len(unknown_rejected) / len(unknown), 4) if unknown else 0.0,
        "mean_top_score": round(mean(item["top_score"] for item in results), 4),
        "mean_query_latency_ms": round(mean(timings_ms), 3),
        "p95_query_latency_ms": round(sorted(timings_ms)[max(0, int(len(timings_ms) * 0.95) - 1)], 3),
        "threshold": threshold,
        "margin": margin,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--threshold", type=float, default=MATCH_THRESHOLD)
    parser.add_argument("--margin", type=float, default=MATCH_MARGIN)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="also report threshold/margin combinations using the same stored scores",
    )
    args = parser.parse_args()
    report = evaluate(load_manifest(args.manifest), args.root, args.threshold, args.margin)
    if args.sweep:
        report["sweep"] = []
        for threshold in (0.60, 0.65, 0.70, 0.72, 0.75, 0.80, 0.85, 0.90):
            for margin in (0.00, 0.03, 0.06, 0.10):
                evaluated = evaluate(load_manifest(args.manifest), args.root, threshold, margin)
                report["sweep"].append(
                    {
                        "threshold": threshold,
                        "margin": margin,
                        "rank1_accuracy": evaluated["rank1_accuracy"],
                        "rank5_accuracy": evaluated["rank5_accuracy"],
                        "false_matches": evaluated["false_matches"],
                        "abstentions": evaluated["abstentions"],
                    }
                )
    output = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
