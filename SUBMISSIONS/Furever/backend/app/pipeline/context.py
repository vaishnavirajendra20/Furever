"""The object that flows through the CV pipeline.

``PipelineContext`` is the mutable working state stages read and write. It holds the image
and intermediate tensors alongside the ``EvidencePacket`` being assembled.

Note the asymmetry, which is deliberate and load-bearing: the context contains pixels, the
packet does not. Only ``context.packet`` ever crosses into the reasoning layer. Nothing in
this class should ever be handed to ``app.llm``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from app.schemas.evidence import EvidencePacket, ImageQuality


@dataclass
class PipelineContext:
    """Working state for one analysis run.

    Attributes:
        analysis_id: Correlates the run across logs, SSE events and storage.
        source_path: Where the uploaded image lives on disk. Session-scoped and deleted
            on session end - see the ephemeral-data decision in PROJECT_STATE.md.
        artifacts: Stage outputs that are not part of the packet - arrays, masks, crops,
            tensors. Keyed by a stage-defined name. Never serialised, never sent anywhere.
        packet: The evidence being assembled. This is the only part that leaves the
            CV domain.
        aborted: Set when a stage decides the run cannot usefully continue (unusable
            image, no dog found). Remaining stages are skipped; this is a normal
            outcome, not an error.
    """

    analysis_id: UUID = field(default_factory=uuid4)
    source_path: Path | None = None
    artifacts: dict[str, Any] = field(default_factory=dict)
    packet: EvidencePacket = field(
        default_factory=lambda: EvidencePacket(image_quality=ImageQuality(usable=True))
    )
    aborted: bool = False
    abort_reason: str | None = None
    rejection_code: str | None = None

    def abort(self, reason: str, code: str | None = None) -> None:
        """Stop the run cleanly and record why, for the user-facing message."""
        self.aborted = True
        self.abort_reason = reason
        self.rejection_code = code
        self.packet.warnings.append(reason)

    def mark_complete(self, stage_name: str) -> None:
        if stage_name not in self.packet.stages_completed:
            self.packet.stages_completed.append(stage_name)

    def warn(self, message: str) -> None:
        self.packet.warnings.append(message)

    def release_artifacts(self) -> None:
        """Drop intermediate data once the packet is assembled.

        Called before the reasoning phase. Frees CPU and GPU memory, and removes any
        possibility of pixels travelling further down the request.
        """
        self.artifacts.clear()


__all__ = ["PipelineContext"]
