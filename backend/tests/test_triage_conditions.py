"""Tests for the curated veterinary knowledge base (PROJECT_ROADMAP.md Part 9, task 7)."""

from __future__ import annotations

from app.triage.conditions import CONDITIONS, matching_conditions
from app.triage.ontology import ONTOLOGY


def test_every_associated_symptom_id_is_a_real_ontology_entry() -> None:
    """Catches drift the same way Part 7's breed-vocabulary test is meant to - a condition
    referencing a symptom id that no longer exists (or never did) would otherwise fail
    silently: matching_conditions would just never surface it."""
    for condition in CONDITIONS:
        for symptom_id in condition.associated_symptom_ids:
            assert symptom_id in ONTOLOGY, f"{condition.id} references unknown symptom {symptom_id!r}"


def test_condition_ids_are_unique() -> None:
    ids = [c.id for c in CONDITIONS]
    assert len(ids) == len(set(ids))


def test_every_condition_has_at_least_one_associated_symptom() -> None:
    for condition in CONDITIONS:
        assert len(condition.associated_symptom_ids) > 0, condition.id


def test_every_ontology_symptom_is_covered_by_at_least_one_condition() -> None:
    """Not a hard requirement of the schema, but the whole point of this knowledge base is
    coverage - a symptom with zero matching conditions would silently degrade to the old
    "no grounding" behaviour for that symptom alone."""
    covered = {sid for c in CONDITIONS for sid in c.associated_symptom_ids}
    uncovered = set(ONTOLOGY.keys()) - covered
    assert not uncovered, f"no condition references: {sorted(uncovered)}"


def test_matching_conditions_returns_empty_for_no_symptoms() -> None:
    assert matching_conditions(set()) == []


def test_matching_conditions_returns_empty_for_unknown_symptom_id() -> None:
    assert matching_conditions({"not_a_real_symptom"}) == []


def test_matching_conditions_finds_a_direct_match() -> None:
    results = matching_conditions({"suspected_heatstroke"})
    assert any(c.id == "heatstroke" for c in results)


def test_matching_conditions_ranks_by_overlap_count() -> None:
    """gastric_dilatation_volvulus matches both symptoms of a bloat presentation - it
    should outrank a condition matching only one of them."""
    results = matching_conditions({"distended_abdomen", "unproductive_retching"})
    assert results[0].id == "gastric_dilatation_volvulus"


def test_matching_conditions_respects_the_limit() -> None:
    # itching_scratching alone matches 4 conditions in the current knowledge base.
    results = matching_conditions({"itching_scratching"}, limit=2)
    assert len(results) <= 2


def test_a_rare_symptom_outranks_a_common_one_even_at_equal_raw_overlap() -> None:
    """The bug this scoring exists to fix: under plain overlap counting, a condition
    matching one rare, distinctive symptom (bad_breath - only dental_disease references it)
    tied dead even with any condition matching one common, widely-shared symptom
    (itching_scratching - referenced by 7+ conditions in this knowledge base), and the tie
    broke on nothing more meaningful than declaration order. Weighting by specificity means
    the rare match should now win outright, not by luck of ordering."""
    results = matching_conditions({"bad_breath", "itching_scratching"}, limit=1)
    assert results[0].id == "dental_disease"


def test_seizure_matches_multiple_real_conditions_not_a_generic_one() -> None:
    """The live finding this whole feature was built to fix: a seizure used to get
    generic LLM guesses like "hormonal fluctuation" - it should now surface real,
    named neurological conditions."""
    results = matching_conditions({"seizure"})
    result_ids = {c.id for c in results}
    assert "idiopathic_epilepsy" in result_ids
    assert result_ids.isdisjoint({"hormonal_fluctuation"})


# -- infectious/zoonotic disease, added 2026-09-10 --------------------------------------------


def test_rabies_is_findable_from_a_bite_exposure() -> None:
    """The gap the project owner actually noticed: before this pass, nothing in the
    ontology named a bite exposure or a behavior change, so rabies could never surface no
    matter what was reported - a knowledge-base entry alone couldn't have fixed that."""
    results = matching_conditions({"possible_bite_or_scratch_from_unknown_animal"})
    assert any(c.id == "rabies" for c in results)


def test_rabies_ranks_first_when_bite_exposure_and_behavior_change_are_both_reported() -> None:
    results = matching_conditions(
        {"possible_bite_or_scratch_from_unknown_animal", "unusual_behavior_or_aggression"}
    )
    assert results[0].id == "rabies"


def test_bloody_vomit_or_stool_surfaces_parvovirus_not_just_generic_gi_conditions() -> None:
    """Before this pass, a puppy with the classic parvo presentation (repeated vomiting,
    bloody diarrhea, no appetite) could only ever match generic gastroenteritis-family
    conditions, because nothing distinguished "blood" from ordinary diarrhea."""
    results = matching_conditions(
        {"bloody_stool_or_vomit", "vomiting_repeated", "diarrhea", "decreased_appetite"}
    )
    result_ids = {c.id for c in results}
    assert "canine_parvovirus" in result_ids


# -- the illness-coverage expansion added 2026-09-16 -------------------------------------------


def test_eye_symptom_surfaces_real_eye_conditions() -> None:
    """The gap this pass fixed: before it, nothing in the ontology or this knowledge base
    named an eye symptom at all, so no eye condition - however common - could ever surface,
    no matter what was reported. Mirrors test_rabies_is_findable_from_a_bite_exposure's shape
    for the 2026-09-10 pass; same class of gap, same class of fix."""
    results = matching_conditions({"eye_discharge_redness_or_squinting"})
    result_ids = {c.id for c in results}
    assert result_ids & {"conjunctivitis", "corneal_ulcer_or_scratch", "cataracts", "glaucoma", "dry_eye_keratoconjunctivitis_sicca"}


def test_blood_in_urine_surfaces_urinary_conditions_not_the_unrelated_toxin_entry() -> None:
    """grape_raisin_toxicity is tagged UROGENITAL (it causes kidney failure) but doesn't
    reference blood_in_urine at all - a query about visible blood in the urine should surface
    the conditions that actually explain that specific sign, not just anything sharing the
    body-system category."""
    results = matching_conditions({"blood_in_urine"})
    result_ids = {c.id for c in results}
    assert "urinary_tract_infection" in result_ids
    assert "bladder_stones_urolithiasis" in result_ids
    assert "grape_raisin_toxicity" not in result_ids


def test_regurgitation_is_distinguished_from_ordinary_vomiting() -> None:
    """Regurgitation and vomiting are mechanistically different and matter to distinguish
    (megaesophagus is managed very differently from gastroenteritis) - this is exactly why
    `regurgitation_or_difficulty_eating` is its own symptom rather than folded into the
    existing vomiting symptoms. A report of regurgitation alone should surface the
    esophageal-disease entry, not the generic vomiting-keyed GI conditions."""
    results = matching_conditions({"regurgitation_or_difficulty_eating"})
    result_ids = {c.id for c in results}
    assert "megaesophagus_or_esophageal_disease" in result_ids
    assert "gastroenteritis" not in result_ids


def test_canine_cognitive_dysfunction_was_not_added() -> None:
    """Documents a deliberate omission so it can't be silently reversed: CCD was already
    considered and rejected on 2026-09-10 (see PROJECT_STATE.md) because forcing it onto an
    ontology symptom framed around noticeable/sudden behavior change would misrepresent CCD's
    typically gradual, senior-onset presentation. That reasoning didn't change in this pass
    either, so it's still absent - on purpose, not by oversight."""
    assert not any(c.id == "canine_cognitive_dysfunction" for c in CONDITIONS)


def test_swollen_joint_distinguishes_polyarthritis_from_plain_limping() -> None:
    """A swollen, painful joint plus stiffness is a meaningfully different presentation from
    ordinary limping (which matches strains/dysplasia/cruciate injury just fine already) -
    it should surface the inflammatory/infectious joint conditions specifically."""
    results = matching_conditions({"swollen_or_painful_joint", "stiffness_after_rest_or_reluctance_to_move", "lethargy_mild"})
    result_ids = {c.id for c in results}
    assert "immune_mediated_polyarthritis" in result_ids
