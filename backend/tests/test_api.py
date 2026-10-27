"""API smoke tests.

These use FastAPI's TestClient, so they exercise the real app without a running server.
Ollama is not required - /health reports it as down rather than failing.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.evidence import SCHEMA_VERSION

client = TestClient(app)


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["health"] == "/health"


def test_health_reports_every_dependency() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "ok"
    assert body["evidence_schema_version"] == SCHEMA_VERSION
    # Each dependency reports its own state; none of them may 500 the request.
    assert "ok" in body["database"]
    assert "ok" in body["ollama"]
    assert "cuda_available" in body["compute"]


def test_health_is_ok_even_when_ollama_is_down() -> None:
    """A dependency being down is information the UI renders, not a server error."""
    body = client.get("/health").json()
    assert isinstance(body["ollama"]["ok"], bool)
    assert body["status"] == "ok"


def test_version() -> None:
    body = client.get("/version").json()
    assert body["evidence_schema_version"] == SCHEMA_VERSION


def test_pipeline_stages_are_advertised() -> None:
    """The UI renders this list before analysis starts - see UI_SPEC.md section 5.4.

    It reports the stages actually built, not the eventual full sequence: promising a
    'Identifying breed' step the backend cannot run would be a lie to the user. The list
    grows as Parts 3-6 land.
    """
    stages = client.get("/pipeline/stages").json()
    assert stages, "at least one stage must be advertised"
    assert all(s["name"] and s["label"] for s in stages)
    assert stages[0]["name"] == "quality"


def test_openapi_schema_generates() -> None:
    """The frontend's API client is generated from this."""
    schema = client.get("/openapi.json").json()
    assert "/health" in schema["paths"]
