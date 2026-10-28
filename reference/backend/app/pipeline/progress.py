"""Progress events and the per-analysis fan-out channel.

Lives in the pipeline layer rather than the API layer because the pipeline produces these
events; the API merely streams them.

In-process queues are sufficient: the pipeline runs in the same process as the API
(PROJECT_ROADMAP.md section 2.1). A broker would only be needed for multi-worker hosting,
which is a Part 11 concern.
"""

from __future__ import annotations

import asyncio
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

StageState = Literal["pending", "running", "done", "skipped", "failed"]


class ProgressEvent(BaseModel):
    """One stage transition."""

    analysis_id: UUID | None = None
    stage: str
    label: str
    state: StageState
    detail: str | None = None


class ProgressChannel:
    """Per-analysis event queues.

    The queue is created when the analysis starts, not when a client subscribes, so events
    emitted before the browser opens its EventSource are buffered rather than lost. Without
    that, a fast pipeline would routinely finish before the client connected and the UI
    would sit on an empty progress list.
    """

    def __init__(self) -> None:
        self._queues: dict[UUID, asyncio.Queue[ProgressEvent | None]] = {}

    def open(self, analysis_id: UUID) -> asyncio.Queue[ProgressEvent | None]:
        queue: asyncio.Queue[ProgressEvent | None] = asyncio.Queue()
        self._queues[analysis_id] = queue
        return queue

    def get(self, analysis_id: UUID) -> asyncio.Queue[ProgressEvent | None] | None:
        return self._queues.get(analysis_id)

    def publish_threadsafe(self, loop: asyncio.AbstractEventLoop, event: ProgressEvent) -> None:
        """Publish from a worker thread.

        The pipeline runs via ``asyncio.to_thread``, so it cannot touch the queue directly -
        asyncio primitives are not thread-safe. ``call_soon_threadsafe`` hands the work back
        to the event loop.
        """
        if event.analysis_id is None:
            return
        queue = self._queues.get(event.analysis_id)
        if queue is None:
            return
        loop.call_soon_threadsafe(queue.put_nowait, event)

    def close(self, loop: asyncio.AbstractEventLoop, analysis_id: UUID) -> None:
        """Signal end-of-stream. The sentinel None terminates the SSE generator."""
        queue = self._queues.get(analysis_id)
        if queue is not None:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    def discard(self, analysis_id: UUID) -> None:
        self._queues.pop(analysis_id, None)


progress_channel = ProgressChannel()


__all__ = ["ProgressChannel", "ProgressEvent", "StageState", "progress_channel"]
