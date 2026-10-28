"""Tests for the OSM-backed LocationProvider (PROJECT_ROADMAP.md Part 10, tasks 1-8).

Every HTTP call is intercepted with `httpx.MockTransport` - built into httpx (already a
dependency), so no new mocking library is needed to satisfy the roadmap's "recorded
fixtures" testing requirement. `tests/test_vet_live.py` covers the real integration.
"""

from __future__ import annotations

import httpx
import pytest

from app.vet.osm_provider import OSMLocationProvider
from app.vet.provider import LocationUnavailableError
from app.vet.rate_limiter import RateLimiter


class _Router:
    """Answers Overpass calls from a queue, Nominatim calls from a queue - whichever the
    request's host indicates. Also records every request for assertions.

    Once a queue runs out, the last response is repeated rather than raising - realistic
    (a wider radius is a superset of a narrower one, so seeing the same data again is a
    reasonable stand-in) and it means a test that only cares about parsing one element
    doesn't also have to know how many radius tiers `find_veterinary` might try.
    """

    def __init__(self) -> None:
        self.overpass_responses: list[httpx.Response] = []
        self.overpass_requests: list[str] = []
        self.nominatim_responses: list[httpx.Response] = []
        self.nominatim_requests: list[dict] = []
        self._last_overpass: httpx.Response | None = None

    def handler(self, request: httpx.Request) -> httpx.Response:
        if "overpass" in request.url.host:
            self.overpass_requests.append(request.content.decode())
            if self.overpass_responses:
                self._last_overpass = self.overpass_responses.pop(0)
            assert self._last_overpass is not None, "no overpass response queued"
            return self._last_overpass
        self.nominatim_requests.append(dict(request.url.params))
        return self.nominatim_responses.pop(0)


def _overpass_ok(elements: list[dict]) -> httpx.Response:
    return httpx.Response(200, json={"elements": elements})


def _nominatim_ok(results: list[dict]) -> httpx.Response:
    return httpx.Response(200, json=results)


def _element(
    osm_id: int,
    name: str,
    lat: float,
    lon: float,
    *,
    osm_type: str = "node",
    tags: dict | None = None,
    center: bool = False,
) -> dict:
    base_tags = {"amenity": "veterinary", "name": name}
    base_tags.update(tags or {})
    element: dict = {"type": osm_type, "id": osm_id, "tags": base_tags}
    if center:
        element["center"] = {"lat": lat, "lon": lon}
    else:
        element["lat"] = lat
        element["lon"] = lon
    return element


def _provider(router: _Router) -> OSMLocationProvider:
    # `transport`, not `http_client` - keeps this class's own header-setting logic (the
    # Accept header fix below) in the loop rather than bypassing it.
    # Zero-interval limiters: this suite is about parsing/caching/retry behaviour, not
    # timing, which RateLimiter has its own dedicated tests for.
    return OSMLocationProvider(
        transport=httpx.MockTransport(router.handler),
        nominatim_limiter=RateLimiter(0.0),
        overpass_limiter=RateLimiter(0.0),
    )


# -- geocoding --------------------------------------------------------------------------


async def test_geocode_returns_the_first_result(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.nominatim_responses.append(
        _nominatim_ok([{"lat": "19.0760", "lon": "72.8777", "display_name": "Mumbai, India"}])
    )
    result = await _provider(router).geocode("Mumbai", db_session)
    assert result is not None
    assert result.lat == 19.076
    assert result.display_name == "Mumbai, India"


async def test_geocode_with_no_match_returns_none(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.nominatim_responses.append(_nominatim_ok([]))
    result = await _provider(router).geocode("asdkfjhaslkdjfh", db_session)
    assert result is None


async def test_geocode_is_cached_and_does_not_repeat_the_network_call(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.nominatim_responses.append(
        _nominatim_ok([{"lat": "19.0", "lon": "72.0", "display_name": "Somewhere"}])
    )
    provider = _provider(router)
    first = await provider.geocode("Somewhere", db_session)
    second = await provider.geocode("Somewhere", db_session)
    assert first == second
    assert len(router.nominatim_requests) == 1


async def test_geocode_query_is_case_and_whitespace_insensitive_for_caching(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.nominatim_responses.append(
        _nominatim_ok([{"lat": "19.0", "lon": "72.0", "display_name": "Somewhere"}])
    )
    provider = _provider(router)
    await provider.geocode("  Somewhere ", db_session)
    await provider.geocode("somewhere", db_session)
    assert len(router.nominatim_requests) == 1


# -- clinic search: radius expansion -----------------------------------------------------


async def test_dense_urban_stops_at_the_first_radius_with_enough_results(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok([_element(i, f"Clinic {i}", 19.0 + i * 0.001, 72.0) for i in range(5)])
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.searched_radius_km == 5.0
    assert len(result.clinics) == 5
    assert len(router.overpass_requests) == 1  # never had to widen the search


async def test_sparse_rural_expands_the_radius_until_enough_results(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(_overpass_ok([]))  # 5 km: nothing
    router.overpass_responses.append(
        _overpass_ok([_element(1, "Only Clinic", 19.0, 72.0)])
    )  # 15 km: one, still below the threshold of 3
    router.overpass_responses.append(
        _overpass_ok([_element(i, f"Clinic {i}", 19.0, 72.0) for i in range(3)])
    )  # 50 km: enough
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.searched_radius_km == 50.0
    assert len(result.clinics) == 3
    assert len(router.overpass_requests) == 3


async def test_zero_results_across_every_radius_is_handled_gracefully(db_session) -> None:  # noqa: ANN001
    router = _Router()
    for _ in range(3):
        router.overpass_responses.append(_overpass_ok([]))
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics == []
    assert result.searched_radius_km == 50.0  # honestly reports the widest ring tried


async def test_clinic_search_is_cached_and_does_not_repeat_the_network_call(db_session) -> None:  # noqa: ANN001
    router = _Router()
    # 3+ elements so the first search stops at the first radius tier - isolates "does a
    # second call skip the network" from radius-expansion behaviour, tested separately.
    router.overpass_responses.append(
        _overpass_ok([_element(i, f"Clinic {i}", 19.0, 72.0) for i in range(3)])
    )
    provider = _provider(router)
    first = await provider.find_veterinary(19.0, 72.0, db_session)
    second = await provider.find_veterinary(19.0, 72.0, db_session)
    assert [c.id for c in first.clinics] == [c.id for c in second.clinics]
    assert len(router.overpass_requests) == 1


async def test_coordinates_are_rounded_before_reaching_the_overpass_query(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(_overpass_ok([]))
    await _provider(router).find_veterinary(19.076123456, 72.877712345, db_session)
    query = router.overpass_requests[0]
    assert "19.076123456" not in query
    assert "19.076" in query


# -- clinic parsing -----------------------------------------------------------------------


async def test_way_with_a_center_is_parsed(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok([_element(1, "Way Clinic", 19.01, 72.01, osm_type="way", center=True)])
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert len(result.clinics) == 1
    assert result.clinics[0].id == "way/1"
    assert result.clinics[0].lat == 19.01


async def test_emergency_tag_is_detected(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok([_element(1, "Regular Clinic", 19.0, 72.0, tags={"emergency": "yes"})])
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].is_emergency is True


async def test_emergency_name_keyword_is_detected_without_the_tag(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok([_element(1, "24/7 Animal Emergency Hospital", 19.0, 72.0)])
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].is_emergency is True


async def test_a_plain_clinic_is_not_flagged_emergency(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(_overpass_ok([_element(1, "Neighborhood Vet", 19.0, 72.0)]))
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].is_emergency is False


async def test_always_open_hours_are_reflected_in_open_now(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok([_element(1, "Clinic", 19.0, 72.0, tags={"opening_hours": "24/7"})])
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].open_now is True
    assert result.clinics[0].opening_hours_text == "24/7"


async def test_unparseable_hours_leave_open_now_unknown(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok(
            [_element(1, "Clinic", 19.0, 72.0, tags={"opening_hours": "Mo-Fr 09:00-18:00 (call ahead)"})]
        )
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].open_now is None


async def test_address_is_built_from_addr_tags(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok(
            [
                _element(
                    1,
                    "Clinic",
                    19.0,
                    72.0,
                    tags={"addr:housenumber": "12", "addr:street": "Main Rd", "addr:city": "Mumbai"},
                )
            ]
        )
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].address == "12 Main Rd, Mumbai"


async def test_missing_address_tags_yield_none_not_a_guess(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(_overpass_ok([_element(1, "Clinic", 19.0, 72.0)]))
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert result.clinics[0].address is None


async def test_duplicate_elements_at_the_same_spot_are_deduplicated(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(
        _overpass_ok(
            [
                _element(1, "Same Clinic", 19.0, 72.0, osm_type="node"),
                _element(2, "Same Clinic", 19.0, 72.0, osm_type="way", center=True),
            ]
        )
    )
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert len(result.clinics) == 1


async def test_requests_carry_an_explicit_accept_header(db_session) -> None:  # noqa: ANN001
    """Overpass's public instance was measured to 406 a request with no Accept header at
    all (httpx sends none by default) - a real finding, not a defensive guess."""
    captured: dict = {}

    def _capture(request: httpx.Request) -> httpx.Response:
        captured["accept"] = request.headers.get("accept")
        return _overpass_ok([])

    from app.vet.osm_provider import OSMLocationProvider

    provider = OSMLocationProvider(
        transport=httpx.MockTransport(_capture),
        nominatim_limiter=RateLimiter(0.0),
        overpass_limiter=RateLimiter(0.0),
    )
    await provider.find_veterinary(19.0, 72.0, db_session)
    assert captured["accept"] == "*/*"


async def test_attribution_is_always_present(db_session) -> None:  # noqa: ANN001
    router = _Router()
    router.overpass_responses.append(_overpass_ok([]))
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert "OpenStreetMap" in result.attribution


# -- failure handling ----------------------------------------------------------------------


async def test_a_retryable_error_succeeds_after_one_retry(db_session, monkeypatch) -> None:  # noqa: ANN001
    from app.vet import osm_provider as osm_provider_module

    async def _no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(osm_provider_module.asyncio, "sleep", _no_sleep)

    router = _Router()
    router.overpass_responses.append(httpx.Response(503, json={"error": "busy"}))
    router.overpass_responses.append(_overpass_ok([_element(1, "Clinic", 19.0, 72.0)]))
    result = await _provider(router).find_veterinary(19.0, 72.0, db_session)
    assert len(result.clinics) == 1


async def test_persistent_failure_raises_location_unavailable(db_session, monkeypatch) -> None:  # noqa: ANN001
    from app.vet import osm_provider as osm_provider_module

    async def _no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(osm_provider_module.asyncio, "sleep", _no_sleep)

    router = _Router()
    for _ in range(5):
        router.overpass_responses.append(httpx.Response(503, json={"error": "busy"}))
    with pytest.raises(LocationUnavailableError):
        await _provider(router).find_veterinary(19.0, 72.0, db_session)


async def test_a_connection_error_raises_location_unavailable(db_session, monkeypatch) -> None:  # noqa: ANN001
    from app.vet import osm_provider as osm_provider_module

    async def _no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(osm_provider_module.asyncio, "sleep", _no_sleep)

    def _raise(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(_raise))
    provider = OSMLocationProvider(
        http_client=client, nominatim_limiter=RateLimiter(0.0), overpass_limiter=RateLimiter(0.0)
    )
    with pytest.raises(LocationUnavailableError):
        await provider.find_veterinary(19.0, 72.0, db_session)
