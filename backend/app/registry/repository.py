"""Persistence helpers that keep registry writes tied to a real dog row.

The repository accepts an internal UUID only after the caller has resolved and authorized
the registry identity. It never trusts a public code or an uploaded filename as a foreign
key, which prevents records from being silently attached to the wrong dog.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.registry.models import CareEvent, RegistryDog, RegistryDogLegacyLink, Sighting


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def get_registry_dog(db: Session, dog_id: uuid.UUID) -> RegistryDog | None:
    return db.scalar(select(RegistryDog).where(RegistryDog.id == dog_id))


def require_registry_dog(db: Session, dog_id: uuid.UUID) -> RegistryDog:
    dog = get_registry_dog(db, dog_id)
    if dog is None:
        raise ValueError("registry dog does not exist")
    return dog


def create_registry_dog(db: Session, *, public_code: str, **fields: object) -> RegistryDog:
    now = utc_now()
    dog = RegistryDog(public_code=public_code, created_at=now, updated_at=now, **fields)
    db.add(dog)
    db.flush()
    return dog


def add_sighting(
    db: Session,
    *,
    dog_id: uuid.UUID,
    observed_at: datetime,
    contributor_id: uuid.UUID | None = None,
    **fields: object,
) -> Sighting:
    require_registry_dog(db, dog_id)
    sighting = Sighting(
        dog_id=dog_id,
        contributor_id=contributor_id,
        observed_at=observed_at,
        created_at=utc_now(),
        **fields,
    )
    db.add(sighting)
    db.flush()
    return sighting


def add_care_event(
    db: Session,
    *,
    dog_id: uuid.UUID,
    event_type: str,
    summary: str,
    source: str,
    contributor_id: uuid.UUID | None = None,
    **fields: object,
) -> CareEvent:
    require_registry_dog(db, dog_id)
    event = CareEvent(
        dog_id=dog_id,
        contributor_id=contributor_id,
        event_type=event_type,
        summary=summary,
        source=source,
        created_at=utc_now(),
        **fields,
    )
    db.add(event)
    db.flush()
    return event


def link_legacy_dog(
    db: Session,
    *,
    registry_dog_id: uuid.UUID,
    legacy_dog_id: uuid.UUID,
    source: str,
    verification_status: str = "unverified",
) -> RegistryDogLegacyLink:
    require_registry_dog(db, registry_dog_id)
    link = RegistryDogLegacyLink(
        registry_dog_id=registry_dog_id,
        legacy_dog_id=legacy_dog_id,
        source=source,
        verification_status=verification_status,
        created_at=utc_now(),
    )
    db.add(link)
    db.flush()
    return link


__all__ = [
    "add_care_event",
    "add_sighting",
    "create_registry_dog",
    "get_registry_dog",
    "link_legacy_dog",
    "require_registry_dog",
]
