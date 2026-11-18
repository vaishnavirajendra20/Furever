"""HTTP-level tests for the triage endpoints (PROJECT_ROADMAP.md Part 9).

Overrides `get_triage_service` with a `TriageService` built on `FixedOrderSelector` and a
stub Ollama client, so these tests never depend on a real Ollama server being reachable -
see app.api.triage's module docstring for why the endpoints use FastAPI dependency
injection specifically to make this possible.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.llm.client import OllamaUnavailableError
from app.main import app
from app.services.triage_service import TriageService, get_triage_service
from app.triage.question_selector import FixedOrderSelector


class _StubOllamaClient:
    """Always declines - the API tests care about routing and shape, not LLM prose."""

    async def generate(self, prompt, *, system=None, format_schema=None, options=None):  # noqa: ANN001, ANN201
        raise OllamaUnavailableError("stub: unavailable")

    async def embed(self, text, *, model=None):  # noqa: ANN001, ANN201
        raise OllamaUnavailableError("stub: embeddings not available")


class _RoutingOllamaClient:
    """Returns a canned response keyed off which schema is being requested, so one stub
    can serve both extraction and assessment calls differently within a single test."""

    def __init__(self, extraction_response: dict | None = None) -> None:
        self.extraction_response = extraction_response
        self.calls: list[dict] = []

    async def generate(self, prompt, *, system=None, format_schema=None, options=None):  # noqa: ANN001, ANN201
        self.calls.append({"prompt": prompt, "format_schema": format_schema})
        required = (format_schema or {}).get("required", [])
        if "mentions" in required:
            return json.dumps(self.extraction_response or {"mentions": []})
        if "explanations" in required:
            return json.dumps({"explanations": []})
        raise OllamaUnavailableError("stub: unexpected call shape")

    async def embed(self, text, *, model=None):  # noqa: ANN001, ANN201
        raise OllamaUnavailableError("stub: embeddings not available")


@pytest.fixture
def triage_client(client: TestClient) -> Iterator[TestClient]:
    test_service = TriageService(
        question_selector=FixedOrderSelector(), llm_client=_StubOllamaClient()
    )
    app.dependency_overrides[get_triage_service] = lambda: test_service
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_triage_service, None)


@pytest.fixture
def extracting_client(
    client: TestClient,
) -> Iterator[tuple[TestClient, _RoutingOllamaClient, TriageService]]:
    """Like `triage_client`, but the LLM client actually extracts symptoms from free text
    instead of declining - used to test the extraction wiring itself, not just that it
    degrades safely when absent. The service is also returned so tests can inspect session
    state directly rather than only through the API's JSON shape."""
    stub = _RoutingOllamaClient()
    test_service = TriageService(question_selector=FixedOrderSelector(), llm_client=stub)
    app.dependency_overrides[get_triage_service] = lambda: test_service
    try:
        yield client, stub, test_service
    finally:
        app.dependency_overrides.pop(get_triage_service, None)


def test_create_session_returns_the_emergency_screen(triage_client: TestClient) -> None:
    response = triage_client.post("/triage/sessions", json={})
    assert response.status_code == 201
    body = response.json()
    assert body["is_complete"] is False
    assert body["pending_question"]["kind"] == "emergency_screen"
    assert len(body["pending_question"]["options"]) == 13


def test_emergency_screen_with_a_red_flag_ends_immediately(triage_client: TestClient) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    response = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": ["seizure"]}
    )
    body = response.json()
    assert body["is_complete"] is True
    assert body["result"]["urgency"] == "emergency_now"
    assert "seizure" in body["result"]["triggered_red_flags"]
    assert body["pending_question"] is None


def _answer_until_done(triage_client: TestClient, session_id: str, state: dict) -> tuple[dict, list[str]]:
    """Drives a conversation to completion, answering the one-time open-text turn with
    nothing and every fixed question with "no". Returns the final state plus the ids of the
    fixed (single_symptom) questions actually asked, in order."""
    asked_ids: list[str] = []
    guard = 0
    while not state["is_complete"]:
        guard += 1
        assert guard < 20, "conversation did not terminate"
        question = state["pending_question"]
        if question["kind"] == "open_text":
            state = triage_client.post(f"/triage/sessions/{session_id}/describe", json={}).json()
            continue
        symptom_id = question["options"][0]["symptom_id"]
        asked_ids.append(symptom_id)
        state = triage_client.post(
            f"/triage/sessions/{session_id}/answer",
            json={"symptom_id": symptom_id, "present": False},
        ).json()
    return state, asked_ids


def test_benign_path_reaches_completion_and_carries_the_disclaimer(
    triage_client: TestClient,
) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    state = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []}
    ).json()

    state, _asked_ids = _answer_until_done(triage_client, session_id, state)

    assert state["result"]["urgency"] == "monitor_at_home"
    assert state["result"]["disclaimer"]
    assert state["result"]["possible_explanations"] == []  # stub client declines


# -- the open-ended turn offered before history-taking's fixed questions --------------------


def test_open_text_is_offered_immediately_after_a_clear_screen(triage_client: TestClient) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    state = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []}
    ).json()
    assert state["pending_question"]["kind"] == "open_text"
    assert state["pending_question"]["options"] == []


def test_describe_before_screen_is_rejected(triage_client: TestClient) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    response = triage_client.post(f"/triage/sessions/{session_id}/describe", json={})
    assert response.status_code == 422


def test_describing_symptoms_upfront_skips_the_matching_fixed_questions(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    """The whole point of offering this turn first: a real description can answer several
    of the fixed questions at once, via the same extraction already used elsewhere."""
    triage_client, stub, _service = extracting_client
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    state = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []}
    ).json()
    assert state["pending_question"]["kind"] == "open_text"

    stub.extraction_response = {
        "mentions": [
            {"symptom_id": "vomiting_occasional", "present": True},
            {"symptom_id": "decreased_appetite", "present": True},
        ]
    }
    state = triage_client.post(
        f"/triage/sessions/{session_id}/describe",
        json={"text": "she threw up once and hasn't wanted to eat since"},
    ).json()

    assert state["pending_question"]["kind"] == "single_symptom"
    state, asked_ids = _answer_until_done(triage_client, session_id, state)
    assert "vomiting_occasional" not in asked_ids
    assert "decreased_appetite" not in asked_ids
    assert state["result"]["urgency"] == "monitor_at_home"


def test_describe_is_only_offered_once(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    triage_client, _stub, _service = extracting_client
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    triage_client.post(f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []})

    first = triage_client.post(
        f"/triage/sessions/{session_id}/describe", json={"text": "first note"}
    ).json()
    second = triage_client.post(
        f"/triage/sessions/{session_id}/describe", json={"text": "should be a no-op"}
    ).json()

    assert first["pending_question"]["kind"] != "open_text"
    assert second == first


def test_unknown_symptom_id_in_screen_is_rejected(triage_client: TestClient) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    response = triage_client.post(
        f"/triage/sessions/{session_id}/screen",
        json={"present_symptom_ids": ["not_a_real_symptom"]},
    )
    assert response.status_code == 422
    assert "message" in response.json()["detail"]


def test_answer_before_screen_is_rejected(triage_client: TestClient) -> None:
    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    response = triage_client.post(
        f"/triage/sessions/{session_id}/answer",
        json={"symptom_id": "limping", "present": True},
    )
    assert response.status_code == 422


def test_unknown_session_id_returns_404(triage_client: TestClient) -> None:
    response = triage_client.get(f"/triage/sessions/{uuid4()}")
    assert response.status_code == 404
    assert "message" in response.json()["detail"]


def test_breed_context_present_when_verified(triage_client: TestClient) -> None:
    session_id = triage_client.post(
        "/triage/sessions", json={"mock_verification": "verified_labrador"}
    ).json()["session_id"]
    body = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": ["seizure"]}
    ).json()
    assert any("hip dysplasia" in note for note in body["result"]["breed_context"])


def test_breed_context_suppressed_when_uncertain(triage_client: TestClient) -> None:
    session_id = triage_client.post(
        "/triage/sessions", json={"mock_verification": "uncertain_mixed"}
    ).json()["session_id"]
    body = triage_client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": ["seizure"]}
    ).json()
    assert body["result"]["breed_context"] == []


def test_unknown_mock_verification_key_is_rejected(triage_client: TestClient) -> None:
    response = triage_client.post(
        "/triage/sessions", json={"mock_verification": "not_a_real_key"}
    )
    assert response.status_code == 422


# -- free-text extraction wiring (task 5) ---------------------------------------------------


def test_red_flag_named_only_in_the_screen_note_still_escalates(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    """No box ticked at all - the red flag comes entirely from the owner's own words."""
    triage_client, stub, _service = extracting_client
    stub.extraction_response = {"mentions": [{"symptom_id": "seizure", "present": True}]}

    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    body = triage_client.post(
        f"/triage/sessions/{session_id}/screen",
        json={"present_symptom_ids": [], "note": "she just had a seizure a minute ago"},
    ).json()

    assert body["is_complete"] is True
    assert body["result"]["urgency"] == "emergency_now"
    assert "seizure" in body["result"]["triggered_red_flags"]


def test_benign_symptom_named_in_the_note_is_not_asked_about_again(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    triage_client, stub, _service = extracting_client
    stub.extraction_response = {"mentions": [{"symptom_id": "limping", "present": True}]}

    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    state = triage_client.post(
        f"/triage/sessions/{session_id}/screen",
        json={"present_symptom_ids": [], "note": "she's been limping on her front leg"},
    ).json()

    state, asked_ids = _answer_until_done(triage_client, session_id, state)

    assert "limping" not in asked_ids
    # One fewer live turn than the no-note benign path (which needs all 7) - "limping" was
    # already answered by the time history-taking started.
    assert len(asked_ids) == 6


def test_a_note_on_an_answer_cannot_downgrade_the_answer_just_given(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    """Extraction only ever fills in *other* symptoms - the chip answer for the symptom
    actually being asked about is authoritative, whatever the note-derived extraction says
    about that same id."""
    triage_client, stub, service = extracting_client
    from uuid import UUID

    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    triage_client.post(f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []})

    stub.extraction_response = {
        "mentions": [{"symptom_id": "vomiting_occasional", "present": False}]
    }
    triage_client.post(
        f"/triage/sessions/{session_id}/answer",
        json={
            "symptom_id": "vomiting_occasional",
            "present": True,
            "free_text": "actually now that I think about it, probably not",
        },
    )

    conversation = service.get(UUID(session_id))
    assert conversation is not None
    assert conversation.session.answers["vomiting_occasional"].present is True


def test_a_note_can_still_fill_in_a_different_symptom_on_the_same_turn(
    extracting_client: tuple[TestClient, _RoutingOllamaClient, TriageService],
) -> None:
    triage_client, stub, service = extracting_client
    from uuid import UUID

    session_id = triage_client.post("/triage/sessions", json={}).json()["session_id"]
    triage_client.post(f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []})

    stub.extraction_response = {"mentions": [{"symptom_id": "decreased_appetite", "present": True}]}
    triage_client.post(
        f"/triage/sessions/{session_id}/answer",
        json={
            "symptom_id": "vomiting_occasional",
            "present": False,
            "free_text": "she's also barely eating the last two days",
        },
    )

    conversation = service.get(UUID(session_id))
    assert conversation is not None
    assert conversation.session.answers["decreased_appetite"].present is True
