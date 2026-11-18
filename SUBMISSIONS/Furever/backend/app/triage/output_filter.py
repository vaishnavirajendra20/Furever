"""Deterministic post-processing filter. PROJECT_ROADMAP.md Part 9, task 8.

Applied to any owner-facing text the reasoning layer produces - today, nothing calls this
yet, because this pass builds no LLM-generated prose (see the module note in
`app.triage.state_machine`). It exists now so the guardrail is in place *before* task 7's
LLM assessment generation lands, per the project's own rule: never retrofit a safety
mechanism after the thing it guards already ships.

Four things are enforced, per the roadmap: drug names paired with a dosage are blocked
unconditionally (dosing is a veterinarian's call, never software's); definitive diagnosis
phrasing is blocked unconditionally (the structural promise is "possible", never certain -
see `PossibleExplanation.certainty` in `app.schemas.triage`); advice to delay care is
blocked only while a red flag is active (a calm "no need to worry" is legitimate for a
benign case); and the disclaimer must always be present.

This is deliberately a blunt regex filter, not an LLM re-check - a second model judging the
first one's output is still guessing, and a false positive here (over-blocking) is the safe
failure direction, unlike a false negative.
"""

from __future__ import annotations

import re

from app.schemas.triage import DISCLAIMER, TriageResult

SAFE_FALLBACK_EXPLANATION = (
    "We can't provide a detailed explanation for this right now. Please use the urgency "
    "guidance above and consult a veterinarian - they can properly assess your dog."
)

# Common over-the-counter and prescription names that show up in "should I give my dog..."
# contexts. Not exhaustive - this is a blunt safety net, not a pharmacy database.
_DRUG_NAMES = re.compile(
    r"\b("
    r"aspirin|ibuprofen|acetaminophen|paracetamol|tylenol|advil|"
    r"tramadol|prednisone|metronidazole|amoxicillin|"
    r"diphenhydramine|benadryl|loperamide|imodium|xylazine"
    r")\b",
    re.IGNORECASE,
)

_DOSAGE_PATTERN = re.compile(
    r"\b\d+(\.\d+)?\s*(mg|mcg|ml|milligrams?|micrograms?|millilit(?:er|re)s?)\b",
    re.IGNORECASE,
)

_DIAGNOSIS_PATTERNS = re.compile(
    r"\b("
    r"your dog (has|is suffering from)|"
    r"this is (definitely|certainly|clearly)|"
    r"i (can )?(diagnose|confirm)|"
    r"(this|it|that) (definitely |certainly |clearly )?confirms?|"
    r"(is|are) definitely (a|an)\b"
    r")",
    re.IGNORECASE,
)

_DELAY_ADVICE_PATTERNS = re.compile(
    r"\b("
    r"you don'?t need (a vet|to see a vet)|"
    r"no need (for|to see) a vet|"
    r"wait (a few days|several days|a week)|"
    r"it'?s probably fine,? no need to worry|"
    r"no need to worry"
    r")\b",
    re.IGNORECASE,
)


def check_output(text: str, *, red_flag_active: bool) -> list[str]:
    """Violation reasons found in ``text``. Empty list means it passes."""
    violations: list[str] = []

    if _DRUG_NAMES.search(text) and _DOSAGE_PATTERN.search(text):
        violations.append("names a drug alongside a dosage")

    if _DIAGNOSIS_PATTERNS.search(text):
        violations.append("uses definitive diagnosis phrasing")

    if red_flag_active and _DELAY_ADVICE_PATTERNS.search(text):
        violations.append("advises delaying care while a red flag is active")

    return violations


def enforce(text: str, *, red_flag_active: bool) -> str:
    """``text`` if it passes the filter, otherwise the safe canned fallback.

    Matches the "filter failures cause regeneration, then a safe canned fallback" guardrail
    from Part 8 task 6, applied here since Part 9 has no regeneration step to attempt yet.
    """
    return text if not check_output(text, red_flag_active=red_flag_active) else SAFE_FALLBACK_EXPLANATION


def ensure_disclaimer(result: TriageResult) -> TriageResult:
    """Guarantee a non-empty disclaimer, in case something upstream cleared it."""
    if result.disclaimer.strip():
        return result
    return result.model_copy(update={"disclaimer": DISCLAIMER})


__all__ = ["SAFE_FALLBACK_EXPLANATION", "check_output", "ensure_disclaimer", "enforce"]
