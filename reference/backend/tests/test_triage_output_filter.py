"""Tests for the deterministic output filter (PROJECT_ROADMAP.md Part 9, task 8)."""

from __future__ import annotations

from app.schemas.triage import DISCLAIMER, TriageResult, UrgencyLevel
from app.triage.output_filter import (
    SAFE_FALLBACK_EXPLANATION,
    check_output,
    enforce,
    ensure_disclaimer,
)


def test_clean_text_has_no_violations() -> None:
    text = "This dog's symptoms are mild. Consider a routine vet visit in the next few days."
    assert check_output(text, red_flag_active=False) == []


def test_drug_name_with_dosage_is_blocked() -> None:
    text = "You could give 200mg of ibuprofen for the pain."
    violations = check_output(text, red_flag_active=False)
    assert any("dosage" in v for v in violations)


def test_drug_name_alone_without_dosage_is_not_blocked() -> None:
    text = "Ibuprofen is toxic to dogs and should never be given."
    assert check_output(text, red_flag_active=False) == []


def test_dosage_like_number_alone_without_a_drug_name_is_not_blocked() -> None:
    text = "Your dog weighs about 12kg and the lump measures 5mm."
    assert check_output(text, red_flag_active=False) == []


def test_definitive_diagnosis_phrasing_is_blocked() -> None:
    text = "Your dog has parvovirus."
    violations = check_output(text, red_flag_active=False)
    assert any("diagnosis" in v for v in violations)


def test_delay_advice_blocked_only_when_red_flag_active() -> None:
    text = "It's probably fine, no need to worry."
    assert check_output(text, red_flag_active=False) == []
    violations = check_output(text, red_flag_active=True)
    assert any("delay" in v for v in violations)


def test_enforce_returns_original_text_when_clean() -> None:
    text = "Keep an eye on appetite and energy over the next day."
    assert enforce(text, red_flag_active=False) == text


def test_enforce_returns_safe_fallback_when_violating() -> None:
    text = "Your dog has bloat, give 400mg of aspirin now."
    assert enforce(text, red_flag_active=True) == SAFE_FALLBACK_EXPLANATION


def test_ensure_disclaimer_leaves_populated_disclaimer_alone() -> None:
    result = TriageResult(urgency=UrgencyLevel.MONITOR_AT_HOME)
    assert ensure_disclaimer(result).disclaimer == DISCLAIMER


def test_ensure_disclaimer_fills_in_a_blank_one() -> None:
    result = TriageResult(urgency=UrgencyLevel.MONITOR_AT_HOME, disclaimer="")
    fixed = ensure_disclaimer(result)
    assert fixed.disclaimer == DISCLAIMER
