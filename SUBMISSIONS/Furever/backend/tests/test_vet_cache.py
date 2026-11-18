"""Tests for the TTL cache repository (PROJECT_ROADMAP.md Part 10, task 3)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.schemas.vet import Clinic
from app.vet import cache
from app.vet.models import ClinicSearchCacheEntry, GeocodeCacheEntry


def _clinic(clinic_id: str) -> Clinic:
    return Clinic(
        id=clinic_id,
        name="Test Clinic",
        lat=19.0,
        lon=72.0,
        distance_km=1.0,
        is_emergency=False,
        directions_url="https://example.com",
    )


def test_geocode_cache_round_trip(db_session) -> None:  # noqa: ANN001
    cache.set_geocode(db_session, "mumbai", 19.076, 72.8777, "Mumbai, India")
    result = cache.get_geocode(db_session, "mumbai", ttl_seconds=3600)
    assert result is not None
    assert result.lat == 19.076
    assert result.display_name == "Mumbai, India"


def test_geocode_cache_miss_returns_none(db_session) -> None:  # noqa: ANN001
    assert cache.get_geocode(db_session, "nowhere", ttl_seconds=3600) is None


def test_geocode_cache_expired_entry_is_a_miss(db_session) -> None:  # noqa: ANN001
    cache.set_geocode(db_session, "mumbai", 19.076, 72.8777, "Mumbai, India")
    entry = db_session.get(GeocodeCacheEntry, "mumbai")
    entry.cached_at = datetime.now(UTC) - timedelta(seconds=10)
    db_session.commit()
    assert cache.get_geocode(db_session, "mumbai", ttl_seconds=5) is None


def test_geocode_cache_overwrites_on_repeated_set(db_session) -> None:  # noqa: ANN001
    cache.set_geocode(db_session, "mumbai", 19.0, 72.0, "old")
    cache.set_geocode(db_session, "mumbai", 19.1, 72.1, "new")
    result = cache.get_geocode(db_session, "mumbai", ttl_seconds=3600)
    assert result is not None
    assert result.display_name == "new"


def test_clinic_search_cache_round_trip(db_session) -> None:  # noqa: ANN001
    clinics = [_clinic("node/1"), _clinic("node/2")]
    cache.set_clinic_search(db_session, "key1", clinics, searched_radius_km=15.0)
    result = cache.get_clinic_search(db_session, "key1", ttl_seconds=3600)
    assert result is not None
    cached_clinics, radius = result
    assert [c.id for c in cached_clinics] == ["node/1", "node/2"]
    assert radius == 15.0


def test_clinic_search_cache_expired_entry_is_a_miss(db_session) -> None:  # noqa: ANN001
    cache.set_clinic_search(db_session, "key1", [_clinic("node/1")], searched_radius_km=5.0)
    entry = db_session.get(ClinicSearchCacheEntry, "key1")
    entry.cached_at = datetime.now(UTC) - timedelta(days=30)
    db_session.commit()
    assert cache.get_clinic_search(db_session, "key1", ttl_seconds=3600) is None
