"""TTL-backed reads and writes over `app.vet.models`. PROJECT_ROADMAP.md Part 10, task 3."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.schemas.vet import Clinic
from app.vet.models import ClinicSearchCacheEntry, GeocodeCacheEntry


@dataclass(frozen=True)
class GeocodeResultRow:
    lat: float
    lon: float
    display_name: str


def _is_expired(cached_at: datetime, ttl_seconds: int) -> bool:
    # SQLite round-trips DateTime columns as naive - treat a naive value as UTC rather than
    # letting a naive/aware comparison raise.
    aware = cached_at if cached_at.tzinfo else cached_at.replace(tzinfo=UTC)
    return datetime.now(UTC) - aware > timedelta(seconds=ttl_seconds)


def get_geocode(db: Session, query: str, *, ttl_seconds: int) -> GeocodeResultRow | None:
    entry = db.get(GeocodeCacheEntry, query)
    if entry is None or _is_expired(entry.cached_at, ttl_seconds):
        return None
    return GeocodeResultRow(lat=entry.lat, lon=entry.lon, display_name=entry.display_name)


def set_geocode(db: Session, query: str, lat: float, lon: float, display_name: str) -> None:
    entry = db.get(GeocodeCacheEntry, query)
    if entry is None:
        entry = GeocodeCacheEntry(query=query)
        db.add(entry)
    entry.lat = lat
    entry.lon = lon
    entry.display_name = display_name
    entry.cached_at = datetime.now(UTC)
    db.commit()


def get_clinic_search(
    db: Session, cache_key: str, *, ttl_seconds: int
) -> tuple[list[Clinic], float] | None:
    entry = db.get(ClinicSearchCacheEntry, cache_key)
    if entry is None or _is_expired(entry.cached_at, ttl_seconds):
        return None
    clinics = [Clinic.model_validate(item) for item in json.loads(entry.results_json)]
    return clinics, entry.searched_radius_km


def set_clinic_search(
    db: Session, cache_key: str, clinics: list[Clinic], searched_radius_km: float
) -> None:
    entry = db.get(ClinicSearchCacheEntry, cache_key)
    if entry is None:
        entry = ClinicSearchCacheEntry(cache_key=cache_key)
        db.add(entry)
    entry.results_json = json.dumps([c.model_dump(mode="json") for c in clinics])
    entry.searched_radius_km = searched_radius_km
    entry.cached_at = datetime.now(UTC)
    db.commit()


__all__ = [
    "GeocodeResultRow",
    "get_clinic_search",
    "get_geocode",
    "set_clinic_search",
    "set_geocode",
]
