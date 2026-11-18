from __future__ import annotations

import uuid
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.registry import _health_observation_comparisons, _registry_timeline
from app.db.base import Base
from app.registry.models import (
    DogPhoto,
    RegistryHealthObservationReview,
    Sighting,
)
from app.registry.repository import (
    add_health_observation,
    create_registry_dog,
    review_health_observation,
    utc_now,
)
from app.schemas.evidence import HealthObservation, HealthSign, HealthUrgency
from app.veterinarians.models import Veterinarian


def _evidence(session: Session, public_code: str) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    dog = create_registry_dog(session, public_code=public_code)
    sighting = Sighting(dog_id=dog.id, observed_at=utc_now(), created_at=utc_now())
    session.add(sighting)
    session.flush()
    photo = DogPhoto(
        dog_id=dog.id,
        sighting_id=sighting.id,
        storage_key=f"registry/{dog.id}.png",
        sha256=str(dog.id).replace("-", ""),
        created_at=utc_now(),
    )
    session.add(photo)
    session.flush()
    return dog.id, sighting.id, photo.id


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_observation_is_traceable_and_cross_dog_writes_are_rejected(db_session: Session) -> None:
    dog_a, sighting_a, photo_a = _evidence(db_session, "FUR-HEALTH-A")
    dog_b, _, _ = _evidence(db_session, "FUR-HEALTH-B")
    observation = HealthObservation(
        sign=HealthSign.REDNESS,
        present=True,
        confidence=0.88,
        evidence_note="A red colour change is visible near the left ear.",
        urgency=HealthUrgency.SOON,
    )

    row = add_health_observation(
        db_session,
        dog_id=dog_a,
        photo_id=photo_a,
        sighting_id=sighting_a,
        observation=observation,
        observed_at=datetime(2026, 10, 30),
        model_version="screening-test-v1",
    )
    assert row.dog_id == dog_a
    assert row.photo_id == photo_a
    assert row.sighting_id == sighting_a
    assert row.verification_status == "unconfirmed"

    with pytest.raises(ValueError, match="different registry dog"):
        add_health_observation(
            db_session,
            dog_id=dog_b,
            photo_id=photo_a,
            sighting_id=sighting_a,
            observation=observation,
            observed_at=utc_now(),
        )


def test_review_updates_state_and_preserves_append_only_history(db_session: Session) -> None:
    dog_id, sighting_id, photo_id = _evidence(db_session, "FUR-HEALTH-REVIEW")
    row = add_health_observation(
        db_session,
        dog_id=dog_id,
        photo_id=photo_id,
        sighting_id=sighting_id,
        observation=HealthObservation(sign=HealthSign.WOUND, present=True),
        observed_at=utc_now(),
    )
    confirmed, first_review = review_health_observation(
        db_session,
        observation_id=row.id,
        action="confirm",
        reviewer_role="contributor",
    )
    assert confirmed.verification_status == "user_confirmed"
    disputed, second_review = review_health_observation(
        db_session,
        observation_id=row.id,
        action="dispute",
        reviewer_role="contributor",
        note="The image is too unclear to confirm this sign.",
    )
    assert disputed.verification_status == "disputed"
    assert first_review.id != second_review.id
    assert db_session.query(RegistryHealthObservationReview).count() == 2


def test_only_verified_veterinarian_can_verify(db_session: Session) -> None:
    dog_id, sighting_id, photo_id = _evidence(db_session, "FUR-HEALTH-VET")
    row = add_health_observation(
        db_session,
        dog_id=dog_id,
        photo_id=photo_id,
        sighting_id=sighting_id,
        observation=HealthObservation(sign=HealthSign.SWELLING, present=True),
        observed_at=utc_now(),
    )
    unverified = Veterinarian(
        full_name="Unverified Vet",
        identity_verification_status="unverified",
        clinic_verification_status="unverified",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    verified = Veterinarian(
        full_name="Verified Vet",
        identity_verification_status="verified",
        clinic_verification_status="verified",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    db_session.add_all([unverified, verified])
    db_session.flush()

    with pytest.raises(ValueError, match="verified veterinarian"):
        review_health_observation(
            db_session,
            observation_id=row.id,
            action="vet_verify",
            reviewer_role="veterinarian",
            reviewer_id=unverified.id,
        )
    updated, _ = review_health_observation(
        db_session,
        observation_id=row.id,
        action="vet_verify",
        reviewer_role="veterinarian",
        reviewer_id=verified.id,
    )
    assert updated.verification_status == "vet_verified"
    assert updated.verified_by_veterinarian_id == verified.id


def test_repeat_observation_comparison_reports_change_and_confidence_delta() -> None:
    latest = SimpleNamespace(
        photo_id="latest-photo",
        sign="redness",
        present=True,
        confidence=0.9,
        observed_at=datetime(2026, 11, 2),
    )
    previous = SimpleNamespace(
        photo_id="previous-photo",
        sign="redness",
        present=False,
        confidence=0.6,
        observed_at=datetime(2026, 11, 1),
    )

    pairs = _health_observation_comparisons([latest, previous])

    assert pairs[0][1] is None
    assert pairs[1][1] == {
        "previous_observed_at": "2026-11-02T00:00:00",
        "previous_present": True,
        "confidence_delta": -0.3,
        "state": "changed",
        "previous_evidence_photo_url": f"/api/registry/photos/{latest.photo_id}",
    }


def test_registry_timeline_orders_records_and_preserves_provenance() -> None:
    sighting = SimpleNamespace(
        id="sighting-1", observed_at=datetime(2026, 10, 1), notes="North market",
        location_label="North market", source="community_report", verification_status="unverified",
    )
    observation = SimpleNamespace(
        photo_id="photo-1", observed_at=datetime(2026, 11, 1), sign="redness", present=True,
        source="ai_health_screening", verification_status="user_confirmed", issue_status="monitoring",
    )
    timeline = _registry_timeline(
        sightings=[sighting], health_observations=[observation], care_events=[], veterinary_visits=[],
        photo_by_sighting={"sighting-1": SimpleNamespace(id="photo-2")},
    )

    assert [item["kind"] for item in timeline] == ["health_observation", "sighting"]
    assert timeline[0]["verification_status"] == "user_confirmed"
    assert timeline[1]["photo_url"] == "/api/registry/photos/photo-2"

    timeline = _registry_timeline(
        sightings=[sighting], health_observations=[], care_events=[],
        veterinary_visits=[SimpleNamespace(
            visit_date=date(2026, 10, 15), created_at=datetime(2026, 10, 15),
            diagnosis="Follow-up recorded", source="veterinary_visit", verification_status="verified",
        )], photo_by_sighting={},
    )
    assert [item["kind"] for item in timeline] == ["veterinary_visit", "sighting"]


def test_registry_timeline_includes_care_assistant_checks() -> None:
    check = SimpleNamespace(
        created_at=datetime(2026, 11, 3),
        urgency="urgent_24h",
        source="ai_assessment",
        verification_status="unconfirmed",
    )
    timeline = _registry_timeline(
        sightings=[], health_observations=[], care_events=[], veterinary_visits=[],
        assistant_checks=[check], photo_by_sighting={},
    )

    assert timeline == [{
        "kind": "assistant_check",
        "occurred_at": "2026-11-03T00:00:00",
        "title": "Care assistant check",
        "summary": "Questions answered · urgent 24h urgency",
        "source": "ai_assessment",
        "verification_status": "unconfirmed",
        "photo_url": None,
    }]


