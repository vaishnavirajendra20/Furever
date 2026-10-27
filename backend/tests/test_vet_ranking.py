"""Tests for clinic ranking (PROJECT_ROADMAP.md Part 10, task 5)."""

from __future__ import annotations

from app.schemas.vet import Clinic
from app.vet.ranking import rank_clinics


def _clinic(**overrides) -> Clinic:  # noqa: ANN003
    defaults = dict(
        id="node/1",
        name="Test Clinic",
        address=None,
        lat=19.0,
        lon=72.0,
        distance_km=1.0,
        is_emergency=False,
        open_now=None,
        opening_hours_text=None,
        phone=None,
        website=None,
        directions_url="https://example.com",
    )
    defaults.update(overrides)
    return Clinic(**defaults)


def test_closer_clinic_ranks_first_when_emergency_is_not_a_factor() -> None:
    near = _clinic(id="node/1", distance_km=1.0)
    far = _clinic(id="node/2", distance_km=5.0)
    ranked = rank_clinics([far, near], emergency_first=False)
    assert [c.id for c in ranked] == ["node/1", "node/2"]


def test_emergency_clinics_rank_first_when_requested_even_if_farther() -> None:
    close_non_emergency = _clinic(id="node/1", distance_km=1.0, is_emergency=False)
    far_emergency = _clinic(id="node/2", distance_km=10.0, is_emergency=True)
    ranked = rank_clinics([close_non_emergency, far_emergency], emergency_first=True)
    assert [c.id for c in ranked] == ["node/2", "node/1"]


def test_emergency_flag_ignored_when_not_requested() -> None:
    close_non_emergency = _clinic(id="node/1", distance_km=1.0, is_emergency=False)
    far_emergency = _clinic(id="node/2", distance_km=10.0, is_emergency=True)
    ranked = rank_clinics([close_non_emergency, far_emergency], emergency_first=False)
    assert [c.id for c in ranked] == ["node/1", "node/2"]


def test_completeness_breaks_ties_at_equal_distance() -> None:
    bare = _clinic(id="node/1", distance_km=2.0)
    complete = _clinic(
        id="node/2", distance_km=2.0, address="123 Main St", phone="555", website="x.com"
    )
    ranked = rank_clinics([bare, complete], emergency_first=False)
    assert [c.id for c in ranked] == ["node/2", "node/1"]
