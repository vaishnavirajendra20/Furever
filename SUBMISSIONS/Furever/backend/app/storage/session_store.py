"""Ephemeral, session-scoped image storage.

The project's data decision is that **uploads and conversations do not persist**
(PROJECT_STATE.md section 4.1). Images live only as long as the analysis session and are
then deleted - by explicit request, or by the sweeper when the TTL expires.

That decision is a privacy guarantee, so it is enforced rather than intended:

* Every file lives under a directory named for its ``analysis_id``. Deleting a session is
  one recursive removal, with nothing to miss.
* A background sweeper removes expired sessions even if nothing calls ``delete``.
* Paths are derived from a UUID, never from a user-supplied filename, so there is no path
  traversal surface at all.
* ``tests/test_session_store.py`` proves expiry actually deletes, rather than assuming it.
"""

from __future__ import annotations

import asyncio
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import structlog
from PIL import Image

from app.config import get_settings

logger = structlog.get_logger(__name__)

WORKING_FILENAME = "working.png"
ANALYSIS_FILENAME = "analysis.png"
OVERLAY_FILENAME = "overlay.png"


@dataclass(frozen=True)
class SessionPaths:
    root: Path
    working: Path
    analysis: Path
    overlay: Path


class SessionStore:
    """Filesystem storage for one analysis session's images."""

    def __init__(self, root: Path | None = None, ttl_seconds: int | None = None) -> None:
        settings = get_settings()
        self.root = root or settings.data_dir
        self.ttl_seconds = ttl_seconds if ttl_seconds is not None else settings.session_ttl_seconds
        self.root.mkdir(parents=True, exist_ok=True)

    # -- paths -------------------------------------------------------------------------

    def paths_for(self, analysis_id: UUID) -> SessionPaths:
        # str(UUID) is always 36 safe characters - no traversal is possible regardless of
        # what the client sent, because the client never supplies this value.
        root = self.root / str(analysis_id)
        return SessionPaths(
            root=root,
            working=root / WORKING_FILENAME,
            analysis=root / ANALYSIS_FILENAME,
            overlay=root / OVERLAY_FILENAME,
        )

    def exists(self, analysis_id: UUID) -> bool:
        return self.paths_for(analysis_id).root.is_dir()

    # -- write and read ----------------------------------------------------------------

    def save(self, analysis_id: UUID, working: Image.Image, analysis: Image.Image) -> SessionPaths:
        """Persist the normalised copies for this session.

        PNG rather than JPEG: these are intermediates that later stages measure, and
        re-encoding as JPEG would add compression artefacts to images we are about to
        assess for quality.
        """
        paths = self.paths_for(analysis_id)
        paths.root.mkdir(parents=True, exist_ok=True)
        working.save(paths.working, format="PNG")
        analysis.save(paths.analysis, format="PNG")
        logger.debug("session.saved", analysis_id=str(analysis_id))
        return paths

    def save_overlay(self, analysis_id: UUID, image: Image.Image) -> Path | None:
        """Store the detection/mask overlay the results screen shows.

        It lives in the session directory with the upload, so the TTL sweep and the
        user's delete control already cover it - an image of someone's dog must not
        outlive the analysis it belongs to.

        Returns None, writing nothing, when the session directory is gone. That is not a
        defensive nicety: the pipeline runs in the background, so a user can press
        "Delete this photo" *while* it is running, and a derived write that created its
        own directory would put a picture of their dog back on disk moments after the
        deletion returned success. Only ``save`` may create a session directory.
        """
        paths = self.paths_for(analysis_id)
        if not paths.root.is_dir():
            logger.info("session.overlay_skipped", analysis_id=str(analysis_id), reason="deleted")
            return None
        image.save(paths.overlay, format="PNG")
        return paths.overlay

    def load_analysis_image(self, analysis_id: UUID) -> Image.Image | None:
        paths = self.paths_for(analysis_id)
        if not paths.analysis.is_file():
            return None
        with Image.open(paths.analysis) as img:
            return img.copy()

    def load_pair(self, analysis_id: UUID) -> tuple[Image.Image, Image.Image] | None:
        """The working and analysis copies, or None if the session has been swept."""
        paths = self.paths_for(analysis_id)
        if not (paths.working.is_file() and paths.analysis.is_file()):
            return None
        with Image.open(paths.working) as working, Image.open(paths.analysis) as analysis:
            return working.copy(), analysis.copy()

    # -- deletion ----------------------------------------------------------------------

    def delete(self, analysis_id: UUID) -> bool:
        """Remove a session's directory. True if anything was removed."""
        root = self.paths_for(analysis_id).root
        if not root.is_dir():
            return False
        shutil.rmtree(root, ignore_errors=True)
        logger.info("session.deleted", analysis_id=str(analysis_id))
        return True

    def sweep(self, *, now: float | None = None) -> int:
        """Delete every session older than the TTL. Returns how many were removed.

        Age is taken from the directory's mtime. ``now`` is injectable so the test can
        advance the clock instead of sleeping.
        """
        current = now if now is not None else time.time()
        removed = 0

        if not self.root.is_dir():
            return 0

        for entry in self.root.iterdir():
            if not entry.is_dir():
                continue
            try:
                age = current - entry.stat().st_mtime
            except OSError:
                continue
            if age > self.ttl_seconds:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1

        if removed:
            logger.info("session.swept", removed=removed, ttl_seconds=self.ttl_seconds)
        return removed


session_store = SessionStore()


async def sweeper_loop(store: SessionStore | None = None, interval_seconds: int = 300) -> None:
    """Background task: sweep expired sessions periodically.

    Started in the FastAPI lifespan. Exceptions are caught and logged rather than allowed
    to kill the task - a failed sweep should not silently stop all future sweeps, which is
    exactly how "ephemeral" data quietly becomes permanent.
    """
    target = store or session_store
    while True:
        try:
            await asyncio.sleep(interval_seconds)
            await asyncio.to_thread(target.sweep)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("session.sweep_failed")


__all__ = [
    "SessionPaths",
    "SessionStore",
    "session_store",
    "sweeper_loop",
]
