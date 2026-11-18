"""FastAPI application entry point.

Run with::

    uvicorn app.main:app --reload

or use ``scripts/dev.ps1`` from the repository root, which starts the backend, the
frontend and Ollama together.
"""

from __future__ import annotations

import asyncio
import sys
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import (
    analysis,
    assessments,
    dogs,
    extractions,
    governance,
    health,
    integration,
    lost_found,
    medications,
    moods,
    owners,
    private_veterinarians,
    progress,
    registry,
    scans,
    triage,
    vet,
    veterinarians,
    visits,
)
from app.config import get_settings
from app.logging_config import configure_logging
from app.observability import request_metrics
from app.pipeline.model_manager import device_summary, model_manager
from app.storage.session_store import session_store, sweeper_loop

logger = structlog.get_logger(__name__)

# The default Proactor loop can block while creating its self-pipe in the managed Windows
# desktop environment used for local development. Selector is fully supported by FastAPI
# and keeps multipart/model requests responsive on Windows as well as Linux.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    # Sweep once at startup: a crash or a restart can leave sessions behind, and
    # "ephemeral" has to survive process death to mean anything.
    swept = session_store.sweep()
    sweeper = asyncio.create_task(sweeper_loop())

    logger.info(
        "app.startup", version=settings.version, compute=device_summary(), swept_on_start=swept
    )
    yield

    sweeper.cancel()
    with suppress(asyncio.CancelledError):
        await sweeper
    # Never leave models on the GPU across a restart - with 6 GB, a stale allocation
    # is the difference between the next run working and an out-of-memory error.
    model_manager.release_all()
    logger.info("app.shutdown")


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=(
        "AI-assisted dog identification and veterinary support. "
        "The computer-vision pipeline identifies the breed; the LLM verifies and reasons "
        "over structured evidence and never receives the image."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def collect_request_metrics(request: Request, call_next):
    started = time.perf_counter()
    try:
        response = await call_next(request)
        request_metrics.record((time.perf_counter() - started) * 1000, error=response.status_code >= 500)
        return response
    except Exception:
        request_metrics.record((time.perf_counter() - started) * 1000, error=True)
        raise

# --- error shape ----------------------------------------------------------------------
#
# Every failure leaves this application as {"detail": {"code", "message"}}, where message
# is a sentence written for a person. The frontend renders that message directly, so a
# response that does not carry one becomes generic copy on the user's screen - which
# UI_SPEC.md section 7 forbids, and which is exactly what "Request to /analysis failed"
# was. FastAPI's own error responses do not use this shape, so they are converted here.


def _problem(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"detail": {"code": code, "message": message}}
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """FastAPI reports these as a list of field errors, which is developer-facing.

    The user cannot act on "body.file: Field required" - and by the time they see it, the
    honest advice is to pick the photo again.
    """
    logger.warning("request.invalid", path=request.url.path, errors=exc.errors()[:3])
    return _problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "bad_request",
        "That photo could not be sent for analysis. Please choose it again.",
    )


# Registered against Starlette's class, not FastAPI's subclass: an unmatched route or a
# wrong method is raised by the router itself, and only the base class catches those too.
@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Pass through details this application authored; give copy to the ones it did not."""
    detail = exc.detail
    if isinstance(detail, dict) and "message" in detail:
        return JSONResponse(
            status_code=exc.status_code, content={"detail": detail}, headers=exc.headers
        )

    # Starlette's own 404s and 405s arrive as plain strings, which are not user copy.
    message = (
        "That page does not exist."
        if exc.status_code == status.HTTP_404_NOT_FOUND
        else "That request could not be handled. Please try again."
    )
    return _problem(exc.status_code, "http_error", message)


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """A bug, not a user problem. Log it in full; tell the user something true and short.

    Without this, an unhandled exception returns FastAPI's {"detail": "Internal Server
    Error"} - no message field, so the frontend would fall back to generic copy.
    """
    logger.exception("request.unhandled_error", path=request.url.path, error=str(exc))
    return _problem(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "internal_error",
        "Something went wrong on the server while handling that photo. Please try again.",
    )


app.include_router(health.router)
app.include_router(integration.router)
app.include_router(governance.router)
app.include_router(progress.router)
app.include_router(analysis.router)
app.include_router(triage.router)
app.include_router(vet.router)
app.include_router(dogs.router)
app.include_router(owners.router)
app.include_router(private_veterinarians.router)
app.include_router(lost_found.router)
app.include_router(visits.router)
app.include_router(medications.router)
app.include_router(moods.router)
app.include_router(assessments.router)
app.include_router(scans.router)
app.include_router(extractions.router)
app.include_router(veterinarians.router)
app.include_router(registry.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.version,
        "docs": "/docs",
        "health": "/health",
    }


__all__ = ["app"]
