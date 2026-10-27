"""A safe-subset parser for OSM's `opening_hours` tag. PROJECT_ROADMAP.md Part 10, task 4.

The full OSM opening_hours specification
(https://wiki.openstreetmap.org/wiki/Key:opening_hours) covers public/school holidays,
sunrise/sunset times, week numbers, and free-form comments - genuinely needing a dedicated
grammar, and a half-correct implementation of that grammar is worse than an honest
"unknown". This parses the common real-world subset - weekday ranges, single days,
comma-separated day groups, semicolon-separated rule groups, `24/7`, and explicit
closed/off - and returns `None` for anything else, never a guess.

This is the same posture the roadmap already requires when the tag is absent entirely:
"treat absent tags as unknown, never as closed." Extended here to cover "present, but not
confidently parseable" too - a clause this module doesn't understand (holidays, a comment in
parentheses, a typo) must not silently produce a wrong open/closed answer.

Within a *successfully parsed* schedule, a day that is never mentioned in any rule is
genuinely closed that day - that is the specification's actual semantics (a whitelist of
open times), not this module inventing a default.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

_DAY_CODES = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
_DAY_INDEX = {code: i for i, code in enumerate(_DAY_CODES)}

_TIME_RANGE = re.compile(r"^(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})$")

# A holiday-conditioned rule needs a holiday calendar this project doesn't have. Refusing
# outright is safer than silently ignoring a clause that changes what the rest means.
_HOLIDAY_MARKER = re.compile(r"\b(PH|SH)\b")


@dataclass(frozen=True)
class TimeRange:
    start_minutes: int
    end_minutes: int  # may exceed 1440 for a range that crosses midnight


@dataclass(frozen=True)
class DaySchedule:
    day_index: int  # 0=Mo .. 6=Su
    ranges: tuple[TimeRange, ...]  # explicitly empty means closed that day


@dataclass(frozen=True)
class OpeningHours:
    always_open: bool = False
    schedule: tuple[DaySchedule, ...] = ()

    def is_open_at(self, moment: datetime) -> bool:
        """Whether this schedule says open at `moment`. Only meaningful on a value this
        module actually returned - a `None` from `parse_opening_hours` means "unknown" and
        must be handled by the caller, never passed here."""
        if self.always_open:
            return True
        weekday = moment.weekday()
        minutes = moment.hour * 60 + moment.minute
        for day in self.schedule:
            if day.day_index != weekday:
                continue
            return any(r.start_minutes <= minutes < r.end_minutes for r in day.ranges)
        return False  # this day was never mentioned - closed, per the spec's own semantics


def parse_opening_hours(raw: str | None) -> OpeningHours | None:
    """Best-effort parse of an OSM `opening_hours` value.

    Returns `None` when the value can't be confidently parsed - callers must treat that as
    unknown, never as closed.
    """
    if not raw or not raw.strip():
        return None
    text = raw.strip()

    if text == "24/7":
        return OpeningHours(always_open=True)
    if _HOLIDAY_MARKER.search(text):
        return None

    schedule: dict[int, list[TimeRange]] = {}
    try:
        for rule in text.split(";"):
            rule = rule.strip()
            if not rule:
                continue
            if rule.lower() in {"closed", "off"}:
                continue  # a bare closed/off rule with no day spec applies to nothing yet
            parts = rule.split()
            if len(parts) != 2:
                return None  # a comment, a holiday clause, or anything else out of scope

            day_spec, time_spec = parts
            if time_spec.lower() in {"closed", "off"}:
                ranges: list[TimeRange] = []
            else:
                parsed = [_parse_time_range(t) for t in time_spec.split(",")]
                if any(r is None for r in parsed):
                    return None
                ranges = [r for r in parsed if r is not None]

            for day_index in _parse_day_spec(day_spec):
                schedule[day_index] = list(ranges)
    except (ValueError, KeyError):
        return None

    if not schedule:
        return None
    return OpeningHours(
        schedule=tuple(
            DaySchedule(day_index=day, ranges=tuple(ranges))
            for day, ranges in sorted(schedule.items())
        )
    )


def _parse_day_spec(spec: str) -> list[int]:
    days: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start_code, end_code = part.split("-")
            start_i = _DAY_INDEX[start_code.strip().capitalize()]
            end_i = _DAY_INDEX[end_code.strip().capitalize()]
            if start_i <= end_i:
                days.extend(range(start_i, end_i + 1))
            else:  # a range that wraps the week, e.g. "Fr-Mo"
                days.extend([*range(start_i, 7), *range(0, end_i + 1)])
        else:
            days.append(_DAY_INDEX[part.capitalize()])
    return days


def _parse_time_range(text: str) -> TimeRange | None:
    match = _TIME_RANGE.match(text.strip())
    if not match:
        return None
    h1, m1, h2, m2 = (int(g) for g in match.groups())
    if not (0 <= h1 <= 24 and 0 <= m1 < 60 and 0 <= h2 <= 48 and 0 <= m2 < 60):
        return None
    start = h1 * 60 + m1
    end = h2 * 60 + m2
    if end <= start:
        end += 24 * 60  # crosses midnight
    return TimeRange(start_minutes=start, end_minutes=end)


__all__ = ["DaySchedule", "OpeningHours", "TimeRange", "parse_opening_hours"]
