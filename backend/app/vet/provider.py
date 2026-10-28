"""The `LocationProvider` interface. PROJECT_ROADMAP.md Part 10, task 1.

Kept separate from any implementation so a future provider (Google Places is the roadmap's
named escape hatch if OSM coverage proves inadequate) is a contained swap - callers depend on
this, never on `app.vet.osm_provider` directly.
"""

from __future__ import annotations

from typing import Protocol

from sqlalchemy.orm import Session

from app.schemas.vet import ClinicSearchResult, GeocodeResult


class LocationUnavailableError(RuntimeError):
    """The provider's upstream service could not be reached or kept failing.

    Distinct from a zero-result search, which is a normal, successful outcome - roadmap
    task 6 is explicit that sparse or empty results must be presented honestly, not treated
    as an error.
    """


class LocationProvider(Protocol):
    async def geocode(self, query: str, db: Session) -> GeocodeResult | None:
        """Resolve a free-text address or place name to coordinates.

        Returns `None` if the query genuinely matched nothing - not the same as
        `LocationUnavailableError`, which means the lookup itself could not be performed.
        """
        ...

    async def find_veterinary(
        self, lat: float, lon: float, db: Session, *, emergency_only: bool = False
    ) -> ClinicSearchResult:
        """Nearby veterinary clinics, ranked, within a progressively widened search."""
        ...


__all__ = ["LocationProvider", "LocationUnavailableError"]
