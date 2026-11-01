"""Contract tests for the Evidence Packet.

The packet is the interface between the CV pipeline and the reasoning layer. Everything
built in Parts 2 through 9 depends on its shape, so it is tested before any of them exist.
"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.schemas.evidence import (
    SCHEMA_VERSION,
    BreedCandidate,
    BreedDecision,
    BreedPrediction,
    Detection,
    EvidencePacket,
    HealthObservation,
    HealthSign,
    ImageQuality,
    Morphometrics,
    QualityIssue,
)


def test_minimal_packet_is_valid() -> None:
    packet = EvidencePacket(image_quality=ImageQuality(usable=True))
    assert packet.schema_version == SCHEMA_VERSION
    assert packet.analysis_id is not None
    assert packet.breed_prediction is None


def test_round_trip_preserves_content() -> None:
    original = EvidencePacket(
        image_quality=ImageQuality(usable=True, width=1920, height=1080),
        detection=Detection(animal_present=True, is_dog=True, dog_confidence=0.97, dog_count=1),
        breed_prediction=BreedPrediction(
            top_1=BreedCandidate(breed="beagle", probability=0.68),
            decision=BreedDecision.CONFIDENT,
        ),
    )
    restored = EvidencePacket.model_validate(json.loads(original.model_dump_json()))
    assert restored.analysis_id == original.analysis_id
    assert restored.detection is not None
    assert restored.detection.dog_confidence == 0.97
    assert restored.breed_prediction is not None
    assert restored.breed_prediction.top_1 is not None
    assert restored.breed_prediction.top_1.breed == "beagle"


def test_unknown_field_is_rejected() -> None:
    """extra='forbid' - a typo must fail loudly rather than vanish silently."""
    with pytest.raises(ValidationError):
        EvidencePacket.model_validate(
            {"image_quality": {"usable": True}, "bredd_prediction": {}}
        )


@pytest.mark.parametrize("bad", [-0.1, 1.1, 42.0])
def test_probabilities_are_bounded(bad: float) -> None:
    with pytest.raises(ValidationError):
        BreedCandidate(breed="beagle", probability=bad)


def test_unmeasured_values_are_none_not_zero() -> None:
    """The distinction the whole reasoning layer depends on.

    A ratio of 0.0 and 'could not measure' mean entirely different things. The default
    must be None so an unmeasured field can never be mistaken for a measured zero.
    """
    morph = Morphometrics()
    assert morph.height_to_length_ratio is None
    assert morph.muzzle_to_skull_ratio is None
    assert morph.confidence == {}


def test_default_decision_is_conservative() -> None:
    """An unpopulated prediction must not read as confident."""
    assert BreedPrediction().decision is BreedDecision.INSUFFICIENT_EVIDENCE
    assert BreedPrediction().calibrated is False
    assert BreedPrediction().possible_mixed_breed is False


def test_quality_issues_use_the_controlled_vocabulary() -> None:
    quality = ImageQuality(usable=False, issues=[QualityIssue.BLURRY, QualityIssue.TOO_SMALL])
    assert QualityIssue.BLURRY in quality.issues
    with pytest.raises(ValidationError):
        ImageQuality(usable=False, issues=["a bit fuzzy"])


def test_json_schema_exports() -> None:
    """The schema must be exportable - the frontend's types are generated from it."""
    schema = EvidencePacket.model_json_schema()
    assert schema["title"] == "EvidencePacket"
    assert "image_quality" in schema["properties"]
    assert "$defs" in schema


def test_warnings_accumulate() -> None:
    packet = EvidencePacket(image_quality=ImageQuality(usable=True))
    packet.warnings.append("pose confidence low for muzzle landmarks")
    assert len(packet.warnings) == 1


def test_health_observations_are_observations_not_diagnoses() -> None:
    packet = EvidencePacket(
        image_quality=ImageQuality(usable=True),
        health_observations=[
            HealthObservation(
                sign=HealthSign.REDNESS,
                present=True,
                confidence=0.81,
                location="left ear flap",
                evidence_note="red colour change visible in the image",
                possible_explanations=["irritation or another cause; not determined from image"],
                urgency="soon",
            )
        ],
    )
    assert packet.health_observations[0].sign is HealthSign.REDNESS
    assert packet.health_observations[0].present is True


def test_health_observation_rejects_unbounded_confidence_and_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        HealthObservation(sign=HealthSign.WOUND, present=True, confidence=1.1)
    with pytest.raises(ValidationError):
        HealthObservation(sign=HealthSign.WOUND, present=True, diagnosis="infection")


def test_health_taxonomy_contains_the_documented_observable_signs() -> None:
    assert {item.value for item in HealthSign} == {
        "hair_loss",
        "redness",
        "crusting",
        "scaling",
        "wound",
        "swelling",
        "discharge",
        "eye_change",
        "ear_change",
        "visible_parasite",
        "body_condition_concern",
        "mobility_posture",
    }


@pytest.mark.parametrize(
    "text",
    [
        "This is an infection and should be treated with antibiotics.",
        "Give 5 mg of medicine twice daily.",
        "The image confirms mange; apply the prescribed cream.",
        "This is definitely a fracture.",
    ],
)
def test_health_observation_rejects_diagnosis_and_treatment_claims(text: str) -> None:
    with pytest.raises(ValidationError):
        HealthObservation(sign=HealthSign.WOUND, present=True, evidence_note=text)
    with pytest.raises(ValidationError):
        HealthObservation(sign=HealthSign.WOUND, present=True, possible_explanations=[text])
