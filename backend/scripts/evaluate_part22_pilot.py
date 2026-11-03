"""Score an anonymized Part 22 pilot and block unsupported sign-off claims."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any

_FORBIDDEN_KEYS = {
    "image_path", "photo_path", "source_url", "latitude", "longitude", "email", "phone",
    "person_name", "full_name", "address",
}
_CRITICAL_CODES = {"ID-FM", "ID-ND", "H-OVER", "H-UNDER", "REC-MIX", "PRIV-GPS"}


def load_manifest(path: Path, *, require_multiple_photographers: bool = True) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        row = json.loads(raw)
        if not isinstance(row, dict) or not isinstance(row.get("case_id"), str) or not row["case_id"]:
            raise ValueError(f"line {line_number}: every case needs a case_id")
        if row["case_id"] in seen:
            raise ValueError(f"line {line_number}: duplicate case_id")
        seen.add(row["case_id"])
        forbidden = _FORBIDDEN_KEYS.intersection(row)
        if forbidden:
            raise ValueError(f"line {line_number}: privacy-sensitive keys are not allowed: {sorted(forbidden)}")
        if not isinstance(row.get("photographer_id"), str) or not row["photographer_id"]:
            raise ValueError(f"line {line_number}: photographer_id must be a pseudonymous string")
        if row.get("review_status") not in {"independent_reviewed", "pending_review"}:
            raise ValueError(f"line {line_number}: review_status must be explicit")
        if row.get("critical_error_code") in _CRITICAL_CODES and not row.get("critical_error_resolved", False):
            raise ValueError(f"line {line_number}: unresolved critical error blocks the pilot score")
        rows.append(row)
    if not rows:
        raise ValueError("pilot manifest is empty")
    if require_multiple_photographers and len({row["photographer_id"] for row in rows}) < 2:
        raise ValueError("pilot manifest needs at least two pseudonymous photographers")
    return rows


def score_manifest(rows: list[dict[str, Any]]) -> dict[str, Any]:
    reviewed = [row for row in rows if row["review_status"] == "independent_reviewed"]
    identity = [row for row in rows if "expected_identity" in row and "predicted_identity" in row]
    health = [row for row in rows if "expected_health_present" in row]
    urgency = [row for row in rows if "expected_urgency" in row and "predicted_urgency" in row]
    record = [row for row in rows if "record_round_trip_ok" in row]
    usability = [row for row in rows if "task_seconds" in row and "ease_score" in row]
    false_merges = sum(
        row.get("expected_identity") is not None
        and row.get("predicted_identity") not in {row.get("expected_identity"), None, "new_or_uncertain", "needs_confirmation"}
        for row in identity
    )
    unresolved = [row["case_id"] for row in rows if row.get("critical_error_code") in _CRITICAL_CODES and not row.get("critical_error_resolved", False)]
    ready = len(reviewed) == len(rows) and not unresolved and len({row["photographer_id"] for row in rows}) >= 2
    return {
        "cases": len(rows),
        "photographers": len({row["photographer_id"] for row in rows}),
        "independently_reviewed": len(reviewed),
        "identity": {"cases": len(identity), "false_merges": false_merges},
        "health_observation": {"cases": len(health), "abstentions": sum(bool(row.get("health_abstained")) for row in health)},
        "urgency": {"cases": len(urgency), "exact_agreement": sum(row.get("expected_urgency") == row.get("predicted_urgency") for row in urgency)},
        "record_correctness": {"cases": len(record), "errors": sum(not row["record_round_trip_ok"] for row in record)},
        "usability": {"cases": len(usability), "mean_task_seconds": mean(row["task_seconds"] for row in usability) if usability else None, "mean_ease_score": mean(row["ease_score"] for row in usability) if usability else None},
        "unresolved_critical_cases": unresolved,
        "sign_off": "ready" if ready else "not_ready",
        "claim_boundary": "Field performance is unmeasured until this manifest is independently reviewed and signed off." if not ready else "Only the cohorts and conditions in this reviewed manifest are measured.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(score_manifest(load_manifest(args.manifest)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
