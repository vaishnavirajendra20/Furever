"""Tests for Task 3.5: veterinarian profiles, ratings, treatment outcomes and summaries.

Builds a minimal app exposing the dogs, visits and veterinarians routers over a shared
in-memory database (the same StaticPool technique as the other Part 2/3 tests). No LLM is
needed - these features are pure data. Focus: identity linking (no duplicate, no similar-name
merge), owner-scoped ratings/outcomes, and a summary that shows sample sizes without ever
claiming scientific effectiveness.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dogs import router as dogs_router
from app.api.veterinarians import router as veterinarians_router
from app.api.visits import router as visits_router
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.veterinarians import models as _vet_models  # noqa: F401
from app.visits import models as _visit_models  # noqa: F401

PASSWORD = "a-secret-password"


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
def client(session_factory: sessionmaker) -> Iterator[TestClient]:
    def _override_db() -> Iterator:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(dogs_router)
    app.include_router(visits_router)
    app.include_router(veterinarians_router)
    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session(session_factory: sessionmaker) -> Iterator[Session]:
    db = session_factory()
    yield db
    db.close()


# -- helpers --------------------------------------------------------------------------------


def _register(client: TestClient, login_id: str, name: str) -> tuple[str, dict]:
    response = client.post(
        "/dogs/register",
        json={"login_id": login_id, "password": PASSWORD, "name": name},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return body["token"], body["dog"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_vet(client: TestClient, token: str, **fields) -> dict:
    body = {"full_name": "Dr Jane Doe", **fields}
    response = client.post("/veterinarians", json=body, headers=_auth(token))
    assert response.status_code == 201, response.text
    return response.json()


def _create_visit(client: TestClient, token: str, **fields) -> dict:
    response = client.post("/visits", json=fields, headers=_auth(token))
    assert response.status_code == 201, response.text
    return response.json()


# -- A. veterinarian entity ------------------------------------------------------------------


def test_create_and_get_veterinarian(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(
        client,
        token,
        clinic_name="City Vet Clinic",
        phone="+1 555 0100",
        registration_id="REG-123",
    )
    assert vet["full_name"] == "Dr Jane Doe"
    assert vet["clinic_name"] == "City Vet Clinic"
    assert vet["identity_verification_status"] == "unverified"

    fetched = client.get(f"/veterinarians/{vet['id']}", headers=_auth(token)).json()
    assert fetched["id"] == vet["id"]
    assert fetched["summary"]["recorded_visit_count"] == 0


def test_update_veterinarian_corrects_info(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token, clinic_name="Old Clinic")
    updated = client.patch(
        f"/veterinarians/{vet['id']}",
        json={"clinic_name": "New Clinic", "phone": "+1 555 0200"},
        headers=_auth(token),
    ).json()
    assert updated["clinic_name"] == "New Clinic"
    assert updated["phone"] == "+1 555 0200"


# -- B. linking / matching -------------------------------------------------------------------


def test_match_prefers_registration_id(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    _create_vet(client, token, full_name="Dr A", registration_id="REG-1")
    _create_vet(client, token, full_name="Dr B", registration_id="REG-2")

    matches = client.get(
        "/veterinarians/match", params={"registration_id": "reg-1"}, headers=_auth(token)
    ).json()
    assert len(matches) == 1
    assert matches[0]["full_name"] == "Dr A"


def test_match_by_clinic_and_name(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    _create_vet(client, token, full_name="Dr Smith", clinic_name="Alpha Clinic")
    _create_vet(client, token, full_name="Dr Smith", clinic_name="Beta Clinic")

    matches = client.get(
        "/veterinarians/match",
        params={"name": "Dr Smith", "clinic_name": "Beta Clinic"},
        headers=_auth(token),
    ).json()
    assert len(matches) == 1
    assert matches[0]["clinic_name"] == "Beta Clinic"


def test_similar_names_are_not_merged(client: TestClient) -> None:
    """B.6: two different vets with similar names stay separate."""
    token, _dog = _register(client, "rex", "Rex")
    a = _create_vet(client, token, full_name="Dr John Smith", registration_id="REG-A")
    b = _create_vet(client, token, full_name="Dr John Smith", registration_id="REG-B")

    assert a["id"] != b["id"]
    vets = client.get("/veterinarians", headers=_auth(token)).json()
    assert len(vets) == 2


def test_link_visit_to_veterinarian(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token)
    visit = _create_visit(client, token, veterinarian_id=vet["id"], veterinarian_name="Dr Jane Doe")

    assert visit["veterinarian_id"] == vet["id"]
    # Original string detail is preserved alongside the link (B.8).
    assert visit["veterinarian_name"] == "Dr Jane Doe"


# -- C. ratings and reviews ------------------------------------------------------------------


def test_review_create_edit_delete(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token)

    review = client.post(
        f"/veterinarians/{vet['id']}/reviews",
        json={"overall_rating": 4, "written_review": "Great care."},
        headers=_auth(token),
    ).json()
    assert review["overall_rating"] == 4
    assert review["written_review"] == "Great care."

    edited = client.patch(
        f"/veterinarians/{vet['id']}/reviews/{review['id']}",
        json={"overall_rating": 5},
        headers=_auth(token),
    ).json()
    assert edited["overall_rating"] == 5

    assert (
        client.delete(
            f"/veterinarians/{vet['id']}/reviews/{review['id']}", headers=_auth(token)
        ).status_code
        == 204
    )
    # Deleted - editing it again is a 404.
    assert (
        client.patch(
            f"/veterinarians/{vet['id']}/reviews/{review['id']}",
            json={"overall_rating": 3},
            headers=_auth(token),
        ).status_code
        == 404
    )


def test_review_from_recorded_visit_is_flagged(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token)
    visit = _create_visit(client, token, veterinarian_id=vet["id"])

    client.post(
        f"/veterinarians/{vet['id']}/reviews",
        json={"visit_id": visit["id"], "overall_rating": 5},
        headers=_auth(token),
    )

    profile = client.get(f"/veterinarians/{vet['id']}", headers=_auth(token)).json()
    review = profile["summary"]["recent_reviews"][0]
    assert review["from_recorded_visit"] is True
    # F.3: the public review carries no dog/visit identity.
    assert "dog_id" not in review
    assert "visit_id" not in review


def test_review_cannot_claim_another_dogs_visit(client: TestClient) -> None:
    token_a, _dog_a = _register(client, "rex", "Rex")
    token_b, _dog_b = _register(client, "bella", "Bella")
    vet = _create_vet(client, token_a)
    visit_a = _create_visit(client, token_a, veterinarian_id=vet["id"])

    # Dog B cannot use dog A's visit to back a review.
    response = client.post(
        f"/veterinarians/{vet['id']}/reviews",
        json={"visit_id": visit_a["id"], "overall_rating": 1},
        headers=_auth(token_b),
    )
    assert response.status_code == 400


# -- D. treatment outcomes -------------------------------------------------------------------


def test_outcome_report_create_list_edit_delete(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    visit = _create_visit(client, token)

    outcome = client.post(
        f"/visits/{visit['id']}/outcomes",
        json={"outcome": "improved", "comments": "back to normal"},
        headers=_auth(token),
    ).json()
    assert outcome["outcome"] == "improved"

    listed = client.get(f"/visits/{visit['id']}/outcomes", headers=_auth(token)).json()
    assert len(listed) == 1

    edited = client.patch(
        f"/visits/{visit['id']}/outcomes/{outcome['id']}",
        json={"outcome": "worsened"},
        headers=_auth(token),
    ).json()
    assert edited["outcome"] == "worsened"

    assert (
        client.delete(
            f"/visits/{visit['id']}/outcomes/{outcome['id']}", headers=_auth(token)
        ).status_code
        == 204
    )


def test_multiple_outcomes_at_different_times(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    visit = _create_visit(client, token)

    client.post(
        f"/visits/{visit['id']}/outcomes",
        json={"outcome": "unchanged", "reported_at": "2026-10-01T00:00:00Z"},
        headers=_auth(token),
    )
    client.post(
        f"/visits/{visit['id']}/outcomes",
        json={"outcome": "improved", "reported_at": "2026-10-15T00:00:00Z"},
        headers=_auth(token),
    )

    outcomes = client.get(f"/visits/{visit['id']}/outcomes", headers=_auth(token)).json()
    assert len(outcomes) == 2


def test_outcomes_are_scoped_to_owner(client: TestClient) -> None:
    token_a, _dog_a = _register(client, "rex", "Rex")
    token_b, _dog_b = _register(client, "bella", "Bella")
    visit_a = _create_visit(client, token_a)
    outcome = client.post(
        f"/visits/{visit_a['id']}/outcomes",
        json={"outcome": "improved"},
        headers=_auth(token_a),
    ).json()

    # Dog B cannot read, edit or delete dog A's outcome.
    assert client.get(f"/visits/{visit_a['id']}/outcomes", headers=_auth(token_b)).status_code == 404
    assert (
        client.patch(
            f"/visits/{visit_a['id']}/outcomes/{outcome['id']}",
            json={"outcome": "worsened"},
            headers=_auth(token_b),
        ).status_code
        == 404
    )


# -- E. effectiveness summary -----------------------------------------------------------------


def test_summary_shows_counts_and_percentages(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token)

    visit1 = _create_visit(client, token, veterinarian_id=vet["id"])
    visit2 = _create_visit(client, token, veterinarian_id=vet["id"])

    client.post(
        f"/visits/{visit1['id']}/outcomes", json={"outcome": "improved"}, headers=_auth(token)
    )
    client.post(
        f"/visits/{visit2['id']}/outcomes", json={"outcome": "worsened"}, headers=_auth(token)
    )
    client.post(
        f"/veterinarians/{vet['id']}/reviews",
        json={"overall_rating": 4, "written_review": "Helpful."},
        headers=_auth(token),
    )
    client.post(
        f"/veterinarians/{vet['id']}/reviews",
        json={"overall_rating": 5},
        headers=_auth(token),
    )

    summary = client.get(f"/veterinarians/{vet['id']}", headers=_auth(token)).json()["summary"]
    assert summary["recorded_visit_count"] == 2
    assert summary["outcome_report_count"] == 2
    assert summary["review_count"] == 2
    assert summary["improvement_percent"] == 50.0
    assert summary["no_improvement_percent"] == 50.0
    assert summary["average_overall_rating"] == 4.5


def test_summary_has_no_data_when_none(client: TestClient) -> None:
    token, _dog = _register(client, "rex", "Rex")
    vet = _create_vet(client, token)

    summary = client.get(f"/veterinarians/{vet['id']}", headers=_auth(token)).json()["summary"]
    assert summary["recorded_visit_count"] == 0
    assert summary["improvement_percent"] is None
    assert summary["average_overall_rating"] is None
    # No "success rate" field exists anywhere - nothing is presented as scientific.
    assert "success_rate" not in summary


def test_auth_is_required(client: TestClient) -> None:
    assert client.get("/veterinarians").status_code == 401
