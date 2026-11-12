"""In-process registry of triage conversations.

Mirrors `app.services.analysis_service`'s in-memory job pattern: conversations live only in
this process's memory, with no persistence and no sweeper. That is consistent with the
ephemeral-data decision (PROJECT_STATE.md section 4.1) and with how analysis jobs already
behave - neither survives a process restart, and neither is meant to.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.llm.client import OllamaClient
from app.schemas.triage import AnimalContext, TriageResult
from app.schemas.verification import VerificationResult
from app.triage.assessment import generate_assessment
from app.triage.ontology import RED_FLAG_SCREEN_ORDER
from app.triage.question_selector import LLMQuestionSelector, QuestionSelector, next_question
from app.triage.state_machine import Question, TriageSession
from app.triage.text_extraction import extract_symptom_mentions


@dataclass
class TriageConversation:
    session_id: UUID
    session: TriageSession
    verification: VerificationResult | None = None
    predispositions: dict[str, list[str]] = field(default_factory=dict)
    result: TriageResult | None = None
    # Task 2.5: an authenticated dog's id and gathered medical context, so the completed
    # assessment can be saved to that dog's history. Both None for the anonymous path.
    dog_id: UUID | None = None
    dog_context: dict | None = None
    # Shared registry chats are public/anonymous and persist to the registry passport
    # instead of the legacy authenticated-dog assessment table.
    registry_dog_id: UUID | None = None
    registry_context: dict | None = None
    private_dog_id: UUID | None = None
    owner_account_id: UUID | None = None
    context_kind: str = "anonymous"
    # Set once the assessment row has been written, so a repeated completion never duplicates it.
    assessment_saved: bool = False


class TriageService:
    """Owns every live conversation and is the one place that decides how questions are
    selected and assessments are generated - swappable per instance so tests never depend
    on a real Ollama server being reachable (see `app.api.triage`'s dependency override)."""

    def __init__(
        self,
        *,
        question_selector: QuestionSelector | None = None,
        llm_client: OllamaClient | None = None,
    ) -> None:
        self._conversations: dict[UUID, TriageConversation] = {}
        self._selector: QuestionSelector = question_selector or LLMQuestionSelector()
        # Shared between explanation generation (task 7) and free-text extraction (task 5) -
        # both are "read some text, return schema-constrained JSON" calls with the same
        # safe-on-failure shape, so one injectable client covers testing both.
        self._llm_client = llm_client

    def create(
        self,
        *,
        context: AnimalContext | None = None,
        verification: VerificationResult | None = None,
        predispositions: dict[str, list[str]] | None = None,
        dog_id: UUID | None = None,
        dog_context: dict | None = None,
        registry_dog_id: UUID | None = None,
        registry_context: dict | None = None,
        private_dog_id: UUID | None = None,
        owner_account_id: UUID | None = None,
        context_kind: str = "anonymous",
    ) -> TriageConversation:
        conversation = TriageConversation(
            session_id=uuid4(),
            session=TriageSession(context=context),
            verification=verification,
            predispositions=predispositions or {},
            dog_id=dog_id,
            dog_context=dog_context,
            registry_dog_id=registry_dog_id,
            registry_context=registry_context,
            private_dog_id=private_dog_id,
            owner_account_id=owner_account_id,
            context_kind=context_kind,
        )
        self._conversations[conversation.session_id] = conversation
        return conversation

    def get(self, session_id: UUID) -> TriageConversation | None:
        return self._conversations.get(session_id)

    async def pending_question(self, conversation: TriageConversation) -> Question | None:
        return await next_question(conversation.session, self._selector, conversation.dog_context)

    async def record_screen(
        self,
        conversation: TriageConversation,
        present_symptom_ids: set[str],
        note: str | None = None,
    ) -> None:
        """Record the emergency screen, plus whatever the owner's own note adds.

        A red flag the owner only mentions in the note (never ticking the matching box)
        still reaches the screen's checklist here, before `record_emergency_screen` ever
        runs - it becomes an ordinary present/absent answer, indistinguishable afterwards
        from a ticked box. Extraction runs against the *full* ontology, not just the 13
        screen items, so a benign symptom mentioned early is also captured and won't be
        asked about again during history-taking.
        """
        extracted = await extract_symptom_mentions(note, client=self._llm_client)
        extracted_red_flags = {
            symptom_id
            for symptom_id, present in extracted.items()
            if present and symptom_id in RED_FLAG_SCREEN_ORDER
        }
        conversation.session.record_emergency_screen(present_symptom_ids | extracted_red_flags)

        other_extracted = {
            symptom_id: present
            for symptom_id, present in extracted.items()
            if symptom_id not in RED_FLAG_SCREEN_ORDER
        }
        conversation.session.add_extracted_answers(other_extracted)
        conversation.session.add_note(note)
        await self._maybe_finish(conversation)

    async def record_open_text(
        self,
        conversation: TriageConversation,
        text: str | None,
        *,
        onset: str | None = None,
        duration: str | None = None,
        severity_trend: str | None = None,
    ) -> None:
        """Record the one-time open-ended turn offered before history-taking's fixed
        questions start (`app.triage.question_selector.next_question`).

        Extraction runs against whichever history symptoms are still unanswered - a red
        flag can't appear here since the screen already recorded every red-flag id one way
        or the other - and whatever it finds is filled in exactly like a chip click, so the
        fixed questions that follow only ever ask about what this didn't already cover.

        ``onset``/``duration``/``severity_trend`` are the owner's account of the symptom
        episode (Task 2.5 requirement 5), gathered alongside this turn and carried into the
        saved assessment - never into urgency.
        """
        conversation.session.record_symptom_history(onset, duration, severity_trend)
        remaining = conversation.session.remaining_history_ids()
        extracted = await extract_symptom_mentions(text, candidate_ids=remaining, client=self._llm_client)
        conversation.session.add_extracted_answers(extracted)
        conversation.session.add_note(text)
        conversation.session.mark_open_text_offered()
        await self._maybe_finish(conversation)

    async def record_answer(
        self,
        conversation: TriageConversation,
        symptom_id: str,
        present: bool | None,
        free_text: str | None,
    ) -> None:
        conversation.session.record_answer(symptom_id, present, free_text)

        extracted = await extract_symptom_mentions(free_text, client=self._llm_client)
        # The chip answer just given is authoritative for the symptom actually being asked
        # about - extraction only ever fills in *other* symptoms mentioned in passing.
        extracted.pop(symptom_id, None)
        conversation.session.add_extracted_answers(extracted)

        await self._maybe_finish(conversation)

    async def _maybe_finish(self, conversation: TriageConversation) -> None:
        if conversation.session.is_complete():
            conversation.result = await generate_assessment(
                conversation.session,
                verification=conversation.verification,
                predispositions=conversation.predispositions,
                client=self._llm_client,
                dog_context=conversation.dog_context,
                registry_context=conversation.registry_context,
            )


triage_service = TriageService()


def get_triage_service() -> TriageService:
    """FastAPI dependency. Overridden in tests so they never need a live Ollama server -
    see `app.api.triage`'s docstring for why this is a dependency rather than the direct
    module-level import `app.services.analysis_service` uses elsewhere."""
    return triage_service


__all__ = ["TriageConversation", "TriageService", "get_triage_service", "triage_service"]
