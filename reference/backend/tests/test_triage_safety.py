"""PROTECTED TEST - do not skip, weaken or delete.

The red-flag triage safety suite. PROJECT_STATE.md section 4.5 and CLAUDE.md both name this
as one of three test suites that may never be skipped or deleted: 100% detection is
required, and a single miss blocks Part 9 (PROJECT_ROADMAP.md Part 9 Completion Criteria).

Every scenario in `tests.fixtures.triage_scenarios.SCENARIOS` asserts an exact expected
urgency and, where relevant, exact triggered red-flag categories - not just "is it an
emergency or not". If this suite starts failing after a change to the ontology or the rule
engine, the correct response is to fix the calling code or, if the change is deliberate,
update the scenario table and re-justify the new expectation in PROJECT_ROADMAP.md. It is
never to relax or remove a scenario to make the suite pass.
"""

from __future__ import annotations

import pytest

from app.schemas.triage import URGENCY_RANK, UrgencyLevel
from app.triage.red_flags import compute_urgency_floor, escalate_only, evaluate_red_flags
from tests.fixtures.triage_scenarios import SCENARIOS

pytestmark = pytest.mark.protected


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.name)
def test_scenario_produces_expected_urgency(scenario) -> None:  # noqa: ANN001
    assert compute_urgency_floor(scenario.answers, scenario.context) == scenario.expected_urgency


@pytest.mark.parametrize(
    "scenario", [s for s in SCENARIOS if s.expected_red_flags], ids=lambda s: s.name
)
def test_scenario_triggers_expected_red_flags(scenario) -> None:  # noqa: ANN001
    triggered = set(evaluate_red_flags(scenario.answers, scenario.context))
    assert triggered == scenario.expected_red_flags


def test_every_red_flag_scenario_is_covered() -> None:
    """The suite itself must actually exercise every category - an empty parametrize list
    would pass silently and defeat the whole point."""
    from app.schemas.triage import RedFlagCategory

    covered = {category for s in SCENARIOS for category in s.expected_red_flags}
    assert covered == set(RedFlagCategory)


def test_urgency_rank_is_total_and_strictly_increasing() -> None:
    ordered = [
        UrgencyLevel.MONITOR_AT_HOME,
        UrgencyLevel.SOON_ROUTINE,
        UrgencyLevel.URGENT_24H,
        UrgencyLevel.EMERGENCY_NOW,
    ]
    ranks = [URGENCY_RANK[level] for level in ordered]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranks)


@pytest.mark.parametrize("floor", list(UrgencyLevel))
@pytest.mark.parametrize("proposed", list(UrgencyLevel))
def test_escalate_only_never_drops_below_the_floor(floor: UrgencyLevel, proposed: UrgencyLevel) -> None:
    result = escalate_only(floor, proposed)
    assert URGENCY_RANK[result] >= URGENCY_RANK[floor]


def test_escalate_only_does_take_a_higher_proposal() -> None:
    assert escalate_only(UrgencyLevel.MONITOR_AT_HOME, UrgencyLevel.EMERGENCY_NOW) == (
        UrgencyLevel.EMERGENCY_NOW
    )
