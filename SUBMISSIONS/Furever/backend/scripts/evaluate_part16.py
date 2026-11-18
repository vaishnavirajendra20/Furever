"""Score an anonymized Part 16 replay manifest.

The manifest contains outcomes, not images or personal data. This tool intentionally does
not calculate a medical-diagnosis score: health rows measure observable-sign agreement and
safe abstention only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

_FORBIDDEN_KEYS = {
    "image_path",
    "photo_path",
    "source_url",
    "latitude",
    "longitude",
    "email",
    "phone",
    "person_name",
}
_ABSTAIN_STATES = {None, "", "new_or_uncertain", "needs_confirmation", "not_a_dog", "abstain"}


def load_manifest(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        row = json.loads(raw)
        if not isinstance(row, dict) or not row.get("case_id"):
            raise ValueError(f"line {line_number}: every case needs a case_id")
        forbidden = _FORBIDDEN_KEYS.intersection(row)
        if forbidden:
            raise ValueError(f"line {line_number}: privacy-sensitive keys are not allowed: {sorted(forbidden)}")
        rows.append(row)
    return rows


def _identity_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [row for row in rows if "expected_identity" in row]
    if not cases:
        return {"cases": 0, "accuracy": None, "false_merges": 0, "false_merge_rate": None}
    correct = 0
    false_merges = 0
    for row in cases:
        expected = row.get("expected_identity")
        predicted = row.get("predicted_identity")
        if expected is None:
            correct += int(predicted in _ABSTAIN_STATES)
        else:
            correct += int(predicted == expected)
            false_merges += int(predicted not in _ABSTAIN_STATES and predicted != expected)
    return {
        "cases": len(cases),
        "accuracy": round(correct / len(cases), 4),
        "false_merges": false_merges,
        "false_merge_rate": round(false_merges / len(cases), 4),
    }


def _non_dog_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [row for row in rows if row.get("expected_is_dog") is False]
    rejected = [row for row in cases if row.get("predicted_is_dog") is False or row.get("predicted_state") in {"not_a_dog", "rejected"}]
    return {
        "cases": len(cases),
        "rejected": len(rejected),
        "rejection_rate": round(len(rejected) / len(cases), 4) if cases else None,
    }


def _health_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [row for row in rows if "expected_health_present" in row]
    if not cases:
        return {"cases": 0, "agreement": None, "abstentions": 0, "abstention_rate": None}
    agreement = sum(row.get("predicted_health_present") == row.get("expected_health_present") for row in cases)
    abstentions = sum(bool(row.get("health_abstained")) for row in cases)
    return {
        "cases": len(cases),
        "agreement": round(agreement / len(cases), 4),
        "abstentions": abstentions,
        "abstention_rate": round(abstentions / len(cases), 4),
    }


def _urgency_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [row for row in rows if "expected_urgency" in row]
    correct = sum(row.get("predicted_urgency") == row.get("expected_urgency") for row in cases)
    return {"cases": len(cases), "exact_agreement": round(correct / len(cases), 4) if cases else None}


def score_manifest(rows: list[dict[str, Any]]) -> dict[str, Any]:
    round_trip_cases = [row for row in rows if "record_round_trip_ok" in row]
    round_trip_errors = sum(not bool(row["record_round_trip_ok"]) for row in round_trip_cases)
    return {
        "cases": len(rows),
        "identity": _identity_metrics(rows),
        "non_dog_rejection": _non_dog_metrics(rows),
        "health_observation": _health_metrics(rows),
        "urgency": _urgency_metrics(rows),
        "record_correctness": {
            "cases": len(round_trip_cases),
            "errors": round_trip_errors,
            "pass_rate": round((len(round_trip_cases) - round_trip_errors) / len(round_trip_cases), 4)
            if round_trip_cases
            else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(score_manifest(load_manifest(args.manifest)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
