"""HTTP-level tests for document scanning (master prompt Task 3.2).

Builds a minimal app exposing the dogs and scans routers over a shared in-memory database
(the same pattern as test_visits.py). OCR is stubbed - the real RapidOCR models are not
loaded here; their correctness was measured in Task 3.1 (backend/scripts/ocr_test.py). What
these tests exercise is the scan lifecycle: validation, multi-page handling, per-page OCR
association, durable preservation, duplicate rejection, and cross-dog isolation.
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
from app.api.scans import router as scans_router
from app.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.dogs import models as _dog_models  # noqa: F401
from app.scans import models as _scan_models  # noqa: F401
from app.scans.ocr import OcrResult

PASSWORD = "correct-horse-battery"


def _png_bytes(seed: int = 0) -> bytes:
    """A tiny valid 1x1 PNG - enough to pass the magic-byte sniffing in the scanner.

    ``seed`` varies the pixel so distinct pages hash differently (the scanner dedups by
    content hash, and a test needs two different pages to be two different documents).
    """

    def chunk(typ: bytes, data: bytes) -> bytes:
        body = struct.pack(">I", len(data)) + typ + data
        return body + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)  # 1x1, 8-bit, truecolour
    pixel = bytes([seed & 0xFF, 0x00, 0xFF])  # one pixel, red varies with seed
    idat = zlib.compress(b"\x00" + pixel)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


@pytest.fixture
def scans_engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def scans_client(scans_engine: Engine, tmp_path, monkeypatch) -> Iterator[TestClient]:
    # Never write scanned pages into the real repo during tests.
    settings = get_settings()
    monkeypatch.setattr(settings, "documents_dir", tmp_path / "documents")

    # OCR is stubbed: available, and every page reads as a legible prescription.
    monkeypatch.setattr("app.scans.ocr.ocr_available", lambda: True)
    monkeypatch.setattr(
        "app.scans.ocr.ocr_document",
        lambda data: OcrResult(text="Rx: Amoxicillin 250 mg", confidence=0.98, unreadable=False),
    )

    test_session = sessionmaker(bind=scans_engine, autoflush=False, expire_on_commit=False)

    def _override_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(dogs_router)
    test_app.include_router(scans_router)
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


_next_seed = 0


def _scan(client: TestClient, token: str, *filenames: str) -> tuple[int, dict]:
    global _next_seed
    files = []
    for name in filenames:
        files.append(("files", (name, _png_bytes(seed=_next_seed), "image/png")))
        _next_seed += 1
    response = client.post("/scans", headers=_auth(token), files=files)
    return response.status_code, response.json()


def test_create_scan_ocr_complete(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    status, body = _scan(scans_client, token, "prescription.png")
    assert status == 201, body
    assert body["status"] == "ocr_complete"
    assert body["page_count"] == 1
    assert len(body["pages"]) == 1
    page = body["pages"][0]
    assert page["page_number"] == 1
    assert page["ocr_text"] == "Rx: Amoxicillin 250 mg"
    assert page["ocr_confidence"] == 0.98
    assert page["unreadable"] is False


def test_multi_page_scan(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    status, body = _scan(scans_client, token, "page1.png", "page2.png", "page3.png")
    assert status == 201, body
    assert body["page_count"] == 3
    assert [p["page_number"] for p in body["pages"]] == [1, 2, 3]


def test_unreadable_page_is_flagged(scans_client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.scans.ocr.ocr_document",
        lambda data: OcrResult(text=None, confidence=None, unreadable=True),
    )
    token = _register(scans_client, "rex", "Rex")
    status, body = _scan(scans_client, token, "blank.png")
    assert status == 201
    assert body["status"] == "unreadable"
    assert body["pages"][0]["unreadable"] is True
    assert body["pages"][0]["ocr_text"] is None


def test_partial_scan_marks_some_pages_unreadable(scans_client: TestClient, monkeypatch) -> None:
    # First page readable, second blank.
    results = iter(
        [
            OcrResult(text="readable", confidence=0.9, unreadable=False),
            OcrResult(text=None, confidence=None, unreadable=True),
        ]
    )
    monkeypatch.setattr("app.scans.ocr.ocr_document", lambda data: next(results))
    token = _register(scans_client, "rex", "Rex")
    status, body = _scan(scans_client, token, "a.png", "b.png")
    assert status == 201
    assert body["status"] == "ocr_partial"


def test_list_scans_returns_only_own(scans_client: TestClient) -> None:
    token_a = _register(scans_client, "alpha", "Alpha")
    token_b = _register(scans_client, "bravo", "Bravo")
    _scan(scans_client, token_a, "a.png")
    _scan(scans_client, token_a, "b.png")
    _scan(scans_client, token_b, "other.png")

    response = scans_client.get("/scans", headers=_auth(token_a))
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_scan_includes_pages(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    _, created = _scan(scans_client, token, "a.png", "b.png")
    response = scans_client.get(f"/scans/{created['id']}", headers=_auth(token))
    assert response.status_code == 200
    assert len(response.json()["pages"]) == 2


def test_cross_dog_cannot_read_scan(scans_client: TestClient) -> None:
    token_a = _register(scans_client, "alpha", "Alpha")
    token_b = _register(scans_client, "bravo", "Bravo")
    _, created = _scan(scans_client, token_a, "a.png")
    response = scans_client.get(f"/scans/{created['id']}", headers=_auth(token_b))
    assert response.status_code == 404


def test_duplicate_page_is_rejected(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    data = _png_bytes(seed=999)
    first = scans_client.post(
        "/scans", headers=_auth(token), files=[("files", ("a.png", data, "image/png"))]
    )
    assert first.status_code == 201

    second = scans_client.post(
        "/scans",
        headers=_auth(token),
        files=[("files", ("a-again.png", data, "image/png"))],
    )
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "duplicate_page"


def test_empty_file_is_rejected(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    response = scans_client.post(
        "/scans", headers=_auth(token), files=[("files", ("empty.png", b"", "image/png"))]
    )
    assert response.status_code == 422


def test_unsupported_type_is_rejected(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    response = scans_client.post(
        "/scans",
        headers=_auth(token),
        files=[("files", ("report.pdf", b"%PDF-1.4 not an image", "application/pdf"))],
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unsupported_type"


def test_too_many_pages_is_rejected(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    names = [f"p{i}.png" for i in range(21)]
    status, body = _scan(scans_client, token, *names)
    assert status == 422
    assert body["detail"]["code"] == "too_many_pages"


def test_no_files_is_rejected(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    response = scans_client.post("/scans", headers=_auth(token), files=[])
    assert response.status_code == 422


def test_download_page_returns_original(scans_client: TestClient) -> None:
    token = _register(scans_client, "rex", "Rex")
    _, created = _scan(scans_client, token, "a.png")
    page = created["pages"][0]
    response = scans_client.get(
        f"/scans/{created['id']}/pages/{page['id']}", headers=_auth(token)
    )
    assert response.status_code == 200
    assert response.content.startswith(b"\x89PNG")


def test_scans_require_auth(scans_client: TestClient) -> None:
    assert scans_client.get("/scans").status_code == 401
    assert scans_client.post("/scans", files=[]).status_code == 401
