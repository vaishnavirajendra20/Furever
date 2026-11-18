from app.api.integration import integration_contract


def test_part14_contract_describes_complete_capture_to_care_flow() -> None:
    body = integration_contract()
    assert body["name"] == "furever-capture-to-care"
    assert [step["step"] for step in body["flow"]] == [
        "capture", "matching", "confirmation", "profile", "care_summary", "care", "chat", "escalation"
    ]
    assert "health observations are observations, not diagnoses" in body["guarantees"]
    assert body["migration"]["default_mode"] == "dry_run"

