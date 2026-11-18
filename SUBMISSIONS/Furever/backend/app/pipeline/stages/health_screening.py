"""Conservative visible-sign screening stage (Part 9).

The stage boundary is usable before a trained checkpoint exists: a predictor may emit only
validated Part 7 observations, and the default predictor abstains. This prevents an
unmeasured placeholder or a disease guess from entering the Evidence Packet.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.schemas.evidence import HealthObservation, HealthScreeningStatus

Predictor = Callable[[Any], list[HealthObservation] | None]


def abstain(_: Any) -> list[HealthObservation]:
    """Safe default until a measured, held-out health model is installed."""
    return []


class HealthScreeningStage(PipelineStage):
    name = "health_screening"
    label = "Checking for visible health signs"
    version = "1.0"
    requires = ("dog_crop", "subject_quality")
    provides = ("health_observations",)
    needs_gpu = False

    def __init__(self, predictor: Predictor = abstain, *, checkpoint_approved: bool = False) -> None:
        self.predictor = predictor
        self.checkpoint_approved = checkpoint_approved

    def run(self, context: PipelineContext) -> PipelineContext:
        quality = context.packet.image_quality
        if not quality.usable or quality.degraded:
            context.packet.health_observations = []
            context.packet.health_screening_status = HealthScreeningStatus.INSUFFICIENT_EVIDENCE
            context.warn("Health screening abstained because image quality is insufficient.")
            return context

        # A predictor can be injected for tests or a future measured release, but it must
        # never become active in production merely because a callable was configured.
        # Part 8 has not approved a frozen observation-only manifest yet.
        if not self.checkpoint_approved:
            context.packet.health_observations = []
            context.packet.health_screening_status = HealthScreeningStatus.UNCERTAIN
            context.warn(
                "Health screening abstained because no approved checkpoint is available; "
                "this is not a diagnosis."
            )
            return context

        observations = self.predictor(context.artifacts["dog_crop"])
        if observations is None:
            context.packet.health_observations = []
            context.packet.health_screening_status = HealthScreeningStatus.UNCERTAIN
            context.warn("Health screening abstained because there is not enough evidence.")
            return context
        if not isinstance(observations, list):
            raise ValueError("health screening predictor must return a list or None")

        # Re-validate at the stage boundary so a model cannot smuggle arbitrary fields or
        # out-of-range values into the packet.
        context.packet.health_observations = [
            HealthObservation.model_validate(item.model_dump() if isinstance(item, HealthObservation) else item)
            for item in observations
        ]
        if not context.packet.health_observations:
            context.packet.health_screening_status = HealthScreeningStatus.UNCERTAIN
            context.warn("No visible health sign was detected; this is not a diagnosis.")
        elif any(item.present for item in context.packet.health_observations):
            context.packet.health_screening_status = HealthScreeningStatus.VISIBLE_SIGN_DETECTED
        else:
            context.packet.health_screening_status = HealthScreeningStatus.UNCERTAIN
        return context


__all__ = ["HealthScreeningStage", "abstain"]
