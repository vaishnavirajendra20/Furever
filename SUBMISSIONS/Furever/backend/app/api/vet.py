"""Veterinary location endpoints. PROJECT_ROADMAP.md Part 10.

`find_clinics` is POST, not GET, deliberately: the roadmap's privacy requirement says
coordinates must never sit in a URL beyond the one Overpass call that needs them (task 8) -
a GET with `?lat=&lon=` would put them in this application's own access logs and browser
history for no reason.

Uses FastAPI `Depends` injection for the provider, same reasoning as `app.api.triage`: it
lets tests substitute a stub `LocationProvider` without a live network call.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.vet.osm_provider import OSMLocationProvider
from app.vet.provider import LocationProvider, LocationUnavailableError

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/vet", tags=["vet"])

_default_provider = OSMLocationProvider()


def get_location_provider() -> LocationProvider:
    """FastAPI dependency. Overridden in tests - see `app.services.triage_service`'s
    docstring for why this project uses Depends for LLM/network-backed services."""
    return _default_provider


class GeocodeRequest(BaseModel):
    query: str


class ClinicSearchRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    emergency_only: bool = False


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": "location_service_unavailable",
            "message": (
                "We couldn't reach the map service right now. Please try again in a "
                "moment, or search online for a vet near you."
            ),
        },
    )


@router.post("/geocode")
async def geocode(
    body: GeocodeRequest,
    db: Session = Depends(get_db),
    provider: LocationProvider = Depends(get_location_provider),
) -> dict[str, Any]:
    try:
        result = await provider.geocode(body.query, db)
    except LocationUnavailableError as exc:
        logger.warning("vet.geocode_failed", error=str(exc))
        raise _unavailable() from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "not_found",
                "message": "That location could not be found. Try a more specific address.",
            },
        )
    return result.model_dump(mode="json")


@router.post("/clinics")
async def find_clinics(
    body: ClinicSearchRequest,
    db: Session = Depends(get_db),
    provider: LocationProvider = Depends(get_location_provider),
) -> dict[str, Any]:
    try:
        result = await provider.find_veterinary(
            body.lat, body.lon, db, emergency_only=body.emergency_only
        )
    except LocationUnavailableError as exc:
        logger.warning("vet.clinic_search_failed", error=str(exc))
        raise _unavailable() from exc

    return result.model_dump(mode="json")


__all__ = ["get_location_provider", "router"]
