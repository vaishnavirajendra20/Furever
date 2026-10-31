"""Persistence helpers that keep registry writes tied to a real dog row.

The repository accepts an internal UUID only after the caller has resolved and authorized
the registry identity. It never trusts a public code or an uploaded filename as a foreign
key, which prevents records from being silently attached to the wrong dog.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.registry.models import (
    CareEvent,
    DogPhoto,
    MatchAuditEvent,
    MatchDecision,
    RegistryDog,
    RegistryDogLegacyLink,
    RegistryHealthObservation,
    RegistryHealthObservationReview,
    Sighting,
)
from app.schemas.evidence import HealthObservation
from app.veterinarians.models import Veterinarian


_MATCH_REVIEWER_ROLES = {"contributor", "volunteer", "veterinarian", "administrator"}
_MERGE_REVIEWER_ROLES = {"volunteer", "veterinarian", "administrator"}


def _require_reviewer_role(role: str, allowed: set[str]) -> None:
    if role not in allowed:
        raise ValueError("reviewer role is not authorized for this registry action")


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def get_registry_dog(db: Session, dog_id: uuid.UUID) -> RegistryDog | None:
    return db.scalar(select(RegistryDog).where(RegistryDog.id == dog_id))


def require_registry_dog(db: Session, dog_id: uuid.UUID) -> RegistryDog:
    dog = get_registry_dog(db, dog_id)
    if dog is None:
        raise ValueError("registry dog does not exist")
    return dog


def canonical_registry_dog(db: Session, dog_id: uuid.UUID) -> RegistryDog:
    """Follow audited merge redirects and fail closed on a corrupt cycle."""
    dog = require_registry_dog(db, dog_id)
    seen: set[uuid.UUID] = set()
    while dog.merged_into_dog_id is not None:
        if dog.id in seen:
            raise ValueError("registry dog merge cycle detected")
        seen.add(dog.id)
        dog = require_registry_dog(db, dog.merged_into_dog_id)
    return dog


def confidence_language(score: float) -> str:
    if score >= 0.95:
        return "Strong visual similarity — compare the visible marks before confirming."
    if score >= 0.88:
        return "Possible match — human confirmation is required."
    return "Uncertain match — consider registering this as a new dog."


def _append_audit(
    db: Session,
    *,
    event_type: str,
    reviewer_role: str,
    reviewer_id: uuid.UUID | None = None,
    photo_id: uuid.UUID | None = None,
    source_dog_id: uuid.UUID | None = None,
    target_dog_id: uuid.UUID | None = None,
    reason: str | None = None,
) -> MatchAuditEvent:
    previous = db.scalar(
        select(MatchAuditEvent).order_by(MatchAuditEvent.created_at.desc(), MatchAuditEvent.id.desc())
    )
    created_at = utc_now()
    event_id = uuid.uuid4()
    payload = {
        "previous": previous.event_hash if previous else None,
        "id": str(event_id),
        "event_type": event_type,
        "photo_id": str(photo_id) if photo_id else None,
        "source_dog_id": str(source_dog_id) if source_dog_id else None,
        "target_dog_id": str(target_dog_id) if target_dog_id else None,
        "reviewer_role": reviewer_role,
        "reason": reason,
        "created_at": created_at.isoformat(),
    }
    event = MatchAuditEvent(
        id=event_id,
        photo_id=photo_id,
        source_dog_id=source_dog_id,
        target_dog_id=target_dog_id,
        event_type=event_type,
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        reason=reason,
        event_hash=hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(),
        created_at=created_at,
    )
    db.add(event)
    db.flush()
    return event


def record_match_decision(
    db: Session,
    *,
    photo_id: uuid.UUID,
    candidate_dog_id: uuid.UUID | None,
    decision: str,
    reviewer_role: str,
    reviewer_id: uuid.UUID | None = None,
    visible_marks: str | None = None,
    notes: str | None = None,
) -> tuple[MatchDecision, bool]:
    _require_reviewer_role(reviewer_role, _MATCH_REVIEWER_ROLES)
    photo = db.get(DogPhoto, photo_id)
    if photo is None:
        raise ValueError("registry photo does not exist")
    if candidate_dog_id is not None:
        require_registry_dog(db, candidate_dog_id)
    if decision == "confirm" and candidate_dog_id is None:
        raise ValueError("a confirmed match requires a candidate dog")
    previous_confirmations = db.scalars(
        select(MatchDecision).where(
            MatchDecision.photo_id == photo_id,
            MatchDecision.decision == "confirm",
        )
    ).all()
    conflict = any(item.candidate_dog_id != candidate_dog_id for item in previous_confirmations)
    language = "Human decision recorded; automatic matching remains advisory."
    if conflict:
        language = "Conflicting confirmations require volunteer or veterinarian review."
    decision_row = MatchDecision(
        id=uuid.uuid4(),
        photo_id=photo_id,
        candidate_dog_id=candidate_dog_id,
        decision=decision if not conflict else "flag_conflict",
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        visible_marks=visible_marks,
        notes=notes,
        confidence_language=language,
        created_at=utc_now(),
    )
    db.add(decision_row)
    db.flush()
    _append_audit(
        db,
        event_type="match_conflict" if conflict else f"match_{decision_row.decision}",
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        photo_id=photo_id,
        source_dog_id=photo.dog_id,
        target_dog_id=candidate_dog_id,
        reason=notes or visible_marks,
    )
    if decision == "confirm" and not conflict and candidate_dog_id != photo.dog_id:
        confirmed_dog_id = candidate_dog_id
        if confirmed_dog_id is None:
            raise ValueError("a confirmed match requires a candidate dog")
        photo.dog_id = confirmed_dog_id
        if photo.sighting_id is not None:
            sighting = db.get(Sighting, photo.sighting_id)
            if sighting is not None:
                sighting.dog_id = confirmed_dog_id
        photo.verification_status = "human_confirmed"
        db.flush()
    return decision_row, conflict


def merge_registry_dog(
    db: Session,
    *,
    source_dog_id: uuid.UUID,
    target_dog_id: uuid.UUID,
    reviewer_role: str,
    reviewer_id: uuid.UUID | None,
    reason: str,
) -> RegistryDog:
    _require_reviewer_role(reviewer_role, _MERGE_REVIEWER_ROLES)
    source = canonical_registry_dog(db, source_dog_id)
    target = canonical_registry_dog(db, target_dog_id)
    if source.id == target.id:
        raise ValueError("a dog cannot be merged into itself")
    source.merged_into_dog_id = target.id
    source.status = "merged"
    _append_audit(
        db,
        event_type="dog_merge",
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        source_dog_id=source.id,
        target_dog_id=target.id,
        reason=reason,
    )
    db.flush()
    return target


def split_registry_dog(
    db: Session,
    *,
    dog_id: uuid.UUID,
    reviewer_role: str,
    reviewer_id: uuid.UUID | None,
    reason: str,
) -> RegistryDog:
    _require_reviewer_role(reviewer_role, _MERGE_REVIEWER_ROLES)
    dog = require_registry_dog(db, dog_id)
    if dog.merged_into_dog_id is None:
        raise ValueError("dog has no active merge to reverse")
    dog.merged_into_dog_id = None
    dog.status = "active"
    _append_audit(
        db,
        event_type="dog_split",
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        source_dog_id=dog.id,
        reason=reason,
    )
    db.flush()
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


def add_health_observation(
    db: Session,
    *,
    dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    sighting_id: uuid.UUID,
    observation: HealthObservation,
    observed_at: datetime,
    model_version: str | None = None,
) -> RegistryHealthObservation:
    """Persist a validated visual observation only against its source evidence."""
    require_registry_dog(db, dog_id)
    photo = db.get(DogPhoto, photo_id)
    sighting = db.get(Sighting, sighting_id)
    if photo is None:
        raise ValueError("registry photo does not exist")
    if sighting is None:
        raise ValueError("sighting does not exist")
    if photo.dog_id != dog_id or sighting.dog_id != dog_id:
        raise ValueError("health evidence belongs to a different registry dog")
    if photo.sighting_id != sighting_id:
        raise ValueError("health evidence must reference the photo's sighting")

    values = observation.model_dump(mode="json")
    row = RegistryHealthObservation(
        id=uuid.uuid4(),
        dog_id=dog_id,
        photo_id=photo_id,
        sighting_id=sighting_id,
        observed_at=observed_at,
        created_at=utc_now(),
        model_version=model_version,
        **values,
    )
    db.add(row)
    db.flush()
    return row


def add_health_observations(
    db: Session,
    *,
    dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    sighting_id: uuid.UUID,
    observations: Sequence[HealthObservation],
    observed_at: datetime,
    model_version: str | None = None,
) -> list[RegistryHealthObservation]:
    """Persist the validated output of one screening run as a single evidence batch."""
    return [
        add_health_observation(
            db,
            dog_id=dog_id,
            photo_id=photo_id,
            sighting_id=sighting_id,
            observation=observation,
            observed_at=observed_at,
            model_version=model_version,
        )
        for observation in observations
    ]


def review_health_observation(
    db: Session,
    *,
    observation_id: uuid.UUID,
    action: str,
    reviewer_role: str,
    reviewer_id: uuid.UUID | None = None,
    note: str | None = None,
) -> tuple[RegistryHealthObservation, RegistryHealthObservationReview]:
    """Apply a review action while preserving an append-only correction record."""
    observation = db.get(RegistryHealthObservation, observation_id)
    if observation is None:
        raise ValueError("health observation does not exist")

    if action == "volunteer_review" and reviewer_role not in {"volunteer", "administrator"}:
        raise ValueError("volunteer review requires a volunteer or administrator role")
    if action == "vet_verify":
        if reviewer_role != "veterinarian" or reviewer_id is None:
            raise ValueError("veterinary verification requires a veterinarian reviewer")
        veterinarian = db.get(Veterinarian, reviewer_id)
        if veterinarian is None or veterinarian.identity_verification_status != "verified":
            raise ValueError("only a verified veterinarian can verify a health observation")

    if action == "confirm":
        observation.verification_status = "user_confirmed"
        observation.issue_status = "monitoring"
    elif action == "dispute":
        observation.verification_status = "disputed"
        observation.issue_status = "disputed"
    elif action == "resolve":
        observation.issue_status = "resolved"
    elif action == "volunteer_review":
        observation.verification_status = "volunteer_reviewed"
    elif action == "vet_verify":
        observation.verification_status = "vet_verified"
        observation.verified_by_veterinarian_id = reviewer_id
        observation.issue_status = "monitoring"
    elif action == "escalate_vet":
        observation.escalation_state = "vet_recommended"
    elif action == "escalate_rescue":
        observation.escalation_state = "rescue_recommended"
    else:
        raise ValueError("unsupported health observation review action")

    review = RegistryHealthObservationReview(
        id=uuid.uuid4(),
        observation_id=observation_id,
        action=action,
        reviewer_role=reviewer_role,
        reviewer_id=reviewer_id,
        note=note,
        created_at=utc_now(),
    )
    db.add(review)
    db.flush()
    return observation, review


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
    "add_health_observation",
    "add_health_observations",
    "add_sighting",
    "canonical_registry_dog",
    "confidence_language",
    "create_registry_dog",
    "get_registry_dog",
    "link_legacy_dog",
    "merge_registry_dog",
    "record_match_decision",
    "review_health_observation",
    "require_registry_dog",
    "split_registry_dog",
]
