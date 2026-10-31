"""Analysis endpoints: upload, poll, stream progress, delete.

Status-code choices worth stating, since they shape the frontend:

* **422** for a rejected upload (corrupt, wrong format, too large). The request was
  well-formed but the file is not usable, and the body carries a specific message.
* **200 with ``state: "rejected"``** for a photo that decoded fine but failed the quality
  gate. That is a *successful analysis with a negative result*, not an error - the pipeline
  did exactly what it should. Conflating the two would make the frontend treat a blurry
  photo as a server fault.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Body, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse

from app.config import get_settings
from app.imaging.validation import MAX_UPLOAD_BYTES, UploadRejected
from app.pipeline.progress import ProgressEvent, progress_channel
from app.services.analysis_service import JobState, analysis_service
from app.storage.session_store import session_store

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/analysis", tags=["analysis"])


def _job_response(job: Any) -> dict[str, Any]:
    return {
        "analysis_id": str(job.analysis_id),
        "state": str(job.state),
        "message": job.message,
        "rejection_code": job.rejection_code,
        "packet": job.packet.model_dump(mode="json") if job.packet else None,
    }


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_analysis(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a photo and start the pipeline.

    Returns 202 with an ``analysis_id``. The client then subscribes to
    ``/analysis/{id}/progress`` and fetches the result from ``/analysis/{id}``.
    """
    settings = get_settings()

    # Read with a hard ceiling rather than trusting Content-Length, which the client
    # controls. Reading one byte past the limit is enough to know it is too big.
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail={
                "code": "too_large",
                "message": (
                    f"That photo is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB. "
                    "Try a smaller version."
                ),
            },
        )

    try:
        job = await analysis_service.submit(data)
    except UploadRejected as exc:
        # The file itself is unusable - distinct from a photo that decodes but is poor.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": str(exc.code), "message": exc.message},
        ) from exc

    logger.info("analysis.created", analysis_id=str(job.analysis_id), bytes=len(data))
    return {"analysis_id": str(job.analysis_id), "state": str(job.state)}


@router.get("/{analysis_id}")
async def get_analysis(analysis_id: UUID) -> dict[str, Any]:
    """Current state and, once finished, the Evidence Packet."""
    job = analysis_service.get(analysis_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "not_found",
                "message": "That analysis no longer exists. Uploads are deleted automatically.",
            },
        )
    return _job_response(job)


@router.get("/{analysis_id}/overlay")
async def get_overlay(analysis_id: UUID) -> FileResponse:
    """The analysed photo with the dog's outline and box drawn on it.

    Showing the user what was actually looked at is the cheapest trust feature in the
    project: a mask that grabbed the sofa instead of the dog is obvious in a glance and
    invisible in a confidence score.

    It is served from the session directory, so it disappears with the rest of the
    session - on delete, or when the TTL sweeper runs.
    """
    path = session_store.paths_for(analysis_id).overlay
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "There is no overlay for that analysis."},
        )
    # no-store: this is a photograph of someone's dog, and the session is ephemeral by
    # design. It must not linger in a browser cache after the user deletes it.
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.post("/{analysis_id}/subject", status_code=status.HTTP_202_ACCEPTED)
async def choose_subject(
    analysis_id: UUID, subject_index: int = Body(..., embed=True, ge=0)
) -> dict[str, Any]:
    """Re-run the analysis about a different dog in the same photo.

    The index refers to ``detection.dog_boxes``, which is ranked and stable for a given
    photo. Progress is republished on the same SSE stream, so the client re-subscribes
    exactly as it does for a fresh upload.
    """
    job = await analysis_service.choose_subject(analysis_id, subject_index)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "not_found",
                "message": "That analysis no longer exists. Uploads are deleted automatically.",
            },
        )
    return _job_response(job)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(analysis_id: UUID) -> None:
    """Delete the photo and result immediately.

    Backs the user-facing 'delete my data' control. The TTL sweeper would remove it
    anyway, but waiting is not an acceptable answer to someone who asked now.
    """
    analysis_service.delete(analysis_id)


@router.get("/{analysis_id}/progress")
async def stream_progress(analysis_id: UUID) -> EventSourceResponse:
    """Stream stage transitions as server-sent events.

    Ends with a ``complete`` event carrying the final state, so the client does not have to
    guess when to fetch the result.
    """
    job = analysis_service.get(analysis_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "not_found"})

    queue = progress_channel.get(analysis_id)

    async def generator() -> AsyncIterator[dict[str, str]]:
        if queue is not None:
            while True:
                try:
                    event: ProgressEvent | None = await asyncio.wait_for(queue.get(), timeout=60.0)
                except TimeoutError:
                    # Never hang a connection open indefinitely; the client can refetch.
                    break
                if event is None:
                    break
                yield {"event": "progress", "data": event.model_dump_json()}

        final = analysis_service.get(analysis_id)
        state = str(final.state) if final else str(JobState.FAILED)
        yield {"event": "complete", "data": f'{{"state":"{state}"}}'}

    return EventSourceResponse(generator())


__all__ = ["router"]
