"""HTTP-level tests for verified record saving (master prompt Task 3.4).

Confirming an extraction now writes the veterinary visit to History, preserves the scanned
pages as visit documents, and creates medication records - in one transaction. These tests
exercise that whole path over a minimal app (dogs, scans, extractions, visits, medications
routers) with OCR and the LLM stubbed, covering: the visit is created correctly, documents
are preserved, a complete medication is activated while an ambiguous one stays unconfirmed,
a document-to-dog mismatch blocks the save, and a second confirm is idempotent.
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dogs import router as dogs_router
from app.api.extractions import router as extractions_router
from app.api.medications import router as medications_router
from app.api.scans import router as scans_router
from app.api.visits import router as visits_router
from app.assessments import models as _assessment_models  # noqa: F401
from app.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.extractions import models as _extraction_models  # noqa: F401
from app.extractions.schemas import ExtractedMedication, ExtractionData
from app.medications import models as _medication_models  # noqa: F401
from app.scans import models as _scan_models  # noqa: F401
from app.scans.ocr import OcrResult
from app.visits import models as _visit_models  # noqa: F401

PASSWORD = "correct-horse-battery"


def _png_bytes(seed: int = 0) -> bytes:
    def chunk(typ: bytes, data: bytes) -> bytes:
        body = struct.pack(">I", len(data)) + typ + data
        return body + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    pixel = bytes([seed & 0xFF, 0x00, 0xFF])
    idat = zlib.compress(b"\x00" + pixel)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _sample_extraction() -> ExtractionData:
    return ExtractionData(
        veterinarian_name="Dr. Priya Sharma",
        clinic_name="Sunnyvale Veterinary Clinic",
        clinic_address="12 Maple Street, Sunnyvale",
        clinic_phone="(555) 014-8823",
        visit_date="14 October 2026",
        diagnosis="Otitis externa",
        tests_and_results=["Ear cytology: cocci present"],
        follow_up_recommendations="Recheck in 10 days",
        follow_up_appointment_date="24 October 2026",
        medications=[
            ExtractedMedication(
                name_as_written="Amoxicillin-clavulanate",
                normalized_name="amoxicillin-clavulanate",
                strength="250 mg",
                dosage_amount="one tablet",
                dosage_unit="tablet",
                frequency="twice daily",
                duration="10 days",
            )
        ],
    )


def _stub_extract(data: ExtractionData):
    async def fake(ocr_text, dog=None, client=None):
        return data

    return fake


@pytest.fixture
def save_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def save_client(save_engine: Engine, tmp_path, monkeypatch) -> Iterator[TestClient]:
    settings = get_settings()
    monkeypatch.setattr(settings, "documents_dir", tmp_path / "documents")

    monkeypatch.setattr("app.scans.ocr.ocr_available", lambda: True)
    monkeypatch.setattr(
        "app.scans.ocr.ocr_document",
        lambda data: OcrResult(text="Rx: Amoxicillin 250 mg", confidence=0.98, unreadable=False),
    )
    monkeypatch.setattr(
        "app.extractions.extractor.extract_fields", _stub_extract(_sample_extraction())
    )

    test_session = sessionmaker(bind=save_engine, autoflush=False, expire_on_commit=False)

    def _override_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    for router in (dogs_router, scans_router, extractions_router, visits_router, medications_router):
        test_app.include_router(router)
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


def _create_scan(client: TestClient, token: str) -> dict:
    response = client.post(
        "/scans", headers=_auth(token), files=[("files", ("p.png", _png_bytes(), "image/png"))]
    )
    assert response.status_code == 201, response.text
    return response.json()


def _extract(client: TestClient, token: str, scan_id: str):
    return client.post(f"/scans/{scan_id}/extract", headers=_auth(token))


def _confirm(client: TestClient, token: str, extraction_id: str):
    return client.post(f"/extractions/{extraction_id}/confirm", headers=_auth(token))


def test_confirm_saves_visit(save_client: TestClient) -> None:
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "confirmed"
    assert body["visit_id"] is not None
    assert body["saved"]["visit_id"] == body["visit_id"]

    visit = save_client.get(f"/visits/{body['visit_id']}", headers=_auth(token)).json()
    assert visit["diagnosis"] == "Otitis externa"
    assert visit["veterinarian_name"] == "Dr. Priya Sharma"
    assert visit["clinic_name"] == "Sunnyvale Veterinary Clinic"
    assert visit["tests_and_results"] == "Ear cytology: cocci present"
    assert visit["source"] == "document_extraction"
    assert visit["verification_status"] == "verified"


def test_confirm_preserves_original_document(save_client: TestClient) -> None:
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    visit_id = response.json()["visit_id"]

    visit = save_client.get(f"/visits/{visit_id}", headers=_auth(token)).json()
    assert len(visit["documents"]) == 1
    document = visit["documents"][0]
    assert document["original_filename"] == "p.png"

    download = save_client.get(
        f"/visits/{visit_id}/documents/{document['id']}", headers=_auth(token)
    )
    assert download.status_code == 200
    assert download.content == _png_bytes()


def test_confirm_activates_complete_medication(save_client: TestClient) -> None:
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    assert response.json()["saved"]["medication_count"] == 1
    assert response.json()["saved"]["unconfirmed_medication_count"] == 0

    medications = save_client.get("/medications", headers=_auth(token)).json()
    assert len(medications) == 1
    medication = medications[0]
    assert medication["name"] == "Amoxicillin-clavulanate"
    assert medication["strength"] == "250 mg"
    assert medication["dosage_amount"] == "one tablet"
    assert medication["frequency"] == "twice daily"
    assert medication["status"] == "active"
    assert medication["verification_status"] == "verified"
    assert medication["source"] == "prescription_extraction"

    # It reaches the AI Assist surface (active + verified).
    current = save_client.get("/medications/current", headers=_auth(token)).json()
    assert [m["name"] for m in current] == ["Amoxicillin-clavulanate"]


def test_confirm_keeps_ambiguous_medication_unconfirmed(save_client: TestClient, monkeypatch) -> None:
    ambiguous = _sample_extraction()
    ambiguous.medications[0].frequency = None  # no frequency -> essential instructions missing
    monkeypatch.setattr("app.extractions.extractor.extract_fields", _stub_extract(ambiguous))
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    assert response.json()["saved"]["medication_count"] == 0
    assert response.json()["saved"]["unconfirmed_medication_count"] == 1

    medication = save_client.get("/medications", headers=_auth(token)).json()[0]
    assert medication["status"] == "unconfirmed"
    assert medication["verification_status"] == "unverified"

    # An unconfirmed medication is never treated as a verified prescription.
    assert save_client.get("/medications/current", headers=_auth(token)).json() == []


def test_confirm_does_not_invent_missing_values(save_client: TestClient, monkeypatch) -> None:
    sparse = ExtractionData(diagnosis="Otitis externa")
    monkeypatch.setattr("app.extractions.extractor.extract_fields", _stub_extract(sparse))
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    visit = save_client.get(f"/visits/{response.json()['visit_id']}", headers=_auth(token)).json()
    assert visit["diagnosis"] == "Otitis externa"
    assert visit["clinic_name"] is None
    assert visit["veterinarian_name"] is None
    assert visit["visit_date"] is None
    assert save_client.get("/medications", headers=_auth(token)).json() == []


def test_confirm_blocks_document_dog_mismatch(save_client: TestClient, monkeypatch) -> None:
    mismatched = _sample_extraction()
    mismatched.patient_name = "Max"  # the dog is registered as "Rex"
    monkeypatch.setattr("app.extractions.extractor.extract_fields", _stub_extract(mismatched))
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    response = _confirm(save_client, token, extraction["id"])
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "document_mismatch"

    # Nothing was saved: no visit, no medication, and the extraction stays a draft.
    assert save_client.get("/visits", headers=_auth(token)).json() == []
    assert save_client.get("/medications", headers=_auth(token)).json() == []
    assert (
        save_client.get(f"/extractions/{extraction['id']}", headers=_auth(token)).json()["status"]
        == "draft"
    )


def test_confirm_is_idempotent(save_client: TestClient) -> None:
    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()

    first = _confirm(save_client, token, extraction["id"])
    second = _confirm(save_client, token, extraction["id"])
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["visit_id"] == first.json()["visit_id"]

    visits = save_client.get("/visits", headers=_auth(token)).json()
    assert len(visits) == 1
    medications = save_client.get("/medications", headers=_auth(token)).json()
    assert len(medications) == 1


def test_saved_record_reaches_ai_context(save_client: TestClient, save_engine: Engine) -> None:
    """The saved visit and medication feed AI Assist's shared medical context (Task 2.6)."""
    from sqlalchemy import select

    from app.assessments.context import gather_dog_context
    from app.dogs.models import Dog

    token = _register(save_client, "rex", "Rex")
    scan = _create_scan(save_client, token)
    extraction = _extract(save_client, token, scan["id"]).json()
    _confirm(save_client, token, extraction["id"]).json()["visit_id"]

    session = sessionmaker(bind=save_engine, expire_on_commit=False)()
    try:
        dog = session.scalars(select(Dog).where(Dog.name == "Rex")).one()
        context = gather_dog_context(session, dog)
    finally:
        session.close()

    assert [v["diagnosis"] for v in context["recent_visits"] if v["diagnosis"]] == [
        "Otitis externa"
    ]
    assert any(v["source"] == "document_extraction" for v in context["recent_visits"])
    med_names = [m["name"] for m in context["current_medications"]]
    assert "Amoxicillin-clavulanate" in med_names
