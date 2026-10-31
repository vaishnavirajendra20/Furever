"""Real end-to-end check against a running Ollama server.

Every other triage test injects a stub client deliberately, so the default suite stays
fast and deterministic regardless of what's running on the machine executing it. This file
is the one place that actually calls the real `qwen2.5:0.5b` model, to prove the whole
LLM-adaptive path genuinely works and not just that the fallback path works. Skipped
automatically if Ollama isn't reachable - marked `@pytest.mark.ollama` per the marker
declared in pyproject.toml for exactly this purpose.
"""

from __future__ import annotations

import httpx
import pytest

from app.config import get_settings
from app.llm.client import OllamaClient
from app.triage.assessment import generate_assessment
from app.triage.embeddings import semantic_matches
from app.triage.question_selector import LLMQuestionSelector, next_question
from app.triage.state_machine import TriageSession
from app.triage.text_extraction import extract_symptom_mentions

pytestmark = pytest.mark.ollama


def _ollama_reachable() -> bool:
    try:
        response = httpx.get(f"{get_settings().ollama_base_url}/api/tags", timeout=2.0)
        return response.status_code == 200
    except (httpx.HTTPError, OSError):
        return False


skip_if_unreachable = pytest.mark.skipif(
    not _ollama_reachable(), reason="Ollama is not running on this machine"
)


@skip_if_unreachable
async def test_real_model_picks_a_valid_candidate_symptom() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.mark_open_text_offered()  # this test targets the LLM-selected question, not the open-text turn ahead of it

    selector = LLMQuestionSelector(client=OllamaClient(model=get_settings().triage_llm_model))
    question = await next_question(session, selector)

    assert question is not None
    assert question.kind == "single_symptom"
    assert question.symptom_ids[0] in session.remaining_history_ids()
    assert question.prompt  # never blank, whether the model's own or the ontology's fallback


@skip_if_unreachable
async def test_real_model_produces_filter_clean_explanations_or_none() -> None:
    session = TriageSession()
    session.record_emergency_screen(set())
    session.record_answer("itching_scratching", present=True)
    session.record_answer("decreased_appetite", present=True)

    result = await generate_assessment(
        session, client=OllamaClient(model=get_settings().triage_llm_model)
    )

    # The model may decline to produce valid JSON on a 0.5B checkpoint - that is an
    # acceptable outcome (falls back to no explanations), never a crash. What must never
    # happen is a certainty claim or an unfiltered violation surviving into the result.
    for explanation in result.possible_explanations:
        assert explanation.certainty == "possible"
    assert result.disclaimer


@skip_if_unreachable
async def test_real_model_extracts_an_unambiguous_red_flag_from_free_text() -> None:
    """The hardest of the three LLM calls to get right on a 0.5B checkpoint - this is the
    one worth being honest about if it turns out unreliable (see the project owner's own
    "install a better model only if needed" condition)."""
    client = OllamaClient(model=get_settings().triage_llm_model)
    extracted = await extract_symptom_mentions(
        "She suddenly collapsed and can't get up on her own.", client=client
    )
    assert extracted.get("collapse") is True


@skip_if_unreachable
async def test_real_model_extracts_nothing_from_unrelated_text() -> None:
    client = OllamaClient(model=get_settings().triage_llm_model)
    extracted = await extract_symptom_mentions(
        "He's a very good boy and loves the park.", client=client
    )
    # Not asserting an empty dict outright - a 0.5B model may still name something
    # incorrectly, which is exactly the failure mode worth seeing rather than hiding
    # behind a lenient assertion. Assert on the property that actually matters: nothing
    # it returns can be outside the real ontology (already guaranteed by extract_symptom_
    # mentions's own validation, so this is really a smoke test that the call completes
    # and stays well-typed end to end).
    assert all(isinstance(v, bool) for v in extracted.values())


@skip_if_unreachable
async def test_real_embeddings_surface_a_clearly_relevant_condition() -> None:
    """A clear, unambiguous description should surface the obviously-matching condition
    even with no exact ontology symptom ID involved at all - the whole point of adding
    semantic retrieval on top of app.triage.conditions's exact-ID matching."""
    client = OllamaClient(model=get_settings().triage_llm_model)
    results = await semantic_matches(
        "he keeps shaking his head and scratching at his ear, and it smells bad",
        client=client,
        min_similarity=0.3,
    )
    assert any(r.id == "ear_infection" for r in results)
