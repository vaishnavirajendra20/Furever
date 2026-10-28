"""The conversation state machine. PROJECT_ROADMAP.md Part 9, tasks 4-7.

No Ollama call happens anywhere in this module - that lives in `app.triage.question_selector`
(task 4) and `app.triage.assessment` (task 7). What's here is the "safe canned fallback" Part
8 task 6 describes for verdicts, applied to question *selection* instead: `pending_question`
always returns the fixed, reviewable order. `question_for` builds a question for any specific
symptom id, which is what lets `app.triage.question_selector.next_question` sit in front of
this class and choose a different symptom next, via an LLM or otherwise, without this class
ever needing to know that happened.

Two phases, matching task 6 ("front-load the emergency check"):

1. **Emergency screen** - one turn, every red-flag symptom offered as a multi-select
   question. Answered as a batch because waiting for red flags to surface one at a time
   is exactly what task 6 says not to do ("should not be six questions deep into a
   coat-condition discussion").
2. **History-taking** - only reached if the screen didn't already trigger a red flag.
   Walks the benign symptom ontology in a fixed order, one symptom per turn, capped at
   `question_cap` total turns (screen counts as one), and stops the moment
   `current_urgency()` reaches `EMERGENCY_NOW` - which cannot happen from a benign symptom
   alone today, but the check is written generally so it stays correct once task 4's
   LLM layer can also raise urgency mid-conversation via `escalate_only`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.schemas.triage import (
    RECOMMENDED_NEXT_STEPS,
    WHAT_TO_MONITOR,
    AnimalContext,
    PossibleExplanation,
    TriageAnswer,
    TriageResult,
    UrgencyLevel,
)
from app.triage.ontology import (
    BENIGN_HISTORY_ORDER,
    ONTOLOGY,
    RED_FLAG_SCREEN_ORDER,
    get_symptom,
)
from app.triage.red_flags import compute_urgency_floor, evaluate_red_flags

DEFAULT_QUESTION_CAP = 8

EMERGENCY_SCREEN_PROMPT = "Is your dog showing any of the following right now?"

OPEN_TEXT_PROMPT = (
    "Before specific questions - tell us what's going on, in your own words. Anything you "
    "describe here that matches a known symptom counts the same as answering a question "
    "directly, so we won't ask about it again."
)


@dataclass(frozen=True)
class Question:
    """One turn's worth of question(s) to present. Not a wire model - internal only."""

    kind: Literal["emergency_screen", "single_symptom", "open_text"]
    symptom_ids: tuple[str, ...]
    prompt: str


class TriageSession:
    """Mutable conversation state for a single triage run."""

    def __init__(
        self, *, context: AnimalContext | None = None, question_cap: int = DEFAULT_QUESTION_CAP
    ) -> None:
        self.context = context or AnimalContext()
        self.question_cap = question_cap
        self.answers: dict[str, TriageAnswer] = {}
        self._emergency_screen_done = False
        self._open_text_offered = False
        self._history_order = list(BENIGN_HISTORY_ORDER)
        self._notes: list[str] = []
        # The symptom episode, in the owner's words (Task 2.5 requirement 5). Gathered once,
        # alongside the open-text turn, and carried into the saved assessment - never read by
        # the urgency/red-flag engine.
        self.onset: str | None = None
        self.duration: str | None = None
        self.severity_trend: str | None = None

    # -- reading state -------------------------------------------------------------------

    def _present_map(self) -> dict[str, bool | None]:
        return {symptom_id: answer.present for symptom_id, answer in self.answers.items()}

    @property
    def emergency_screen_done(self) -> bool:
        return self._emergency_screen_done

    @property
    def open_text_offered(self) -> bool:
        return self._open_text_offered

    def answered_history(self) -> dict[str, bool | None]:
        """Benign-symptom answers recorded so far - the screen batch is excluded.

        Used as context for the LLM-driven selector (`app.triage.question_selector`),
        which only ever chooses among history-taking questions, never the screen.
        """
        return {
            symptom_id: answer.present
            for symptom_id, answer in self.answers.items()
            if symptom_id in self._history_order
        }

    def present_symptoms(self) -> list[str]:
        """Labels of every symptom currently marked present, screen and history combined.

        Used as the LLM's only view into what happened in the conversation
        (`app.triage.assessment`) - it never sees raw answer objects or free text.
        """
        return [
            get_symptom(symptom_id).label
            for symptom_id, answer in self.answers.items()
            if answer.present is True
        ]

    def present_symptom_ids(self) -> set[str]:
        """Ontology IDs (not labels) of every symptom currently marked present.

        Used to look up matching entries in `app.triage.conditions` - retrieval needs the
        stable ID, not the display label.
        """
        return {
            symptom_id for symptom_id, answer in self.answers.items() if answer.present is True
        }

    def free_text_notes(self) -> list[str]:
        """Every non-blank note the owner has typed, in the order given.

        Read-only context for `app.triage.question_selector` and `app.triage.assessment` -
        never read by anything that decides urgency. Facts an owner mentions in their own
        words reach the deterministic engine only via `add_extracted_answers`, as ordinary
        `TriageAnswer`s, exactly like a chip click.
        """
        return list(self._notes)

    def current_urgency(self) -> UrgencyLevel:
        return compute_urgency_floor(self._present_map(), self.context)

    def triggered_red_flags(self) -> list[str]:
        return [category.value for category in evaluate_red_flags(self._present_map(), self.context)]

    def is_complete(self) -> bool:
        if not self._emergency_screen_done:
            return False
        if self.current_urgency() == UrgencyLevel.EMERGENCY_NOW:
            return True
        asked_history = [sid for sid in self._history_order if sid in self.answers]
        return len(asked_history) >= self._history_budget() or not self.remaining_history_ids()

    def _history_budget(self) -> int:
        return max(self.question_cap - 1, 0)

    def remaining_history_ids(self) -> list[str]:
        return [sid for sid in self._history_order if sid not in self.answers]

    # -- driving the conversation ----------------------------------------------------------

    def question_for(self, symptom_id: str, phrasing: str | None = None) -> Question:
        """Build the `Question` for one specific history-taking symptom.

        Public so a selector outside this class (`app.triage.question_selector`) can pick
        *which* remaining symptom to ask about - via an LLM or otherwise - while this class
        keeps owning what a question actually looks like.
        """
        symptom = get_symptom(symptom_id)
        return Question(
            kind="single_symptom",
            symptom_ids=(symptom.id,),
            prompt=phrasing or symptom.lay_description,
        )

    def open_text_question(self) -> Question:
        """The one-time, open-ended turn offered before history-taking's fixed questions
        start - see `app.triage.question_selector.next_question`, which is what actually
        decides when to offer it. Kept here, not there, so this class keeps owning what a
        question looks like, same as `question_for`."""
        return Question(kind="open_text", symptom_ids=(), prompt=OPEN_TEXT_PROMPT)

    def mark_open_text_offered(self) -> None:
        self._open_text_offered = True

    def record_symptom_history(
        self,
        onset: str | None,
        duration: str | None,
        severity_trend: str | None,
    ) -> None:
        """Record the owner's account of onset/duration/severity (Task 2.5 requirement 5).

        Purely descriptive context, gathered once with the open-text turn. Like free text,
        these never drive urgency - the deterministic engine reads only ``answers``.
        """
        self.onset = (onset or "").strip() or None
        self.duration = (duration or "").strip() or None
        self.severity_trend = (severity_trend or "").strip() or None

    def pending_question(self) -> Question | None:
        """The next thing to ask, in the fixed deterministic order, or None if done.

        This is the "safe canned fallback" path - always available, never dependent on an
        LLM. `app.triage.question_selector.next_question` wraps this to let a selector
        choose *which* remaining symptom comes next instead of always the first.
        """
        if not self._emergency_screen_done:
            return Question(
                kind="emergency_screen",
                symptom_ids=RED_FLAG_SCREEN_ORDER,
                prompt=EMERGENCY_SCREEN_PROMPT,
            )
        if self.is_complete():
            return None
        remaining = self.remaining_history_ids()
        if not remaining:
            return None
        return self.question_for(remaining[0])

    def record_emergency_screen(self, present_symptom_ids: set[str]) -> None:
        """Record the batched answer to the emergency screen. Missing IDs are False, not None.

        Unlike history-taking, a skipped red flag is treated as "not present" rather than
        "unknown" - the screen is a checklist the owner actively marks, not a series of
        questions they can decline to answer, and treating a blank as unknown would let a
        red flag silently fail to register.
        """
        for symptom_id in RED_FLAG_SCREEN_ORDER:
            self.answers[symptom_id] = TriageAnswer(
                symptom_id=symptom_id, present=symptom_id in present_symptom_ids
            )
        self._emergency_screen_done = True

    def record_answer(self, symptom_id: str, present: bool | None, free_text: str | None = None) -> None:
        self.answers[symptom_id] = TriageAnswer(
            symptom_id=symptom_id, present=present, free_text=free_text
        )
        self.add_note(free_text)

    def add_note(self, text: str | None) -> None:
        """Record a free-text note for context. Never consulted for urgency - see
        `free_text_notes`."""
        if text and text.strip():
            self._notes.append(text.strip())

    def add_extracted_answers(self, extracted: dict[str, bool]) -> None:
        """Merge symptom mentions an LLM found in free text (`app.triage.text_extraction`).

        Monotonic: this can add a fact the fixed question flow hasn't reached yet - including
        a red flag - or fill in a symptom the owner already addressed unprompted, but it can
        never downgrade a symptom already confirmed present. Once true, always true; that
        asymmetry is deliberate, matching the roadmap's "over-triage strongly preferred to
        under-triage" design principle. Unknown ids are ignored, not guessed into the
        ontology.
        """
        for symptom_id, present in extracted.items():
            if symptom_id not in ONTOLOGY:
                continue
            existing = self.answers.get(symptom_id)
            if existing is not None and existing.present is True:
                continue
            if present or existing is None:
                self.answers[symptom_id] = TriageAnswer(symptom_id=symptom_id, present=present)

    # -- finishing -------------------------------------------------------------------------

    def finish(self, possible_explanations: list[PossibleExplanation] | None = None) -> TriageResult:
        """Build the result.

        Urgency, triggered red flags, next steps and monitoring are always computed here,
        deterministically - nothing above this method can touch them. `possible_explanations`
        is the one field an LLM layer may fill in (`app.triage.assessment`); left empty by
        default, which is a complete and safe result on its own (Part 8 task 6's guardrail
        philosophy: the system must never depend on the LLM behaving).
        """
        urgency = self.current_urgency()
        return TriageResult(
            urgency=urgency,
            triggered_red_flags=list(evaluate_red_flags(self._present_map(), self.context)),
            possible_explanations=possible_explanations or [],
            recommended_next_steps=list(RECOMMENDED_NEXT_STEPS[urgency]),
            what_to_monitor=list(WHAT_TO_MONITOR[urgency]),
        )


__all__ = [
    "DEFAULT_QUESTION_CAP",
    "EMERGENCY_SCREEN_PROMPT",
    "OPEN_TEXT_PROMPT",
    "Question",
    "TriageSession",
]
