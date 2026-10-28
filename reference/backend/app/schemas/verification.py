"""A minimal stand-in for Part 8's real output contract.

Part 8 (the Ollama verification agent) has not been built yet. Track B is being developed
against hand-authored mock evidence ahead of it — see PROJECT_STATE.md section 3.4, which
already establishes this pattern for the Evidence Packet itself. This module extends the
same precedent one step further: Part 9 needs *a* verdict to gate breed context on (roadmap
Part 9, task 9), and building that gate against a real ``VerificationResult`` shape is more
honest than stubbing it out entirely.

Replace call sites with Part 8's real implementation at the Part 11 join. The shape below is
deliberately the one Part 8's roadmap section already specifies under "Outputs" — this is not
a new design, just an early instance of it.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from app.schemas.evidence import Probability, StrictModel


class VerificationVerdict(StrEnum):
    """How much weight the reasoning layer places on the CV breed prediction."""

    VERIFIED = "verified"
    PROVISIONAL = "provisional"
    UNCERTAIN = "uncertain"


class VerificationResult(StrictModel):
    """Part 8's eventual output. Hand-authored here; never produced by an LLM in this part."""

    verdict: VerificationVerdict
    breed: str | None = Field(
        default=None,
        description="Canonical breed ID being verified. None if no breed survived verification.",
    )
    confidence: Probability | None = None
    supporting_evidence: list[str] = Field(default_factory=list)
    conflicting_evidence: list[str] = Field(default_factory=list)
    explanation: str = ""


__all__ = ["VerificationResult", "VerificationVerdict"]
