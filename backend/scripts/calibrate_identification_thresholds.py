"""Build a reproducible calibration report from an identification benchmark report.

The input is the JSON written by ``benchmark_registry_matching.py``.  This tool never
chooses a production threshold automatically: a threshold is a safety policy and must
be reviewed against an approved, provenance-labelled evaluation set.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def calibration_rows(report: dict) -> list[dict[str, object]]:
    rows = []
    for result in report.get("results", []):
        known = result.get("dog_id") is not None
        rows.append(
            {
                "score": float(result.get("top_score", 0.0)),
                "correct": bool(known and result.get("top1") == result.get("dog_id")),
                "known": known,
                "accepted": bool(result.get("accepted", False)),
            }
        )
    return rows


def build_report(report: dict, *, bins: int = 10) -> dict[str, object]:
    if bins < 2:
        raise ValueError("bins must be at least 2")
    rows = calibration_rows(report)
    table = []
    for index in range(bins):
        lower = index / bins
        upper = (index + 1) / bins
        bucket = [
            row for row in rows
            if lower <= row["score"] < upper or (index == bins - 1 and row["score"] == upper)
        ]
        table.append(
            {
                "lower": round(lower, 4),
                "upper": round(upper, 4),
                "count": len(bucket),
                "mean_score": round(sum(float(row["score"]) for row in bucket) / len(bucket), 4)
                if bucket else None,
                "empirical_accuracy": round(sum(bool(row["correct"]) for row in bucket) / len(bucket), 4)
                if bucket else None,
            }
        )
    known = [row for row in rows if row["known"]]
    unknown = [row for row in rows if not row["known"]]
    return {
        "descriptor_version": report.get("descriptor_version"),
        "provenance_scope": report.get("provenance_scope", "unknown"),
        "threshold": report.get("threshold"),
        "margin": report.get("margin"),
        "queries": len(rows),
        "known_queries": len(known),
        "unknown_queries": len(unknown),
        "brier_score": round(
            sum((float(row["score"]) - float(row["correct"])) ** 2 for row in rows) / len(rows), 6
        ) if rows else None,
        "bins": table,
        "limitations": [
            "Score calibration is descriptive until the manifest has approved provenance and review.",
            "A single-source or camera-source benchmark must not be reported as multi-photographer evidence.",
            "Threshold changes require rerunning the benchmark and protected identity-safety tests.",
        ],
    }


def markdown(report: dict[str, object]) -> str:
    lines = [
        "# Identification threshold calibration",
        "",
        "This report is generated from a benchmark JSON report. It is descriptive and does not",
        "promote a threshold automatically.",
        "",
        f"- Provenance scope: `{report['provenance_scope']}`",
        f"- Descriptor: `{report['descriptor_version']}`",
        f"- Policy: threshold `{report['threshold']}`, margin `{report['margin']}`",
        f"- Queries: {report['queries']} ({report['known_queries']} known, {report['unknown_queries']} new/unknown)",
        f"- Brier score (descriptive): `{report['brier_score']}`",
        "",
        "| Score range | Queries | Mean score | Empirical correctness |",
        "|---|---:|---:|---:|",
    ]
    for bucket in report["bins"]:
        accuracy = "—" if bucket["empirical_accuracy"] is None else f"{bucket['empirical_accuracy']:.4f}"
        mean_score = "—" if bucket["mean_score"] is None else f"{bucket['mean_score']:.4f}"
        lines.append(f"| {bucket['lower']:.1f}–{bucket['upper']:.1f} | {bucket['count']} | {mean_score} | {accuracy} |")
    lines += ["", "## Limitations", ""]
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path, help="benchmark_registry_matching JSON output")
    parser.add_argument("--out", type=Path, required=True, help="JSON calibration output")
    parser.add_argument("--markdown", type=Path, required=True, help="Markdown calibration output")
    args = parser.parse_args()
    source = json.loads(args.report.read_text(encoding="utf-8"))
    result = build_report(source)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.markdown.write_text(markdown(result), encoding="utf-8")
    print(f"Calibration report: {args.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
