"""The public identification response hides weak scores without hiding ambiguity."""

from __future__ import annotations

import asyncio
import io

import pytest
from fastapi import UploadFile
from PIL import Image

from app.api import registry


@pytest.mark.parametrize(
    ("scores", "expected_state", "expected_scores"),
    [
        ([1.0, 0.0], "candidates", [1.0]),
        ([0.73, 0.70, 0.1], "needs_confirmation", [0.73, 0.70]),
        ([0.720001, 0.66, 0.659999], "candidates", [0.720001, 0.66]),
        ([0.71, 0.70], "new_or_uncertain", []),
    ],
)
def test_identification_response_filters_only_weak_candidates(
    monkeypatch: pytest.MonkeyPatch,
    scores: list[float],
    expected_state: str,
    expected_scores: list[float],
) -> None:
    class FakeSession:
        def close(self) -> None:
            pass

    async def fake_prepare(_image: Image.Image) -> tuple[list[float], float]:
        return [1.0], 0.98

    candidates = [{"dog_id": str(index), "score": score} for index, score in enumerate(scores)]
    monkeypatch.setattr(registry, "SessionLocal", FakeSession)
    monkeypatch.setattr(registry, "_prepare_registry_image", fake_prepare)
    monkeypatch.setattr(registry, "_rank_matches", lambda *_args, **_kwargs: candidates)
    raw = io.BytesIO()
    Image.new("RGB", (64, 64), "orange").save(raw, format="PNG")
    upload = UploadFile(filename="test.png", file=io.BytesIO(raw.getvalue()))

    response = asyncio.run(registry.match_registry_photo(file=upload, top_k=5))

    assert response["state"] == expected_state
    assert [item["score"] for item in response["candidates"]] == expected_scores
