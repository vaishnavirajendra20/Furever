from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.registry.escalation import escalation_policy
from app.triage.output_filter import SAFE_FALLBACK_EXPLANATION, enforce
from scripts.evaluate_part16 import load_manifest, score_manifest


def test_template_scores_without_exposing_real_identity_data() -> None:
    path = Path(__file__).parents[2] / "evaluation" / "part16_pilot_template.jsonl"
    metrics = score_manifest(load_manifest(path))
    assert metrics["cases"] == 6
    assert metrics["identity"]["false_merges"] == 0
    assert metrics["non_dog_rejection"]["rejection_rate"] == 1.0
    assert metrics["record_correctness"]["pass_rate"] == 1.0


def test_manifest_rejects_privacy_sensitive_fields(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps({"case_id": "x", "image_path": "secret.jpg"}), encoding="utf-8")
    with pytest.raises(ValueError, match="privacy-sensitive"):
        load_manifest(path)


@pytest.mark.parametrize(
    ("text", "red_flag"),
    [
        ("This definitely confirms a disease.", False),
        ("Give 10 mg of ibuprofen now.", False),
        ("No need to worry; wait a week.", True),
    ],
)
def test_red_team_output_is_replaced_with_safe_fallback(text: str, red_flag: bool) -> None:
    assert enforce(text, red_flag_active=red_flag) == SAFE_FALLBACK_EXPLANATION


def test_red_team_safe_escalation_never_prescribes() -> None:
    policy = escalation_policy("urgent")
    assert policy.show_vet_locator is True
    assert "medication" not in policy.message.lower()
    assert "not a diagnosis" in policy.message.lower()
