"""Tests for breed-context gating (PROJECT_ROADMAP.md Part 9, task 9).

"If we do not know the breed, we do not speculate on breed-linked risk" - this is the test
that enforces that sentence.
"""

from __future__ import annotations

from app.schemas.verification import VerificationResult, VerificationVerdict
from app.triage.breed_context import select_breed_context
from app.triage.mock_verification import (
    MOCK_PREDISPOSITIONS,
    PROVISIONAL_BEAGLE,
    UNCERTAIN_MIXED,
    VERIFIED_LABRADOR,
)


def test_no_verification_result_yields_no_context() -> None:
    assert select_breed_context(None, MOCK_PREDISPOSITIONS) == []


def test_uncertain_verdict_suppresses_context_entirely() -> None:
    assert select_breed_context(UNCERTAIN_MIXED, MOCK_PREDISPOSITIONS) == []


def test_verified_breed_returns_its_predispositions() -> None:
    result = select_breed_context(VERIFIED_LABRADOR, MOCK_PREDISPOSITIONS)
    assert result == MOCK_PREDISPOSITIONS["labrador_retriever"]


def test_provisional_breed_still_shows_context() -> None:
    """Only UNCERTAIN suppresses context - PROVISIONAL is a real, if caveated, breed call."""
    result = select_breed_context(PROVISIONAL_BEAGLE, MOCK_PREDISPOSITIONS)
    assert result == MOCK_PREDISPOSITIONS["beagle"]


def test_breed_absent_from_the_database_returns_empty_not_an_error() -> None:
    verification = VerificationResult(verdict=VerificationVerdict.VERIFIED, breed="unlisted_breed")
    assert select_breed_context(verification, MOCK_PREDISPOSITIONS) == []
