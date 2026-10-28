"""Tests for LLM-driven question selection (PROJECT_ROADMAP.md Part 9, task 4).

No test here talks to a real Ollama server - every case injects a stub client, so the
suite is fast and deterministic regardless of whether Ollama happens to be running on the
machine executing it. `tests/test_triage_ollama_live.py` covers the real integration,
gated behind `@pytest.mark.ollama`.
"""

from __future__ import annotations

import json

from app.llm.client import OllamaUnavailableError
from app.triage.question_selector import FixedOrderSelector, LLMQuestionSelector, next_question
from app.triage.state_machine import TriageSession


class _StubOllamaClient:
    """Duck-typed stand-in for OllamaClient - only `.generate` is ever called."""

    def __init__(self, response: str | None = None, unavailable: bool = False) -> None:
        self.response = response
        self.unavailable = unavailable
        self.calls: list[dict] = []

    async def generate(self, prompt, *, system=None, format_schema=None, options=None):  # noqa: ANN001, ANN201
        self.calls.append({"prompt": prompt, "system": system, "format_schema": format_schema})
        if self.unavailable:
            raise OllamaUnavailableError("stub: unavailable")
        return self.response


async def test_fixed_order_selector_always_picks_the_first_remaining() -> None:
    selector = FixedOrderSelector()
    symptom_id, phrasing = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "limping"
    assert phrasing is None


async def test_llm_selector_uses_a_valid_response() -> None:
    client = _StubOllamaClient(
        response=json.dumps({"symptom_id": "diarrhea", "phrasing": "Any loose stools?"})
    )
    selector = LLMQuestionSelector(client=client)
    symptom_id, phrasing = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "diarrhea"
    assert phrasing == "Any loose stools?"
    assert len(client.calls) == 1


async def test_llm_selector_falls_back_on_an_id_outside_the_candidate_list() -> None:
    client = _StubOllamaClient(
        response=json.dumps({"symptom_id": "seizure", "phrasing": "anything"})
    )
    selector = LLMQuestionSelector(client=client)
    symptom_id, phrasing = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "limping"  # the fixed-order fallback, not the invented choice
    assert phrasing is None


async def test_llm_selector_falls_back_on_malformed_json() -> None:
    client = _StubOllamaClient(response="not json at all")
    selector = LLMQuestionSelector(client=client)
    symptom_id, _ = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "limping"


async def test_llm_selector_falls_back_when_ollama_is_unavailable() -> None:
    client = _StubOllamaClient(unavailable=True)
    selector = LLMQuestionSelector(client=client)
    symptom_id, _ = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "limping"


async def test_llm_selector_treats_blank_phrasing_as_no_override() -> None:
    client = _StubOllamaClient(response=json.dumps({"symptom_id": "limping", "phrasing": "   "}))
    selector = LLMQuestionSelector(client=client)
    symptom_id, phrasing = await selector.choose_next(["limping", "diarrhea"], {})
    assert symptom_id == "limping"
    assert phrasing is None


async def test_next_question_does_not_consult_the_selector_before_the_screen() -> None:
    class _AssertNotCalled:
        async def choose_next(self, remaining_ids, answered):  # noqa: ANN001, ANN201
            raise AssertionError("selector must not be consulted before the emergency screen")

    session = TriageSession()
    question = await next_question(session, _AssertNotCalled())
    assert question is not None
    assert question.kind == "emergency_screen"


async def test_next_question_returns_none_once_a_red_flag_completes_the_conversation() -> None:
    class _AssertNotCalled:
        async def choose_next(self, remaining_ids, answered):  # noqa: ANN001, ANN201
            raise AssertionError("selector must not be consulted once the conversation is over")

    session = TriageSession()
    session.record_emergency_screen({"seizure"})
    assert await next_question(session, _AssertNotCalled()) is None


async def test_next_question_offers_open_text_once_before_the_first_fixed_question() -> None:
    """History-taking now opens with one free-form turn before any yes/no question - see
    app.triage.question_selector's module docstring. The selector must not even be
    consulted for this turn."""

    class _AssertNotCalled:
        async def choose_next(self, remaining_ids, answered, notes=()):  # noqa: ANN001, ANN201
            raise AssertionError("selector must not be consulted for the open-text turn")

    session = TriageSession()
    session.record_emergency_screen(set())

    question = await next_question(session, _AssertNotCalled())
    assert question is not None
    assert question.kind == "open_text"
    assert question.symptom_ids == ()


async def test_next_question_uses_the_selectors_choice_during_history_taking() -> None:
    client = _StubOllamaClient(
        response=json.dumps({"symptom_id": "limping", "phrasing": "Is your dog limping today?"})
    )
    session = TriageSession()
    session.record_emergency_screen(set())
    session.mark_open_text_offered()  # the open-text turn (tested above) already happened

    question = await next_question(session, LLMQuestionSelector(client=client))
    assert question is not None
    assert question.symptom_ids == ("limping",)
    assert question.prompt == "Is your dog limping today?"
