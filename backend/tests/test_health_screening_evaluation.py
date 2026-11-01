from __future__ import annotations

import pytest

from scripts.evaluate_health_screening import evaluate, load


def test_evaluation_reports_basic_held_out_metrics() -> None:
    report = evaluate([
        {"image_id": "a", "actual": True, "score": 0.9},
        {"image_id": "b", "actual": False, "score": 0.1},
    ])
    assert report["sensitivity"] == 1.0
    assert report["specificity"] == 1.0
    assert report["precision"] == 1.0
    assert report["expected_calibration_error"] == pytest.approx(0.1)
    assert report["false_positives"] == 0
    assert report["false_negatives"] == 0


def test_evaluation_rejects_empty_or_malformed_data(tmp_path) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load(empty)

    with pytest.raises(ValueError, match="boolean"):
        load_rows = [{"image_id": "a", "actual": "yes", "score": 0.5}]
        path = tmp_path / "bad.jsonl"
        import json
        path.write_text(json.dumps(load_rows[0]) + "\n", encoding="utf-8")
        load(path)
