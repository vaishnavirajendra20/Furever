"""HTTP-level tests for medication management (master prompt Task 2.4).

Mirrors test_visits.py: a minimal app exposing the dogs, visits and medications routers over
a shared in-memory database, with cross-dog isolation exercised through the real
`get_current_dog` token path.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dogs import router as dogs_router
from app.api.medications import router as medications_router
from app.api.visits import router as visits_router
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.medications import models as _medication_models  # noqa: F401
from app.visits import models as _visit_models  # noqa: F401

PASSWORD = "correct-horse-battery"


@pytest.fixture
def meds_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def meds_client(meds_engine: Engine) -> Iterator[TestClient]:
    test_session = sessionmaker(bind=meds_engine, autoflush=False, expire_on_commit=False)

    def _override_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.include_router(visits_router)
    test_app.include_router(medications_router)
    test_app.dependency_overrides[get_db] = _override_db
    yield TestClient(test_app)


def _register(client: TestClient, login_id: str, name: str) -> str:
    response = client.post(
        "/dogs/register", json={"login_id": login_id, "password": PASSWORD, "name": name}
    )
    assert response.status_code == 201, response.text
    return response.json()["token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_medication(client: TestClient, token: str, **fields) -> dict:
    response = client.post("/medications", headers=_auth(token), json=fields)
    assert response.status_code == 201, response.text
    return response.json()


def _create_visit(client: TestClient, token: str, **fields) -> dict:
    response = client.post("/visits", headers=_auth(token), json=fields)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_medication_manual_entry(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    body = _create_medication(
        meds_client,
        token,
        name="Amoxicillin",
        dosage_amount="250",
        dosage_unit="mg",
        frequency="Twice daily",
        start_date="2026-10-01",
    )
    assert body["name"] == "Amoxicillin"
    assert body["dosage_unit"] == "mg"
    assert body["status"] == "active"
    assert body["source"] == "manual_entry"
    assert body["verification_status"] == "verified"
    assert body["dog_id"]
    assert body["needs_review"] is False


def test_create_medication_does_not_invent_missing_fields(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    body = _create_medication(meds_client, token, name="Carprofen")
    assert body["strength"] is None
    assert body["dosage_amount"] is None
    assert body["route"] is None
    assert body["end_date"] is None
    assert body["prescribing_veterinarian"] is None
    assert body["visit_id"] is None


def test_medication_name_is_required(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    assert (
        meds_client.post("/medications", headers=_auth(token), json={"name": "   "}).status_code
        == 422
    )


def test_list_medications_returns_only_own(meds_client: TestClient) -> None:
    token_a = _register(meds_client, "alpha", "Alpha")
    token_b = _register(meds_client, "bravo", "Bravo")
    _create_medication(meds_client, token_a, name="One")
    _create_medication(meds_client, token_a, name="Two")
    _create_medication(meds_client, token_b, name="Other dog")

    response = meds_client.get("/medications", headers=_auth(token_a))
    assert response.status_code == 200
    names = [m["name"] for m in response.json()]
    assert names == ["Two", "One"]  # newest first


def test_update_medication_changes_fields(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    med = _create_medication(meds_client, token, name="Amoxicillin", dosage_unit="mg")

    response = meds_client.patch(
        f"/medications/{med['id']}",
        headers=_auth(token),
        json={"status": "completed", "end_date": "2026-10-14"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["end_date"] == "2026-10-14"
    assert response.json()["name"] == "Amoxicillin"  # untouched field preserved


def test_cross_dog_cannot_read_or_update_medication(meds_client: TestClient) -> None:
    token_a = _register(meds_client, "alpha", "Alpha")
    token_b = _register(meds_client, "bravo", "Bravo")
    med = _create_medication(meds_client, token_a, name="Private")

    assert meds_client.get(f"/medications/{med['id']}", headers=_auth(token_b)).status_code == 404
    assert (
        meds_client.patch(
            f"/medications/{med['id']}", headers=_auth(token_b), json={"status": "discontinued"}
        ).status_code
        == 404
    )


def test_duplicate_active_medication_is_rejected(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    _create_medication(meds_client, token, name="Amoxicillin", start_date="2026-10-01")

    duplicate = meds_client.post(
        "/medications",
        headers=_auth(token),
        json={"name": "amoxicillin", "start_date": "2026-10-01"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["code"] == "duplicate_medication"


def test_duplicate_allowed_once_status_not_active(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    first = _create_medication(meds_client, token, name="Amoxicillin", start_date="2026-10-01")
    meds_client.patch(
        f"/medications/{first['id']}", headers=_auth(token), json={"status": "completed"}
    )

    # The completed course no longer blocks a new active record of the same prescription.
    second = meds_client.post(
        "/medications",
        headers=_auth(token),
        json={"name": "Amoxicillin", "start_date": "2026-10-01"},
    )
    assert second.status_code == 201


def test_active_medication_past_end_date_is_flagged_for_review(
    meds_client: TestClient,
) -> None:
    token = _register(meds_client, "rex", "Rex")
    # Fixed dates far from "today" so the assertion cannot drift across a timezone
    # boundary (the flag compares against the UTC date, the machine may be UTC+05:30).
    past = "2020-01-01"
    future = "2100-01-01"

    expired = _create_medication(
        meds_client, token, name="Metronidazole", start_date="2019-12-20", end_date=past
    )
    ongoing = _create_medication(meds_client, token, name="Carprofen", end_date=future)

    assert expired["needs_review"] is True
    assert ongoing["needs_review"] is False

    # Marking it completed clears the review flag without anyone having to wait.
    resolved = meds_client.patch(
        f"/medications/{expired['id']}", headers=_auth(token), json={"status": "completed"}
    )
    assert resolved.json()["needs_review"] is False


def test_current_returns_only_confirmed_active(meds_client: TestClient) -> None:
    token = _register(meds_client, "rex", "Rex")
    _create_medication(meds_client, token, name="Active verified")
    _create_medication(
        meds_client, token, name="Active unverified", verification_status="unverified"
    )
    _create_medication(meds_client, token, name="Completed", status="completed")
    _create_medication(meds_client, token, name="Unconfirmed", status="unconfirmed")

    response = meds_client.get("/medications/current", headers=_auth(token))
    assert response.status_code == 200
    names = [m["name"] for m in response.json()]
    assert names == ["Active verified"]


def test_visit_association_must_belong_to_dog(meds_client: TestClient) -> None:
    token_a = _register(meds_client, "alpha", "Alpha")
    token_b = _register(meds_client, "bravo", "Bravo")
    other_visit = _create_visit(meds_client, token_b, reason_for_visit="Not yours")

    response = meds_client.post(
        "/medications",
        headers=_auth(token_a),
        json={"name": "Amoxicillin", "visit_id": other_visit["id"]},
    )
    assert response.status_code == 404


def test_medications_require_auth(meds_client: TestClient) -> None:
    assert meds_client.get("/medications").status_code == 401
    assert meds_client.post("/medications", json={"name": "x"}).status_code == 401
