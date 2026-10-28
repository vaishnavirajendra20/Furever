"""Free-text symptom extraction. PROJECT_ROADMAP.md Part 9, task 5's "parse free text into
ontology terms."

An owner's own description is read by an LLM and mapped onto the fixed symptom ontology -
never onto anything else. Every extracted mention is validated against the real ontology ID
list before being trusted, so this channel has exactly the same ceiling as a chip click: it
can only ever produce a ``{symptom_id, present}`` pair that
`app.triage.state_machine.TriageSession.add_extracted_answers` already knows how to record.
Urgency is still computed the same deterministic way afterwards
(`app.triage.red_flags`) - this module only ever gets to say "the owner also seems to be
describing X", never "this is how urgent it is". That is also why a red flag mentioned only
in free text ("she's bleeding and it won't stop") still reaches `EMERGENCY_NOW`: it becomes
an ordinary structured answer before the rule engine ever sees it, not a second, unaudited
path to a verdict.

Malformed output, an unrecognised ID, or Ollama being unreachable all yield no extraction at
all (not a guess) - the conversation proceeds exactly as if the owner had typed nothing.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

import structlog

from app.config import get_settings
from app.llm.client import OllamaClient, OllamaUnavailableError
from app.triage.ontology import ONTOLOGY, get_symptom

logger = structlog.get_logger(__name__)

_SYSTEM_PROMPT = (
    "You extract which known symptoms an owner is describing about their dog, from their "
    "own words. You may only report symptoms from the exact candidate list you are given, "
    "using their exact ids. You do not diagnose anything and you do not decide how urgent "
    "the situation is - a separate system owns that. Never report a symptom that was not "
    "actually described, and never invent an id that is not in the candidate list - when "
    "in doubt, omit it."
)

_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "mentions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "symptom_id": {"type": "string"},
                    "present": {"type": "boolean"},
                },
                "required": ["symptom_id", "present"],
            },
        }
    },
    "required": ["mentions"],
}

MAX_MENTIONS = 8


async def extract_symptom_mentions(
    text: str | None,
    *,
    candidate_ids: Sequence[str] | None = None,
    client: OllamaClient | None = None,
) -> dict[str, bool]:
    """Which known symptoms ``text`` seems to describe as present or explicitly absent.

    Returns ``{}`` on any failure or on blank input - unreachable Ollama, malformed JSON,
    nothing recognised. This is a widen-only channel for
    `TriageSession.add_extracted_answers`: it can add facts the fixed question flow hasn't
    reached yet, never override what the deterministic engine does with them.
    """
    if not text or not text.strip():
        return {}

    ids = list(candidate_ids) if candidate_ids is not None else list(ONTOLOGY.keys())
    settings = get_settings()
    ollama = client or OllamaClient(model=settings.triage_llm_model)
    prompt = _build_prompt(text, ids)

    try:
        raw = await ollama.generate(prompt, system=_SYSTEM_PROMPT, format_schema=_RESPONSE_SCHEMA)
    except OllamaUnavailableError:
        logger.info("triage.text_extraction.ollama_unavailable")
        return {}

    try:
        parsed = json.loads(raw)
        mentions = parsed["mentions"]
        if not isinstance(mentions, list):
            raise TypeError("mentions is not a list")
    except (json.JSONDecodeError, KeyError, TypeError):
        logger.warning("triage.text_extraction.malformed_response", raw=raw[:200])
        return {}

    valid_ids = set(ids)
    extracted: dict[str, bool] = {}
    for item in mentions[:MAX_MENTIONS]:
        try:
            symptom_id = item["symptom_id"]
            present = item["present"]
        except (KeyError, TypeError):
            continue
        if not isinstance(symptom_id, str) or symptom_id not in valid_ids:
            continue
        if not isinstance(present, bool):
            continue
        extracted[symptom_id] = present

    return extracted


def _build_prompt(text: str, candidate_ids: Sequence[str]) -> str:
    candidates = "\n".join(
        f'- id: "{sid}" - {get_symptom(sid).lay_description}' for sid in candidate_ids
    )
    return (
        f'The owner wrote, in their own words:\n"{text}"\n\n'
        "Known symptoms you may report (choose only from this exact list, using the exact "
        "id):\n"
        f"{candidates}\n\n"
        "List every one of these symptoms the owner's words describe as either happening or "
        "explicitly not happening. Omit anything not actually mentioned - do not guess."
    )


__all__ = ["extract_symptom_mentions"]
