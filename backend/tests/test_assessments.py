"""Tests for Task 2.5: completed symptom assessments saved to the dog's history.

Builds a minimal app exposing the dogs, triage and assessments routers over a shared
in-memory database, and overrides ``get_triage_service`` with a deterministic
``FixedOrderSelector`` + stub Ollama client (the same technique as ``test_triage_api.py``),
so no live Ollama server is needed. The whole point of these tests is the wiring Task 2.5
adds on top of the already-tested triage engine: an authenticated dog's completed
assessment is saved with an explicit AI-generated label, and never leaks to another dog.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, timedelta
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.accounts import models as _account_models  # noqa: F401
from app.api.assessments import router as assessments_router
from app.api.dogs import router as dogs_router
from app.api.owners import router as owners_router
from app.api.triage import router as triage_router
from app.assessments import models as _assessment_models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.llm.client import OllamaUnavailableError
from app.medications import models as _medication_models  # noqa: F401
from app.services.triage_service import TriageService, get_triage_service
from app.triage.question_selector import FixedOrderSelector
from app.visits import models as _visit_models  # noqa: F401

PASSWORD = "a-secret-password"


class _StubOllamaClient:
    """Always declines - assessment explanations fall back to the knowledge base."""

    async def generate(self, prompt, *, system=None, format_schema=None, options=None):  # noqa: ANN001, ANN201
        raise OllamaUnavailableError("stub: unavailable")

    async def embed(self, text, *, model=None):  # noqa: ANN001, ANN201
        raise OllamaUnavailableError("stub: embeddings unavailable")


@pytest.fixture
def triage_service() -> TriageService:
    return TriageService(  # type: ignore[arg-type] - _StubOllamaClient is a duck-typed test double
        question_selector=FixedOrderSelector(), llm_client=_StubOllamaClient()
    )


@pytest.fixture
def client(triage_service: TriageService) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _override_db() -> Iterator:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(dogs_router)
    app.include_router(owners_router)
    app.include_router(triage_router)
    app.include_router(assessments_router)
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_triage_service] = lambda: triage_service
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def _register(client: TestClient, login_id: str, name: str, **profile) -> tuple[str, dict]:
    response = client.post(
        "/dogs/register",
        json={"login_id": login_id, "password": PASSWORD, "name": name, **profile},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return body["token"], body["dog"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _complete_via_screen(client: TestClient, token: str, present: list[str]) -> dict:
    session_id = client.post("/triage/sessions", json={}, headers=_auth(token)).json()["session_id"]
    return client.post(
        f"/triage/sessions/{session_id}/screen",
        json={"present_symptom_ids": present},
        headers=_auth(token),
    ).json()


def _answer_until_done(client: TestClient, token: str, session_id: str, state: dict) -> dict:
    guard = 0
    while not state["is_complete"]:
        guard += 1
        assert guard < 20, "conversation did not terminate"
        question = state["pending_question"]
        if question["kind"] == "open_text":
            state = client.post(
                f"/triage/sessions/{session_id}/describe", json={}, headers=_auth(token)
            ).json()
            continue
        symptom_id = question["options"][0]["symptom_id"]
        state = client.post(
            f"/triage/sessions/{session_id}/answer",
            json={"symptom_id": symptom_id, "present": False},
            headers=_auth(token),
        ).json()
    return state


# -- the saved assessment and its AI-generated label --------------------------------------


def test_completed_red_flag_assessment_is_saved_with_an_ai_label(client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    body = _complete_via_screen(client, token, ["seizure"])

    assert body["is_complete"] is True
    assert body["result"]["urgency"] == "emergency_now"

    assessments = client.get("/assessments", headers=_auth(token)).json()
    assert len(assessments) == 1
    saved = assessments[0]
    assert saved["dog_id"] == dog["id"]
    # The clear AI-generated label (requirement 12), distinct from a vet-confirmed visit.
    assert saved["source"] == "ai_assessment"
    assert saved["verification_status"] == "unconfirmed"
    assert saved["urgency"] == "emergency_now"
    assert "seizure" in saved["triggered_red_flags"]
    assert "Seizure" in saved["present_symptoms"]


def test_completion_saves_exactly_once(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    _complete_via_screen(client, token, ["seizure"])
    # Re-listing must not grow the record - completion is idempotent.
    assert len(client.get("/assessments", headers=_auth(token)).json()) == 1


def test_benign_path_saves_assessment_with_symptom_episode(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    session_id = client.post("/triage/sessions", json={}, headers=_auth(token)).json()["session_id"]
    state = client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": []}, headers=_auth(token)
    ).json()

    assert state["pending_question"]["kind"] == "open_text"
    state = client.post(
        f"/triage/sessions/{session_id}/describe",
        json={
            "text": "he's been off his food for a couple of days",
            "onset": "started two days ago",
            "duration": "about 48 hours",
            "severity_trend": "worsening",
        },
        headers=_auth(token),
    ).json()

    state = _answer_until_done(client, token, session_id, state)
    assert state["is_complete"] is True

    assessments = client.get("/assessments", headers=_auth(token)).json()
    assert len(assessments) == 1
    saved = assessments[0]
    assert saved["onset"] == "started two days ago"
    assert saved["duration"] == "about 48 hours"
    assert saved["severity_trend"] == "worsening"


def test_anonymous_triage_saves_nothing(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    # No auth header: the triage still works (demo path) but produces no assessment.
    session_id = client.post("/triage/sessions", json={}).json()["session_id"]
    body = client.post(
        f"/triage/sessions/{session_id}/screen", json={"present_symptom_ids": ["seizure"]}
    ).json()
    assert body["is_complete"] is True
    assert client.get("/assessments", headers=_auth(token)).json() == []


# -- cross-dog isolation -------------------------------------------------------------------


def test_assessments_are_scoped_to_the_authenticated_dog(client: TestClient) -> None:
    token_a, _dog_a = _register(client, "rex", "Rex")
    token_b, _dog_b = _register(client, "bella", "Bella")

    _complete_via_screen(client, token_a, ["seizure"])

    # Dog B sees none of dog A's assessments.
    assert client.get("/assessments", headers=_auth(token_b)).json() == []

    assessment_id = client.get("/assessments", headers=_auth(token_a)).json()[0]["id"]
    # And cannot fetch one by id.
    assert client.get(f"/assessments/{assessment_id}", headers=_auth(token_b)).status_code == 404
    assert client.get(f"/assessments/{assessment_id}", headers=_auth(token_a)).status_code == 200


def test_listing_assessments_requires_auth(client: TestClient) -> None:
    assert client.get("/assessments").status_code == 401


# -- the dog's profile context is attached to the conversation -----------------------------


def test_dog_profile_context_is_gathered(client: TestClient, triage_service: TriageService) -> None:
    token, _dog = _register(
        client,
        "rex",
        "Rex",
        breed="Labrador Retriever",
        allergies="peanuts",
        medical_conditions="mild hip dysplasia",
    )
    session_id = client.post("/triage/sessions", json={}, headers=_auth(token)).json()["session_id"]

    conversation = triage_service.get(UUID(session_id))
    assert conversation is not None
    assert conversation.dog_context is not None
    profile = conversation.dog_context["profile"]
    assert profile["breed"] == "Labrador Retriever"
    assert profile["allergies"] == "peanuts"
    assert profile["medical_conditions"] == "mild hip dysplasia"


def test_age_group_is_derived_from_date_of_birth(
    client: TestClient, triage_service: TriageService
) -> None:
    token, _dog = _register(client, "rex", "Rex", date_of_birth=(date.today() - timedelta(days=200)).isoformat())
    session_id = client.post("/triage/sessions", json={}, headers=_auth(token)).json()["session_id"]

    conversation = triage_service.get(UUID(session_id))
    assert conversation is not None
    assert conversation.dog_context is not None
    assert conversation.dog_context["profile"]["age_group"] == "puppy"


def test_selected_private_profile_is_bound_to_owner_context(
    client: TestClient, triage_service: TriageService
) -> None:
    registration = client.post(
        "/owners/register",
        json={"login_id": "private-assistant-owner", "password": PASSWORD, "display_name": "Owner"},
    )
    assert registration.status_code == 201, registration.text
    token = registration.json()["token"]
    profile = client.post(
        "/owners/private-dogs",
        json={"name": "Luna", "breed": "Mixed", "allergies": "chicken"},
        headers=_auth(token),
    )
    assert profile.status_code == 201, profile.text
    private_dog_id = profile.json()["id"]

    response = client.post(
        "/triage/sessions",
        json={"private_dog_id": private_dog_id},
        headers=_auth(token),
    )
    assert response.status_code == 200, response.text
    state = response.json()
    assert state["context_kind"] == "private_dog"
    assert state["private_dog_id"] == private_dog_id
    conversation = triage_service.get(UUID(state["session_id"]))
    assert conversation is not None
    assert conversation.owner_account_id is not None
    assert conversation.dog_context is not None
    assert conversation.dog_context["profile"]["private_dog_id"] == private_dog_id
    assert conversation.dog_context["profile"]["name"] == "Luna"


def test_private_assistant_session_cannot_be_read_by_another_owner(
    client: TestClient,
) -> None:
    owner_a = client.post(
        "/owners/register",
        json={"login_id": "private-assistant-a", "password": PASSWORD},
    ).json()
    owner_b = client.post(
        "/owners/register",
        json={"login_id": "private-assistant-b", "password": PASSWORD},
    ).json()
    profile = client.post(
        "/owners/private-dogs",
        json={"name": "Rex"},
        headers=_auth(owner_a["token"]),
    ).json()
    session = client.post(
        "/triage/sessions",
        json={"private_dog_id": profile["id"]},
        headers=_auth(owner_a["token"]),
    ).json()

    response = client.get(
        f"/triage/sessions/{session['session_id']}", headers=_auth(owner_b["token"])
    )
    assert response.status_code == 403
