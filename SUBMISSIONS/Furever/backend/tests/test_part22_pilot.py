from __future__ import annotations

import json

import pytest

from scripts.evaluate_part22_pilot import load_manifest, score_manifest


def _row(case_id: str, photographer_id: str) -> dict:
    return {
        "case_id": case_id,
        "cohort": "identity",
        "photographer_id": photographer_id,
        "expected_identity": "dog-a",
        "predicted_identity": "dog-a",
        "review_status": "independent_reviewed",
        "critical_error_resolved": False,
    }


def test_pilot_requires_two_photographers(tmp_path) -> None:  # noqa: ANN001
    path = tmp_path / "pilot.jsonl"
    path.write_text(json.dumps(_row("a", "p1")) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="two pseudonymous photographers"):
        load_manifest(path)


def test_pilot_blocks_unresolved_critical_error(tmp_path) -> None:  # noqa: ANN001
    rows = [_row("a", "p1"), _row("b", "p2")]
    rows[1]["critical_error_code"] = "ID-FM"
    path = tmp_path / "pilot.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unresolved critical"):
        load_manifest(path)


def test_pilot_score_is_not_ready_until_independent_review_is_complete() -> None:
    rows = [_row("a", "p1"), {**_row("b", "p2"), "review_status": "pending_review"}]
    score = score_manifest(rows)
    assert score["photographers"] == 2
    assert score["sign_off"] == "not_ready"
    assert "unmeasured" in score["claim_boundary"]


def test_pilot_rejects_private_fields(tmp_path) -> None:  # noqa: ANN001
    row = _row("a", "p1")
    row["image_path"] = "private.jpg"
    path = tmp_path / "pilot.jsonl"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="privacy-sensitive"):
        load_manifest(path, require_multiple_photographers=False)
