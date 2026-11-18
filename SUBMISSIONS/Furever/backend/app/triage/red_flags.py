"""The deterministic safety floor. PROJECT_ROADMAP.md Part 9, tasks 2-3.

This module is what makes "the LLM cannot decide triage urgency unilaterally"
(CLAUDE.md, "Never do these") a structural fact rather than a prompting hope:

* ``evaluate_red_flags`` reads only *structured* ``present`` booleans - never free text -
  so nothing a user (or an adversarial prompt hiding in their answer) writes in prose can
  change which red flags fire. See ``TriageAnswer.free_text`` in ``app.schemas.triage``.
* ``escalate_only`` is the one function anything upstream (today: nothing; eventually: the
  Part 9 LLM layer) is allowed to combine its own opinion with. It can only return a level
  at or above the floor it is given - there is no code path to a lower one.

Two rules are gated on a *combination* of signs rather than firing on either alone. Both are
judgement calls made without a veterinarian's review, exactly the review the roadmap
recommends before any public exposure (Part 9, Potential Problems):

* **Bloat/GDV** requires distension *and* unproductive retching together. The roadmap
  describes the red flag this way ("distended abdomen with unproductive retching"), and
  each sign alone is common and far less specific - a full stomach after a big meal, or
  ordinary vomiting - so treating either alone as an emergency would trigger constantly and
  erode trust in the signal (the "over-triage fatigue" problem the roadmap also names).
* **Protracted vomiting** is only a red flag in puppies (task 2's "protracted vomiting in a
  puppy"), who dehydrate and decompensate far faster than adult dogs from the same fluid
  loss. The same symptom in an adult still raises the urgency floor via severity weighting,
  just not to ``EMERGENCY_NOW``.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.schemas.triage import (
    URGENCY_RANK,
    AgeGroup,
    AnimalContext,
    RedFlagCategory,
    UrgencyLevel,
)
from app.triage.ontology import ONTOLOGY

# Every other red flag fires on a single symptom's presence. Kept as one explicit table -
# not derived from `Symptom.is_red_flag` - so the actual triggering condition for each
# category is readable in one place rather than split across the ontology and this module.
_SINGLE_SYMPTOM_RED_FLAGS: dict[str, RedFlagCategory] = {
    "collapse": RedFlagCategory.COLLAPSE,
    "seizure": RedFlagCategory.SEIZURE,
    "respiratory_distress": RedFlagCategory.RESPIRATORY_DISTRESS,
    "pale_or_blue_gums": RedFlagCategory.PALE_OR_BLUE_GUMS,
    "suspected_toxin_ingestion": RedFlagCategory.TOXIN_INGESTION,
    "major_trauma": RedFlagCategory.MAJOR_TRAUMA,
    "unable_to_urinate": RedFlagCategory.URINARY_OBSTRUCTION,
    "difficulty_giving_birth": RedFlagCategory.DYSTOCIA,
    "suspected_heatstroke": RedFlagCategory.HEATSTROKE,
    "uncontrolled_bleeding": RedFlagCategory.UNCONTROLLED_BLEEDING,
    "sudden_neurological_signs": RedFlagCategory.NEUROLOGICAL_SIGNS,
}

# Severity-weight bands for the non-emergency floor. Deliberately coarse: this is the
# canned fallback the system falls back to when nothing smarter is available (in this part,
# always; from the LLM layer onward, only if it misbehaves) - see Part 8 task 6's guardrail
# philosophy, applied here to urgency instead of verdicts.
_URGENT_24H_THRESHOLD = 0.7
_SOON_ROUTINE_THRESHOLD = 0.35


def evaluate_red_flags(
    answers: Mapping[str, bool | None], context: AnimalContext | None = None
) -> list[RedFlagCategory]:
    """Which red flags are triggered by these structured answers. Never reads free text."""
    context = context or AnimalContext()
    present = {symptom_id for symptom_id, value in answers.items() if value is True}
    triggered: list[RedFlagCategory] = []

    if "distended_abdomen" in present and "unproductive_retching" in present:
        triggered.append(RedFlagCategory.BLOAT_GDV)

    for symptom_id, category in _SINGLE_SYMPTOM_RED_FLAGS.items():
        if symptom_id in present:
            triggered.append(category)

    if "vomiting_repeated" in present and context.age_group == AgeGroup.PUPPY:
        triggered.append(RedFlagCategory.PROTRACTED_PUPPY_VOMITING)

    return triggered


def compute_urgency_floor(
    answers: Mapping[str, bool | None], context: AnimalContext | None = None
) -> UrgencyLevel:
    """The urgency level these answers demand on their own, before any LLM opinion.

    Any red flag forces ``EMERGENCY_NOW``. Otherwise the floor comes from the highest
    severity weight among symptoms marked present - deliberately simple, since this is the
    fallback path, not the final word (Part 9 task 7's LLM assessment is the final word,
    constrained by ``escalate_only`` to never go below what this function returns).
    """
    if evaluate_red_flags(answers, context):
        return UrgencyLevel.EMERGENCY_NOW

    present_weights = [
        ONTOLOGY[symptom_id].severity_weight
        for symptom_id, value in answers.items()
        if value is True and symptom_id in ONTOLOGY
    ]
    max_severity = max(present_weights, default=0.0)

    if max_severity >= _URGENT_24H_THRESHOLD:
        return UrgencyLevel.URGENT_24H
    if max_severity >= _SOON_ROUTINE_THRESHOLD:
        return UrgencyLevel.SOON_ROUTINE
    return UrgencyLevel.MONITOR_AT_HOME


def escalate_only(floor: UrgencyLevel, proposed: UrgencyLevel) -> UrgencyLevel:
    """The one legal way to combine a deterministic floor with anyone else's opinion.

    Returns whichever of the two is more urgent. There is no argument order or flag that
    produces a result below ``floor`` - that is the entire point of this function existing
    as the sole crossing point, rather than letting callers compare ``UrgencyLevel`` values
    themselves.
    """
    return floor if URGENCY_RANK[floor] >= URGENCY_RANK[proposed] else proposed


__all__ = ["compute_urgency_floor", "escalate_only", "evaluate_red_flags"]
