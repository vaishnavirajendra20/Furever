"""Ollama client.

Every outbound request passes through ``app.llm.guard`` first. There is no way to send a
payload from this module without that check running, and that is the point - see the module
docstring in ``guard.py``.

Part 1 provides connectivity and the guard. Prompt construction, JSON-schema-constrained
output and the verification rubric arrive in Part 8.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings
from app.llm.guard import assert_no_image_data, assert_text_only_model


class OllamaUnavailableError(RuntimeError):
    """Ollama is not reachable. Distinct from a model or payload error."""


class OllamaClient:
    """Thin async wrapper over the Ollama HTTP API.

    Args:
        base_url: Ollama server root. Defaults to the configured local server.
        model: Model tag. Rejected if it looks like a vision model.
    """

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout = settings.ollama_timeout_seconds
        self._settings = settings

        # Fail at construction, not at first use, if someone points this at a VLM.
        assert_text_only_model(self.model)

    # -- connectivity ------------------------------------------------------------------

    async def is_available(self) -> bool:
        """True if the Ollama server responds. Never raises."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except (httpx.HTTPError, OSError):
            return False

    async def list_models(self) -> list[str]:
        """Model tags available on the server."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, OSError) as exc:
            raise OllamaUnavailableError(
                f"Could not reach Ollama at {self.base_url}. Is `ollama serve` running?"
            ) from exc
        return [m.get("name", "") for m in data.get("models", [])]

    # -- generation --------------------------------------------------------------------

    async def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        format_schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> str:
        """Send a text prompt and return the completion.

        Args:
            prompt: The user message. Must contain no image data.
            system: Optional system prompt.
            format_schema: JSON schema constraining the response shape (Part 8 uses this).
            options: Extra Ollama options, merged over the defaults.

        Raises:
            ImagePayloadError: if anything in the payload could carry an image.
            OllamaUnavailableError: if the server cannot be reached.
        """
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": self._settings.ollama_keep_alive,
            "options": {
                "temperature": self._settings.llm_temperature,
                "seed": self._settings.llm_seed,
                **(options or {}),
            },
        }
        if system is not None:
            payload["system"] = system
        if format_schema is not None:
            payload["format"] = format_schema

        # The guard runs on the fully assembled payload, after every caller-supplied
        # value has been merged in. Checking earlier would miss injected fields.
        assert_no_image_data(payload)
        assert_text_only_model(self.model)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/api/generate", json=payload)
                response.raise_for_status()
                return str(response.json().get("response", ""))
        except (httpx.HTTPError, OSError) as exc:
            raise OllamaUnavailableError(
                f"Ollama request failed against {self.base_url}: {exc}"
            ) from exc

    # -- embeddings ----------------------------------------------------------------------

    async def embed(self, text: str, *, model: str | None = None) -> list[float]:
        """Return the embedding vector for ``text``.

        Uses ``model`` (default: ``settings.embedding_model``) rather than this client's
        own generation model - `app.triage.embeddings` is the caller, and an embedding
        model is a different kind of model than whatever this instance generates text with.
        Goes through the same image-isolation guard as `generate`: the payload cannot carry
        image data any more than a generation request could.

        Raises:
            OllamaUnavailableError: if the server cannot be reached or the response is
                not shaped as expected.
        """
        embed_model = model or self._settings.embedding_model
        payload: dict[str, Any] = {"model": embed_model, "input": text}
        assert_no_image_data(payload)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/api/embed", json=payload)
                response.raise_for_status()
                data = response.json()
                return [float(v) for v in data["embeddings"][0]]
        except (httpx.HTTPError, OSError, KeyError, IndexError, TypeError) as exc:
            raise OllamaUnavailableError(
                f"Ollama embed request failed against {self.base_url}: {exc}"
            ) from exc


__all__ = ["OllamaClient", "OllamaUnavailableError"]
