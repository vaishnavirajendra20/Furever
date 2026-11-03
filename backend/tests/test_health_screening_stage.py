from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.pipeline.context import PipelineContext
from app.pipeline.stages.health_screening import HealthScreeningStage
from app.schemas.evidence import HealthObservation, HealthScreeningStatus, HealthSign, ImageQuality


def _context(*, degraded: bool = False) -> PipelineContext:
    context = PipelineContext()
    context.packet.image_quality = ImageQuality(usable=True, degraded=degraded)
    context.artifacts["dog_crop"] = object()
    context.artifacts["subject_quality"] = object()
    return context


def test_default_screening_abstains_without_claiming_a_sign() -> None:
    context = HealthScreeningStage()(_context())
    assert context.packet.health_observations == []
    assert context.packet.health_screening_status is HealthScreeningStatus.UNCERTAIN
    assert any("not a diagnosis" in warning for warning in context.packet.warnings)


def test_predictor_observation_is_written_to_evidence_packet() -> None:
    stage = HealthScreeningStage(
        lambda _: [HealthObservation(sign=HealthSign.SWELLING, present=True, confidence=0.84)],
        checkpoint_approved=True,
    )
    context = stage(_context())
    assert context.packet.health_observations[0].sign is HealthSign.SWELLING
    assert context.packet.health_observations[0].confidence == 0.84
    assert context.packet.health_screening_status is HealthScreeningStatus.VISIBLE_SIGN_DETECTED


def test_degraded_quality_forces_abstention() -> None:
    called = False

    def predictor(_: object) -> list[HealthObservation]:
        nonlocal called
        called = True
        return [HealthObservation(sign=HealthSign.WOUND, present=True)]

    context = HealthScreeningStage(predictor, checkpoint_approved=True)(_context(degraded=True))
    assert called is False
    assert context.packet.health_observations == []
    assert context.packet.health_screening_status is HealthScreeningStatus.INSUFFICIENT_EVIDENCE


def test_invalid_predictor_output_is_rejected_at_boundary() -> None:
    stage = HealthScreeningStage(
        lambda _: [{"sign": "wound", "present": True, "confidence": 2}],
        checkpoint_approved=True,
    )
    with pytest.raises(ValidationError):
        stage(_context())


def test_present_observation_with_bad_quality_is_rejected() -> None:
    stage = HealthScreeningStage(
        lambda _: [
            HealthObservation(
                sign=HealthSign.WOUND,
                present=True,
                quality_sufficient=False,
            )
        ],
        checkpoint_approved=True,
    )
    with pytest.raises(ValidationError):
        stage(_context())


def test_non_list_predictor_output_is_rejected() -> None:
    stage = HealthScreeningStage(
        lambda _: {"sign": "wound"},  # type: ignore[arg-type]
        checkpoint_approved=True,
    )
    with pytest.raises(ValueError, match="list or None"):
        stage(_context())


def test_injected_predictor_stays_abstaining_without_release_gate() -> None:
    called = False

    def predictor(_: object) -> list[HealthObservation]:
        nonlocal called
        called = True
        return [HealthObservation(sign=HealthSign.WOUND, present=True)]

    context = HealthScreeningStage(predictor)(_context())
    assert called is False
    assert context.packet.health_observations == []
    assert context.packet.health_screening_status is HealthScreeningStatus.UNCERTAIN
    assert any("approved checkpoint" in warning for warning in context.packet.warnings)
