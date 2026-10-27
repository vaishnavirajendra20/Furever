"""Tests for Task 2.6: shared medical context and data integrity.

These verify that the dog's Profile, History (visits), Medications and AI assessments feed a
single, provenance-carrying medical context for AI Assist, and that the integrity guarantees
hold: a confirmed vet diagnosis is never overwritten by an AI prediction, the AI never
creates medication or visit records, context is bounded and cross-dog-isolated, and contact
details stay out of the AI context.

The app exposes the dogs, triage and assessments routers over a shared in-memory database
(the same StaticPool technique as ``test_assessments.py``), plus a direct ``db_session`` for
inspecting and seeding records. ``get_triage_service`` is overridden with a deterministic
``FixedOrderSelector`` + stub Ollama client so no live model is needed.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.assessments import router as assessments_router
from app.api.dogs import router as dogs_router
from app.api.triage import router as triage_router
from app.assessments import models as _assessment_models  # noqa: F401
from app.assessments.context import gather_dog_context
from app.assessments.models import Assessment
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.dogs.models import Dog
from app.llm.client import OllamaUnavailableError
from app.medications import models as _medication_models  # noqa: F401
from app.medications.models import Medication
from app.services.triage_service import TriageService, get_triage_service
from app.triage.question_selector import FixedOrderSelector
from app.visits import models as _visit_models  # noqa: F401
from app.visits.models import VeterinaryVisit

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
def session_factory() -> Iterator[sessionmaker]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


@pytest.fixture
def client(session_factory: sessionmaker, triage_service: TriageService) -> Iterator[TestClient]:
    def _override_db() -> Iterator:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(dogs_router)
    app.include_router(triage_router)
    app.include_router(assessments_router)
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_triage_service] = lambda: triage_service
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session(session_factory: sessionmaker) -> Iterator[Session]:
    db = session_factory()
    yield db
    db.close()


# -- helpers --------------------------------------------------------------------------------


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


def _dog(db: Session, dog_id: str) -> Dog:
    dog = db.get(Dog, UUID(dog_id))
    assert dog is not None
    return dog


def _visit(db: Session, dog_id: str, diagnosis: str, visit_date: datetime | None = None) -> VeterinaryVisit:
    now = datetime.now(UTC)
    visit = VeterinaryVisit(
        dog_id=UUID(dog_id),
        source="manual_entry",
        verification_status="verified",
        visit_date=visit_date or now,
        reason_for_visit="lethargy and appetite loss",
        diagnosis=diagnosis,
        tests_and_results="blood panel: elevated liver enzymes",
        treatments_prescribed="antibiotics and a bland diet",
        follow_up_recommendations="return in two weeks for a recheck",
        clinic_name="City Vet Clinic",
        clinic_phone="+1 555 0100",
        clinic_email="frontdesk@cityvet.example",
        created_at=now,
        updated_at=now,
    )
    db.add(visit)
    db.commit()
    return visit


def _medication(db: Session, dog_id: str, name: str, status: str = "active") -> Medication:
    now = datetime.now(UTC)
    med = Medication(
        dog_id=UUID(dog_id),
        name=name,
        status=status,
        source="manual_entry",
        verification_status="verified",
        instructions="with food",
        created_at=now,
        updated_at=now,
    )
    db.add(med)
    db.commit()
    return med


def _assessment(db: Session, dog_id: str) -> Assessment:
    now = datetime.now(UTC)
    assessment = Assessment(
        dog_id=UUID(dog_id),
        urgency="urgent_vet_visit",
        triggered_red_flags=[],
        present_symptoms=["Vomiting"],
        possible_explanations=[
            {"label": "dietary indiscretion", "supporting_observations": ["recent food change"], "certainty": "possible"}
        ],
        recommended_next_steps=["monitor hydration"],
        what_to_monitor=["vomiting frequency"],
        breed_context=[],
        free_text_notes=["owner reports recent food change"],
        source="ai_assessment",
        verification_status="unconfirmed",
        created_at=now,
    )
    db.add(assessment)
    db.commit()
    return assessment


def _complete_assessment(client: TestClient, token: str, present: list[str]) -> dict:
    session_id = client.post("/triage/sessions", json={}, headers=_auth(token)).json()["session_id"]
    state = client.post(
        f"/triage/sessions/{session_id}/screen",
        json={"present_symptom_ids": present},
        headers=_auth(token),
    ).json()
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


# -- shared context completeness (req 3) ----------------------------------------------------


def test_context_includes_all_four_sections(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex", breed="Labrador Retriever")
    _visit(db_session, dog["id"], "hip dysplasia")
    _medication(db_session, dog["id"], "carprofen")
    _assessment(db_session, dog["id"])

    context = gather_dog_context(db_session, _dog(db_session, dog["id"]))

    assert context["profile"]["breed"] == "Labrador Retriever"
    assert context["recent_visits"][0]["diagnosis"] == "hip dysplasia"
    assert context["recent_visits"][0]["tests_and_results"] == "blood panel: elevated liver enzymes"
    assert context["recent_visits"][0]["treatments_prescribed"] == "antibiotics and a bland diet"
    assert context["recent_visits"][0]["follow_up_recommendations"] == "return in two weeks for a recheck"
    assert context["current_medications"][0]["name"] == "carprofen"
    assert context["recent_assessments"][0]["present_symptoms"] == ["Vomiting"]


def test_context_omits_contact_details(db_session: Session, client: TestClient) -> None:
    """Req 9: contact details never reach the AI context."""
    token, dog = _register(client, "rex", "Rex")
    _visit(db_session, dog["id"], "ear infection")

    context = gather_dog_context(db_session, _dog(db_session, dog["id"]))
    visit_entry = context["recent_visits"][0]

    assert "clinic_phone" not in visit_entry
    assert "clinic_email" not in visit_entry
    assert "clinic_address" not in visit_entry
    assert "clinic_name" not in visit_entry


# -- provenance (req 5) ---------------------------------------------------------------------


def test_every_fact_carries_provenance(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    _visit(db_session, dog["id"], "hip dysplasia")
    _medication(db_session, dog["id"], "carprofen")
    _assessment(db_session, dog["id"])

    context = gather_dog_context(db_session, _dog(db_session, dog["id"]))

    assert context["profile"]["source"] == "owner_profile"
    assert context["recent_visits"][0]["source"] == "manual_entry"
    assert context["recent_visits"][0]["verification_status"] == "verified"
    assert context["current_medications"][0]["verification_status"] == "verified"
    assert context["recent_assessments"][0]["source"] == "ai_assessment"
    assert context["recent_assessments"][0]["verification_status"] == "unconfirmed"


# -- bounded / prioritised context (req 4) --------------------------------------------------


def test_context_is_bounded_to_recent_records(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    base = datetime.now(UTC)
    for i in range(8):
        _visit(db_session, dog["id"], f"diagnosis {i}", visit_date=base - timedelta(days=i))

    context = gather_dog_context(db_session, _dog(db_session, dog["id"]))

    assert len(context["recent_visits"]) == 5
    # Newest first: the most recent visit is the one with no day offset.
    assert context["recent_visits"][0]["diagnosis"] == "diagnosis 0"
    assert context["recent_visits"][-1]["diagnosis"] == "diagnosis 4"


def test_only_active_medications_are_current(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    _medication(db_session, dog["id"], "carprofen", status="active")
    _medication(db_session, dog["id"], "old-antibiotic", status="completed")

    context = gather_dog_context(db_session, _dog(db_session, dog["id"]))

    names = [m["name"] for m in context["current_medications"]]
    assert names == ["carprofen"]


# -- changes reflected in subsequent context (req 7) ----------------------------------------


def test_new_visit_is_reflected_in_context(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    dog_obj = _dog(db_session, dog["id"])

    assert gather_dog_context(db_session, dog_obj)["recent_visits"] == []

    _visit(db_session, dog["id"], "kennel cough")
    context = gather_dog_context(db_session, dog_obj)
    assert context["recent_visits"][0]["diagnosis"] == "kennel cough"


# -- integrity: AI never overwrites or fabricates records (reqs 6, 8) -----------------------


def test_confirmed_diagnosis_is_not_overwritten_by_ai(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")
    _visit(db_session, dog["id"], "hip dysplasia")

    _complete_assessment(client, token, ["seizure"])

    # The vet-confirmed diagnosis is unchanged.
    db_session.expire_all()
    visit = db_session.scalar(select(VeterinaryVisit).where(VeterinaryVisit.dog_id == UUID(dog["id"])))
    assert visit is not None
    assert visit.diagnosis == "hip dysplasia"

    # And the AI assessment has no diagnosis field at all - only "possible" explanations.
    assessment = db_session.scalar(select(Assessment).where(Assessment.dog_id == UUID(dog["id"])))
    assert assessment is not None
    assert not hasattr(assessment, "diagnosis")


def test_ai_does_not_create_medication_or_visit_records(db_session: Session, client: TestClient) -> None:
    token, dog = _register(client, "rex", "Rex")

    visits_before = db_session.scalar(select(func.count()).select_from(VeterinaryVisit))
    meds_before = db_session.scalar(select(func.count()).select_from(Medication))

    _complete_assessment(client, token, ["seizure"])

    db_session.expire_all()
    visits_after = db_session.scalar(select(func.count()).select_from(VeterinaryVisit))
    meds_after = db_session.scalar(select(func.count()).select_from(Medication))

    assert visits_after == visits_before == 0
    assert meds_after == meds_before == 0
    # The only new row is the assessment itself.
    assert db_session.scalar(select(func.count()).select_from(Assessment)) == 1


# -- cross-dog isolation --------------------------------------------------------------------


def test_context_never_leaks_across_dogs(db_session: Session, client: TestClient) -> None:
    _token_a, dog_a = _register(client, "rex", "Rex")
    _token_b, dog_b = _register(client, "bella", "Bella")

    _visit(db_session, dog_a["id"], "hip dysplasia")
    _medication(db_session, dog_a["id"], "carprofen")
    _assessment(db_session, dog_a["id"])

    context_b = gather_dog_context(db_session, _dog(db_session, dog_b["id"]))

    assert context_b["recent_visits"] == []
    assert context_b["current_medications"] == []
    assert context_b["recent_assessments"] == []
