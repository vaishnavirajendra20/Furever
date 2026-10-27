"""HTTP-level tests for the vet location endpoints (PROJECT_ROADMAP.md Part 10).

Overrides both `get_db` (an isolated in-memory database) and `get_location_provider` (a
stub, no real network) - see `app.api.vet`'s module docstring for why the provider is
injected via `Depends` rather than a module-level singleton import.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.vet import get_location_provider
from app.db.session import get_db
from app.main import app
from app.schemas.vet import Clinic, ClinicSearchResult, GeocodeResult
from app.vet.provider import LocationUnavailableError


class _StubProvider:
    def __init__(self) -> None:
        self.geocode_result: GeocodeResult | None = GeocodeResult(
            lat=19.0, lon=72.0, display_name="Somewhere"
        )
        self.search_result: ClinicSearchResult | None = ClinicSearchResult(
            clinics=[
                Clinic(
                    id="node/1",
                    name="Test Clinic",
                    lat=19.0,
                    lon=72.0,
                    distance_km=1.0,
                    is_emergency=False,
                    directions_url="https://example.com",
                )
            ],
            searched_radius_km=5.0,
            attribution="Location data © OpenStreetMap contributors",
        )
        self.raise_unavailable = False

    async def geocode(self, query, db):  # noqa: ANN001, ANN201
        if self.raise_unavailable:
            raise LocationUnavailableError("stub: unavailable")
        return self.geocode_result

    async def find_veterinary(self, lat, lon, db, *, emergency_only=False):  # noqa: ANN001, ANN201
        if self.raise_unavailable:
            raise LocationUnavailableError("stub: unavailable")
        return self.search_result


@pytest.fixture
def vet_client(client: TestClient, db_session: Session) -> Iterator[tuple[TestClient, _StubProvider]]:
    provider = _StubProvider()
    app.dependency_overrides[get_location_provider] = lambda: provider
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield client, provider
    finally:
        app.dependency_overrides.pop(get_location_provider, None)
        app.dependency_overrides.pop(get_db, None)


def test_geocode_success(vet_client) -> None:  # noqa: ANN001
    triage_client, _provider = vet_client
    response = triage_client.post("/vet/geocode", json={"query": "Mumbai"})
    assert response.status_code == 200
    assert response.json()["display_name"] == "Somewhere"


def test_geocode_not_found_returns_404_with_a_specific_message(vet_client) -> None:  # noqa: ANN001
    triage_client, provider = vet_client
    provider.geocode_result = None
    response = triage_client.post("/vet/geocode", json={"query": "asdkjfhaslkdjf"})
    assert response.status_code == 404
    assert "message" in response.json()["detail"]


def test_geocode_service_unavailable_returns_503_with_a_specific_message(vet_client) -> None:  # noqa: ANN001
    triage_client, provider = vet_client
    provider.raise_unavailable = True
    response = triage_client.post("/vet/geocode", json={"query": "Mumbai"})
    assert response.status_code == 503
    assert "message" in response.json()["detail"]


def test_find_clinics_success(vet_client) -> None:  # noqa: ANN001
    triage_client, _provider = vet_client
    response = triage_client.post("/vet/clinics", json={"lat": 19.0, "lon": 72.0})
    assert response.status_code == 200
    body = response.json()
    assert body["clinics"][0]["name"] == "Test Clinic"
    assert "OpenStreetMap" in body["attribution"]


def test_find_clinics_service_unavailable(vet_client) -> None:  # noqa: ANN001
    triage_client, provider = vet_client
    provider.raise_unavailable = True
    response = triage_client.post("/vet/clinics", json={"lat": 19.0, "lon": 72.0})
    assert response.status_code == 503


def test_find_clinics_rejects_out_of_range_latitude(vet_client) -> None:  # noqa: ANN001
    triage_client, _provider = vet_client
    response = triage_client.post("/vet/clinics", json={"lat": 200.0, "lon": 72.0})
    assert response.status_code == 422


def test_find_clinics_zero_results_is_a_normal_200_not_an_error(vet_client) -> None:  # noqa: ANN001
    triage_client, provider = vet_client
    provider.search_result = ClinicSearchResult(
        clinics=[], searched_radius_km=50.0, attribution="Location data © OpenStreetMap contributors"
    )
    response = triage_client.post("/vet/clinics", json={"lat": 19.0, "lon": 72.0})
    assert response.status_code == 200
    assert response.json()["clinics"] == []
