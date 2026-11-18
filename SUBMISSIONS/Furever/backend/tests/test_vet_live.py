"""Real end-to-end check against Nominatim and Overpass's public instances.

Every other vet-location test intercepts HTTP with `httpx.MockTransport`, so the default
suite never depends on a real network call or a third party's uptime. This file is the one
place that calls the real services - both to prove the whole integration genuinely works,
and to close out the "Mumbai OSM/Overpass coverage has not yet been spot-checked" item
flagged open since PROJECT_STATE.md section 3.4.

Marked `@pytest.mark.network` (declared in pyproject.toml) - not run by default, and
skipped automatically if there's no internet path to Nominatim.
"""

from __future__ import annotations

import httpx
import pytest

from app.vet.osm_provider import OSMLocationProvider

pytestmark = pytest.mark.network


def _network_reachable() -> bool:
    try:
        response = httpx.get("https://nominatim.openstreetmap.org/status", timeout=5.0)
        return response.status_code == 200
    except (httpx.HTTPError, OSError):
        return False


skip_if_unreachable = pytest.mark.skipif(
    not _network_reachable(), reason="No network path to Nominatim from this machine"
)


@skip_if_unreachable
async def test_geocode_resolves_a_real_mumbai_address(db_session) -> None:  # noqa: ANN001
    provider = OSMLocationProvider()
    result = await provider.geocode("Gateway of India, Mumbai", db_session)
    assert result is not None
    assert 18.9 < result.lat < 19.1
    assert 72.7 < result.lon < 72.9


@skip_if_unreachable
async def test_mumbai_has_veterinary_clinics_findable_via_overpass(db_session) -> None:  # noqa: ANN001
    """The actual spot-check: does OSM/Overpass coverage of Mumbai return anything real."""
    provider = OSMLocationProvider()
    # South Mumbai (Fort/Colaba area) - dense, well-mapped, a fair test of real coverage.
    result = await provider.find_veterinary(18.9398, 72.8355, db_session)
    assert result.clinics, (
        f"No veterinary clinics found within {result.searched_radius_km} km of South "
        "Mumbai - either OSM coverage there is genuinely thin, or something regressed. "
        "See PROJECT_STATE.md section 3.4."
    )
    for clinic in result.clinics:
        assert clinic.name
        assert clinic.distance_km >= 0
        assert clinic.directions_url.startswith("https://")
