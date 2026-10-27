"""Tests for the deterministic conversation state machine (PROJECT_ROADMAP.md Part 9, tasks 4-7)."""

from __future__ import annotations

from app.schemas.triage import RedFlagCategory, UrgencyLevel
from app.triage.ontology import BENIGN_HISTORY_ORDER, RED_FLAG_SCREEN_ORDER
from app.triage.state_machine import TriageSession


def test_first_question_is_always_the_emergency_screen() -> None:
    session = TriageSession()
    question = session.pending_question()
    assert question is not None
    assert question.kind == "emergency_screen"
    assert set(question.symptom_ids) == set(RED_FLAG_SCREEN_ORDER)


def test_screen_with_no_red_flags_moves_to_history_taking() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    assert session.current_urgency() == UrgencyLevel.MONITOR_AT_HOME
    assert not session.is_complete()
    question = session.pending_question()
    assert question is not None
    assert question.kind == "single_symptom"
    assert question.symptom_ids[0] in BENIGN_HISTORY_ORDER


def test_screen_with_a_red_flag_ends_the_conversation_immediately() -> None:
    session = TriageSession()
    session.record_emergency_screen({"seizure"})
    assert session.current_urgency() == UrgencyLevel.EMERGENCY_NOW
    assert session.is_complete()
    assert session.pending_question() is None

    result = session.finish()
    assert result.urgency == UrgencyLevel.EMERGENCY_NOW
    assert RedFlagCategory.SEIZURE in result.triggered_red_flags


def test_unmarked_red_flags_are_recorded_as_false_not_unknown() -> None:
    session = TriageSession()
    session.record_emergency_screen({"seizure"})
    for symptom_id in RED_FLAG_SCREEN_ORDER:
        if symptom_id != "seizure":
            assert session.answers[symptom_id].present is False


def test_history_taking_stops_at_the_question_cap() -> None:
    cap = 4
    session = TriageSession(question_cap=cap)
    session.record_emergency_screen(set())

    asked = 0
    while (question := session.pending_question()) is not None:
        session.record_answer(question.symptom_ids[0], present=False)
        asked += 1
        assert asked <= cap  # guard against an infinite loop if is_complete() is ever wrong

    # The screen counts as one of the `cap` turns.
    assert asked == cap - 1
    assert session.is_complete()


def test_history_taking_covers_the_whole_ontology_when_cap_is_generous() -> None:
    session = TriageSession(question_cap=len(BENIGN_HISTORY_ORDER) + 1)
    session.record_emergency_screen(set())

    asked_ids = []
    while (question := session.pending_question()) is not None:
        asked_ids.append(question.symptom_ids[0])
        session.record_answer(question.symptom_ids[0], present=False)

    assert set(asked_ids) == set(BENIGN_HISTORY_ORDER)
    assert session.is_complete()


def test_skipped_answer_does_not_count_as_present() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("limping", present=None)
    assert session.current_urgency() == UrgencyLevel.MONITOR_AT_HOME


def test_finish_populates_canned_next_steps_and_monitoring() -> None:
    from app.schemas.triage import RECOMMENDED_NEXT_STEPS, WHAT_TO_MONITOR

    session = TriageSession()
    session.record_emergency_screen({"major_trauma"})
    result = session.finish()

    assert result.recommended_next_steps == RECOMMENDED_NEXT_STEPS[UrgencyLevel.EMERGENCY_NOW]
    assert result.what_to_monitor == WHAT_TO_MONITOR[UrgencyLevel.EMERGENCY_NOW]
    assert result.disclaimer


# -- free-text notes and extracted answers (task 5) ----------------------------------------


def test_notes_accumulate_across_answers_in_order() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("limping", present=False, free_text="started yesterday")
    session.record_answer("diarrhea", present=True, free_text="just once this morning")
    assert session.free_text_notes() == ["started yesterday", "just once this morning"]


def test_blank_free_text_is_not_recorded_as_a_note() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("limping", present=False, free_text="   ")
    session.record_answer("diarrhea", present=False, free_text=None)
    assert session.free_text_notes() == []


def test_add_extracted_answers_fills_a_gap() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.add_extracted_answers({"limping": True})
    assert session.answers["limping"].present is True
    assert "limping" not in session.remaining_history_ids()


def test_add_extracted_answers_can_add_a_red_flag_not_on_the_screen() -> None:
    """The screen already ran (all False), but a note mentioned one afterwards - this must
    still be able to raise urgency, exactly like a chip click would."""
    session = TriageSession()
    session.record_emergency_screen(set())
    assert session.current_urgency() == UrgencyLevel.MONITOR_AT_HOME

    session.add_extracted_answers({"seizure": True})
    assert session.current_urgency() == UrgencyLevel.EMERGENCY_NOW


def test_add_extracted_answers_never_downgrades_a_confirmed_positive() -> None:
    session = TriageSession()
    session.record_emergency_screen({"seizure"})
    session.add_extracted_answers({"seizure": False})
    assert session.answers["seizure"].present is True
    assert session.current_urgency() == UrgencyLevel.EMERGENCY_NOW


def test_add_extracted_answers_ignores_unknown_symptom_ids() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.add_extracted_answers({"not_a_real_symptom": True})
    assert "not_a_real_symptom" not in session.answers


# -- the open-ended turn offered before history-taking's fixed questions ---------------------


def test_open_text_is_not_offered_by_default() -> None:
    session = TriageSession()
    assert session.open_text_offered is False


def test_open_text_question_has_no_symptom_ids() -> None:
    session = TriageSession()
    question = session.open_text_question()
    assert question.kind == "open_text"
    assert question.symptom_ids == ()
    assert question.prompt


def test_mark_open_text_offered_is_recorded() -> None:
    session = TriageSession()
    session.mark_open_text_offered()
    assert session.open_text_offered is True


# -- the infectious/zoonotic-disease symptoms added 2026-09-10 -------------------------------


def test_bite_exposure_alone_floors_urgency_at_urgent_24h_not_emergency() -> None:
    """The judgement call documented in app.triage.ontology: a bite from a wild or
    unknown-vaccination animal is real rabies-exposure risk and must never be under-triaged
    to "monitor at home" - but it is deliberately not a red flag, so it should not force the
    full EMERGENCY_NOW/"go to the ER now" response on its own either."""
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("possible_bite_or_scratch_from_unknown_animal", present=True)
    assert session.current_urgency() == UrgencyLevel.URGENT_24H


def test_behavior_change_alone_does_not_reach_urgent_24h() -> None:
    """A behavior change alone is real evidence (feeds rabies/pain differentials in
    app.triage.conditions) but is not, by itself, as urgent as a confirmed bite exposure -
    its lower severity weight should keep it below the urgent_24h floor on its own."""
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("unusual_behavior_or_aggression", present=True)
    assert session.current_urgency() != UrgencyLevel.URGENT_24H
    assert session.current_urgency() != UrgencyLevel.EMERGENCY_NOW
