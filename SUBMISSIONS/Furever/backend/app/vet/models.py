"""Cache tables for geocoding and clinic searches. PROJECT_ROADMAP.md Part 10, task 3.

Persistent rather than in-memory, so the cache survives a server restart - the whole point
of a multi-day TTL is not re-querying the same address or search area on every deploy.
Migrated through Alembic like every other table in this project (CLAUDE.md: "Migrations go
through Alembic, never create_all()").
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GeocodeCacheEntry(Base):
    """One resolved address/place query. Keyed by the normalised query text."""

    __tablename__ = "vet_geocode_cache"

    query: Mapped[str] = mapped_column(String, primary_key=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    display_name: Mapped[str]
    cached_at: Mapped[datetime] = mapped_column(DateTime)


class ClinicSearchCacheEntry(Base):
    """One clinic search result, keyed by rounded coordinates + emergency_only.

    Coordinates are rounded (`app.vet.geo.round_coordinate`) before ever reaching this
    table, same as before they reach Overpass - the privacy requirement applies to what is
    stored, not only to what is transmitted.
    """

    __tablename__ = "vet_clinic_search_cache"

    cache_key: Mapped[str] = mapped_column(String, primary_key=True)
    results_json: Mapped[str]
    searched_radius_km: Mapped[float] = mapped_column(Float, nullable=False)
    cached_at: Mapped[datetime] = mapped_column(DateTime)


__all__ = ["ClinicSearchCacheEntry", "GeocodeCacheEntry"]
