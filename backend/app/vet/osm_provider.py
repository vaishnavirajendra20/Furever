"""OpenStreetMap-backed `LocationProvider`. PROJECT_ROADMAP.md Part 10, tasks 1-8.

Nominatim for geocoding, Overpass for the `amenity=veterinary` POI search, both free and
keyless - which is exactly why their usage policies must be honoured rather than merely not
violated: a descriptive `User-Agent` naming this application and a contact address, at most
one request/second, aggressive caching, and the required attribution displayed wherever
results are shown (`ClinicSearchResult.attribution`, not just carried in the payload).
"""

from __future__ import annotations

import asyncio
import re
import ssl
from datetime import datetime

import httpx
import structlog
import truststore
from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas.vet import Clinic, ClinicSearchResult, GeocodeResult
from app.vet import cache
from app.vet.geo import haversine_km, round_coordinate
from app.vet.opening_hours import parse_opening_hours
from app.vet.provider import LocationUnavailableError
from app.vet.ranking import rank_clinics
from app.vet.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)

ATTRIBUTION = "Location data © OpenStreetMap contributors"

# Emergency tagging on OSM is sparse (roadmap task 5's own note), so a name-keyword match is
# a documented second line of defence alongside the emergency=yes tag. Short tokens like
# "ER" are matched as whole words only, to avoid firing on unrelated text.
_EMERGENCY_SUBSTRINGS = ("emergency", "24 hour", "24-hour", "24/7", "24hr", "notdienst")
_EMERGENCY_WORD_PATTERN = re.compile(r"\ber\b", re.IGNORECASE)

_RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
_MAX_RETRIES = 2
_RETRY_BACKOFF_SECONDS = (1.0, 2.0)


class OSMLocationProvider:
    def __init__(
        self,
        *,
        http_client: httpx.AsyncClient | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        nominatim_limiter: RateLimiter | None = None,
        overpass_limiter: RateLimiter | None = None,
    ) -> None:
        settings = get_settings()
        self._settings = settings
        # `transport` (e.g. httpx.MockTransport in tests) still gets this class's own
        # headers - `http_client` is a full override for callers that want complete
        # control instead.
        self._client = http_client or httpx.AsyncClient(
            headers={
                "User-Agent": f"{settings.app_name}/{settings.version} ({settings.vet_contact_email})",
                # Overpass's public instance 406s a request that omits Accept entirely -
                # measured directly against the real server, not a guess. httpx sends no
                # default Accept header, so it must be set explicitly here.
                "Accept": "*/*",
            },
            timeout=15.0,
            transport=transport,
            # This app's only outbound HTTPS calls. Norton intercepts TLS on this machine
            # with a root only Windows' own trust store knows about - no static CA bundle
            # file (however it's assembled) can verify against it, because the failure is
            # in AIA chain-building, not a missing certificate (confirmed directly: even a
            # bundle with the Windows root appended still fails identically). truststore
            # defers verification to the OS's own APIs instead, which already do this
            # correctly - the same reason PowerShell's Invoke-WebRequest just works. A mock
            # `transport` in tests never performs a real handshake, so this is inert there.
            verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
        )
        # Injectable so tests can exercise the rate-limiting code path without paying the
        # real 1 req/s wait - RateLimiter's own timing is covered by its dedicated tests.
        self._nominatim_limiter = nominatim_limiter or RateLimiter(
            settings.nominatim_min_interval_seconds
        )
        self._overpass_limiter = overpass_limiter or RateLimiter(
            settings.overpass_min_interval_seconds
        )

    # -- geocoding ------------------------------------------------------------------------

    async def geocode(self, query: str, db: Session) -> GeocodeResult | None:
        normalised = query.strip().lower()
        if not normalised:
            return None

        cached = cache.get_geocode(db, normalised, ttl_seconds=self._settings.vet_geocode_cache_ttl_seconds)
        if cached is not None:
            return GeocodeResult(lat=cached.lat, lon=cached.lon, display_name=cached.display_name)

        await self._nominatim_limiter.wait()
        response = await self._request(
            "GET",
            f"{self._settings.nominatim_base_url}/search",
            params={"q": query, "format": "jsonv2", "limit": 1},
        )
        results = response.json()
        if not results:
            return None

        first = results[0]
        lat, lon = float(first["lat"]), float(first["lon"])
        display_name = str(first.get("display_name", query))
        cache.set_geocode(db, normalised, lat, lon, display_name)
        return GeocodeResult(lat=lat, lon=lon, display_name=display_name)

    # -- clinic search --------------------------------------------------------------------

    async def find_veterinary(
        self, lat: float, lon: float, db: Session, *, emergency_only: bool = False
    ) -> ClinicSearchResult:
        precision = self._settings.vet_coordinate_precision
        rounded_lat = round_coordinate(lat, precision)
        rounded_lon = round_coordinate(lon, precision)
        cache_key = f"{rounded_lat}:{rounded_lon}:{emergency_only}"

        cached = cache.get_clinic_search(db, cache_key, ttl_seconds=self._settings.vet_cache_ttl_seconds)
        if cached is not None:
            cached_clinics, cached_radius = cached
            return ClinicSearchResult(
                clinics=cached_clinics[: self._settings.vet_max_results],
                searched_radius_km=cached_radius,
                attribution=ATTRIBUTION,
            )

        clinics: list[Clinic] = []
        radius_used = self._settings.vet_search_radii_km[-1]
        for radius_km in self._settings.vet_search_radii_km:
            elements = await self._query_overpass(rounded_lat, rounded_lon, radius_km)
            all_clinics = self._parse_clinics(elements, rounded_lat, rounded_lon)
            candidate = [c for c in all_clinics if c.is_emergency] if emergency_only else all_clinics
            radius_used = radius_km
            clinics = candidate
            if len(clinics) >= self._settings.vet_min_results_before_stopping:
                break

        ranked = rank_clinics(clinics, emergency_first=emergency_only)[: self._settings.vet_max_results]
        cache.set_clinic_search(db, cache_key, ranked, radius_used)
        return ClinicSearchResult(clinics=ranked, searched_radius_km=radius_used, attribution=ATTRIBUTION)

    async def _query_overpass(self, lat: float, lon: float, radius_km: float) -> list[dict]:
        radius_m = int(radius_km * 1000)
        query = (
            "[out:json][timeout:25];"
            "("
            f'node["amenity"="veterinary"](around:{radius_m},{lat},{lon});'
            f'way["amenity"="veterinary"](around:{radius_m},{lat},{lon});'
            f'relation["amenity"="veterinary"](around:{radius_m},{lat},{lon});'
            ");"
            "out center;"
        )
        await self._overpass_limiter.wait()
        response = await self._request(
            "POST", self._settings.overpass_base_url, data={"data": query}
        )
        body = response.json()
        return list(body.get("elements", []))

    def _parse_clinics(self, elements: list[dict], origin_lat: float, origin_lon: float) -> list[Clinic]:
        clinics: list[Clinic] = []
        seen: set[tuple[str, float, float]] = set()

        for element in elements:
            osm_type = element.get("type")
            osm_id = element.get("id")
            if osm_type is None or osm_id is None:
                continue

            if "lat" in element and "lon" in element:
                lat, lon = element["lat"], element["lon"]
            else:
                center = element.get("center")
                if not center:
                    continue  # a way/relation Overpass could not centre - skip, don't guess
                lat, lon = center["lat"], center["lon"]

            tags = element.get("tags", {})
            name = tags.get("name", "Unnamed veterinary clinic")

            dedup_key = (name, round(lat, 4), round(lon, 4))
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            opening_hours_text = tags.get("opening_hours")
            parsed_hours = parse_opening_hours(opening_hours_text)
            open_now = parsed_hours.is_open_at(datetime.now()) if parsed_hours is not None else None

            clinics.append(
                Clinic(
                    id=f"{osm_type}/{osm_id}",
                    name=name,
                    address=_build_address(tags),
                    lat=lat,
                    lon=lon,
                    distance_km=haversine_km(origin_lat, origin_lon, lat, lon),
                    is_emergency=_is_emergency(tags, name),
                    open_now=open_now,
                    opening_hours_text=opening_hours_text,
                    phone=tags.get("phone") or tags.get("contact:phone"),
                    website=tags.get("website") or tags.get("contact:website"),
                    directions_url=f"https://www.google.com/maps/search/?api=1&query={lat},{lon}",
                )
            )

        return clinics

    async def _request(self, method: str, url: str, **kwargs: object) -> httpx.Response:
        last_exc: Exception | None = None
        for attempt in range(_MAX_RETRIES + 1):
            try:
                response = await self._client.request(method, url, **kwargs)  # type: ignore[arg-type]
            except (httpx.HTTPError, OSError) as exc:
                last_exc = exc
            else:
                if response.status_code == 200:
                    return response
                if response.status_code not in _RETRYABLE_STATUS_CODES:
                    raise LocationUnavailableError(
                        f"{url} returned {response.status_code}"
                    )
                last_exc = LocationUnavailableError(f"{url} returned {response.status_code}")

            if attempt < _MAX_RETRIES:
                await asyncio.sleep(_RETRY_BACKOFF_SECONDS[attempt])

        logger.warning("vet.location_unavailable", url=url, error=str(last_exc))
        raise LocationUnavailableError(str(last_exc)) from last_exc


def _build_address(tags: dict[str, str]) -> str | None:
    if "addr:full" in tags:
        return tags["addr:full"]
    parts = [
        " ".join(p for p in (tags.get("addr:housenumber"), tags.get("addr:street")) if p),
        tags.get("addr:city"),
    ]
    joined = ", ".join(p for p in parts if p)
    return joined or None


def _is_emergency(tags: dict[str, str], name: str) -> bool:
    if tags.get("emergency") == "yes":
        return True
    lowered = name.lower()
    if any(keyword in lowered for keyword in _EMERGENCY_SUBSTRINGS):
        return True
    return bool(_EMERGENCY_WORD_PATTERN.search(name))


__all__ = ["ATTRIBUTION", "OSMLocationProvider"]
