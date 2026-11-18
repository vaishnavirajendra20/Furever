"""Orchestrates one analysis: validate, normalise, store, run the pipeline, report.

Split of responsibility, and the reason for it:

* **Validation and normalisation happen synchronously**, inside the request. They are fast
  (milliseconds) and their failures are the user's problem to fix right now - a corrupt or
  oversized file should come back as an immediate, specific error rather than as a job that
  the client has to poll only to learn it was rejected.
* **The pipeline runs as a background task.** Today it is only the quality gate and takes
  under a second; by Part 6 it will be several seconds of GPU work. Building the async
  path now means Parts 3 to 6 add stages without reshaping the API.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

import structlog

from app.imaging.normalize import normalise
from app.imaging.validation import validate_upload
from app.pipeline.context import PipelineContext
from app.pipeline.progress import ProgressEvent, progress_channel
from app.pipeline.runner import PipelineRunner
from app.pipeline.stages.appearance import AppearanceStage
from app.pipeline.stages.breed import BreedStage
from app.pipeline.stages.depth import DepthStage
from app.pipeline.stages.detection import DetectionStage
from app.pipeline.stages.health_screening import HealthScreeningStage
from app.pipeline.stages.pose import PoseStage
from app.pipeline.stages.quality import QualityStage
from app.pipeline.stages.segmentation import SegmentationStage
from app.pipeline.stages.subject_quality import SubjectQualityStage
from app.schemas.evidence import EvidencePacket
from app.storage.session_store import session_store

logger = structlog.get_logger(__name__)


class JobState(StrEnum):
    RUNNING = "running"
    COMPLETE = "complete"
    REJECTED = "rejected"
    """The pipeline ran and decided the photo is unusable. A normal outcome, not a failure."""
    FAILED = "failed"
    """Something went wrong. A bug, not a user problem."""


@dataclass
class AnalysisJob:
    analysis_id: UUID
    state: JobState = JobState.RUNNING
    packet: EvidencePacket | None = None
    message: str | None = None
    rejection_code: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


def build_pipeline() -> PipelineRunner:
    """The stage sequence.

    Parts 5 and 6 append to this list. Ordering is validated at construction.

    Note the shape of it: the cheap frame-level gate runs first and rejects hopeless
    photos before any model loads, and the subject-level quality re-check runs before the
    feature stages, because until the dog has been found and outlined there is no subject
    to measure.

    Pose runs before appearance because it produces the contour features - ear shape and
    tail carriage - that appearance reports, and because view and posture gate what
    morphometrics is allowed to measure. Breed identification only needs the segmentation
    crop, not Part 4's output (PROJECT_STATE.md section 3), but runs after appearance so
    it is ready to read those features too if a future fusion experiment ever needs them.
    Depth runs last and is a no-op unless ``depth_enabled`` is set; see
    PROJECT_ROADMAP.md section 5.4.
    """
    return PipelineRunner(
        [
            QualityStage(),
            DetectionStage(),
            SegmentationStage(),
            SubjectQualityStage(),
            PoseStage(),
            AppearanceStage(),
            BreedStage(),
            HealthScreeningStage(),
            DepthStage(),
        ]
    )


class AnalysisService:
    def __init__(self) -> None:
        self._jobs: dict[UUID, AnalysisJob] = {}
        self._runner = build_pipeline()
        # asyncio holds only a weak reference to a running task, so a task nobody keeps
        # can be garbage-collected mid-flight and simply vanish. Holding it here until it
        # finishes is the documented way to avoid that.
        self._tasks: set[asyncio.Task[None]] = set()
        # The newest run for each analysis. Re-running with a different subject starts a
        # second pipeline over the same analysis id, and without this the first one to
        # finish would close the shared progress stream and report its own result - so a
        # client watching the second run would be told "finished" while it was still
        # going, then read state "running" and treat a healthy analysis as an error.
        self._current_run: dict[UUID, UUID] = {}

    @property
    def stage_list(self) -> list[dict[str, str]]:
        return self._runner.stage_list

    def get(self, analysis_id: UUID) -> AnalysisJob | None:
        return self._jobs.get(analysis_id)

    def delete(self, analysis_id: UUID) -> bool:
        """Remove the job and its images. Backs the user's 'delete my data' control.

        A pipeline may still be running for this analysis - the user can press delete
        while it works. Dropping the run token is what tells that run, when it finishes,
        that its output is unwanted and its session directory must not come back.
        """
        self._current_run.pop(analysis_id, None)
        removed_files = session_store.delete(analysis_id)
        removed_job = self._jobs.pop(analysis_id, None) is not None
        progress_channel.discard(analysis_id)
        return removed_files or removed_job

    async def submit(self, data: bytes) -> AnalysisJob:
        """Validate, normalise and store an upload, then start the pipeline.

        Raises:
            UploadRejected: for anything that fails validation or cannot be decoded.
        """
        # Synchronous and fast. Raises UploadRejected, which the router turns into a 422
        # with a specific message.
        upload = validate_upload(data)
        normalised = await asyncio.to_thread(normalise, upload)

        analysis_id = uuid4()
        await asyncio.to_thread(
            session_store.save, analysis_id, normalised.working, normalised.analysis
        )

        job = AnalysisJob(analysis_id=analysis_id)
        self._jobs[analysis_id] = job
        run_token = uuid4()
        self._current_run[analysis_id] = run_token

        context = PipelineContext(analysis_id=analysis_id)
        context.source_path = session_store.paths_for(analysis_id).working
        context.artifacts["analysis_image"] = normalised.analysis
        context.artifacts["working_image"] = normalised.working
        context.artifacts["original_width"] = normalised.original_width
        context.artifacts["original_height"] = normalised.original_height

        if normalised.was_rotated:
            context.warn("The photo was rotated to match its orientation tag.")

        # Open the queue before starting work so no early event is lost.
        progress_channel.open(analysis_id)
        loop = asyncio.get_running_loop()

        task = asyncio.create_task(self._run(job, context, loop, run_token))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return job

    async def choose_subject(self, analysis_id: UUID, subject_index: int) -> AnalysisJob | None:
        """Re-run the analysis about a different dog in the same photo.

        Multiple dogs must never be resolved silently (PROJECT_ROADMAP.md Part 3, task 4),
        so the user can pick. Re-running the whole pipeline rather than resuming from the
        detection is deliberate: it is a second or two of GPU work, and every stage after
        the choice depends on it, so a resume would be a second code path producing a
        packet that is meant to be identical. One path, one result.
        """
        previous = self._jobs.get(analysis_id)
        if previous is None:
            return None

        images = await asyncio.to_thread(session_store.load_pair, analysis_id)
        if images is None:
            return None
        working, analysis = images

        job = AnalysisJob(analysis_id=analysis_id)
        self._jobs[analysis_id] = job
        run_token = uuid4()
        self._current_run[analysis_id] = run_token

        context = PipelineContext(analysis_id=analysis_id)
        context.source_path = session_store.paths_for(analysis_id).working
        context.artifacts["analysis_image"] = analysis
        context.artifacts["working_image"] = working
        # The original upload's dimensions, carried over rather than re-derived. The
        # working copy has already had its EXIF rotation applied, so measuring it here
        # would report 800x1200 for a photo the user knows as 1200x800 - a number on
        # screen that silently changes when they switch to a different dog.
        original = previous.packet.image_quality if previous.packet else None
        context.artifacts["original_width"] = (original and original.width) or working.width
        context.artifacts["original_height"] = (original and original.height) or working.height
        context.artifacts["forced_subject_index"] = subject_index

        progress_channel.open(analysis_id)
        loop = asyncio.get_running_loop()
        task = asyncio.create_task(self._run(job, context, loop, run_token))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return job

    async def _run(
        self,
        job: AnalysisJob,
        context: PipelineContext,
        loop: asyncio.AbstractEventLoop,
        run_token: UUID,
    ) -> None:
        def is_current() -> bool:
            """False once this run has been superseded, or the analysis deleted."""
            return self._current_run.get(job.analysis_id) == run_token

        def publish(stage: str, label: str, state: str) -> None:
            if not is_current():
                return
            progress_channel.publish_threadsafe(
                loop,
                ProgressEvent(
                    analysis_id=job.analysis_id,
                    stage=stage,
                    label=label,
                    state=state,  # type: ignore[arg-type]
                ),
            )

        try:
            result = await asyncio.to_thread(self._runner.run, context, publish)
        except Exception as exc:
            job.state = JobState.FAILED
            job.message = "The analysis could not be completed. Please try again."
            logger.exception("analysis.failed", analysis_id=str(job.analysis_id), error=str(exc))
        else:
            job.packet = result.packet
            if result.aborted:
                job.state = JobState.REJECTED
                job.message = result.abort_reason
                job.rejection_code = result.rejection_code
            else:
                job.state = JobState.COMPLETE
                job.message = None
                job.rejection_code = None
        finally:
            # Intermediate images are dropped as soon as the packet exists. Nothing
            # image-shaped travels further down the request.
            context.release_artifacts()

            if is_current():
                self._current_run.pop(job.analysis_id, None)
                progress_channel.close(loop, job.analysis_id)
            else:
                # Superseded, or deleted while running. Say nothing on a stream that now
                # belongs to someone else, and sweep up anything this run wrote after the
                # deletion - the user asked for it to be gone and got a 204 saying it was.
                logger.info("analysis.run_discarded", analysis_id=str(job.analysis_id))
                if job.analysis_id not in self._jobs:
                    session_store.delete(job.analysis_id)


analysis_service = AnalysisService()


__all__ = ["AnalysisJob", "AnalysisService", "JobState", "analysis_service", "build_pipeline"]
