"""Vet location contracts. PROJECT_ROADMAP.md Part 10."""

from __future__ import annotations

from pydantic import Field

from app.schemas.evidence import StrictModel


class GeocodeResult(StrictModel):
    lat: float
    lon: float
    display_name: str


class Clinic(StrictModel):
    id: str = Field(description="OSM type/id, e.g. 'node/12345' - stable across requests.")
    name: str
    address: str | None = None
    lat: float
    lon: float
    distance_km: float
    is_emergency: bool = Field(
        description="From OSM's emergency=yes tag or an emergency-keyword name match "
        "(roadmap: emergency tagging is sparse, so name keywords help)."
    )
    open_now: bool | None = Field(
        default=None, description="None means unknown - never inferred as closed."
    )
    opening_hours_text: str | None = None
    phone: str | None = None
    website: str | None = None
    directions_url: str


class ClinicSearchResult(StrictModel):
    clinics: list[Clinic]
    searched_radius_km: float = Field(
        description="Which ring of the progressive search actually got used - shown to the "
        "user so a sparse result reads as 'nothing within 50 km', not as a broken list."
    )
    attribution: str = Field(
        description="Required OSM/Nominatim/Overpass attribution text - must be displayed, "
        "not just carried."
    )


__all__ = ["Clinic", "ClinicSearchResult", "GeocodeResult"]
