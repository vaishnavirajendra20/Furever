"""Distance and coordinate-privacy helpers. PROJECT_ROADMAP.md Part 10, tasks 7-8."""

from __future__ import annotations

import math

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres. Used for ranking only - real routing is out
    of scope (roadmap task 7); the frontend links out to a maps provider for directions.
    """
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def round_coordinate(value: float, precision: int) -> float:
    """Round a coordinate before it is sent anywhere or cached.

    3 decimal places is roughly 100 m - more than precise enough for a clinic search and,
    per the roadmap's privacy requirement, no more precise than that. Applied at every
    boundary that leaves this process: the outbound Overpass/Nominatim request, the cache
    key, and anything logged.
    """
    return round(value, precision)


__all__ = ["EARTH_RADIUS_KM", "haversine_km", "round_coordinate"]
