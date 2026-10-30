from fastapi.testclient import TestClient

from app.main import app


def test_part14_contract_describes_complete_capture_to_care_flow() -> None:
    with TestClient(app) as client:
        response = client.get("/integration/contract")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "furever-capture-to-care"
    assert [step["step"] for step in body["flow"]] == [
        "capture", "matching", "confirmation", "profile", "care", "chat", "escalation"
    ]
    assert "health observations are observations, not diagnoses" in body["guarantees"]

