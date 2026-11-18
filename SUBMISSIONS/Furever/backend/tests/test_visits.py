"""HTTP-level tests for veterinary visit history (master prompt Task 2.3).

Builds a minimal app exposing the dogs and visits routers over a shared in-memory database
(the same pattern as test_dogs.py). Cross-dog isolation is exercised end-to-end through the
real `get_current_dog` token path.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dogs import router as dogs_router
from app.api.visits import router as visits_router
from app.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.visits import models as _visit_models  # noqa: F401
from app.visits.models import VisitAuditEntry

PASSWORD = "correct-horse-battery"


@pytest.fixture
def visits_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def visits_client(visits_engine: Engine, tmp_path, monkeypatch) -> Iterator[TestClient]:
    # Never write preserved documents into the real repo during tests.
    settings = get_settings()
    monkeypatch.setattr(settings, "documents_dir", tmp_path / "documents")

    test_session = sessionmaker(bind=visits_engine, autoflush=False, expire_on_commit=False)

    def _override_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.include_router(visits_router)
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


def _create_visit(client: TestClient, token: str, **fields) -> dict:
    response = client.post("/visits", headers=_auth(token), json=fields)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_visit_manual_entry(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    body = _create_visit(
        visits_client,
        token,
        veterinarian_name="Dr. Patel",
        clinic_name="City Vet Clinic",
        visit_date="2026-10-15T10:30:00",
        reason_for_visit="Persistent cough",
        diagnosis="Kennel cough",
    )
    assert body["veterinarian_name"] == "Dr. Patel"
    assert body["clinic_name"] == "City Vet Clinic"
    assert body["diagnosis"] == "Kennel cough"
    assert body["source"] == "manual_entry"
    assert body["verification_status"] == "verified"
    assert body["dog_id"]


def test_create_visit_does_not_invent_missing_fields(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    body = _create_visit(visits_client, token, reason_for_visit="Check-up")
    # Fields the owner did not provide stay absent (None), never empty strings or guesses.
    assert body["veterinarian_name"] is None
    assert body["clinic_name"] is None
    assert body["diagnosis"] is None
    assert body["visit_date"] is None
    assert body["tests_and_results"] is None


def test_list_visits_returns_only_own_visits(visits_client: TestClient) -> None:
    token_a = _register(visits_client, "alpha", "Alpha")
    token_b = _register(visits_client, "bravo", "Bravo")
    _create_visit(visits_client, token_a, reason_for_visit="One")
    _create_visit(visits_client, token_a, reason_for_visit="Two")
    _create_visit(visits_client, token_b, reason_for_visit="Other dog")

    response = visits_client.get("/visits", headers=_auth(token_a))
    assert response.status_code == 200
    reasons = [v["reason_for_visit"] for v in response.json()]
    assert reasons == ["Two", "One"]  # newest first


def test_get_visit_includes_documents_list(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    visit = _create_visit(visits_client, token, reason_for_visit="Check-up")
    response = visits_client.get(f"/visits/{visit['id']}", headers=_auth(token))
    assert response.status_code == 200
    assert response.json()["documents"] == []


def test_update_visit_changes_fields_and_records_audit(
    visits_client: TestClient, visits_engine: Engine
) -> None:
    token = _register(visits_client, "rex", "Rex")
    visit = _create_visit(visits_client, token, reason_for_visit="Cough")

    response = visits_client.patch(
        f"/visits/{visit['id']}",
        headers=_auth(token),
        json={"diagnosis": "Kennel cough", "clinic_name": "Updated Clinic"},
    )
    assert response.status_code == 200
    assert response.json()["diagnosis"] == "Kennel cough"
    assert response.json()["clinic_name"] == "Updated Clinic"
    assert response.json()["reason_for_visit"] == "Cough"  # untouched field preserved

    test_session = sessionmaker(bind=visits_engine)
    with test_session() as session:
        entries = session.scalars(
            select(VisitAuditEntry).where(VisitAuditEntry.visit_id == uuid.UUID(visit["id"]))
        ).all()
    actions = [e.action for e in entries]
    assert actions == ["created", "updated"]


def test_cross_dog_cannot_read_or_update_visit(visits_client: TestClient) -> None:
    token_a = _register(visits_client, "alpha", "Alpha")
    token_b = _register(visits_client, "bravo", "Bravo")
    visit = _create_visit(visits_client, token_a, reason_for_visit="Private")

    assert visits_client.get(f"/visits/{visit['id']}", headers=_auth(token_b)).status_code == 404
    assert (
        visits_client.patch(
            f"/visits/{visit['id']}", headers=_auth(token_b), json={"diagnosis": "Nope"}
        ).status_code
        == 404
    )
    assert (
        visits_client.post(
            f"/visits/{visit['id']}/documents",
            headers=_auth(token_b),
            files={"file": ("x.pdf", b"data", "application/pdf")},
        ).status_code
        == 404
    )


def test_upload_and_download_document(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    visit = _create_visit(visits_client, token, reason_for_visit="Check-up")

    content = b"%PDF-1.4 prescription"
    upload = visits_client.post(
        f"/visits/{visit['id']}/documents",
        headers=_auth(token),
        files={"file": ("prescription.pdf", content, "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    document = upload.json()
    assert document["original_filename"] == "prescription.pdf"

    detail = visits_client.get(f"/visits/{visit['id']}", headers=_auth(token)).json()
    assert [d["id"] for d in detail["documents"]] == [document["id"]]

    download = visits_client.get(
        f"/visits/{visit['id']}/documents/{document['id']}", headers=_auth(token)
    )
    assert download.status_code == 200
    assert download.content == content


def test_duplicate_document_is_rejected(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    visit = _create_visit(visits_client, token, reason_for_visit="Check-up")

    content = b"same report contents"
    first = visits_client.post(
        f"/visits/{visit['id']}/documents",
        headers=_auth(token),
        files={"file": ("report.pdf", content, "application/pdf")},
    )
    assert first.status_code == 201

    second = visits_client.post(
        f"/visits/{visit['id']}/documents",
        headers=_auth(token),
        files={"file": ("report-again.pdf", content, "application/pdf")},
    )
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "duplicate_document"


def test_empty_document_is_rejected(visits_client: TestClient) -> None:
    token = _register(visits_client, "rex", "Rex")
    visit = _create_visit(visits_client, token, reason_for_visit="Check-up")
    response = visits_client.post(
        f"/visits/{visit['id']}/documents",
        headers=_auth(token),
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 422


def test_visits_require_auth(visits_client: TestClient) -> None:
    assert visits_client.get("/visits").status_code == 401
    assert visits_client.post("/visits", json={"reason_for_visit": "x"}).status_code == 401
