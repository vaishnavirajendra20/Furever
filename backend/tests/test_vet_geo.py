"""Tests for distance and coordinate-rounding helpers (PROJECT_ROADMAP.md Part 10)."""

from __future__ import annotations

from app.vet.geo import haversine_km, round_coordinate


def test_haversine_zero_distance() -> None:
    assert haversine_km(19.076, 72.8777, 19.076, 72.8777) == 0.0


def test_haversine_known_distance() -> None:
    # Mumbai (CST) to Pune (Shivajinagar), roughly 120 km apart as the crow flies.
    distance = haversine_km(18.9398, 72.8355, 18.5308, 73.8474)
    assert 110 < distance < 130


def test_round_coordinate_precision() -> None:
    assert round_coordinate(19.076123456, 3) == 19.076
    assert round_coordinate(-72.987654, 2) == -72.99
