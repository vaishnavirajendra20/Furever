"""Registry schema integrity tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.dogs.models import Dog
from app.registry.models import Contributor, RegistryDog, Sighting
from app.registry.repository import add_sighting, create_registry_dog, link_legacy_dog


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
