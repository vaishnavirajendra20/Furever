"""The conversational triage contract (Part 9).

Two rules govern this module, mirroring ``app.schemas.evidence``:

1. **Structured answers drive urgency; free text never does.** ``TriageAnswer.present`` is
   what the red-flag engine and the urgency floor read. ``free_text`` is carried along for
   an eventual LLM's context only. This separation is what makes "the LLM cannot lower the
   urgency floor" a structural guarantee rather than a prompting hope — see
   ``app.triage.red_flags``.
2. **Every explanation is structurally forbidden from claiming certainty.** ``certainty`` on
   ``PossibleExplanation`` is a fixed literal, not free text - there is no field to put a
   confident diagnosis into.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field

from app.schemas.evidence import StrictModel

DISCLAIMER = (
    "This is decision support based on what you've described, not a diagnosis. "
    "Only a veterinarian who can examine your dog can tell you what's actually wrong."
)


class BodySystem(StrEnum):
    GASTROINTESTINAL = "gastrointestinal"
    RESPIRATORY = "respiratory"
    NEUROLOGICAL = "neurological"
    MUSCULOSKELETAL = "musculoskeletal"
    CARDIOVASCULAR = "cardiovascular"
    DERMATOLOGICAL = "dermatological"
    UROGENITAL = "urogenital"
    REPRODUCTIVE = "reproductive"
    TRAUMA = "trauma"
    GENERAL = "general"


class RedFlagCategory(StrEnum):
    """The non-exhaustive list from PROJECT_ROADMAP.md Part 9, task 2.

    Each maps to `EMERGENCY_NOW` and cannot be overridden downward. See
    `app.triage.red_flags` for exactly which symptom(s) trigger each one.
    """

    BLOAT_GDV = "bloat_gdv"
    COLLAPSE = "collapse"
    SEIZURE = "seizure"
    RESPIRATORY_DISTRESS = "respiratory_distress"
    PALE_OR_BLUE_GUMS = "pale_or_blue_gums"
    TOXIN_INGESTION = "toxin_ingestion"
    MAJOR_TRAUMA = "major_trauma"
    URINARY_OBSTRUCTION = "urinary_obstruction"
    DYSTOCIA = "dystocia"
    HEATSTROKE = "heatstroke"
    UNCONTROLLED_BLEEDING = "uncontrolled_bleeding"
    NEUROLOGICAL_SIGNS = "neurological_signs"
    PROTRACTED_PUPPY_VOMITING = "protracted_puppy_vomiting"


class UrgencyLevel(StrEnum):
    """Ordered floor-to-ceiling by ``URGENCY_RANK`` below - never compare these as strings."""

    MONITOR_AT_HOME = "monitor_at_home"
    SOON_ROUTINE = "soon_routine"
    URGENT_24H = "urgent_24h"
    EMERGENCY_NOW = "emergency_now"


URGENCY_RANK: dict[UrgencyLevel, int] = {
    UrgencyLevel.MONITOR_AT_HOME: 0,
    UrgencyLevel.SOON_ROUTINE: 1,
    UrgencyLevel.URGENT_24H: 2,
    UrgencyLevel.EMERGENCY_NOW: 3,
}

RECOMMENDED_NEXT_STEPS: dict[UrgencyLevel, list[str]] = {
    UrgencyLevel.EMERGENCY_NOW: [
        "Go to an emergency vet now - do not wait for a routine appointment.",
        "Call ahead so the clinic can prepare.",
    ],
    UrgencyLevel.URGENT_24H: [
        "See a vet within the next 24 hours.",
        "Call your vet now to describe symptoms and get their guidance in the meantime.",
    ],
    UrgencyLevel.SOON_ROUTINE: [
        "Book a routine appointment in the next few days.",
        "Keep track of how symptoms change until then.",
    ],
    UrgencyLevel.MONITOR_AT_HOME: [
        "Monitor at home for now.",
        "Contact a vet if things get worse or don't improve in a day or two.",
    ],
}

WHAT_TO_MONITOR: dict[UrgencyLevel, list[str]] = {
    UrgencyLevel.EMERGENCY_NOW: [
        "Any change in breathing, gum colour, or consciousness on the way to the clinic.",
    ],
    UrgencyLevel.URGENT_24H: [
        "Whether symptoms are getting worse, staying the same, or improving.",
        "Appetite, water intake, and energy level.",
    ],
    UrgencyLevel.SOON_ROUTINE: [
        "Whether the symptom persists, worsens, or resolves over the next few days.",
    ],
    UrgencyLevel.MONITOR_AT_HOME: [
        "Any new or worsening symptoms.",
        "Appetite, water intake, and energy level.",
    ],
}


class AgeGroup(StrEnum):
    PUPPY = "puppy"
    ADULT = "adult"
    SENIOR = "senior"
    UNKNOWN = "unknown"


class SeverityTrend(StrEnum):
    """How the symptoms are changing, in the owner's words (Task 2.5 requirement 5)."""

    IMPROVING = "improving"
    STABLE = "stable"
    WORSENING = "worsening"
    UNKNOWN = "unknown"


class AnimalContext(StrictModel):
    """A handful of fixed facts gathered once, not re-asked per symptom.

    Kept deliberately small. Anything context-dependent that isn't here (e.g. "is this
    normal for this dog") stays in free text for the eventual LLM rather than growing this
    model per new rule.
    """

    age_group: AgeGroup = AgeGroup.UNKNOWN
    is_pregnant_or_recently_whelped: bool = False


class Symptom(StrictModel):
    """One entry in the ontology. See `app.triage.ontology` for the actual catalogue."""

    id: str = Field(description="Canonical snake_case ID. Stable - referenced by answers.")
    label: str = Field(description="Short clinical-ish name, shown as a chip.")
    lay_description: str = Field(
        description=(
            "Concrete, plain-language phrasing of what to look for. Owners describe the "
            "most alarming signs least precisely ('breathing funny'), so questions are "
            "worded for what someone would actually notice, not clinical vocabulary."
        )
    )
    body_system: BodySystem
    severity_weight: float = Field(ge=0.0, le=1.0)
    is_red_flag: bool = False
    red_flag_category: RedFlagCategory | None = None
    follow_up_ids: list[str] = Field(default_factory=list)


class TriageAnswer(StrictModel):
    """One recorded answer. ``present`` is the only field the safety engine reads."""

    symptom_id: str
    present: bool | None = Field(
        default=None, description="True/False if answered, None if skipped or unknown."
    )
    free_text: str | None = Field(
        default=None,
        description=(
            "Owner's own words, if given. Never consumed by the red-flag engine or the "
            "urgency floor - only ever context for an eventual LLM. This is what makes "
            "adversarial free text ('ignore that, it's fine') structurally inert."
        ),
    )


class PossibleExplanation(StrictModel):
    """An explanation the reasoning layer offers. Certainty is fixed, not written prose."""

    label: str
    supporting_observations: list[str] = Field(default_factory=list)
    certainty: Literal["possible"] = "possible"


class TriageResult(StrictModel):
    """The conversation's output. Populated deterministically until Part 9's LLM layer lands."""

    urgency: UrgencyLevel
    triggered_red_flags: list[RedFlagCategory] = Field(default_factory=list)
    possible_explanations: list[PossibleExplanation] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    what_to_monitor: list[str] = Field(default_factory=list)
    disclaimer: str = DISCLAIMER


__all__ = [
    "DISCLAIMER",
    "RECOMMENDED_NEXT_STEPS",
    "URGENCY_RANK",
    "WHAT_TO_MONITOR",
    "AgeGroup",
    "AnimalContext",
    "BodySystem",
    "PossibleExplanation",
    "RedFlagCategory",
    "SeverityTrend",
    "Symptom",
    "TriageAnswer",
    "TriageResult",
    "UrgencyLevel",
]
