"""Breed context gating. PROJECT_ROADMAP.md Part 9, task 9.

Breed-linked predispositions are shown as context, never as a driver of urgency (roadmap
section 5.1's decoupling rule - breed and triage urgency are computed independently and
never mixed), and are suppressed entirely when verification is ``UNCERTAIN``: "If we do not
know the breed, we do not speculate on breed-linked risk."

The predisposition data itself is Part 7's job (the breed feature database) and doesn't
exist yet. This module only owns the gating rule; callers pass in whatever mapping they
have, real or mocked.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.schemas.verification import VerificationResult, VerificationVerdict


def select_breed_context(
    verification: VerificationResult | None,
    predispositions: Mapping[str, list[str]],
) -> list[str]:
    """Predisposition notes to show, or an empty list if breed shouldn't be mentioned at all."""
    if verification is None or verification.verdict == VerificationVerdict.UNCERTAIN:
        return []
    if verification.breed is None:
        return []
    return list(predispositions.get(verification.breed, []))


__all__ = ["select_breed_context"]
