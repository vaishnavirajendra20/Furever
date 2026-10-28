"""Clinic ranking. PROJECT_ROADMAP.md Part 10, task 5.

Emergency-capable clinics first when urgency demands it, then distance, with data
completeness as a tiebreaker - a clinic with a phone number and hours is a more useful
answer than a bare name at the same distance.
"""

from __future__ import annotations

from app.schemas.vet import Clinic


def _completeness(clinic: Clinic) -> int:
    return sum(
        field is not None
        for field in (clinic.address, clinic.phone, clinic.website, clinic.opening_hours_text)
    )


def rank_clinics(clinics: list[Clinic], *, emergency_first: bool) -> list[Clinic]:
    def sort_key(clinic: Clinic) -> tuple[int, float, int]:
        emergency_rank = 0 if (emergency_first and clinic.is_emergency) else 1
        return (emergency_rank, clinic.distance_km, -_completeness(clinic))

    return sorted(clinics, key=sort_key)


__all__ = ["rank_clinics"]
