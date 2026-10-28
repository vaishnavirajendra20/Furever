"""HTTP-level tests for dog accounts and profiles (master prompt Task 2.1).

The auth dependency `get_current_dog` is exercised end-to-end through the real token
issuance/verification path - no stubbing - because "one dog's records never appear in
another dog's account" is the exact property Task 2.1 exists to guarantee.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dogs import router as dogs_router
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401  (registers `Dog`)
from app.dogs.models import Dog

VALID_PASSWORD = "correct-horse-battery"


@pytest.fixture
def dogs_engine() -> Iterator[Engine]:
    """An isolated in-memory database shared across threads.

    The dog endpoints are sync, so FastAPI runs them in a threadpool; the database must
    therefore be a single shared connection (`StaticPool`) rather than the per-connection
    `:memory:` database conftest's `db_session` builds (which only works because the vet
    and triage endpoints are async and run on the event loop).
    """
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def dogs_client(dogs_engine: Engine) -> Iterator[TestClient]:
    """A minimal app exposing only the dogs router, over `dogs_engine`.

    Building a dedicated app rather than importing `app.main` keeps this module's tests
    independent of the CV/LLM stack (torch, transformers, Ollama), which the endpoints
    under test do not touch.
    """
    test_session = sessionmaker(bind=dogs_engine, autoflush=False, expire_on_commit=False)

    def _override_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.dependency_overrides[get_db] = _override_db
    yield TestClient(test_app)


def _register(client: TestClient, login_id: str, name: str) -> dict:
    response = client.post(
        "/dogs/register",
        json={
            "login_id": login_id,
            "password": VALID_PASSWORD,
            "name": name,
            "breed": "Labrador Retriever",
            "sex": "female",
            "weight_kg": 28.5,
            "allergies": "Penicillin",
            "medical_conditions": "Hip dysplasia",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_token_and_profile(dogs_client: TestClient) -> None:
    body = _register(dogs_client, "rex", "Rex")
    assert body["token"]
    assert body["dog"]["login_id"] == "rex"
    assert body["dog"]["name"] == "Rex"
    assert body["dog"]["breed"] == "Labrador Retriever"
    assert body["dog"]["weight_kg"] == 28.5
    # The internal id is present and is never the login id.
    assert body["dog"]["id"] and body["dog"]["id"] != "rex"


def test_register_does_not_return_credentials(dogs_client: TestClient) -> None:
    body = _register(dogs_client, "rex", "Rex")
    assert "password" not in body["dog"]
    assert "password_hash" not in body["dog"]
    assert "password_salt" not in body["dog"]


def test_password_is_stored_hashed(dogs_client: TestClient, dogs_engine: Engine) -> None:
    _register(dogs_client, "rex", "Rex")
    test_session = sessionmaker(bind=dogs_engine)
    with test_session() as session:
        row = session.scalar(select(Dog).where(Dog.login_id == "rex"))
        assert row is not None
        assert row.password_hash != VALID_PASSWORD
        assert row.password_salt and row.password_hash


def test_duplicate_login_id_is_rejected(dogs_client: TestClient) -> None:
    _register(dogs_client, "rex", "Rex")
    response = dogs_client.post(
        "/dogs/register", json={"login_id": "rex", "password": VALID_PASSWORD, "name": "Other"}
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "login_id_taken"


def test_login_with_correct_password_returns_token(dogs_client: TestClient) -> None:
    _register(dogs_client, "rex", "Rex")
    response = dogs_client.post("/dogs/login", json={"login_id": "rex", "password": VALID_PASSWORD})
    assert response.status_code == 200
    assert response.json()["token"]
    assert response.json()["dog"]["name"] == "Rex"


def test_login_with_wrong_password_is_401(dogs_client: TestClient) -> None:
    _register(dogs_client, "rex", "Rex")
    response = dogs_client.post("/dogs/login", json={"login_id": "rex", "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "invalid_credentials"


def test_login_with_unknown_id_is_401(dogs_client: TestClient) -> None:
    response = dogs_client.post("/dogs/login", json={"login_id": "nobody", "password": VALID_PASSWORD})
    assert response.status_code == 401


def test_me_requires_a_token(dogs_client: TestClient) -> None:
    assert dogs_client.get("/dogs/me").status_code == 401


def test_me_returns_the_authenticated_profile(dogs_client: TestClient) -> None:
    token = _register(dogs_client, "rex", "Rex")["token"]
    response = dogs_client.get("/dogs/me", headers=_auth(token))
    assert response.status_code == 200
    assert response.json()["login_id"] == "rex"


def test_me_rejects_a_forged_token(dogs_client: TestClient) -> None:
    _register(dogs_client, "rex", "Rex")
    forged = f"00000000-0000-0000-0000-000000000000.{'0' * 64}"
    response = dogs_client.get("/dogs/me", headers=_auth(forged))
    assert response.status_code == 401


def test_cross_dog_access_is_not_possible(dogs_client: TestClient) -> None:
    """A's token must never resolve to B's profile (Task 2.1 requirement 6)."""
    token_a = _register(dogs_client, "alpha", "Alpha")["token"]
    body_b = _register(dogs_client, "bravo", "Bravo")

    response = dogs_client.get("/dogs/me", headers=_auth(token_a))
    assert response.status_code == 200
    assert response.json()["id"] != body_b["dog"]["id"]
    assert response.json()["login_id"] == "alpha"
    assert response.json()["name"] == "Alpha"


def test_update_me_changes_only_provided_fields(dogs_client: TestClient) -> None:
    token = _register(dogs_client, "rex", "Rex")["token"]
    response = dogs_client.patch(
        "/dogs/me",
        headers=_auth(token),
        json={"weight_kg": 30.0, "medical_conditions": "None known"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["weight_kg"] == 30.0
    assert body["medical_conditions"] == "None known"
    # Untouched fields are preserved, not wiped.
    assert body["name"] == "Rex"
    assert body["breed"] == "Labrador Retriever"


def test_update_me_rejects_an_empty_name(dogs_client: TestClient) -> None:
    token = _register(dogs_client, "rex", "Rex")["token"]
    response = dogs_client.patch("/dogs/me", headers=_auth(token), json={"name": "   "})
    assert response.status_code == 422


def test_update_me_requires_a_token(dogs_client: TestClient) -> None:
    response = dogs_client.patch("/dogs/me", json={"weight_kg": 30.0})
    assert response.status_code == 401
