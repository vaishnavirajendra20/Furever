"""Semantic retrieval over the knowledge base, using local embeddings.

`app.triage.conditions.matching_conditions` only ever finds a condition if an owner's
answer landed on one of the fixed ontology symptom IDs. This module adds a second,
complementary retrieval path over the *free text* an owner actually types:
`nomic-embed-text` - a real embedding neural network, not a generative model, already
pulled locally via Ollama - converts both the knowledge base's condition descriptions and
the owner's own words into vectors, and similarity between them can surface a condition
that would never match on ID alone (an owner's phrasing that doesn't map cleanly onto any
of the fixed symptom labels).

Like every other LLM/embedding-adjacent call in this project: any failure here (Ollama
down, the embedding model not pulled, a malformed response) yields an empty result, never
an exception. `app.triage.conditions.matching_conditions` already provides a retrieval path
that doesn't depend on this at all - this module only ever adds candidates, never removes
the ones exact-ID matching already found.
"""

from __future__ import annotations

import math

import structlog

from app.config import get_settings
from app.llm.client import OllamaClient, OllamaUnavailableError
from app.triage.conditions import CONDITIONS, Condition

logger = structlog.get_logger(__name__)

# Computed once per process, not per request - the knowledge base is static, so
# re-embedding all ~95 conditions on every conversation turn would be pure waste.
_condition_embeddings: dict[str, list[float]] | None = None

DEFAULT_TOP_K = 3
DEFAULT_MIN_SIMILARITY = 0.5


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


async def _ensure_condition_embeddings(client: OllamaClient) -> dict[str, list[float]] | None:
    """Compute and cache one embedding per condition. Returns `None` - not an exception -
    if the embedding service can't be reached; callers must treat that as "no semantic
    matches available", the same posture as every other optional retrieval path here."""
    global _condition_embeddings
    if _condition_embeddings is not None:
        return _condition_embeddings

    embeddings: dict[str, list[float]] = {}
    try:
        for condition in CONDITIONS:
            embeddings[condition.id] = await client.embed(f"{condition.name}. {condition.description}")
    except OllamaUnavailableError:
        logger.info("triage.embeddings.unavailable")
        return None

    _condition_embeddings = embeddings
    return embeddings


async def semantic_matches(
    free_text: str,
    *,
    client: OllamaClient | None = None,
    top_k: int = DEFAULT_TOP_K,
    min_similarity: float = DEFAULT_MIN_SIMILARITY,
) -> list[Condition]:
    """Conditions whose description is semantically close to `free_text`.

    Returns `[]` on blank input, or if the embedding service can't be reached at all -
    never raises. `min_similarity` exists so an owner's text that isn't actually close to
    anything in the knowledge base surfaces nothing, rather than the top-k regardless of
    how weak the match is.
    """
    if not free_text or not free_text.strip():
        return []

    settings = get_settings()
    ollama = client or OllamaClient(model=settings.triage_llm_model)

    embeddings = await _ensure_condition_embeddings(ollama)
    if embeddings is None:
        return []

    try:
        query_embedding = await ollama.embed(free_text)
    except OllamaUnavailableError:
        logger.info("triage.embeddings.query_unavailable")
        return []

    scored = [
        (_cosine_similarity(query_embedding, embeddings[condition.id]), condition)
        for condition in CONDITIONS
        if condition.id in embeddings
    ]
    scored.sort(key=lambda pair: -pair[0])
    return [condition for score, condition in scored[:top_k] if score >= min_similarity]


def reset_embedding_cache() -> None:
    """Test-only. Clears the process-level cache so a test's stub client's embeddings are
    used fresh rather than a previous test's (real or differently-stubbed) values."""
    global _condition_embeddings
    _condition_embeddings = None


__all__ = ["DEFAULT_MIN_SIMILARITY", "DEFAULT_TOP_K", "reset_embedding_cache", "semantic_matches"]
