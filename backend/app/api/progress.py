"""Pipeline metadata endpoint.

The per-analysis progress stream lives in ``app.api.analysis``. This module exposes the
stage list so the UI can render the full sequence before analysis starts, rather than
having stages pop into existence one by one.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.services.analysis_service import analysis_service

router = APIRouter(tags=["pipeline"])


@router.get("/pipeline/stages")
async def pipeline_stages() -> list[dict[str, str]]:
    """The stages this build will run, in order, with UI labels."""
    return analysis_service.stage_list


__all__ = ["router"]
