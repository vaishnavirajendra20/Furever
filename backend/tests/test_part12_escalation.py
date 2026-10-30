from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

from app.registry.escalation import build_care_summary, escalation_policy


def _dog() -> SimpleNamespace:
    return SimpleNamespace(id=uuid4(), public_code="FD-PART12", display_name="Milo")


def _observation(*, urgency: str, present: bool = True, issue_status: str = "open") -> SimpleNamespace:
    return SimpleNamespace(
        sign="redness",
        present=present,
        urgency=urgency,
        confidence=0.86,
        extent="small",
        verification_status="unconfirmed",
        issue_status=issue_status,
        observed_at=datetime(2026, 10, 30),
    )


def test_serious_observation_gets_vet_and_rescue_action_without_precise_location() -> None:
    summary = build_care_summary(
        _dog(),
        [_observation(urgency="urgent")],
        [
            SimpleNamespace(
                observed_at=datetime(2026, 10, 30),
                location_label="North market",
                location_precision="neighborhood",
                latitude_approx=12.9716,
                longitude_approx=77.5946,
            )
        ],
    )

    assert summary["urgency"] == "urgent"
    assert summary["escalation"]["show_vet_locator"] is True
    assert summary["escalation"]["show_rescue_guidance"] is True
    assert summary["last_reported_area"] == {
        "label": "North market",
        "precision": "neighborhood",
    }
    assert "12.9716" not in summary["shareable_text"]
    assert "77.5946" not in summary["shareable_text"]
    assert "evidence_photo_url" not in summary


def test_routine_observation_does_not_create_unnecessary_panic() -> None:
    summary = build_care_summary(_dog(), [_observation(urgency="routine")], [])

    assert summary["escalation"]["priority"] == "low"
    assert summary["escalation"]["show_vet_locator"] is False
    assert "No urgent escalation" in summary["escalation"]["message"]


def test_unknown_or_resolved_observations_fail_safe_to_human_review() -> None:
    assert escalation_policy("future_value").urgency == "not_assessed"
    summary = build_care_summary(
        _dog(),
        [_observation(urgency="urgent", issue_status="resolved")],
        [],
    )
    assert summary["urgency"] == "not_assessed"
    assert summary["observations"] == []
