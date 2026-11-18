"""Sanity checks on the symptom ontology itself, not on the rules built over it."""

from __future__ import annotations

import pytest

from app.triage.ontology import (
    BENIGN_HISTORY_ORDER,
    ONTOLOGY,
    RED_FLAG_SCREEN_ORDER,
    get_symptom,
)


def test_ontology_is_not_empty() -> None:
    assert len(ONTOLOGY) > 0


def test_every_symptom_id_matches_its_key() -> None:
    for symptom_id, symptom in ONTOLOGY.items():
        assert symptom.id == symptom_id


def test_red_flag_screen_order_matches_flagged_symptoms() -> None:
    flagged = {s.id for s in ONTOLOGY.values() if s.is_red_flag}
    assert set(RED_FLAG_SCREEN_ORDER) == flagged
    assert len(RED_FLAG_SCREEN_ORDER) == len(set(RED_FLAG_SCREEN_ORDER)), "no duplicates"


def test_vomiting_repeated_is_not_an_unconditional_red_flag() -> None:
    """It only becomes one combined with puppy age - see app.triage.red_flags."""
    assert "vomiting_repeated" in ONTOLOGY
    assert not ONTOLOGY["vomiting_repeated"].is_red_flag
    assert "vomiting_repeated" not in RED_FLAG_SCREEN_ORDER


def test_benign_history_order_excludes_red_flags() -> None:
    assert set(BENIGN_HISTORY_ORDER).isdisjoint(set(RED_FLAG_SCREEN_ORDER))


def test_get_symptom_returns_known_symptom() -> None:
    symptom = get_symptom("seizure")
    assert symptom.id == "seizure"


def test_get_symptom_raises_on_unknown_id() -> None:
    with pytest.raises(KeyError):
        get_symptom("not_a_real_symptom")


# -- the infectious/zoonotic-disease symptoms added 2026-09-10 -------------------------------


def test_bite_exposure_symptom_is_benign_tier_not_a_red_flag() -> None:
    """A deliberate judgement call, not an oversight - see the module docstring above
    ontology.py's `_BENIGN` list and PROJECT_STATE.md section 3.7: a bite from a wild or
    unknown-vaccination animal is real rabies-exposure risk, but forcing EMERGENCY_NOW would
    have meant growing the protected red-flag engine for an unreviewed judgement call.
    Severity weighting (tested in test_triage_state_machine.py) carries the urgency instead."""
    symptom = get_symptom("possible_bite_or_scratch_from_unknown_animal")
    assert symptom.is_red_flag is False
    assert symptom.id not in RED_FLAG_SCREEN_ORDER
    assert symptom.id in BENIGN_HISTORY_ORDER


# -- the illness-coverage expansion added 2026-09-16 --------------------------------------


_NEW_2026_09_16_SYMPTOM_IDS = (
    "eye_discharge_redness_or_squinting",
    "nasal_discharge_or_sneezing",
    "increased_urination_frequency",
    "blood_in_urine",
    "straining_or_infrequent_bowel_movements",
    "scooting_or_licking_rear_end",
    "regurgitation_or_difficulty_eating",
    "hair_loss_or_flaky_skin",
    "stiffness_after_rest_or_reluctance_to_move",
    "swollen_or_painful_joint",
    "unexplained_weight_loss",
    "unexplained_weight_gain",
    "reproductive_discharge_or_swelling",
)


def test_new_illness_coverage_symptoms_are_all_benign_tier() -> None:
    """The project owner explicitly confirmed this pass may expand coverage but must never
    introduce a new red flag - that stays a judgement call needing veterinary review nobody
    here can provide, the same boundary test_bite_exposure_symptom_is_benign_tier_not_a_red_flag
    already encodes for the 2026-09-10 pass. Every symptom this pass added must land in the
    benign tier, with no exceptions."""
    for symptom_id in _NEW_2026_09_16_SYMPTOM_IDS:
        symptom = get_symptom(symptom_id)
        assert symptom.is_red_flag is False, symptom_id
        assert symptom.id not in RED_FLAG_SCREEN_ORDER, symptom_id
        assert symptom.id in BENIGN_HISTORY_ORDER, symptom_id
