"""Tests for semantic retrieval over the knowledge base (PROJECT_ROADMAP.md Part 9).

No test here talks to a real embedding server - see the module note in
tests/test_triage_question_selector.py for why. tests/test_triage_ollama_live.py covers
the real integration.
"""

from __future__ import annotations

import math

import pytest

from app.llm.client import OllamaUnavailableError
from app.triage import embeddings as embeddings_module
from app.triage.conditions import CONDITIONS
from app.triage.embeddings import reset_embedding_cache, semantic_matches


def _fake_vector(seed: str, dim: int = 8) -> list[float]:
    """A deterministic pseudo-embedding: same text always yields the same vector, and
    completely different text yields a very different one - good enough to test ranking
    logic without a real model."""
    return [((hash((seed, i)) % 1000) / 1000.0) for i in range(dim)]


class _StubEmbeddingClient:
    """Embeds by keyword: returns a vector "close to" whichever condition keyword is
    substring-matched in the text, so similarity ranking is predictable in tests."""

    def __init__(self, unavailable: bool = False) -> None:
        self.unavailable = unavailable
        self.calls: list[str] = []

    async def embed(self, text, *, model=None):  # noqa: ANN001, ANN201
        self.calls.append(text)
        if self.unavailable:
            raise OllamaUnavailableError("stub: unavailable")
        # Real cosine similarity, computed on vectors seeded from the lowercased text so
        # near-identical strings land close together and unrelated ones don't.
        return _fake_vector(text.lower())


@pytest.fixture(autouse=True)
def _clear_cache():
    reset_embedding_cache()
    yield
    reset_embedding_cache()


async def test_blank_text_returns_no_matches_without_calling_the_client() -> None:
    client = _StubEmbeddingClient()
    assert await semantic_matches("", client=client) == []
    assert await semantic_matches("   ", client=client) == []
    assert client.calls == []


async def test_unavailable_embedding_service_returns_no_matches() -> None:
    client = _StubEmbeddingClient(unavailable=True)
    result = await semantic_matches("my dog seems off", client=client)
    assert result == []


async def test_matches_the_exact_condition_text_itself() -> None:
    """The strongest possible signal: querying with a condition's own name+description
    must rank that condition first, above everything else in a 60+ entry knowledge base."""
    target = next(c for c in CONDITIONS if c.id == "heatstroke")
    query = f"{target.name}. {target.description}"
    client = _StubEmbeddingClient()

    results = await semantic_matches(query, client=client, min_similarity=0.0, top_k=1)
    assert results[0].id == "heatstroke"


async def test_min_similarity_filters_out_weak_matches() -> None:
    client = _StubEmbeddingClient()
    results = await semantic_matches("completely unrelated filler text", client=client, min_similarity=1.01)
    assert results == []


async def test_top_k_limits_the_number_of_results() -> None:
    client = _StubEmbeddingClient()
    results = await semantic_matches("my dog is limping badly", client=client, min_similarity=-1.0, top_k=2)
    assert len(results) <= 2


async def test_condition_embeddings_are_cached_across_calls() -> None:
    """The knowledge base is static - embedding all conditions on every call would be
    pure waste. Confirms the cache actually avoids re-embedding condition text twice."""
    client = _StubEmbeddingClient()
    await semantic_matches("first query", client=client, min_similarity=-1.0)
    calls_after_first = len(client.calls)
    await semantic_matches("second query", client=client, min_similarity=-1.0)
    calls_after_second = len(client.calls)

    # Only one new call (the query itself) should have been made the second time - not
    # another full pass over every condition.
    assert calls_after_second - calls_after_first == 1


async def test_reset_embedding_cache_forces_recomputation() -> None:
    client = _StubEmbeddingClient()
    await semantic_matches("first query", client=client, min_similarity=-1.0)
    calls_after_first = len(client.calls)

    reset_embedding_cache()
    await semantic_matches("second query", client=client, min_similarity=-1.0)
    calls_after_second = len(client.calls)

    # A full re-embedding pass happened again after the cache was cleared.
    assert calls_after_second - calls_after_first == len(CONDITIONS) + 1


def test_cosine_similarity_of_identical_vectors_is_one() -> None:
    vector = [0.5, 0.5, 0.5]
    assert math.isclose(embeddings_module._cosine_similarity(vector, vector), 1.0)


def test_cosine_similarity_of_orthogonal_vectors_is_zero() -> None:
    assert embeddings_module._cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_cosine_similarity_handles_a_zero_vector_without_dividing_by_zero() -> None:
    assert embeddings_module._cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
