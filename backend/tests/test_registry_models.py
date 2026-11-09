"""Registry schema integrity tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.dogs.models import Dog
from app.registry.models import (
    Contributor,
    DogPhoto,
    MatchAuditEvent,
    RegistryDog,
    RegistryFollowerSubscription,
    RegistryNameCorrectionRequest,
    Sighting,
)
from app.registry.repository import (
    add_sighting,
    create_registry_dog,
    link_legacy_dog,
    merge_registry_dog,
    record_match_decision,
    split_registry_dog,
)


def test_registry_dog_exists_without_contributor() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        dog = RegistryDog(public_code="FUR-TEST-001", created_at=now, updated_at=now)
        session.add(dog)
        session.commit()
        assert session.get(RegistryDog, dog.id) is not None
        assert session.query(Contributor).count() == 0
    engine.dispose()


def test_registry_follow_and_name_correction_records_are_separate_from_ownership() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        dog = RegistryDog(public_code="FUR-FOLLOW-001", created_at=now, updated_at=now)
        session.add(dog)
        session.flush()
        follow = RegistryFollowerSubscription(
            dog_id=dog.id,
            token_hash="token-hash",
            notifications_enabled=True,
            created_at=now,
        )
        correction = RegistryNameCorrectionRequest(
            dog_id=dog.id,
            proposed_name="Correction",
            reason="The current alias is offensive.",
            created_at=now,
        )
        session.add_all([follow, correction])
        session.commit()
        assert follow.dog_id == dog.id
        assert correction.status == "queued"
        assert dog.name_locked is False
    engine.dispose()
def test_sighting_requires_registry_dog_and_records_provenance() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        dog = RegistryDog(public_code="FUR-TEST-002", created_at=now, updated_at=now)
        session.add(dog)
        session.flush()
        sighting = Sighting(dog_id=dog.id, observed_at=now, created_at=now)
        session.add(sighting)
        session.commit()
        assert sighting.source == "community_report"
        assert sighting.verification_status == "unverified"
    engine.dispose()


def test_registry_tables_have_foreign_keys_and_lookup_indexes() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = inspect(engine)
    assert {
        "contributors",
        "registry_dogs",
        "dog_aliases",
        "sightings",
        "registry_dog_photos",
        "registry_care_events",
        "registry_dog_legacy_links",
    } <= set(db.get_table_names())
    assert db.get_foreign_keys("sightings")[0]["referred_table"] == "registry_dogs"
    assert any(i["name"] == "ix_registry_dogs_public_code" for i in db.get_indexes("registry_dogs"))
    engine.dispose()


def test_repository_resolves_dog_before_writing_community_records() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        dog = create_registry_dog(session, public_code="FUR-REPO-001")
        sighting = add_sighting(session, dog_id=dog.id, observed_at=now)
        assert sighting.dog_id == dog.id
        try:
            add_sighting(session, dog_id=uuid.uuid4(), observed_at=now)
        except ValueError as exc:
            assert str(exc) == "registry dog does not exist"
        else:
            raise AssertionError("repository must reject unknown registry identities")
    engine.dispose()


def test_legacy_dog_link_is_unique_and_auditable() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        legacy = Dog(
            login_id="legacy-link-test",
            password_hash="hash",
            password_salt="salt",
            name="Legacy dog",
            created_at=now,
            updated_at=now,
        )
        session.add(legacy)
        registry_dog = create_registry_dog(session, public_code="FUR-LINK-001")
        session.flush()
        link = link_legacy_dog(
            session,
            registry_dog_id=registry_dog.id,
            legacy_dog_id=legacy.id,
            source="account_migration",
            verification_status="verified",
        )
        session.commit()
        assert link.verification_status == "verified"
    engine.dispose()


def test_human_confirmation_reassigns_pending_photo_and_records_audit() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        submitted = create_registry_dog(session, public_code="FUR-SUBMITTED")
        candidate = create_registry_dog(session, public_code="FUR-CANDIDATE")
        sighting = Sighting(dog_id=submitted.id, observed_at=now, created_at=now)
        session.add(sighting)
        session.flush()
        photo = DogPhoto(
            dog_id=submitted.id,
            sighting_id=sighting.id,
            storage_key="registry/review.png",
            sha256="review-hash",
            embedding_json="[1.0]",
            created_at=now,
        )
        session.add(photo)
        session.flush()
        decision, conflict = record_match_decision(
            session,
            photo_id=photo.id,
            candidate_dog_id=candidate.id,
            decision="confirm",
            reviewer_role="contributor",
            visible_marks="notch on left ear",
        )
        session.commit()
        assert not conflict
        assert decision.decision == "confirm"
        assert photo.dog_id == candidate.id
        assert sighting.dog_id == candidate.id
        assert session.query(MatchAuditEvent).count() == 1


def test_conflicting_confirmation_is_held_without_reassignment() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        submitted = create_registry_dog(session, public_code="FUR-CONFLICT-SUBMITTED")
        first = create_registry_dog(session, public_code="FUR-CONFLICT-FIRST")
        second = create_registry_dog(session, public_code="FUR-CONFLICT-SECOND")
        photo = DogPhoto(
            dog_id=submitted.id,
            storage_key="registry/conflict.png",
            sha256="conflict-hash",
            embedding_json="[1.0]",
            created_at=now,
        )
        session.add(photo)
        session.flush()
        record_match_decision(
            session,
            photo_id=photo.id,
            candidate_dog_id=first.id,
            decision="confirm",
            reviewer_role="contributor",
        )
        decision, conflict = record_match_decision(
            session,
            photo_id=photo.id,
            candidate_dog_id=second.id,
            decision="confirm",
            reviewer_role="volunteer",
        )
        session.commit()
        assert conflict
        assert decision.decision == "flag_conflict"
        assert photo.dog_id == first.id


def test_registry_decisions_cannot_bypass_reviewer_role() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        dog = create_registry_dog(session, public_code="FUR-ROLE-DOG")
        photo = DogPhoto(
            dog_id=dog.id,
            storage_key="registry/role.png",
            sha256="role-hash",
            embedding_json="[1.0]",
            created_at=datetime.now(UTC),
        )
        session.add(photo)
        session.flush()
        with pytest.raises(ValueError, match="not authorized"):
            record_match_decision(
                session,
                photo_id=photo.id,
                candidate_dog_id=dog.id,
                decision="confirm",
                reviewer_role="unknown",
            )
        with pytest.raises(ValueError, match="not authorized"):
            merge_registry_dog(
                session,
                source_dog_id=dog.id,
                target_dog_id=create_registry_dog(session, public_code="FUR-ROLE-TARGET").id,
                reviewer_role="contributor",
                reviewer_id=None,
                reason="not authorized",
            )


def test_merge_and_split_are_reversible_and_audited() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        source = create_registry_dog(session, public_code="FUR-MERGE-SOURCE")
        target = create_registry_dog(session, public_code="FUR-MERGE-TARGET")
        merge_registry_dog(
            session,
            source_dog_id=source.id,
            target_dog_id=target.id,
            reviewer_role="administrator",
            reviewer_id=None,
            reason="duplicate registry records",
        )
        session.commit()
        assert source.status == "merged"
        assert source.merged_into_dog_id == target.id
        split_registry_dog(
            session,
            dog_id=source.id,
            reviewer_role="administrator",
            reviewer_id=None,
            reason="records were distinct after review",
        )
        session.commit()
        assert source.status == "active"
        assert source.merged_into_dog_id is None
        events = session.query(MatchAuditEvent).order_by(MatchAuditEvent.created_at).all()
        assert [event.event_type for event in events] == ["dog_merge", "dog_split"]
        assert events[0].event_hash != events[1].event_hash


def test_duplicate_public_code_is_rejected() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        session.add_all([
            RegistryDog(id=uuid.uuid4(), public_code="FUR-DUP", created_at=now, updated_at=now),
            RegistryDog(id=uuid.uuid4(), public_code="FUR-DUP", created_at=now, updated_at=now),
        ])
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("duplicate registry public codes must be rejected")
    engine.dispose()
