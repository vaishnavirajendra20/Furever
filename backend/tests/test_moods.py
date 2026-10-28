"""HTTP-level tests for daily mood tracking.

The properties worth testing are: persistence (a saved entry comes back), the
one-entry-per-day rule (saving twice for the same date updates rather than duplicating),
scoping to the authenticated dog, and the "today" upsert semantics.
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
from app.api.moods import router as moods_router
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.moods import models as _mood_models  # noqa: F401
from app.moods.models import MoodEntry

VALID_PASSWORD = "correct-horse-battery"


@pytest.fixture
def moods_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def moods_client(moods_engine: Engine) -> Iterator[TestClient]:
    test_session = sessionmaker(bind=moods_engine, autoflush=False, expire_on_commit=False)

    def _override_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.include_router(moods_router)
    test_app.dependency_overrides[get_db] = _override_db
    yield TestClient(test_app)


def _register(client: TestClient, login_id: str) -> str:
    response = client.post(
        "/dogs/register",
        json={"login_id": login_id, "password": VALID_PASSWORD, "name": "Rex"},
    )
    assert response.status_code == 201, response.text
    return response.json()["token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_saving_a_mood_then_listing_it_persists(moods_client: TestClient) -> None:
    token = _register(moods_client, "rex")
    response = moods_client.put(
        "/moods/today",
        headers=_auth(token),
        json={"mood": "happy", "note": "played normally today", "entry_date": "2026-10-22"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mood"] == "happy"
    assert body["note"] == "played normally today"
    assert body["entry_date"] == "2026-10-22"

    listed = moods_client.get("/moods", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["mood"] == "happy"


def test_saving_twice_for_the_same_day_updates_instead_of_duplicating(
    moods_client: TestClient, moods_engine: Engine
) -> None:
    token = _register(moods_client, "rex")
    payload = {"mood": "happy", "note": None, "entry_date": "2026-10-22"}
    first = moods_client.put("/moods/today", headers=_auth(token), json=payload)
    assert first.status_code == 200

    second = moods_client.put(
        "/moods/today",
        headers=_auth(token),
        json={"mood": "low_energy", "note": "seemed quieter than usual", "entry_date": "2026-10-22"},
    )
    assert second.status_code == 200
    assert second.json()["mood"] == "low_energy"

    listed = moods_client.get("/moods", headers=_auth(token)).json()
    assert len(listed) == 1
    assert listed[0]["mood"] == "low_energy"

    test_session = sessionmaker(bind=moods_engine)
    with test_session() as session:
        rows = session.scalars(select(MoodEntry)).all()
        assert len(rows) == 1


def test_moods_are_scoped_to_the_authenticated_dog(moods_client: TestClient) -> None:
    token_a = _register(moods_client, "alpha")
    _register(moods_client, "bravo")

    moods_client.put(
        "/moods/today",
        headers=_auth(token_a),
        json={"mood": "calm", "entry_date": "2026-10-22"},
    )
    # Bravo's own list is empty even though Alpha just saved a mood.
    token_b = moods_client.post(
        "/dogs/login", json={"login_id": "bravo", "password": VALID_PASSWORD}
    ).json()["token"]
    assert moods_client.get("/moods", headers=_auth(token_b)).json() == []


def test_moods_require_a_token(moods_client: TestClient) -> None:
    assert moods_client.get("/moods").status_code == 401
    assert (
        moods_client.put(
            "/moods/today", json={"mood": "happy", "entry_date": "2026-10-22"}
        ).status_code
        == 401
    )


def test_unknown_mood_is_rejected(moods_client: TestClient) -> None:
    token = _register(moods_client, "rex")
    response = moods_client.put(
        "/moods/today",
        headers=_auth(token),
        json={"mood": "ecstatic", "entry_date": "2026-10-22"},
    )
    assert response.status_code == 422
