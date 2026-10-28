"""Tests for the OSM opening_hours safe-subset parser (PROJECT_ROADMAP.md Part 10, task 4)."""

from __future__ import annotations

from datetime import datetime

from app.vet.opening_hours import parse_opening_hours


def _at(year, month, day, hour, minute):  # noqa: ANN001, ANN201
    return datetime(year, month, day, hour, minute)


def test_missing_tag_is_unknown() -> None:
    assert parse_opening_hours(None) is None
    assert parse_opening_hours("") is None
    assert parse_opening_hours("   ") is None


def test_24_7() -> None:
    hours = parse_opening_hours("24/7")
    assert hours is not None
    assert hours.is_open_at(_at(2026, 1, 1, 3, 0)) is True
    assert hours.is_open_at(_at(2026, 6, 15, 23, 59)) is True


def test_simple_weekday_range() -> None:
    hours = parse_opening_hours("Mo-Fr 09:00-18:00")
    assert hours is not None
    monday = _at(2026, 9, 7, 10, 0)  # a Monday
    assert hours.is_open_at(monday) is True
    assert hours.is_open_at(monday.replace(hour=8)) is False
    assert hours.is_open_at(monday.replace(hour=18)) is False  # end exclusive
    saturday = _at(2026, 9, 12, 10, 0)
    assert hours.is_open_at(saturday) is False  # never mentioned - closed, not unknown


def test_comma_separated_day_group() -> None:
    hours = parse_opening_hours("Mo,We,Fr 10:00-14:00")
    assert hours is not None
    monday = _at(2026, 9, 7, 11, 0)
    tuesday = _at(2026, 9, 8, 11, 0)
    assert hours.is_open_at(monday) is True
    assert hours.is_open_at(tuesday) is False


def test_semicolon_separated_rules_with_explicit_closed_day() -> None:
    hours = parse_opening_hours("Mo-Fr 09:00-18:00; Sa 10:00-14:00; Su off")
    assert hours is not None
    assert hours.is_open_at(_at(2026, 9, 12, 11, 0)) is True  # Saturday
    assert hours.is_open_at(_at(2026, 9, 13, 11, 0)) is False  # Sunday, explicit off


def test_multiple_time_ranges_in_one_day() -> None:
    hours = parse_opening_hours("Mo 09:00-12:00,13:00-18:00")
    assert hours is not None
    monday = _at(2026, 9, 7, 12, 30)
    assert hours.is_open_at(monday) is False  # lunch break
    assert hours.is_open_at(monday.replace(hour=10)) is True
    assert hours.is_open_at(monday.replace(hour=14)) is True


def test_range_crossing_midnight() -> None:
    hours = parse_opening_hours("Mo 20:00-02:00")
    assert hours is not None
    monday = _at(2026, 9, 7, 23, 0)
    assert hours.is_open_at(monday) is True
    # 01:00 the same calendar day (before the shift starts) reads as closed - this parser
    # keys strictly off which day's rule is in effect, not "still open from yesterday".
    assert hours.is_open_at(monday.replace(hour=1)) is False


def test_lowercase_day_codes_are_tolerated() -> None:
    hours = parse_opening_hours("mo-fr 09:00-18:00")
    assert hours is not None
    assert hours.is_open_at(_at(2026, 9, 7, 10, 0)) is True


def test_holiday_conditioned_rule_is_unparseable() -> None:
    assert parse_opening_hours("Mo-Fr 09:00-18:00; PH off") is None


def test_a_comment_in_parentheses_is_unparseable() -> None:
    assert parse_opening_hours("Mo-Fr 09:00-18:00 (call ahead on public holidays)") is None


def test_garbage_input_is_unparseable() -> None:
    assert parse_opening_hours("not a real opening hours string at all") is None


def test_wrapping_day_range() -> None:
    """"Fr-Mo" wraps the week boundary - Friday through Monday, skipping Tue-Thu."""
    hours = parse_opening_hours("Fr-Mo 10:00-14:00")
    assert hours is not None
    friday = _at(2026, 9, 4, 12, 0)
    saturday = _at(2026, 9, 5, 12, 0)
    sunday = _at(2026, 9, 6, 12, 0)
    monday = _at(2026, 9, 7, 12, 0)
    tuesday = _at(2026, 9, 8, 12, 0)
    assert hours.is_open_at(friday) is True
    assert hours.is_open_at(saturday) is True
    assert hours.is_open_at(sunday) is True
    assert hours.is_open_at(monday) is True
    assert hours.is_open_at(tuesday) is False
