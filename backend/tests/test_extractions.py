"""HTTP-level tests for structured extraction (master prompt Task 3.3).

Builds a minimal app exposing the dogs, scans and extractions routers over a shared
in-memory database. Both OCR and the LLM are stubbed - the real RapidOCR and Ollama are not
loaded here; their correctness was verified in Tasks 3.1/3.2. These tests exercise the
extraction lifecycle: running extraction on a scan, idempotency, document-to-dog mismatch
detection, owner correction, confirm/cancel, and cross-dog isolation.
"""

from __future__ import annotations

import struct
import uuid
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
from app.api.scans import router as scans_router
from app.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.extractions import models as _extraction_models  # noqa: F401
from app.extractions.extractor import (
    detect_mismatches,
    deterministic_fill,
    normalize_medication_name,
)
from app.extractions.schemas import ExtractedMedication, ExtractionData
from app.scans import models as _scan_models  # noqa: F401
from app.scans.ocr import OcrResult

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
        visit_date="14 October 2026",
        diagnosis="Otitis externa",
        medications=[
            ExtractedMedication(
                name_as_written="Amoxicillin-clavulanate",
                strength="250 mg",
                dosage_amount="one tablet",
                frequency="twice daily",
                duration="10 days",
            )
        ],
    )


def _stub_extract(data: ExtractionData):
    """Return an async stand-in for ``extractor.extract_fields`` (it is awaited in the API)."""

    async def fake(ocr_text, dog=None, client=None):
        return data

    return fake


@pytest.fixture
def extractions_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def extractions_client(extractions_engine: Engine, tmp_path, monkeypatch) -> Iterator[TestClient]:
    settings = get_settings()
    monkeypatch.setattr(settings, "documents_dir", tmp_path / "documents")

    # OCR stub: every page reads as a legible prescription.
    monkeypatch.setattr("app.scans.ocr.ocr_available", lambda: True)
    monkeypatch.setattr(
        "app.scans.ocr.ocr_document",
        lambda data: OcrResult(text="Rx: Amoxicillin 250 mg", confidence=0.98, unreadable=False),
    )
    # LLM stub: extraction returns the sample without contacting Ollama.
    monkeypatch.setattr(
        "app.extractions.extractor.extract_fields", _stub_extract(_sample_extraction())
    )

    test_session = sessionmaker(bind=extractions_engine, autoflush=False, expire_on_commit=False)

    def _override_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.include_router(scans_router)
    test_app.include_router(extractions_router)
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


def test_extract_returns_structured_fields(extractions_client: TestClient) -> None:
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)

    response = _extract(extractions_client, token, scan["id"])
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "draft"
    assert body["data"]["veterinarian_name"] == "Dr. Priya Sharma"
    assert body["data"]["diagnosis"] == "Otitis externa"
    assert body["data"]["medications"][0]["strength"] == "250 mg"
    assert body["data"]["medications"][0]["dosage_amount"] == "one tablet"


def test_extract_is_idempotent(extractions_client: TestClient) -> None:
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)

    first = _extract(extractions_client, token, scan["id"])
    second = _extract(extractions_client, token, scan["id"])
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]


def test_extract_flags_document_dog_mismatch(extractions_client: TestClient, monkeypatch) -> None:
    mismatched = _sample_extraction()
    mismatched.patient_name = "Max"  # the dog is registered as "Rex"
    monkeypatch.setattr("app.extractions.extractor.extract_fields", _stub_extract(mismatched))
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)

    response = _extract(extractions_client, token, scan["id"])
    assert response.status_code == 201
    assert "patient_name" in response.json()["mismatch_fields"]


def test_extract_rejects_scan_with_no_text(
    extractions_client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.scans.ocr.ocr_document",
        lambda data: OcrResult(text=None, confidence=None, unreadable=True),
    )
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)

    response = _extract(extractions_client, token, scan["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "no_text"


def test_get_extraction(extractions_client: TestClient) -> None:
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)
    extraction = _extract(extractions_client, token, scan["id"]).json()

    response = extractions_client.get(
        f"/extractions/{extraction['id']}", headers=_auth(token)
    )
    assert response.status_code == 200
    assert response.json()["id"] == extraction["id"]


def test_update_extraction_corrects_fields_and_recomputes_mismatch(
    extractions_client: TestClient, monkeypatch
) -> None:
    mismatched = _sample_extraction()
    mismatched.patient_name = "Max"
    monkeypatch.setattr("app.extractions.extractor.extract_fields", _stub_extract(mismatched))
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)
    extraction = _extract(extractions_client, token, scan["id"]).json()
    assert "patient_name" in extraction["mismatch_fields"]

    # The owner corrects the patient name to match their dog.
    corrected = mismatched.model_dump()
    corrected["patient_name"] = "Rex"
    response = extractions_client.patch(
        f"/extractions/{extraction['id']}", headers=_auth(token), json=corrected
    )
    assert response.status_code == 200
    assert response.json()["data"]["patient_name"] == "Rex"
    assert response.json()["mismatch_fields"] == []


def test_confirm_extraction(extractions_client: TestClient) -> None:
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)
    extraction = _extract(extractions_client, token, scan["id"]).json()

    response = extractions_client.post(
        f"/extractions/{extraction['id']}/confirm", headers=_auth(token)
    )
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


def test_cancel_extraction_deletes_it(extractions_client: TestClient) -> None:
    token = _register(extractions_client, "rex", "Rex")
    scan = _create_scan(extractions_client, token)
    extraction = _extract(extractions_client, token, scan["id"]).json()

    delete = extractions_client.delete(
        f"/extractions/{extraction['id']}", headers=_auth(token)
    )
    assert delete.status_code == 204

    get = extractions_client.get(f"/extractions/{extraction['id']}", headers=_auth(token))
    assert get.status_code == 404


def test_cross_dog_cannot_access_extraction(extractions_client: TestClient) -> None:
    token_a = _register(extractions_client, "alpha", "Alpha")
    token_b = _register(extractions_client, "bravo", "Bravo")
    scan = _create_scan(extractions_client, token_a)
    extraction = _extract(extractions_client, token_a, scan["id"]).json()

    assert (
        extractions_client.get(f"/extractions/{extraction['id']}", headers=_auth(token_b)).status_code
        == 404
    )
    assert (
        extractions_client.post(
            f"/extractions/{extraction['id']}/confirm", headers=_auth(token_b)
        ).status_code
        == 404
    )
    # A different dog cannot extract from this dog's scan either.
    assert _extract(extractions_client, token_b, scan["id"]).status_code == 404


def test_extractions_require_auth(extractions_client: TestClient) -> None:
    assert extractions_client.get(f"/extractions/{uuid.uuid4()}").status_code == 401
    assert extractions_client.post(f"/scans/{uuid.uuid4()}/extract").status_code == 401


# --- pure-function unit tests (no HTTP, no LLM) -------------------------------------------


HEADER_OCR = """SUNNYVALE VETERINARY CLINIC
12 Maple Street, Sunnyvale
Phone: (555) 014-8823
Veterinarian: Dr. Priya Sharma
Date: 14 October 2026
Patient: Buddy (Labrador Retriever, 4 yrs)
Diagnosis: Otitis externa
Follow-up: 24 October 2026"""


def test_deterministic_fill_recovers_labelled_header() -> None:
    data = deterministic_fill(HEADER_OCR, ExtractionData())
    assert data.veterinarian_name == "Dr. Priya Sharma"
    assert data.clinic_name == "SUNNYVALE VETERINARY CLINIC"
    assert data.clinic_address == "12 Maple Street, Sunnyvale"
    assert data.clinic_phone == "(555) 014-8823"
    assert data.visit_date == "14 October 2026"
    assert data.diagnosis == "Otitis externa"
    assert data.follow_up_appointment_date == "24 October 2026"


def test_deterministic_fill_never_overrides_existing() -> None:
    existing = ExtractionData(
        veterinarian_name="Dr. Original",
        diagnosis="Original diagnosis",
    )
    data = deterministic_fill(HEADER_OCR, existing)
    assert data.veterinarian_name == "Dr. Original"  # not overwritten
    assert data.diagnosis == "Original diagnosis"
    assert data.clinic_name == "SUNNYVALE VETERINARY CLINIC"  # null fields still filled


def test_deterministic_fill_leaves_unlabelled_fields_empty() -> None:
    data = deterministic_fill("Just some prose with no labels\nor addresses here.", ExtractionData())
    assert data.veterinarian_name is None
    assert data.clinic_name is None
    assert data.diagnosis is None
    assert data.medications == []


def test_deterministic_fill_recovers_clinical_section_labels() -> None:
    data = deterministic_fill(
        "Breed: Beagle\nAge: 7 years\nReason for visit: persistent cough\n"
        "Symptoms: cough and low energy\nExamination findings: harsh airway sounds\n"
        "Treatment: rest and prescribed medication\nRecommendations: recheck in 7 days",
        ExtractionData(),
    )
    assert data.patient_breed == "Beagle"
    assert data.patient_age == "7 years"
    assert data.reason_for_visit == "persistent cough"
    assert data.symptoms_reported == "cough and low energy"
    assert data.examination_findings == "harsh airway sounds"
    assert data.treatments_prescribed == "rest and prescribed medication"
    assert data.follow_up_recommendations == "recheck in 7 days"


def test_medication_normalization_is_conservative() -> None:
    assert normalize_medication_name("Amoxycillin") == "amoxicillin"
    assert normalize_medication_name("co-amoxiclav") == "amoxicillin-clavulanate"
    assert normalize_medication_name("handwritten mystery tablet") is None


def test_deterministic_fill_recovers_clear_medication_label() -> None:
    data = deterministic_fill("Rx: Amoxycillin", ExtractionData())
    assert len(data.medications) == 1
    assert data.medications[0].name_as_written == "Amoxycillin"
    assert data.medications[0].normalized_name == "amoxicillin"


class _DogStub:
    name = "Rex"
    breed = "Labrador Retriever"


def test_detect_mismatches_flags_different_dog() -> None:
    data = ExtractionData(patient_name="Max", patient_breed="Beagle")
    mismatches = detect_mismatches(data, _DogStub())  # type: ignore[arg-type]
    assert mismatches == ["patient_name", "patient_breed"]


def test_detect_mismatches_treats_substring_as_match() -> None:
    data = ExtractionData(patient_name="Rex", patient_breed="Lab")
    assert detect_mismatches(data, _DogStub()) == []  # type: ignore[arg-type]
