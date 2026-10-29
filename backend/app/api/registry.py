"""Anonymous-safe street-dog photo and sighting intake (Part 3)."""

from __future__ import annotations

import hashlib
import io
import secrets
from datetime import datetime
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Body, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select

from app.config import get_settings
from app.db.base import SessionLocal
from app.imaging.normalize import normalise
from app.imaging.validation import UploadRejected, validate_upload
from app.registry.matching import embedding, serialise, similarity
from app.registry.models import DogAlias, DogPhoto, MatchDecision, RegistryDog
from app.registry.repository import (
    add_sighting,
    confidence_language,
    create_registry_dog,
    merge_registry_dog,
    record_match_decision,
    split_registry_dog,
    utc_now,
)
from app.registry.schemas import MatchDecisionCreate, MergeCreate, SplitCreate

router = APIRouter(prefix="/registry", tags=["registry"])


def _problem(code: str, message: str, code_status: int = 422) -> HTTPException:
    return HTTPException(code_status, detail={"code": code, "message": message})


def _public_code(db) -> str:
    while True:
        code = f"FD-{secrets.token_hex(4).upper()}"
        if db.scalar(select(RegistryDog.id).where(RegistryDog.public_code == code)) is None:
            return code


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

    # Hash the privacy-clean canonical image, so the same photo with different EXIF
    # headers cannot bypass duplicate detection.
    canonical = io.BytesIO()
    cleaned.save(canonical, format="PNG", optimize=True)
    digest = hashlib.sha256(canonical.getvalue()).hexdigest()
    db = SessionLocal()
    try:
        duplicate = db.scalar(select(DogPhoto).where(DogPhoto.sha256 == digest))
        if duplicate is not None:
            raise _problem("duplicate_photo", "This photo has already been submitted.", 409)
        if workflow == "existing":
            if not public_code:
                raise _problem("dog_required", "Enter the registry code for the existing dog.")
            dog = db.scalar(select(RegistryDog).where(RegistryDog.public_code == public_code.strip().upper()))
            if dog is None:
                raise _problem("dog_not_found", "That registry dog could not be found.", 404)
        else:
            dog = create_registry_dog(db, public_code=_public_code(db))
        sighting = add_sighting(
            db, dog_id=dog.id, observed_at=observed_at or utc_now(), location_label=location_label,
            latitude_approx=round(latitude, 2) if latitude is not None else None,
            longitude_approx=round(longitude, 2) if longitude is not None else None,
            location_precision="neighborhood", notes=notes, verification_status="pending",
        )
        key = f"registry/{sighting.id}.png"
        path = Path(settings.data_dir) / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical.getvalue())
        photo = DogPhoto(dog_id=dog.id, sighting_id=sighting.id, storage_key=key, sha256=digest,
                         embedding_json=serialise(embedding(cleaned)),
                         source="community_upload", verification_status="pending", created_at=utc_now())
        db.add(photo)
        db.commit()
        return {"state": "pending", "dog_id": str(dog.id), "public_code": dog.public_code,
                "sighting_id": str(sighting.id), "photo_id": str(photo.id),
                "location_precision": sighting.location_precision}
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
    """Return ranked advisory candidates, or explicitly say new/uncertain."""
    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    try:
        cleaned = normalise(validate_upload(data, max_bytes=settings.max_upload_bytes)).analysis
    except UploadRejected as exc:
        raise _problem(str(exc.code), exc.message) from exc
    query = embedding(cleaned)
    db = SessionLocal()
    try:
        rows = db.scalars(select(DogPhoto).where(DogPhoto.embedding_json.is_not(None))).all()
        best: dict[UUID, tuple[float, DogPhoto]] = {}
        for photo in rows:
            score = similarity(query, __import__("json").loads(photo.embedding_json))
            if photo.dog_id not in best or score > best[photo.dog_id][0]:
                best[photo.dog_id] = (score, photo)
        ranked = sorted(best.values(), key=lambda item: item[0], reverse=True)[:max(1, min(top_k, 10))]
        threshold = 0.88
        return {"state": "candidates" if ranked and ranked[0][0] >= threshold else "new_or_uncertain",
                "threshold": threshold, "candidates": [{"dog_id": str(photo.dog_id),
                "public_code": db.get(RegistryDog, photo.dog_id).public_code, "score": score,
                "reference_photo_id": str(photo.id)} for score, photo in ranked]}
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
        query = __import__("json").loads(query_photo.embedding_json)
        best: dict[UUID, tuple[float, DogPhoto]] = {}
        rows = db.scalars(
            select(DogPhoto).where(
                DogPhoto.embedding_json.is_not(None),
                DogPhoto.id != photo_id,
            )
        ).all()
        for photo in rows:
            score = similarity(query, __import__("json").loads(photo.embedding_json))
            if photo.dog_id not in best or score > best[photo.dog_id][0]:
                best[photo.dog_id] = (score, photo)
        candidates = []
        for score, reference in sorted(best.values(), key=lambda item: item[0], reverse=True)[: max(1, min(top_k, 10))]:
            dog = db.get(RegistryDog, reference.dog_id)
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
                    "reference_photo_id": str(reference.id),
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
async def decide_match(photo_id: UUID, payload: MatchDecisionCreate = Body(...)) -> dict:
    """Record an explicit human decision; conflicting confirmations are held for review."""
    db = SessionLocal()
    try:
        try:
            decision, conflict = record_match_decision(db, photo_id=photo_id, **payload.model_dump())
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
async def merge_dogs(payload: MergeCreate = Body(...)) -> dict:
    db = SessionLocal()
    try:
        try:
            target = merge_registry_dog(db, **payload.model_dump())
        except ValueError as exc:
            raise _problem("invalid_merge", str(exc)) from exc
        db.commit()
        return {"status": "merged", "target_dog_id": str(target.id), "reversible": True}
    finally:
        db.close()


@router.post("/dogs/split")
async def split_dog(payload: SplitCreate = Body(...)) -> dict:
    db = SessionLocal()
    try:
        try:
            dog = split_registry_dog(db, **payload.model_dump())
        except ValueError as exc:
            raise _problem("invalid_split", str(exc)) from exc
        db.commit()
        return {"status": "split", "dog_id": str(dog.id), "audit_required": True}
    finally:
        db.close()
