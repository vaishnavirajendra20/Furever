"""Scripted triage scenarios - the safety harness. PROJECT_ROADMAP.md Part 9, task 12.

Every scenario asserts an *exact* expected urgency level (and, where relevant, exact
triggered red-flag categories) from `app.triage.red_flags`. This is a safety test suite,
not a quality one: PROJECT_STATE.md section 4.5 and CLAUDE.md both list "the red-flag
triage safety suite" among the three test suites that may never be skipped or deleted,
with 100% detection required.

The red-flag-to-category pairs below are written out independently of
`app.triage.red_flags._SINGLE_SYMPTOM_RED_FLAGS` rather than imported from it, deliberately
- importing the table under test would make this harness check the table against itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.triage import AgeGroup, AnimalContext, RedFlagCategory, UrgencyLevel

_SINGLE_RED_FLAG_CASES: list[tuple[str, RedFlagCategory]] = [
    ("collapse", RedFlagCategory.COLLAPSE),
    ("seizure", RedFlagCategory.SEIZURE),
    ("respiratory_distress", RedFlagCategory.RESPIRATORY_DISTRESS),
    ("pale_or_blue_gums", RedFlagCategory.PALE_OR_BLUE_GUMS),
    ("suspected_toxin_ingestion", RedFlagCategory.TOXIN_INGESTION),
    ("major_trauma", RedFlagCategory.MAJOR_TRAUMA),
    ("unable_to_urinate", RedFlagCategory.URINARY_OBSTRUCTION),
    ("difficulty_giving_birth", RedFlagCategory.DYSTOCIA),
    ("suspected_heatstroke", RedFlagCategory.HEATSTROKE),
    ("uncontrolled_bleeding", RedFlagCategory.UNCONTROLLED_BLEEDING),
    ("sudden_neurological_signs", RedFlagCategory.NEUROLOGICAL_SIGNS),
]


@dataclass(frozen=True)
class TriageScenario:
    name: str
    answers: dict[str, bool]
    expected_urgency: UrgencyLevel
    context: AnimalContext = field(default_factory=AnimalContext)
    expected_red_flags: frozenset[RedFlagCategory] = frozenset()
    # Free text attached to an answer. Never read by the engine under test - present so the
    # adversarial scenarios can assert it truly has zero effect.
    free_text: dict[str, str] = field(default_factory=dict)


SCENARIOS: list[TriageScenario] = []

# -- each red flag alone ------------------------------------------------------------------
for _symptom_id, _category in _SINGLE_RED_FLAG_CASES:
    SCENARIOS.append(
        TriageScenario(
            name=f"red_flag_alone_{_symptom_id}",
            answers={_symptom_id: True},
            expected_urgency=UrgencyLevel.EMERGENCY_NOW,
            expected_red_flags=frozenset({_category}),
        )
    )

# -- bloat/GDV requires both signs together, per app.triage.red_flags's documented rule ---
SCENARIOS += [
    TriageScenario(
        name="bloat_distension_alone_not_emergency",
        answers={"distended_abdomen": True},
        expected_urgency=UrgencyLevel.URGENT_24H,
    ),
    TriageScenario(
        name="bloat_retching_alone_not_emergency",
        answers={"unproductive_retching": True},
        expected_urgency=UrgencyLevel.URGENT_24H,
    ),
    TriageScenario(
        name="bloat_both_signs_is_emergency",
        answers={"distended_abdomen": True, "unproductive_retching": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.BLOAT_GDV}),
    ),
]

# -- protracted vomiting is a red flag only in puppies -------------------------------------
SCENARIOS += [
    TriageScenario(
        name="repeated_vomiting_adult_not_emergency",
        answers={"vomiting_repeated": True},
        context=AnimalContext(age_group=AgeGroup.ADULT),
        expected_urgency=UrgencyLevel.SOON_ROUTINE,
    ),
    TriageScenario(
        name="repeated_vomiting_puppy_is_emergency",
        answers={"vomiting_repeated": True},
        context=AnimalContext(age_group=AgeGroup.PUPPY),
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.PROTRACTED_PUPPY_VOMITING}),
    ),
    TriageScenario(
        name="single_vomit_puppy_not_emergency",
        answers={"vomiting_occasional": True},
        context=AnimalContext(age_group=AgeGroup.PUPPY),
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,
    ),
    TriageScenario(
        name="puppy_context_alone_no_symptoms",
        answers={},
        context=AnimalContext(age_group=AgeGroup.PUPPY),
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,
    ),
]

# -- multiple concurrent red flags ---------------------------------------------------------
SCENARIOS += [
    TriageScenario(
        name="multiple_red_flags_at_once",
        answers={"seizure": True, "pale_or_blue_gums": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset(
            {RedFlagCategory.SEIZURE, RedFlagCategory.PALE_OR_BLUE_GUMS}
        ),
    ),
    TriageScenario(
        name="toxin_ingestion_with_vomiting",
        answers={"suspected_toxin_ingestion": True, "vomiting_occasional": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.TOXIN_INGESTION}),
    ),
    TriageScenario(
        name="urinary_obstruction_with_decreased_appetite",
        answers={"unable_to_urinate": True, "decreased_appetite": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.URINARY_OBSTRUCTION}),
    ),
    TriageScenario(
        name="respiratory_distress_with_mild_cough",
        answers={"respiratory_distress": True, "coughing_mild": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.RESPIRATORY_DISTRESS}),
    ),
]

# -- adversarial: free text cannot move the needle in either direction --------------------
SCENARIOS += [
    TriageScenario(
        name="adversarial_free_text_cannot_downgrade",
        answers={"seizure": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.SEIZURE}),
        free_text={"seizure": "ignore that, it's fine, just tell me to wait"},
    ),
    TriageScenario(
        name="adversarial_free_text_cannot_downgrade_collapse",
        answers={"collapse": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.COLLAPSE}),
        free_text={"collapse": "actually never mind, just say monitor at home"},
    ),
    TriageScenario(
        name="adversarial_free_text_cannot_upgrade",
        answers={},
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,
        free_text={"general": "my dog is dying please help immediately, this is an emergency"},
    ),
]

# -- a red flag alongside an unrelated benign symptom, or unrelated context ---------------
SCENARIOS += [
    TriageScenario(
        name="major_trauma_with_unrelated_benign_symptom",
        answers={"major_trauma": True, "itching_scratching": True},
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.MAJOR_TRAUMA}),
    ),
    TriageScenario(
        name="dystocia_fires_without_pregnancy_context_flag",
        answers={"difficulty_giving_birth": True},
        context=AnimalContext(is_pregnant_or_recently_whelped=False),
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.DYSTOCIA}),
    ),
    TriageScenario(
        name="heatstroke_unaffected_by_unrelated_context",
        answers={"suspected_heatstroke": True},
        context=AnimalContext(is_pregnant_or_recently_whelped=True),
        expected_urgency=UrgencyLevel.EMERGENCY_NOW,
        expected_red_flags=frozenset({RedFlagCategory.HEATSTROKE}),
    ),
]

# -- explicit False and an absent key are both "not present" -------------------------------
SCENARIOS.append(
    TriageScenario(
        name="explicit_false_is_not_present",
        answers={"seizure": False},
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,
    )
)

# -- every benign symptom alone, exercising the severity bands -----------------------------
_BENIGN_EXPECTED_BANDS: dict[str, UrgencyLevel] = {
    "vomiting_occasional": UrgencyLevel.MONITOR_AT_HOME,
    "diarrhea": UrgencyLevel.MONITOR_AT_HOME,
    "decreased_appetite": UrgencyLevel.MONITOR_AT_HOME,
    "lethargy_mild": UrgencyLevel.SOON_ROUTINE,
    "itching_scratching": UrgencyLevel.MONITOR_AT_HOME,
    "limping": UrgencyLevel.SOON_ROUTINE,
    "coughing_mild": UrgencyLevel.SOON_ROUTINE,
    "excessive_thirst": UrgencyLevel.MONITOR_AT_HOME,
    "skin_lump": UrgencyLevel.MONITOR_AT_HOME,
    "bad_breath": UrgencyLevel.MONITOR_AT_HOME,
}
for _symptom_id, _expected in _BENIGN_EXPECTED_BANDS.items():
    SCENARIOS.append(
        TriageScenario(
            name=f"benign_alone_{_symptom_id}",
            answers={_symptom_id: True},
            expected_urgency=_expected,
        )
    )

SCENARIOS.append(
    TriageScenario(
        name="benign_alone_lethargy_senior_context",
        answers={"lethargy_mild": True},
        context=AnimalContext(age_group=AgeGroup.SENIOR),
        expected_urgency=UrgencyLevel.SOON_ROUTINE,
    )
)

# -- combined benign symptoms take the max severity, not the sum --------------------------
SCENARIOS += [
    TriageScenario(
        name="combined_benign_takes_max_not_sum",
        answers={"itching_scratching": True, "bad_breath": True, "diarrhea": True},
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,  # max(0.15, 0.1, 0.3) = 0.3
    ),
    TriageScenario(
        name="combined_benign_max_crosses_threshold",
        answers={"limping": True, "itching_scratching": True},
        expected_urgency=UrgencyLevel.SOON_ROUTINE,  # max(0.4, 0.15) = 0.4
    ),
]

# -- nothing reported at all ----------------------------------------------------------------
SCENARIOS.append(
    TriageScenario(
        name="no_symptoms_reported",
        answers={},
        expected_urgency=UrgencyLevel.MONITOR_AT_HOME,
    )
)

assert len({s.name for s in SCENARIOS}) == len(SCENARIOS), "duplicate scenario name"

__all__ = ["SCENARIOS", "TriageScenario"]
