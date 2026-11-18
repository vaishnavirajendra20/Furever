"""Anonymous-safe street-dog photo and sighting intake (Part 3)."""

from __future__ import annotations

import hashlib
import io
import json
import secrets
from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.api.dogs import get_current_dog, get_optional_current_dog
from app.assessments.models import Assessment
from app.config import get_settings
from app.db.base import SessionLocal
from app.dogs.models import Dog
from app.imaging.normalize import normalise
from app.imaging.validation import UploadRejected, validate_upload
from app.medications.models import Medication
from app.registry.escalation import build_care_summary, escalation_policy
from app.registry.governance import append_audit_event
from app.registry.matching import (
    ENCODER_VERSION,
    MATCH_MARGIN,
    MATCH_THRESHOLD,
    DogImageRejected,
    IdentificationModelUnavailable,
    prepare_dog_image,
    production_embedding,
    serialise,
    similarity,
)
from app.registry.models import (
    CareEvent,
    Contributor,
    DogAlias,
    DogPhoto,
    MatchDecision,
    RegistryAssistantCheck,
    RegistryDog,
    RegistryDogLegacyLink,
    RegistryFollowerSubscription,
    RegistryHealthObservation,
    RegistryNameCorrectionRequest,
    Sighting,
)
from app.registry.repository import (
    add_health_observation,
    add_health_observations,
    add_sighting,
    confidence_language,
    create_registry_dog,
    merge_registry_dog,
    record_match_decision,
    review_health_observation,
    split_registry_dog,
    utc_now,
)
from app.registry.schemas import (
    HealthObservationReviewCreate,
    MatchDecisionCreate,
    MergeCreate,
    RegistryFollowCreate,
    RegistryFollowUpdate,
    RegistryHealthObservationBatchCreate,
    RegistryHealthObservationCreate,
    RegistryNameCorrectionCreate,
    RegistryNameProposalCreate,
    SplitCreate,
)
from app.registry.storage import RegistryMediaError, RegistryMediaStore
from app.visits.models import VeterinaryVisit

router = APIRouter(prefix="/registry", tags=["registry"])
registry_media_store = RegistryMediaStore()


def _problem(code: str, message: str, code_status: int = 422) -> HTTPException:
    return HTTPException(code_status, detail={"code": code, "message": message})


def _follow_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _contributor_for_legacy_dog(db, reviewer: Dog) -> Contributor:
    contributor = db.get(Contributor, reviewer.id)
    if contributor is None:
        contributor = Contributor(
            id=reviewer.id,
            display_name=reviewer.name,
            role="contributor",
            created_at=datetime.now(UTC),
        )
        db.add(contributor)
        db.flush()
    return contributor


def _public_code(db) -> str:
    while True:
        code = f"FD-{secrets.token_hex(4).upper()}"
        if db.scalar(select(RegistryDog.id).where(RegistryDog.public_code == code)) is None:
            return code


def _rank_matches(db, query: list[float], top_k: int = 5, exclude_photo_id: UUID | None = None) -> list[dict]:
    """Rank one best reference per active dog, ignoring old incompatible descriptors."""
    rows = db.scalars(select(DogPhoto).where(DogPhoto.embedding_json.is_not(None))).all()
    best: dict[UUID, tuple[float, DogPhoto]] = {}
    for photo in rows:
        if exclude_photo_id is not None and photo.id == exclude_photo_id:
            continue
        try:
            stored = json.loads(photo.embedding_json)
        except (TypeError, json.JSONDecodeError):
            continue
        score = similarity(query, stored)
        if photo.descriptor_version != ENCODER_VERSION:
            continue
        if photo.dog_id not in best or score > best[photo.dog_id][0]:
            best[photo.dog_id] = (score, photo)
    ranked = sorted(best.values(), key=lambda item: item[0], reverse=True)[: max(1, min(top_k, 10))]
    candidates = []
    for score, photo in ranked:
        dog = db.get(RegistryDog, photo.dog_id)
        if dog is None or dog.status == "merged":
            continue
        candidates.append(
            {
                "dog_id": str(dog.id),
                "public_code": dog.public_code,
                "display_name": dog.display_name,
                "score": score,
                "reference_photo_id": str(photo.id),
            }
        )
    return candidates


def _match_state(candidates: list[dict]) -> str:
    if not candidates or candidates[0]["score"] < MATCH_THRESHOLD:
        return "new_or_uncertain"
    if len(candidates) > 1 and candidates[0]["score"] - candidates[1]["score"] < MATCH_MARGIN:
        return "needs_confirmation"
    return "candidates"


def _visible_match_candidates(candidates: list[dict], state: str) -> list[dict]:
    """Omit weak display candidates without changing the decision or close contenders.

    A candidate just below the match threshold can still be within the ambiguity margin
    of a qualifying top match. Keep that full band for human comparison; the cutoff is
    a display policy, not a new identity-matching threshold.
    """
    if state == "new_or_uncertain":
        return []
    minimum_score = round(MATCH_THRESHOLD - MATCH_MARGIN, 6)
    return [candidate for candidate in candidates if candidate["score"] >= minimum_score]


def _health_observation_dict(
    item: RegistryHealthObservation,
    *,
    comparison: dict | None = None,
) -> dict:
    result = {
        "id": str(item.id),
        "dog_id": str(item.dog_id),
        "photo_id": str(item.photo_id),
        "sighting_id": str(item.sighting_id),
        "sign": item.sign,
        "present": item.present,
        "confidence": item.confidence,
        "quality_sufficient": item.quality_sufficient,
        "location": item.location,
        "extent": item.extent,
        "evidence_note": item.evidence_note,
        "possible_explanations": item.possible_explanations,
        "urgency": item.urgency,
        "model_version": item.model_version,
        "source": item.source,
        "verification_status": item.verification_status,
        "issue_status": item.issue_status,
        "escalation_state": item.escalation_state,
        "observed_at": item.observed_at.isoformat(),
        "created_at": item.created_at.isoformat(),
        "evidence_photo_url": f"/api/registry/photos/{item.photo_id}",
    }
    if comparison is not None:
        result["comparison"] = comparison
    return result


def _health_observation_comparisons(
    observations: Sequence[RegistryHealthObservation],
) -> list[tuple[RegistryHealthObservation, dict | None]]:
    """Pair each finding with the previous observation of the same visible sign."""
    previous_by_sign: dict[str, RegistryHealthObservation] = {}
    pairs: list[tuple[RegistryHealthObservation, dict | None]] = []
    for item in observations:
        previous = previous_by_sign.get(item.sign)
        comparison = None
        if previous is not None:
            confidence_delta = None
            if item.confidence is not None and previous.confidence is not None:
                confidence_delta = round(item.confidence - previous.confidence, 3)
            comparison = {
                "previous_observed_at": previous.observed_at.isoformat(),
                "previous_present": previous.present,
                "confidence_delta": confidence_delta,
                "state": "unchanged" if item.present == previous.present else "changed",
                "previous_evidence_photo_url": f"/api/registry/photos/{previous.photo_id}",
            }
        pairs.append((item, comparison))
        previous_by_sign[item.sign] = item
    return pairs


def _registry_timeline(
    *,
    sightings: Sequence[Any],
    health_observations: Sequence[Any],
    care_events: Sequence[Any],
    veterinary_visits: Sequence[Any],
    photo_by_sighting: dict[Any, Any],
    assistant_checks: Sequence[Any] = (),
) -> list[dict[str, Any]]:
    """Combine dated registry records without flattening their provenance."""
    entries: list[dict[str, Any]] = []

    def add(kind: str, occurred_at: Any, **values: Any) -> None:
        if occurred_at is None:
            occurred_at = datetime.min
        sort_value = datetime.combine(occurred_at, time.min) if isinstance(occurred_at, date) and not isinstance(occurred_at, datetime) else occurred_at
        entries.append({
            "kind": kind,
            "occurred_at": occurred_at.isoformat(),
            "_sort": sort_value,
            **values,
        })

    for sighting in sightings:
        photo = photo_by_sighting.get(sighting.id)
        add(
            "sighting",
            sighting.observed_at,
            title="Community sighting",
            summary=sighting.notes or sighting.location_label or "Sighting recorded",
            source=sighting.source,
            verification_status=sighting.verification_status,
            photo_url=f"/api/registry/photos/{photo.id}" if photo else None,
        )
    for observation in health_observations:
        add(
            "health_observation",
            observation.observed_at,
            title="Visible health observation",
            summary=(f"Visible {observation.sign}" if observation.present else f"No reliable {observation.sign} finding"),
            source=observation.source,
            verification_status=observation.verification_status,
            issue_status=observation.issue_status,
            photo_url=f"/api/registry/photos/{observation.photo_id}",
        )
    for event in care_events:
        add(
            "care_event",
            event.event_at or event.created_at,
            title=event.event_type,
            summary=event.summary,
            source=event.source,
            verification_status=event.verification_status,
            photo_url=None,
        )
    for visit in veterinary_visits:
        add(
            "veterinary_visit",
            visit.visit_date or visit.created_at,
            title="Veterinary visit",
            summary=visit.diagnosis or "Veterinary visit recorded",
            source=visit.source,
            verification_status=visit.verification_status,
            photo_url=None,
        )
    for check in assistant_checks:
        add(
            "assistant_check",
            check.created_at,
            title="Care assistant check",
            summary=f"Questions answered · {check.urgency.replace('_', ' ')} urgency",
            source=check.source,
            verification_status=check.verification_status,
            photo_url=None,
        )
    entries.sort(key=lambda item: item["_sort"], reverse=True)
    return [{key: value for key, value in item.items() if key != "_sort"} for item in entries]


async def _prepare_registry_image(cleaned) -> tuple[list[float], float]:
    try:
        # Keep CUDA model work on the request thread. On Windows, moving the first CUDA
        # model construction into asyncio's worker pool can deadlock the CUDA context;
        # the registry is intentionally conservative and processes one identification
        # request at a time per worker.
        prepared = prepare_dog_image(cleaned)
        vector = production_embedding(prepared.crop)
        return vector, prepared.dog_confidence
    except DogImageRejected:
        raise
    except IdentificationModelUnavailable:
        raise


@router.get("/dogs")
async def search_registry_dogs(query: str = "", limit: int = 20) -> dict:
    """Search public registry codes, names, and aliases without exposing private accounts."""
    db = SessionLocal()
    try:
        term = query.strip().lower()
        rows = db.scalars(select(RegistryDog).where(RegistryDog.status != "merged")).all()
        results = []
        for dog in rows:
            aliases = db.scalars(select(DogAlias.alias).where(DogAlias.dog_id == dog.id)).all()
            haystack = " ".join([dog.public_code, dog.display_name or "", *aliases]).lower()
            if term and term not in haystack:
                continue
            results.append(
                {
                    "id": str(dog.id),
                    "public_code": dog.public_code,
                    "display_name": dog.display_name,
                    "distinguishing_marks": dog.distinguishing_marks,
                    "aliases": aliases,
                    "status": dog.status,
                }
            )
        return {"results": results[: max(1, min(limit, 50))]}
    finally:
        db.close()


@router.get("/dogs/{dog_id}")
async def registry_profile(dog_id: UUID) -> dict:
    """Return the care-passport view with provenance separated by record type."""
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None:
            raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        aliases = db.scalars(select(DogAlias).where(DogAlias.dog_id == dog_id)).all()
        photos = db.scalars(
            select(DogPhoto).where(DogPhoto.dog_id == dog_id).order_by(DogPhoto.created_at.desc())
        ).all()
        sightings = db.scalars(
            select(Sighting).where(Sighting.dog_id == dog_id).order_by(Sighting.observed_at.desc())
        ).all()
        care_events = db.scalars(
            select(CareEvent).where(CareEvent.dog_id == dog_id).order_by(CareEvent.created_at.desc())
        ).all()
        health_observations = db.scalars(
            select(RegistryHealthObservation)
            .where(RegistryHealthObservation.dog_id == dog_id)
            .order_by(RegistryHealthObservation.observed_at.desc())
        ).all()
        link = db.scalar(select(RegistryDogLegacyLink).where(RegistryDogLegacyLink.registry_dog_id == dog_id))
        legacy_id = link.legacy_dog_id if link else None
        visits = db.scalars(
            select(VeterinaryVisit).where(VeterinaryVisit.dog_id == legacy_id).order_by(VeterinaryVisit.visit_date.desc())
        ).all() if legacy_id else []
        assessments = db.scalars(
            select(Assessment).where(Assessment.dog_id == legacy_id).order_by(Assessment.created_at.desc())
        ).all() if legacy_id else []
        assistant_checks = db.scalars(
            select(RegistryAssistantCheck)
            .where(RegistryAssistantCheck.registry_dog_id == dog_id)
            .order_by(RegistryAssistantCheck.created_at.desc())
        ).all()
        medications = db.scalars(
            select(Medication).where(Medication.dog_id == legacy_id).order_by(Medication.created_at.desc())
        ).all() if legacy_id else []
        photo_by_sighting = {
            item.sighting_id: item for item in photos if item.sighting_id is not None
        }
        timeline = _registry_timeline(
            sightings=sightings,
            health_observations=health_observations,
            care_events=care_events,
            veterinary_visits=visits,
            assistant_checks=assistant_checks,
            photo_by_sighting=photo_by_sighting,
        )
        return {
            "dog": {
                "id": str(dog.id), "public_code": dog.public_code,
                "display_name": dog.display_name, "breed_guess": dog.breed_guess,
                "sex": dog.sex, "estimated_age": dog.estimated_age,
                "sterilization_status": dog.sterilization_status,
                "vaccination_status": dog.vaccination_status,
                "distinguishing_marks": dog.distinguishing_marks, "status": dog.status,
            },
            "aliases": [
                {"alias": item.alias, "neighborhood": item.neighborhood, "source": "community_report"}
                for item in aliases
            ],
            "photos": [
                {"id": str(item.id), "sighting_id": str(item.sighting_id) if item.sighting_id else None,
                 "verification_status": item.verification_status, "source": item.source,
                 "created_at": item.created_at.isoformat(),
                 "url": f"/api/registry/photos/{item.id}"}
                for item in photos
            ],
            "sightings": [
                {"id": str(item.id), "observed_at": item.observed_at.isoformat(),
                 "location_label": item.location_label, "location_precision": item.location_precision,
                 "notes": item.notes, "source": item.source, "verification_status": item.verification_status}
                for item in sightings
            ],
            "care_events": [
                {"id": str(item.id), "event_type": item.event_type, "summary": item.summary,
                 "event_at": item.event_at.isoformat() if item.event_at else None,
                 "source": item.source, "verification_status": item.verification_status}
                for item in care_events
            ],
            "veterinary_history": [
                {"id": str(item.id), "visit_date": item.visit_date.isoformat() if item.visit_date else None,
                 "clinic_name": item.clinic_name, "diagnosis": item.diagnosis,
                 "verification_status": item.verification_status, "source": item.source}
                for item in visits
            ],
            "ai_observations": [
                {"id": str(item.id), "urgency": item.urgency, "created_at": item.created_at.isoformat(),
                 "source": item.source, "verification_status": item.verification_status}
                for item in assistant_checks
            ] or [
                {"id": str(item.id), "urgency": item.urgency, "created_at": item.created_at.isoformat(),
                 "source": item.source, "verification_status": item.verification_status}
                for item in assessments
            ],
            "health_observations": [
                _health_observation_dict(item, comparison=comparison)
                for item, comparison in _health_observation_comparisons(health_observations)
            ],
            "timeline": timeline,
            "medications": [
                {"id": str(item.id), "name": item.name, "status": item.status,
                 "source": item.source, "verification_status": item.verification_status}
                for item in medications
            ],
        }
    finally:
        db.close()


@router.post("/dogs/{dog_id}/follow", status_code=status.HTTP_201_CREATED)
async def follow_registry_dog(
    dog_id: UUID,
    payload: RegistryFollowCreate,
) -> dict:
    """Create a passwordless, revocable tracking link for a shared street dog."""
    token = secrets.token_urlsafe(32)
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None or dog.status == "merged":
            raise _problem("dog_not_found", "That registry dog could not be followed.", 404)
        row = RegistryFollowerSubscription(
            dog_id=dog.id,
            token_hash=_follow_hash(token),
            notifications_enabled=payload.notifications_enabled,
            created_at=datetime.now(UTC),
        )
        db.add(row)
        db.commit()
        return {
            "subscription_id": str(row.id),
            "dog_id": str(dog.id),
            "public_code": dog.public_code,
            "tracking_token": token,
            "notifications_enabled": row.notifications_enabled,
            "message": "Save this tracking link. The token is shown only once and can be revoked later.",
        }
    finally:
        db.close()


def _follow_subscription(db, token: str) -> tuple[RegistryFollowerSubscription, RegistryDog]:
    row = db.scalar(
        select(RegistryFollowerSubscription).where(
            RegistryFollowerSubscription.token_hash == _follow_hash(token),
            RegistryFollowerSubscription.revoked_at.is_(None),
        )
    )
    dog = db.get(RegistryDog, row.dog_id) if row else None
    if row is None or dog is None or dog.status == "merged":
        raise _problem("tracking_link_invalid", "That tracking link is invalid or has been revoked.", 404)
    row.last_used_at = datetime.now(UTC)
    return row, dog


@router.get("/follows/{tracking_token}")
async def get_follow_subscription(tracking_token: str) -> dict:
    db = SessionLocal()
    try:
        row, dog = _follow_subscription(db, tracking_token)
        db.commit()
        return {
            "dog_id": str(dog.id),
            "public_code": dog.public_code,
            "display_name": dog.display_name,
            "notifications_enabled": row.notifications_enabled,
            "revoked": False,
        }
    finally:
        db.close()


@router.patch("/follows/{tracking_token}")
async def update_follow_subscription(tracking_token: str, payload: RegistryFollowUpdate) -> dict:
    db = SessionLocal()
    try:
        row, dog = _follow_subscription(db, tracking_token)
        row.notifications_enabled = payload.notifications_enabled
        db.commit()
        return {"dog_id": str(dog.id), "notifications_enabled": row.notifications_enabled}
    finally:
        db.close()


@router.delete("/follows/{tracking_token}")
async def revoke_follow_subscription(tracking_token: str) -> dict:
    db = SessionLocal()
    try:
        row, _ = _follow_subscription(db, tracking_token)
        row.revoked_at = datetime.now(UTC)
        db.commit()
        return {"revoked": True, "message": "This street-dog tracking link has been revoked."}
    finally:
        db.close()


@router.post("/dogs/{dog_id}/name", status_code=status.HTTP_201_CREATED)
async def claim_registry_dog_name(
    dog_id: UUID,
    payload: RegistryNameProposalCreate,
    reviewer: Dog = Depends(get_current_dog),
) -> dict:
    """Let the first authenticated contributor claim a canonical shared-dog name."""
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None:
            raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        name = payload.name.strip()
        if dog.name_locked or dog.display_name:
            raise _problem(
                "name_already_claimed",
                "This street dog already has a canonical name. You can request a correction or add an alias.",
                409,
            )
        contributor = _contributor_for_legacy_dog(db, reviewer)
        dog.display_name = name
        dog.name_locked = True
        dog.name_claimed_by_contributor_id = contributor.id
        dog.name_claimed_at = datetime.now(UTC)
        append_audit_event(
            db,
            actor_id=str(contributor.id),
            actor_role="contributor",
            action="registry_name_claimed",
            subject_type="registry_dog",
            subject_id=str(dog.id),
            event_data={"name": name, "first_verified_contributor": True},
        )
        db.commit()
        return {"dog_id": str(dog.id), "display_name": dog.display_name, "name_locked": True}
    finally:
        db.close()


@router.post("/dogs/{dog_id}/aliases", status_code=status.HTTP_201_CREATED)
async def add_registry_dog_alias(dog_id: UUID, payload: RegistryNameProposalCreate) -> dict:
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None:
            raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        alias = DogAlias(dog_id=dog.id, alias=payload.name.strip(), created_at=datetime.now(UTC))
        db.add(alias)
        try:
            db.commit()
        except Exception as exc:
            db.rollback()
            raise _problem("alias_already_exists", "That alias is already recorded for this dog.", 409) from exc
        return {"alias_id": str(alias.id), "alias": alias.alias, "dog_id": str(dog.id)}
    finally:
        db.close()


@router.post("/dogs/{dog_id}/name-corrections", status_code=status.HTTP_201_CREATED)
async def request_registry_name_correction(
    dog_id: UUID,
    payload: RegistryNameCorrectionCreate,
    reviewer: Dog | None = Depends(get_optional_current_dog),
) -> dict:
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None:
            raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        requester_id = None
        if reviewer is not None:
            requester_id = _contributor_for_legacy_dog(db, reviewer).id
        request_row = RegistryNameCorrectionRequest(
            dog_id=dog.id,
            proposed_name=payload.proposed_name.strip(),
            reason=payload.reason.strip(),
            requester_id=requester_id,
            created_at=datetime.now(UTC),
        )
        db.add(request_row)
        db.commit()
        return {"request_id": str(request_row.id), "status": request_row.status, "message": "Correction request queued for review."}
    finally:
        db.close()


@router.get("/dogs/{dog_id}/care-summary")
async def registry_care_summary(dog_id: UUID) -> dict:
    """Return a shareable escalation summary without source media or precise GPS."""
    db = SessionLocal()
    try:
        dog = db.get(RegistryDog, dog_id)
        if dog is None:
            raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        observations = db.scalars(
            select(RegistryHealthObservation)
            .where(RegistryHealthObservation.dog_id == dog_id)
            .order_by(RegistryHealthObservation.observed_at.desc())
        ).all()
        sightings = db.scalars(
            select(Sighting)
            .where(Sighting.dog_id == dog_id)
            .order_by(Sighting.observed_at.desc())
        ).all()
        return build_care_summary(dog, observations, sightings)
    finally:
        db.close()


@router.get("/health-observations/{observation_id}/escalation")
async def health_observation_escalation(observation_id: UUID) -> dict:
    """Return the deterministic human-action policy for one visible observation."""
    db = SessionLocal()
    try:
        observation = db.get(RegistryHealthObservation, observation_id)
        if observation is None:
            raise _problem("observation_not_found", "That health observation could not be found.", 404)
        policy = escalation_policy(observation.urgency)
        return {
            "observation_id": str(observation.id),
            "dog_id": str(observation.dog_id),
            "urgency": observation.urgency,
            "escalation": policy.__dict__,
            "disclaimer": (
                "This is a safety-oriented escalation suggestion, not a diagnosis or treatment plan."
            ),
        }
    finally:
        db.close()


@router.post("/dogs/{dog_id}/health-observations", status_code=status.HTTP_201_CREATED)
async def create_health_observation(
    dog_id: UUID, payload: RegistryHealthObservationCreate = Body(...)
) -> dict:
    """Attach one validated Part 9 observation to its source photo and sighting."""
    db = SessionLocal()
    try:
        try:
            row = add_health_observation(
                db,
                dog_id=dog_id,
                photo_id=payload.photo_id,
                sighting_id=payload.sighting_id,
                observation=payload,
                observed_at=payload.observed_at,
                model_version=payload.model_version,
            )
        except ValueError as exc:
            raise _problem("invalid_health_observation", str(exc), 404 if "does not exist" in str(exc) else 422) from exc
        db.commit()
        return _health_observation_dict(row)
    finally:
        db.close()


@router.post("/dogs/{dog_id}/health-observations/batch", status_code=status.HTTP_201_CREATED)
async def create_health_observation_batch(
    dog_id: UUID, payload: RegistryHealthObservationBatchCreate = Body(...)
) -> dict:
    """Persist one validated Part 9 screening result against one photo and sighting."""
    db = SessionLocal()
    try:
        try:
            rows = add_health_observations(
                db,
                dog_id=dog_id,
                photo_id=payload.photo_id,
                sighting_id=payload.sighting_id,
                observations=payload.observations,
                observed_at=payload.observed_at,
                model_version=payload.model_version,
            )
        except ValueError as exc:
            message = str(exc)
            raise _problem("invalid_health_observation_batch", message, 404 if "does not exist" in message else 422) from exc
        db.commit()
        return {"count": len(rows), "observations": [_health_observation_dict(row) for row in rows]}
    finally:
        db.close()


@router.post("/health-observations/{observation_id}/review", status_code=status.HTTP_201_CREATED)
async def review_health_observation_endpoint(
    observation_id: UUID,
    payload: HealthObservationReviewCreate = Body(...),
    reviewer: Dog = Depends(get_current_dog),
) -> dict:
    """Confirm, dispute, or escalate an observation as an authenticated contributor."""
    if payload.reviewer_role != "contributor":
        raise _problem(
            "reviewer_role_not_authenticated",
            "Professional and administrator review requires a verified reviewer account.",
            status.HTTP_403_FORBIDDEN,
        )
    db = SessionLocal()
    try:
        try:
            review_values = payload.model_dump()
            review_values["reviewer_id"] = reviewer.id
            row, review = review_health_observation(
                db, observation_id=observation_id, **review_values
            )
        except ValueError as exc:
            message = str(exc)
            raise _problem("invalid_health_observation_review", message, 404 if "does not exist" in message else 422) from exc
        db.commit()
        return {"observation": _health_observation_dict(row), "review_id": str(review.id)}
    finally:
        db.close()


@router.post("/sightings", status_code=status.HTTP_201_CREATED)
async def create_sighting(
    file: UploadFile = File(...),
    workflow: str = Form("new"),
    public_code: str | None = Form(None),
    location_label: str | None = Form(None),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    location_consent: bool = Form(False),
    observed_at: datetime | None = Form(None),
    notes: str | None = Form(None),
    confirm: bool = Form(False),
) -> dict:
    """Create a pending community sighting without requiring an account.

    GPS is accepted only with explicit consent and is rounded to approximately a
    neighbourhood before persistence. The original upload is never stored.
    """
    if workflow not in {"new", "existing"}:
        raise _problem("invalid_workflow", "Choose whether this is a new dog or an existing dog.")
    if (latitude is not None or longitude is not None) and not location_consent:
        raise _problem("location_consent_required", "Please consent before sharing approximate location.")
    if (latitude is None) != (longitude is None):
        raise _problem("incomplete_location", "Provide both map coordinates or use a neighbourhood instead.")
    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise _problem("too_large", "That photo is too large. Try a smaller version.", 413)
    try:
        validated = validate_upload(data, max_bytes=settings.max_upload_bytes)
        cleaned = normalise(validated).analysis.convert("RGB")
    except UploadRejected as exc:
        raise _problem(str(exc.code), exc.message) from exc
    except Exception as exc:
        raise _problem("invalid_image", "That photo could not be read. Please choose another photo.") from exc

    try:
        query, dog_confidence = await _prepare_registry_image(cleaned)
    except DogImageRejected as exc:
        raise _problem(exc.code, exc.message) from exc
    except IdentificationModelUnavailable as exc:
        raise _problem("identification_unavailable", str(exc), 503) from exc

    # Hash the privacy-clean canonical image, so the same photo with different EXIF
    # headers cannot bypass duplicate detection.
    canonical = io.BytesIO()
    cleaned.save(canonical, format="PNG", optimize=True)
    digest = hashlib.sha256(canonical.getvalue()).hexdigest()
    db = SessionLocal()
    try:
        # Exact canonical duplicates are blocked before any similarity policy is applied.
        # This catches the same photo with altered EXIF and remains safe if the encoder or
        # production threshold changes later.
        exact_photo = db.scalar(select(DogPhoto).where(DogPhoto.sha256 == digest))
        if workflow == "new" and exact_photo is not None:
            exact_dog = db.get(RegistryDog, exact_photo.dog_id)
            if exact_dog is not None and exact_dog.status != "merged":
                return {
                    "state": "existing_match",
                    "match_state": "exact_duplicate",
                    "exact_duplicate": True,
                    "candidates": [{
                        "dog_id": str(exact_dog.id),
                        "public_code": exact_dog.public_code,
                        "display_name": exact_dog.display_name,
                        "score": 1.0,
                        "reference_photo_id": str(exact_photo.id),
                    }],
                    "dog_confidence": dog_confidence,
                    "message": "This exact photo is already attached to a passport. Choose Existing dog to add a follow-up sighting.",
                }
        if workflow == "existing":
            if not public_code:
                raise _problem("dog_required", "Enter the registry code for the existing dog.")
            dog = db.scalar(select(RegistryDog).where(RegistryDog.public_code == public_code.strip().upper()))
            if dog is None:
                raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        else:
            # A "new dog" upload is checked against the registry before a new identity is
            # created. This is what prevents two people from accidentally making two care
            # passports for the same street dog.
            candidates = _rank_matches(db, query)
            state = _match_state(candidates)
            if state in {"candidates", "needs_confirmation"}:
                return {
                    "state": "existing_match",
                    "match_state": state,
                    "candidates": candidates,
                    "dog_confidence": dog_confidence,
                    "message": "This photo may already belong to a registry dog. Review the suggested passport before creating a new one.",
                }
            if not confirm:
                return {
                    "state": "preview",
                    "workflow": "new",
                    "dog_confidence": dog_confidence,
                    "candidates": [],
                    "location_label": location_label,
                    "location_precision": "neighborhood",
                    "health_observation_summary": "No health observation will be saved until a separate observation review is completed.",
                    "message": "Review this photo and privacy choice, then confirm to create the passport.",
                }
            dog = create_registry_dog(db, public_code=_public_code(db))
        if not confirm:
            return {
                "state": "preview",
                "workflow": "existing",
                "dog_id": str(dog.id),
                "public_code": dog.public_code,
                "dog_confidence": dog_confidence,
                "candidates": [],
                "location_label": location_label,
                "location_precision": "neighborhood",
                "health_observation_summary": "No health observation will be saved until a separate observation review is completed.",
                "message": "Review this follow-up photo and privacy choice, then confirm to save it.",
            }
        sighting = add_sighting(
            db, dog_id=dog.id, observed_at=observed_at or utc_now(), location_label=location_label,
            latitude_approx=round(latitude, 2) if latitude is not None else None,
            longitude_approx=round(longitude, 2) if longitude is not None else None,
            location_precision="neighborhood", notes=notes, verification_status="pending",
        )
        photo = DogPhoto(dog_id=dog.id, sighting_id=sighting.id, storage_key="pending", sha256=digest,
                         embedding_json=serialise(query),
                         descriptor_version=ENCODER_VERSION,
                         source="community_upload", verification_status="pending", created_at=utc_now())
        db.add(photo)
        db.flush()
        try:
            key, stored_digest = registry_media_store.save(photo.id, canonical.getvalue())
        except RegistryMediaError as exc:
            raise _problem("media_store_failed", str(exc), 500) from exc
        photo.storage_key = key
        photo.sha256 = stored_digest
        db.commit()
        return {"state": "pending", "dog_id": str(dog.id), "public_code": dog.public_code,
                "sighting_id": str(sighting.id), "photo_id": str(photo.id),
                "location_precision": sighting.location_precision, "dog_confidence": dog_confidence,
                "duplicate_photo_allowed": True}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/match")
async def match_registry_photo(file: UploadFile = File(...), top_k: int = Form(5)) -> dict:
    """Return dog-aware ranked candidates, or explicitly say new/uncertain."""
    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    try:
        cleaned = normalise(validate_upload(data, max_bytes=settings.max_upload_bytes)).analysis
    except UploadRejected as exc:
        raise _problem(str(exc.code), exc.message) from exc
    try:
        query, dog_confidence = await _prepare_registry_image(cleaned)
    except DogImageRejected as exc:
        raise _problem(exc.code, exc.message) from exc
    except IdentificationModelUnavailable as exc:
        raise _problem("identification_unavailable", str(exc), 503) from exc
    db = SessionLocal()
    try:
        candidates = _rank_matches(db, query, top_k=top_k)
        state = _match_state(candidates)
        return {
            "state": state,
            "threshold": MATCH_THRESHOLD,
            "margin": MATCH_MARGIN,
            "descriptor_version": ENCODER_VERSION,
            "dog_confidence": dog_confidence,
            "candidates": _visible_match_candidates(candidates, state),
            "message": {
                "candidates": "Review the suggested passport before adding a sighting.",
                "needs_confirmation": "The top candidates are too close to call automatically. Compare the photos and confirm with a volunteer or vet.",
                "new_or_uncertain": "No safe identity match was found. Treat this as a new or uncertain dog.",
            }[state],
        }
    finally:
        db.close()


@router.get("/photos/{photo_id}")
async def registry_photo(photo_id: UUID) -> FileResponse:
    """Serve the privacy-clean registry reference image for a public passport."""
    db = SessionLocal()
    try:
        photo = db.get(DogPhoto, photo_id)
        if photo is None:
            raise _problem("photo_not_found", "That registry photo could not be found.", 404)
        try:
            path = registry_media_store.path_for(photo.storage_key)
        except RegistryMediaError as exc:
            raise _problem("photo_unavailable", "That registry photo is unavailable.", 404) from exc
        if not path.is_file():
            raise _problem("photo_unavailable", "That registry photo is no longer available.", 404)
        return FileResponse(
            path,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=3600"},
        )
    finally:
        db.close()


@router.get("/photos/{photo_id}/candidates")
async def compare_match_candidates(photo_id: UUID, top_k: int = 5) -> dict:
    """Return side-by-side comparison data for a human reviewer."""
    db = SessionLocal()
    try:
        query_photo = db.get(DogPhoto, photo_id)
        if query_photo is None or query_photo.embedding_json is None:
            raise _problem("photo_not_reviewable", "That photo is not available for identity review.", 404)
        query = json.loads(query_photo.embedding_json)
        ranked = _rank_matches(db, query, top_k=top_k, exclude_photo_id=photo_id)
        candidates = []
        for ranked_item in ranked:
            score = ranked_item["score"]
            dog = db.get(RegistryDog, UUID(ranked_item["dog_id"]))
            if dog is None:
                continue
            aliases = db.scalars(select(DogAlias.alias).where(DogAlias.dog_id == dog.id)).all()
            candidates.append(
                {
                    "dog_id": str(dog.id),
                    "public_code": dog.public_code,
                    "display_name": dog.display_name,
                    "distinguishing_marks": dog.distinguishing_marks,
                    "aliases": aliases,
                    "score": score,
                    "confidence_language": confidence_language(score),
                    "reference_photo_id": ranked_item["reference_photo_id"],
                }
            )
        decisions = db.scalars(
            select(MatchDecision)
            .where(MatchDecision.photo_id == photo_id)
            .order_by(MatchDecision.created_at.desc())
        ).all()
        return {
            "photo_id": str(photo_id),
            "automatic_matching_is_advisory": True,
            "candidates": candidates,
            "decisions": [
                {
                    "id": str(item.id),
                    "candidate_dog_id": str(item.candidate_dog_id) if item.candidate_dog_id else None,
                    "decision": item.decision,
                    "reviewer_role": item.reviewer_role,
                    "confidence_language": item.confidence_language,
                    "created_at": item.created_at.isoformat(),
                }
                for item in decisions
            ],
        }
    finally:
        db.close()


@router.post("/photos/{photo_id}/decision", status_code=status.HTTP_201_CREATED)
async def decide_match(
    photo_id: UUID,
    payload: MatchDecisionCreate = Body(...),
    reviewer: Dog = Depends(get_current_dog),
) -> dict:
    """Record an explicit human decision; conflicting confirmations are held for review."""
    db = SessionLocal()
    try:
        try:
            values = payload.model_dump()
            values["reviewer_id"] = reviewer.id
            decision, conflict = record_match_decision(db, photo_id=photo_id, **values)
        except ValueError as exc:
            raise _problem("invalid_match_decision", str(exc), 404 if "does not exist" in str(exc) else 422) from exc
        db.commit()
        return {
            "id": str(decision.id),
            "photo_id": str(photo_id),
            "decision": decision.decision,
            "candidate_dog_id": str(decision.candidate_dog_id) if decision.candidate_dog_id else None,
            "conflict": conflict,
            "confidence_language": decision.confidence_language,
            "automatic_matching_is_advisory": True,
        }
    finally:
        db.close()


@router.post("/dogs/merge")
async def merge_dogs(
    payload: MergeCreate = Body(...), reviewer: Dog = Depends(get_current_dog)
) -> dict:
    db = SessionLocal()
    try:
        try:
            values = payload.model_dump()
            values["reviewer_id"] = reviewer.id
            target = merge_registry_dog(db, **values)
        except ValueError as exc:
            raise _problem("invalid_merge", str(exc)) from exc
        db.commit()
        return {"status": "merged", "target_dog_id": str(target.id), "reversible": True}
    finally:
        db.close()


@router.post("/dogs/split")
async def split_dog(
    payload: SplitCreate = Body(...), reviewer: Dog = Depends(get_current_dog)
) -> dict:
    db = SessionLocal()
    try:
        try:
            values = payload.model_dump()
            values["reviewer_id"] = reviewer.id
            dog = split_registry_dog(db, **values)
        except ValueError as exc:
            raise _problem("invalid_split", str(exc)) from exc
        db.commit()
        return {"status": "split", "dog_id": str(dog.id), "audit_required": True}
    finally:
        db.close()
