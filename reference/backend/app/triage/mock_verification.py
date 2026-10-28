"""Hand-authored mock `VerificationResult`s, standing in for Part 8's real output.

Extends the precedent set for mock Evidence Packets in PROJECT_STATE.md section 3.4:
Part 9 needs a verdict to test breed-context gating against, and Part 8 (which would
normally produce one) is sequenced last within Track B. These are replaced by Part 8's
real output at the Part 11 join.

Lives under ``app/`` rather than ``tests/`` because the triage demo API (task 11's
frontend needs something to demonstrate breed-context gating against) uses these at
runtime, not only in tests.
"""

from __future__ import annotations

from app.schemas.verification import VerificationResult, VerificationVerdict

VERIFIED_LABRADOR = VerificationResult(
    verdict=VerificationVerdict.VERIFIED,
    breed="labrador_retriever",
    confidence=0.91,
    supporting_evidence=["coat_colour matches", "ear_shape matches", "morphometrics within range"],
    explanation="Strong agreement between the classifier and the observed features.",
)

PROVISIONAL_BEAGLE = VerificationResult(
    verdict=VerificationVerdict.PROVISIONAL,
    breed="beagle",
    confidence=0.58,
    supporting_evidence=["coat_colour matches"],
    conflicting_evidence=["ear_shape closer to harrier"],
    explanation="Plausible, but a close alternative breed fits some features better.",
)

UNCERTAIN_MIXED = VerificationResult(
    verdict=VerificationVerdict.UNCERTAIN,
    breed=None,
    confidence=0.22,
    conflicting_evidence=["features split across multiple breed groups"],
    explanation="Evidence does not clearly support any single breed - possibly mixed.",
)

# A tiny stand-in for Part 7's breed feature database. Deliberately not a real predisposition
# corpus - just enough to test that select_breed_context reads it correctly and suppresses it
# on UNCERTAIN.
MOCK_PREDISPOSITIONS: dict[str, list[str]] = {
    "labrador_retriever": ["prone to hip dysplasia", "prone to obesity if overfed"],
    "beagle": ["prone to ear infections", "food-motivated, prone to obesity"],
}

MOCK_VERIFICATIONS_BY_KEY: dict[str, VerificationResult | None] = {
    "none": None,
    "verified_labrador": VERIFIED_LABRADOR,
    "provisional_beagle": PROVISIONAL_BEAGLE,
    "uncertain_mixed": UNCERTAIN_MIXED,
}

__all__ = [
    "MOCK_PREDISPOSITIONS",
    "MOCK_VERIFICATIONS_BY_KEY",
    "PROVISIONAL_BEAGLE",
    "UNCERTAIN_MIXED",
    "VERIFIED_LABRADOR",
]
