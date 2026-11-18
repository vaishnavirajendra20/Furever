"""Health and version endpoints.

``/health`` is deliberately thorough. On this project the interesting failures are
environmental - CUDA missing, Ollama not running, the database unreachable - and a
one-word "ok" would hide exactly the things that break.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from app.config import get_settings
from app.db.base import engine
from app.llm.client import OllamaClient
from app.observability import request_metrics
from app.pipeline.model_manager import device_summary
from app.schemas.evidence import SCHEMA_VERSION

router = APIRouter(tags=["system"])


@router.get("/health")
async def health() -> dict[str, Any]:
    """Report the status of every external dependency.

    Always returns 200. A dependency being down is information, not a server error -
    the frontend renders it rather than treating it as a failed request.
    """
    settings = get_settings()

    database: dict[str, Any]
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = {"ok": True}
    except Exception as exc:  # noqa: BLE001 - reporting, not handling
        database = {"ok": False, "error": str(exc)}

    client = OllamaClient()
    ollama_up = await client.is_available()
    ollama: dict[str, Any] = {"ok": ollama_up, "url": client.base_url, "model": client.model}
    if ollama_up:
        try:
            available = await client.list_models()
            ollama["models"] = available
            ollama["model_pulled"] = any(m.startswith(client.model.split(":")[0]) for m in available)
        except Exception as exc:  # noqa: BLE001
            ollama["error"] = str(exc)

    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "evidence_schema_version": SCHEMA_VERSION,
        "database": database,
        "compute": device_summary(),
        "ollama": ollama,
    }


@router.get("/version")
async def version() -> dict[str, str]:
    settings = get_settings()
    return {
        "version": settings.version,
        "evidence_schema_version": SCHEMA_VERSION,
    }


@router.get("/metrics")
async def metrics() -> dict[str, int | float]:
    """Return bounded in-process metrics for local performance and failure checks."""
    return request_metrics.snapshot()


__all__ = ["router"]
