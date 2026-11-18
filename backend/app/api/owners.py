"""Owner accounts and multi-profile private-dog management."""

from __future__ import annotations

import io
import json
import uuid
from datetime import UTC, datetime

import structlog
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.accounts.models import (
    LostDogCase,
    LostDogCaseAudit,
    OwnerAccount,
    PrivateDog,
    PrivateDogCareEvent,
    PrivateDogMember,
    PrivateDogPhoto,
    PrivateDogReminder,
)
from app.accounts.schemas import (
    LostDogCaseCreate,
    LostDogCaseUpdate,
    OwnerLogin,
    OwnerProfile,
    OwnerRegister,
    PrivateCareEventCreate,
    PrivateDogCreate,
    PrivateDogMemberCreate,
    PrivateDogMemberProfile,
    PrivateDogProfile,
    PrivateDogUpdate,
    PrivatePhotoAnalysisUpdate,
    PrivatePhotoBreedUpdate,
    PrivateReminderCreate,
    PrivateReminderUpdate,
)
from app.accounts.storage import PrivatePetMediaError, PrivatePetMediaStore
from app.assessments.models import PrivateAssistantCheck
from app.config import get_settings
from app.db.session import get_db
from app.dogs.models import Dog
from app.dogs.security import hash_password, issue_owner_token, verify_owner_token, verify_password
from app.medications.models import Medication
from app.moods.models import MOODS, MoodEntry, PrivateDogMoodEntry
from app.moods.schemas import PrivateDogMoodCreate
from app.registry.matching import IdentificationModelUnavailable, embedding, serialise, similarity
from app.registry.models import LostFoundNotification
from app.veterinarians.models import PrivateDogVeterinaryRecord, Veterinarian, VeterinarianAccount
from app.visits.models import VeterinaryVisit, VisitDocument

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/owners", tags=["owners"])


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "unauthorized", "message": "That owner login is not valid. Please sign in again."},
    )


def get_current_owner(request: Request, db: Session = Depends(get_db)) -> OwnerAccount:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise _unauthorized()
    owner_id = verify_owner_token(header.removeprefix("Bearer ").strip())
    owner = db.get(OwnerAccount, owner_id) if owner_id is not None else None
    if owner is None:
        raise _unauthorized()
    return owner


def get_optional_current_owner(request: Request, db: Session = Depends(get_db)) -> OwnerAccount | None:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    owner_id = verify_owner_token(header.removeprefix("Bearer ").strip())
    return db.get(OwnerAccount, owner_id) if owner_id is not None else None


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _owner_profile(owner: OwnerAccount) -> dict:
    return OwnerProfile(id=owner.id, login_id=owner.login_id, display_name=owner.display_name).model_dump(mode="json")


def _private_profile(dog: PrivateDog) -> dict:
    return PrivateDogProfile(
        id=dog.id,
        name=dog.name,
        breed=dog.breed,
        date_of_birth=dog.date_of_birth,
        sex=dog.sex,
        weight_kg=dog.weight_kg,
        allergies=dog.allergies,
        medical_conditions=dog.medical_conditions,
        archived_at=dog.archived_at,
        sharing_mode=dog.sharing_mode,
    ).model_dump(mode="json")


def _private_photo(photo: PrivateDogPhoto, dog: PrivateDog) -> dict:
    return {
        "id": str(photo.id),
        "created_at": photo.created_at.isoformat(),
        "url": f"/owners/private-dogs/{dog.id}/photos/{photo.id}",
        "is_primary": photo.is_primary,
        "analysis": {
            "state": photo.analysis_state,
            "analysis_id": photo.analysis_id,
            "ai_breed": photo.ai_breed,
            "ai_decision": photo.ai_decision,
            "owner_confirmed_breed": photo.owner_confirmed_breed,
            "owner_confirmed_at": photo.owner_confirmed_at.isoformat() if photo.owner_confirmed_at else None,
            "packet": photo.analysis_payload,
        },
        "identity_check": {
            "state": photo.identity_state,
            "score": photo.identity_score,
            "reference_photo_id": str(photo.identity_reference_photo_id) if photo.identity_reference_photo_id else None,
            "checked_at": photo.identity_checked_at.isoformat() if photo.identity_checked_at else None,
            "user_confirmed": photo.identity_user_confirmed,
        },
    }


def _private_identity_check(db: Session, dog: PrivateDog, data: bytes) -> tuple[dict, str]:
    try:
        image = Image.open(io.BytesIO(data)).convert("RGB")
        vector = embedding(image)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=422, detail={"code": "invalid_photo", "message": "That file is not a readable dog photo."}) from exc
    except IdentificationModelUnavailable:
        return ({"state": "abstained", "score": None, "reference_photo_id": None, "message": "The visual identity check is unavailable, so the photo can still be saved for review."}, serialise(vector) if "vector" in locals() else "")

    references = db.scalars(select(PrivateDogPhoto).where(PrivateDogPhoto.private_dog_id == dog.id, PrivateDogPhoto.identity_embedding_json.is_not(None))).all()
    if not references:
        return ({"state": "no_reference", "score": None, "reference_photo_id": None, "message": "This is the first visual reference for this Pet Dog."}, serialise(vector))
    best_photo = None
    best_score = -1.0
    for reference in references:
        try:
            score = similarity(vector, json.loads(reference.identity_embedding_json or ""))
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if score > best_score:
            best_photo, best_score = reference, score
    if best_photo is None:
        return ({"state": "abstained", "score": None, "reference_photo_id": None, "message": "There is not enough usable reference data to compare this photo."}, serialise(vector))
    state = "consistent" if best_score >= 0.72 else "needs_confirmation"
    message = "This photo looks consistent with the existing Pet Dog references." if state == "consistent" else "This photo looks substantially different from the existing Pet Dog references. Is it the same dog?"
    return ({"state": state, "score": best_score, "reference_photo_id": str(best_photo.id), "message": message}, serialise(vector))


def _owner_dog(db: Session, owner: OwnerAccount, private_dog_id: uuid.UUID) -> PrivateDog:
    dog = db.scalar(
        select(PrivateDog).where(
            PrivateDog.id == private_dog_id,
            or_(
                PrivateDog.owner_account_id == owner.id,
                select(PrivateDogMember.id)
                .where(
                    PrivateDogMember.private_dog_id == PrivateDog.id,
                    PrivateDogMember.owner_account_id == owner.id,
                )
                .exists(),
            ),
        )
    )
    if dog is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "private_dog_not_found", "message": "That private dog profile was not found."},
        )
    return dog


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_owner(body: OwnerRegister, db: Session = Depends(get_db)) -> dict:
    login_id = body.login_id.strip()
    if db.scalar(select(OwnerAccount).where(OwnerAccount.login_id == login_id)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "owner_login_taken", "message": "That owner login is already in use."},
        )
    salt, digest = hash_password(body.password)
    now = datetime.now(UTC)
    owner = OwnerAccount(
        login_id=login_id,
        password_hash=digest,
        password_salt=salt,
        display_name=_clean(body.display_name),
        created_at=now,
        updated_at=now,
    )
    db.add(owner)
    db.commit()
    db.refresh(owner)
    return {"token": issue_owner_token(owner.id), "owner": _owner_profile(owner), "private_dogs": []}


@router.post("/login")
async def login_owner(body: OwnerLogin, db: Session = Depends(get_db)) -> dict:
    owner = db.scalar(select(OwnerAccount).where(OwnerAccount.login_id == body.login_id.strip()))
    if owner is None or not verify_password(
        body.password, salt_hex=owner.password_salt, hash_hex=owner.password_hash
    ):
        raise _unauthorized()
    dogs = db.scalars(
        select(PrivateDog)
        .where(PrivateDog.owner_account_id == owner.id, PrivateDog.archived_at.is_(None))
        .order_by(PrivateDog.created_at)
    ).all()
    return {
        "token": issue_owner_token(owner.id),
        "owner": _owner_profile(owner),
        "private_dogs": [_private_profile(dog) for dog in dogs],
    }


@router.get("/me")
async def owner_me(owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    return _owner_profile(owner)


@router.get("/private-dogs")
async def list_private_dogs(
    include_archived: bool = False,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> list[dict]:
    query = select(PrivateDog).where(
        or_(
            PrivateDog.owner_account_id == owner.id,
            select(PrivateDogMember.id)
            .where(
                PrivateDogMember.private_dog_id == PrivateDog.id,
                PrivateDogMember.owner_account_id == owner.id,
            )
            .exists(),
        )
    ).order_by(PrivateDog.created_at)
    if not include_archived:
        query = query.where(PrivateDog.archived_at.is_(None))
    return [_private_profile(dog) for dog in db.scalars(query).all()]


@router.post("/private-dogs", status_code=status.HTTP_201_CREATED)
async def create_private_dog(
    body: PrivateDogCreate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    now = datetime.now(UTC)
    salt, digest = hash_password(uuid.uuid4().hex)
    legacy = Dog(
        login_id=f"private-{uuid.uuid4().hex}",
        password_hash=digest,
        password_salt=salt,
        name=body.name.strip(),
        breed=_clean(body.breed),
        date_of_birth=body.date_of_birth,
        sex=_clean(body.sex),
        weight_kg=body.weight_kg,
        allergies=_clean(body.allergies),
        medical_conditions=_clean(body.medical_conditions),
        created_at=now,
        updated_at=now,
    )
    db.add(legacy)
    db.flush()
    dog = PrivateDog(
        owner_account_id=owner.id,
        legacy_dog_id=legacy.id,
        name=legacy.name,
        breed=legacy.breed,
        date_of_birth=legacy.date_of_birth,
        sex=legacy.sex,
        weight_kg=legacy.weight_kg,
        allergies=legacy.allergies,
        medical_conditions=legacy.medical_conditions,
        sharing_mode="private",
        created_at=now,
        updated_at=now,
    )
    db.add(dog)
    db.commit()
    db.refresh(dog)
    logger.info("private_dog.created", owner_id=str(owner.id), private_dog_id=str(dog.id))
    return _private_profile(dog)


@router.patch("/private-dogs/{private_dog_id}")
async def update_private_dog(
    private_dog_id: uuid.UUID,
    body: PrivateDogUpdate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    updates = body.model_dump(exclude_unset=True)
    if "name" in updates:
        updates["name"] = _clean(updates["name"])
        if updates["name"] is None:
            raise HTTPException(status_code=422, detail={"code": "bad_request", "message": "The dog's name cannot be empty."})
    for field, value in updates.items():
        setattr(dog, field, _clean(value) if isinstance(value, str) else value)
    if dog.legacy_dog_id is not None:
        legacy = db.get(Dog, dog.legacy_dog_id)
        if legacy is not None:
            for field, value in updates.items():
                setattr(legacy, field, value)
            legacy.updated_at = datetime.now(UTC)
    dog.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(dog)
    return _private_profile(dog)


@router.delete("/private-dogs/{private_dog_id}")
async def archive_private_dog(
    private_dog_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = db.scalar(
        select(PrivateDog).where(
            PrivateDog.id == private_dog_id,
            PrivateDog.owner_account_id == owner.id,
        )
    )
    if dog is None:
        raise HTTPException(status_code=404, detail={"code": "private_dog_not_found", "message": "That private dog profile was not found."})
    dog.archived_at = datetime.now(UTC)
    dog.updated_at = datetime.now(UTC)
    db.commit()
    return _private_profile(dog)


@router.post("/private-dogs/{private_dog_id}/members", status_code=status.HTTP_201_CREATED)
async def add_private_dog_member(
    private_dog_id: uuid.UUID,
    body: PrivateDogMemberCreate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = db.scalar(
        select(PrivateDog).where(
            PrivateDog.id == private_dog_id,
            PrivateDog.owner_account_id == owner.id,
            PrivateDog.archived_at.is_(None),
        )
    )
    if dog is None:
        raise HTTPException(status_code=404, detail={"code": "private_dog_not_found", "message": "That private dog profile was not found."})
    member = db.scalar(select(OwnerAccount).where(OwnerAccount.login_id == body.login_id.strip()))
    if member is None:
        raise HTTPException(status_code=404, detail={"code": "owner_not_found", "message": "That caregiver account was not found."})
    if member.id == owner.id:
        raise HTTPException(status_code=409, detail={"code": "owner_already_has_access", "message": "The owner already has access to this profile."})
    existing = db.scalar(select(PrivateDogMember).where(PrivateDogMember.private_dog_id == dog.id, PrivateDogMember.owner_account_id == member.id))
    if existing is not None:
        raise HTTPException(status_code=409, detail={"code": "member_already_added", "message": "That caregiver already has access."})
    access = PrivateDogMember(private_dog_id=dog.id, owner_account_id=member.id, role=body.role.strip(), created_at=datetime.now(UTC))
    db.add(access)
    db.commit()
    return PrivateDogMemberProfile(login_id=member.login_id, role=access.role).model_dump()


@router.get("/private-dogs/{private_dog_id}/members")
async def list_private_dog_members(
    private_dog_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> list[dict]:
    dog = db.scalar(select(PrivateDog).where(PrivateDog.id == private_dog_id, PrivateDog.owner_account_id == owner.id))
    if dog is None:
        raise HTTPException(status_code=404, detail={"code": "private_dog_not_found", "message": "That private dog profile was not found."})
    rows = db.execute(
        select(OwnerAccount.login_id, PrivateDogMember.role)
        .join(PrivateDogMember, PrivateDogMember.owner_account_id == OwnerAccount.id)
        .where(PrivateDogMember.private_dog_id == dog.id)
    ).all()
    return [PrivateDogMemberProfile(login_id=login_id, role=role).model_dump() for login_id, role in rows]


@router.post("/private-dogs/{private_dog_id}/photos/check")
async def check_private_dog_photo_identity(
    private_dog_id: uuid.UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    data = await file.read()
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail={"code": "photo_too_large", "message": "That photo is too large. Choose a smaller image."})
    identity, _ = _private_identity_check(db, dog, data)
    return identity


@router.post("/private-dogs/{private_dog_id}/photos", status_code=status.HTTP_201_CREATED)
async def upload_private_dog_photo(
    private_dog_id: uuid.UUID,
    file: UploadFile = File(...),
    identity_confirmed: bool = Form(default=False),
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    data = await file.read()
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail={"code": "photo_too_large", "message": "That photo is too large. Choose a smaller image."})
    has_primary = db.scalar(select(PrivateDogPhoto.id).where(PrivateDogPhoto.private_dog_id == dog.id, PrivateDogPhoto.is_primary.is_(True))) is not None
    identity, identity_vector = _private_identity_check(db, dog, data)
    photo = PrivateDogPhoto(private_dog_id=dog.id, storage_key="pending", sha256="pending", is_primary=not has_primary, created_at=datetime.now(UTC))
    photo.identity_state = identity["state"]
    photo.identity_score = identity["score"]
    photo.identity_reference_photo_id = uuid.UUID(identity["reference_photo_id"]) if identity["reference_photo_id"] else None
    photo.identity_checked_at = datetime.now(UTC)
    photo.identity_user_confirmed = identity_confirmed
    photo.identity_embedding_json = identity_vector or None
    db.add(photo)
    db.flush()
    store = PrivatePetMediaStore()
    try:
        storage_key, digest = store.save(photo.id, data)
    except PrivatePetMediaError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail={"code": "invalid_photo", "message": str(exc)}) from exc
    photo.storage_key = storage_key
    photo.sha256 = digest
    db.commit()
    return _private_photo(photo, dog)


@router.post("/private-dogs/{private_dog_id}/photos/{photo_id}/primary")
async def set_primary_private_dog_photo(
    private_dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.id == photo_id, PrivateDogPhoto.private_dog_id == dog.id))
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "photo_not_found", "message": "That private pet photo was not found."})
    db.query(PrivateDogPhoto).filter(PrivateDogPhoto.private_dog_id == dog.id).update({PrivateDogPhoto.is_primary: False}, synchronize_session=False)
    photo.is_primary = True
    db.commit()
    db.refresh(photo)
    return _private_photo(photo, dog)


@router.patch("/private-dogs/{private_dog_id}/photos/{photo_id}/analysis")
async def save_private_dog_photo_analysis(
    private_dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    body: PrivatePhotoAnalysisUpdate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.id == photo_id, PrivateDogPhoto.private_dog_id == dog.id))
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "photo_not_found", "message": "That private pet photo was not found."})
    photo.analysis_id = body.analysis_id
    photo.analysis_state = body.state
    photo.analysis_payload = body.packet
    prediction = (body.packet or {}).get("breed_prediction") or {}
    top = prediction.get("top_1") or {}
    photo.ai_breed = top.get("breed")
    photo.ai_decision = prediction.get("decision")
    db.commit()
    db.refresh(photo)
    return _private_photo(photo, dog)


@router.patch("/private-dogs/{private_dog_id}/photos/{photo_id}/breed")
async def confirm_private_dog_photo_breed(
    private_dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    body: PrivatePhotoBreedUpdate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.id == photo_id, PrivateDogPhoto.private_dog_id == dog.id))
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "photo_not_found", "message": "That private pet photo was not found."})
    photo.owner_confirmed_breed = _clean(body.breed)
    photo.owner_confirmed_at = datetime.now(UTC) if photo.owner_confirmed_breed else None
    if photo.owner_confirmed_breed:
        dog.breed = photo.owner_confirmed_breed
        dog.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(photo)
    return _private_photo(photo, dog)


@router.get("/private-dogs/{private_dog_id}/photos/{photo_id}")
async def get_private_dog_photo(
    private_dog_id: uuid.UUID,
    photo_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> FileResponse:
    dog = _owner_dog(db, owner, private_dog_id)
    photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.id == photo_id, PrivateDogPhoto.private_dog_id == dog.id))
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "photo_not_found", "message": "That private dog photo was not found."})
    path = PrivatePetMediaStore().path_for(photo.storage_key)
    if not path.is_file():
        raise HTTPException(status_code=404, detail={"code": "photo_unavailable", "message": "That private dog photo is temporarily unavailable."})
    return FileResponse(path, media_type="image/png")


_MOOD_LABELS = dict(zip(MOODS, ("Happy / playful", "Calm / relaxed", "Normal", "Anxious / stressed", "Low energy", "Uncomfortable"), strict=True))


def _timeline_row(record_id: uuid.UUID, kind: str, occurred_at: datetime | str, title: str, summary: str, source: str, verification_status: str, **extra: object) -> dict:
    return {
        "id": str(record_id), "kind": kind,
        "occurred_at": occurred_at.isoformat() if isinstance(occurred_at, datetime) else occurred_at,
        "title": title, "summary": summary, "source": source,
        "verification_status": verification_status, "visibility": "private", **extra,
    }


def _private_timeline(db: Session, dog: PrivateDog, *, offset: int = 0, limit: int = 50) -> tuple[list[dict], bool]:
    """Merge a bounded window from each supported private record source chronologically."""
    window = offset + limit + 1
    rows: list[dict] = []
    for event in db.scalars(select(PrivateDogCareEvent).where(PrivateDogCareEvent.private_dog_id == dog.id).order_by(PrivateDogCareEvent.event_at.desc().nullslast(), PrivateDogCareEvent.created_at.desc()).limit(window)).all():
        rows.append(_timeline_row(event.id, "care_event", event.event_at or event.created_at, event.event_type, event.summary, event.source, event.verification_status))
    for photo in db.scalars(select(PrivateDogPhoto).where(PrivateDogPhoto.private_dog_id == dog.id).order_by(PrivateDogPhoto.created_at.desc()).limit(window)).all():
        photo_url = f"/owners/private-dogs/{dog.id}/photos/{photo.id}"
        rows.append(_timeline_row(photo.id, "photo", photo.created_at, "Pet photo", "Private photo saved to this pet's history.", "owner_entered", "owner_entered", photo_id=str(photo.id), photo_url=photo_url))
        if photo.analysis_state not in {"pending", "failed"} and photo.analysis_payload:
            appearance = photo.analysis_payload.get("appearance") or {}
            facts = [f"{key.replace('_', ' ')}: {value}" for key, value in appearance.items() if isinstance(value, (str, int, float)) and value not in ("", "unknown", "not_recorded")]
            summary = "; ".join(facts[:4]) or "AI visual observations saved; see the photo analysis for available details."
            rows.append(_timeline_row(photo.id, "ai_visual_observation", photo.created_at, "AI visual observation", summary, "ai_visual_observation", "unconfirmed", photo_id=str(photo.id), photo_url=photo_url))
    for mood in db.scalars(select(PrivateDogMoodEntry).where(PrivateDogMoodEntry.private_dog_id == dog.id).order_by(PrivateDogMoodEntry.entry_at.desc()).limit(window)).all():
        rows.append(_timeline_row(mood.id, "mood", mood.entry_at, f"Mood: {_MOOD_LABELS[mood.mood]}", mood.note or "Owner-recorded mood observation.", mood.source, mood.verification_status))
    for check in db.scalars(select(PrivateAssistantCheck).where(PrivateAssistantCheck.private_dog_id == dog.id).order_by(PrivateAssistantCheck.created_at.desc()).limit(window)).all():
        rows.append(_timeline_row(check.id, "assistant_check", check.created_at, "AI assistant check", f"Urgency guidance: {check.urgency}", check.source, check.verification_status))
    if dog.legacy_dog_id is not None:
        from app.assessments.models import Assessment
        for mood in db.scalars(select(MoodEntry).where(MoodEntry.dog_id == dog.legacy_dog_id).order_by(MoodEntry.entry_date.desc()).limit(window)).all():
            note = mood.note or "Earlier owner-recorded mood; original record contains a date only."
            rows.append(_timeline_row(mood.id, "mood", mood.entry_date.isoformat(), f"Mood: {_MOOD_LABELS.get(mood.mood, mood.mood)}", note, "owner_entered", "unverified"))
        for visit in db.scalars(select(VeterinaryVisit).where(VeterinaryVisit.dog_id == dog.legacy_dog_id).order_by(VeterinaryVisit.visit_date.desc().nullslast(), VeterinaryVisit.created_at.desc()).limit(window)).all():
            summary = "; ".join(value for value in (visit.reason_for_visit, visit.examination_findings, visit.tests_and_results, visit.treatments_prescribed, visit.follow_up_recommendations) if value) or visit.diagnosis or "Recorded veterinary visit."
            rows.append(_timeline_row(visit.id, "veterinary_visit", visit.visit_date or visit.created_at, "Veterinary visit", summary, visit.source, visit.verification_status, author_role="veterinarian" if visit.verification_status == "verified" else "record source"))
        for document, visit in db.execute(select(VisitDocument, VeterinaryVisit).join(VeterinaryVisit, VisitDocument.visit_id == VeterinaryVisit.id).where(VisitDocument.dog_id == dog.legacy_dog_id).order_by(VisitDocument.created_at.desc()).limit(window)).all():
            rows.append(_timeline_row(document.id, "veterinary_report", document.created_at, "Veterinary report", document.original_filename, "veterinary_document", "unverified", visit_id=str(visit.id)))
        for medication in db.scalars(select(Medication).where(Medication.dog_id == dog.legacy_dog_id).order_by(Medication.created_at.desc()).limit(window)).all():
            rows.append(_timeline_row(medication.id, "medication", medication.created_at, medication.name, medication.instructions or medication.status, medication.source, medication.verification_status))
        for assessment in db.scalars(select(Assessment).where(Assessment.dog_id == dog.legacy_dog_id).order_by(Assessment.created_at.desc()).limit(window)).all():
            rows.append(_timeline_row(assessment.id, "ai_assessment", assessment.created_at, "AI symptom assessment", f"Urgency guidance: {assessment.urgency}", assessment.source, assessment.verification_status))
    # Completed reminders are historical actions; open reminders remain in the reminders list.
    for reminder in db.scalars(select(PrivateDogReminder).where(PrivateDogReminder.private_dog_id == dog.id, PrivateDogReminder.completed_at.is_not(None)).order_by(PrivateDogReminder.completed_at.desc()).limit(window)).all():
        rows.append(_timeline_row(reminder.id, "care_event", reminder.completed_at, "Reminder completed", reminder.title, "owner_entered", "owner_entered"))
    vet_records = db.execute(
        select(PrivateDogVeterinaryRecord, Veterinarian.full_name)
        .outerjoin(VeterinarianAccount, VeterinarianAccount.id == PrivateDogVeterinaryRecord.veterinarian_account_id)
        .outerjoin(Veterinarian, Veterinarian.id == VeterinarianAccount.veterinarian_id)
        .where(PrivateDogVeterinaryRecord.private_dog_id == dog.id)
        .order_by(PrivateDogVeterinaryRecord.visit_at.desc(), PrivateDogVeterinaryRecord.created_at.desc())
        .limit(window)
    ).all()
    for record, author_name in vet_records:
        kind = "owner_vet_summary" if record.record_type == "owner_visit_summary" else "veterinary_report"
        title = "Vet visit completed" if record.record_type == "owner_visit_summary" else "Veterinary report"
        summary = "; ".join(value for value in (record.original_text, record.treatment, record.follow_up) if value)
        rows.append(_timeline_row(record.id, kind, record.visit_at, title, summary, record.source, record.verification_status, author_role="owner" if record.record_type == "owner_visit_summary" else "veterinarian", author_name=author_name))
    rows.sort(key=lambda row: row["occurred_at"], reverse=True)
    page = rows[offset : offset + limit]
    return page, len(rows) > offset + limit


@router.get("/private-dogs/{private_dog_id}/passport")
async def private_dog_passport(
    private_dog_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    photos = db.scalars(select(PrivateDogPhoto).where(PrivateDogPhoto.private_dog_id == dog.id).order_by(PrivateDogPhoto.created_at.desc())).all()
    events = db.scalars(select(PrivateDogCareEvent).where(PrivateDogCareEvent.private_dog_id == dog.id).order_by(PrivateDogCareEvent.created_at.desc())).all()
    reminders = db.scalars(select(PrivateDogReminder).where(PrivateDogReminder.private_dog_id == dog.id).order_by(PrivateDogReminder.due_at)).all()
    timeline, timeline_has_more = _private_timeline(db, dog)
    return {
        "dog": _private_profile(dog),
        "permissions": {"is_owner": dog.owner_account_id == owner.id},
        "visibility": {"mode": dog.sharing_mode, "public": False, "description": "Private to the owner account and invited caregivers."},
        "photos": [_private_photo(photo, dog) for photo in photos],
        "care_events": [{"id": str(event.id), "event_type": event.event_type, "summary": event.summary, "event_at": event.event_at.isoformat() if event.event_at else None, "source": event.source, "verification_status": event.verification_status, "visibility": event.visibility} for event in events],
        "reminders": [{"id": str(reminder.id), "title": reminder.title, "due_at": reminder.due_at.isoformat(), "completed_at": reminder.completed_at.isoformat() if reminder.completed_at else None} for reminder in reminders],
        "timeline": timeline,
        "timeline_has_more": timeline_has_more,
    }


@router.get("/private-dogs/{private_dog_id}/timeline")
async def private_dog_timeline(
    private_dog_id: uuid.UUID,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    entries, has_more = _private_timeline(db, dog, offset=offset, limit=limit)
    return {"entries": entries, "has_more": has_more, "next_offset": offset + len(entries)}


@router.get("/private-dogs/{private_dog_id}/moods")
async def list_private_dog_moods(
    private_dog_id: uuid.UUID,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    query = select(PrivateDogMoodEntry).where(PrivateDogMoodEntry.private_dog_id == dog.id).order_by(PrivateDogMoodEntry.entry_at.desc()).limit(offset + limit + 1)
    records = [
        {"id": str(item.id), "private_dog_id": str(item.private_dog_id), "entry_at": item.entry_at.replace(tzinfo=UTC).isoformat(), "time_precision": "datetime", "mood": item.mood, "note": item.note, "source": item.source, "verification_status": item.verification_status, "created_at": item.created_at.replace(tzinfo=UTC).isoformat()}
        for item in db.scalars(query).all()
    ]
    if dog.legacy_dog_id is not None:
        legacy = db.scalars(select(MoodEntry).where(MoodEntry.dog_id == dog.legacy_dog_id).order_by(MoodEntry.entry_date.desc()).limit(offset + limit + 1)).all()
        records.extend({"id": str(item.id), "private_dog_id": str(dog.id), "entry_at": item.entry_date.isoformat(), "time_precision": "date", "mood": item.mood, "note": item.note, "source": "owner_entered", "verification_status": "unverified", "created_at": item.created_at.replace(tzinfo=UTC).isoformat()} for item in legacy)
    records.sort(key=lambda item: item["entry_at"], reverse=True)
    page = records[offset : offset + limit + 1]
    has_more = len(page) > limit
    page = page[:limit]
    return {
        "entries": page,
        "has_more": has_more,
        "next_offset": offset + len(page),
    }


@router.post("/private-dogs/{private_dog_id}/moods", status_code=status.HTTP_201_CREATED)
async def add_private_dog_mood(
    private_dog_id: uuid.UUID,
    body: PrivateDogMoodCreate,
    db: Session = Depends(get_db),
    owner: OwnerAccount = Depends(get_current_owner),
) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    now = datetime.now(UTC)
    entry = PrivateDogMoodEntry(private_dog_id=dog.id, entry_at=body.entry_at.astimezone(UTC).replace(tzinfo=None), mood=body.mood, note=_clean(body.note), source="owner_entered", verification_status="owner_entered", created_at=now.replace(tzinfo=None))
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"id": str(entry.id), "private_dog_id": str(entry.private_dog_id), "entry_at": entry.entry_at.replace(tzinfo=UTC).isoformat(), "mood": entry.mood, "note": entry.note, "source": entry.source, "verification_status": entry.verification_status, "created_at": now.isoformat()}


@router.post("/private-dogs/{private_dog_id}/care-events", status_code=status.HTTP_201_CREATED)
async def add_private_care_event(private_dog_id: uuid.UUID, body: PrivateCareEventCreate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    event = PrivateDogCareEvent(private_dog_id=dog.id, event_type=body.event_type.strip(), summary=body.summary.strip(), event_at=body.event_at, created_at=datetime.now(UTC))
    db.add(event)
    db.commit()
    db.refresh(event)
    return {"id": str(event.id), "source": event.source, "verification_status": event.verification_status, "visibility": event.visibility}


@router.post("/private-dogs/{private_dog_id}/reminders", status_code=status.HTTP_201_CREATED)
async def add_private_reminder(private_dog_id: uuid.UUID, body: PrivateReminderCreate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    reminder = PrivateDogReminder(private_dog_id=dog.id, title=body.title.strip(), due_at=body.due_at, created_at=datetime.now(UTC))
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return {"id": str(reminder.id), "title": reminder.title, "due_at": reminder.due_at.isoformat(), "completed_at": None}


@router.patch("/private-dogs/{private_dog_id}/reminders/{reminder_id}")
async def update_private_reminder(private_dog_id: uuid.UUID, reminder_id: uuid.UUID, body: PrivateReminderUpdate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    reminder = db.scalar(select(PrivateDogReminder).where(PrivateDogReminder.id == reminder_id, PrivateDogReminder.private_dog_id == dog.id))
    if reminder is None:
        raise HTTPException(status_code=404, detail={"code": "reminder_not_found", "message": "That reminder was not found."})
    reminder.completed_at = datetime.now(UTC) if body.completed else None
    db.commit()
    return {"id": str(reminder.id), "completed_at": reminder.completed_at.isoformat() if reminder.completed_at else None}


def _case_payload(case: LostDogCase, *, public: bool = False) -> dict:
    payload = {
        "id": str(case.id), "public_code": case.public_code, "status": case.status,
        "public_name": case.public_name, "public_markings": case.public_markings,
        "general_area": case.general_area, "contact_method": case.contact_method,
        "photo_ids": case.selected_photo_ids, "expires_at": case.expires_at.isoformat() if case.expires_at else None,
        "created_at": case.created_at.isoformat(), "updated_at": case.updated_at.isoformat(),
    }
    if public:
        payload.pop("id", None)
        payload.pop("updated_at", None)
    return payload


def _owner_case(db: Session, owner: OwnerAccount, case_id: uuid.UUID) -> LostDogCase:
    case = db.scalar(
        select(LostDogCase).join(PrivateDog, PrivateDog.id == LostDogCase.private_dog_id).where(
            LostDogCase.id == case_id, PrivateDog.owner_account_id == owner.id
        )
    )
    if case is None:
        raise HTTPException(status_code=404, detail={"code": "lost_case_not_found", "message": "That lost-dog case was not found."})
    return case


def _validate_case_photos(db: Session, dog: PrivateDog, photo_ids: list[uuid.UUID]) -> None:
    if not photo_ids:
        return
    found = db.scalars(select(PrivateDogPhoto.id).where(PrivateDogPhoto.private_dog_id == dog.id, PrivateDogPhoto.id.in_(photo_ids))).all()
    if set(found) != set(photo_ids):
        raise HTTPException(status_code=422, detail={"code": "invalid_case_photos", "message": "Only photos already saved on this private dog can be published."})


@router.post("/private-dogs/{private_dog_id}/lost-cases", status_code=status.HTTP_201_CREATED)
async def create_lost_case(private_dog_id: uuid.UUID, body: LostDogCaseCreate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    if dog.owner_account_id != owner.id:
        raise HTTPException(status_code=403, detail={"code": "owner_only", "message": "Only the private dog owner can publish a lost-dog alert."})
    existing = db.scalar(select(LostDogCase).where(LostDogCase.private_dog_id == dog.id, LostDogCase.status.in_(["active", "paused"])))
    if existing is not None:
        raise HTTPException(status_code=409, detail={"code": "lost_case_exists", "message": "This private dog already has an open lost-dog case."})
    if body.expires_at is not None and body.expires_at <= datetime.now(UTC):
        raise HTTPException(status_code=422, detail={"code": "invalid_expiry", "message": "The expiry must be in the future."})
    _validate_case_photos(db, dog, body.photo_ids)
    now = datetime.now(UTC)
    case = LostDogCase(private_dog_id=dog.id, public_code=f"lost-{uuid.uuid4().hex[:12]}", status="active", public_name=_clean(body.public_name), public_markings=body.public_markings.strip(), general_area=body.general_area.strip(), contact_method=body.contact_method, selected_photo_ids=[str(item) for item in body.photo_ids], expires_at=body.expires_at, created_at=now, updated_at=now)
    db.add(case)
    db.flush()
    db.add(LostDogCaseAudit(case_id=case.id, action="created", status=case.status, recorded_at=now))
    db.commit()
    db.refresh(case)
    return _case_payload(case)


@router.get("/private-dogs/{private_dog_id}/lost-cases")
async def list_lost_cases(private_dog_id: uuid.UUID, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> list[dict]:
    dog = _owner_dog(db, owner, private_dog_id)
    cases = db.scalars(select(LostDogCase).where(LostDogCase.private_dog_id == dog.id).order_by(LostDogCase.created_at.desc())).all()
    return [_case_payload(case) for case in cases]


@router.patch("/lost-cases/{case_id}")
async def update_lost_case(case_id: uuid.UUID, body: LostDogCaseUpdate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    case = _owner_case(db, owner, case_id)
    if body.expires_at is not None and body.expires_at <= datetime.now(UTC):
        raise HTTPException(status_code=422, detail={"code": "invalid_expiry", "message": "The expiry must be in the future."})
    updates = body.model_dump(exclude_unset=True)
    if "photo_ids" in updates:
        dog = db.get(PrivateDog, case.private_dog_id)
        if dog is None:
            raise HTTPException(status_code=404, detail={"code": "private_dog_not_found", "message": "That private dog profile was not found."})
        _validate_case_photos(db, dog, updates["photo_ids"])
        updates["photo_ids"] = [str(item) for item in updates["photo_ids"]]
    for field, value in updates.items():
        setattr(case, "selected_photo_ids" if field == "photo_ids" else field, _clean(value) if isinstance(value, str) else value)
    case.updated_at = datetime.now(UTC)
    db.add(LostDogCaseAudit(case_id=case.id, action="updated", status=case.status, recorded_at=case.updated_at))
    db.commit()
    db.refresh(case)
    return _case_payload(case)


@router.get("/lost-dogs/{public_code}")
async def public_lost_case(public_code: str, db: Session = Depends(get_db)) -> dict:
    case = db.scalar(select(LostDogCase).where(LostDogCase.public_code == public_code))
    if case is None or case.status in {"closed", "recovered"} or (case.expires_at is not None and case.expires_at <= datetime.now(UTC)):
        raise HTTPException(status_code=404, detail={"code": "lost_case_unavailable", "message": "That lost-dog alert is no longer available."})
    return _case_payload(case, public=True)


@router.get("/lost-dogs/{public_code}/photos/{photo_id}")
async def public_lost_case_photo(public_code: str, photo_id: uuid.UUID, db: Session = Depends(get_db)) -> FileResponse:
    case = db.scalar(select(LostDogCase).where(LostDogCase.public_code == public_code))
    if case is None or case.status in {"closed", "recovered"} or (case.expires_at is not None and case.expires_at <= datetime.now(UTC)) or str(photo_id) not in case.selected_photo_ids:
        raise HTTPException(status_code=404, detail={"code": "lost_photo_unavailable", "message": "That alert photo is unavailable."})
    photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.id == photo_id, PrivateDogPhoto.private_dog_id == case.private_dog_id))
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "lost_photo_unavailable", "message": "That alert photo is unavailable."})
    path = PrivatePetMediaStore().path_for(photo.storage_key)
    if not path.is_file():
        raise HTTPException(status_code=404, detail={"code": "lost_photo_unavailable", "message": "That alert photo is unavailable."})
    return FileResponse(path, media_type="image/png")


@router.get("/lost-cases/{case_id}/notifications")
async def list_lost_case_notifications(case_id: uuid.UUID, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> list[dict]:
    case = _owner_case(db, owner, case_id)
    rows = db.scalars(select(LostFoundNotification).where(LostFoundNotification.lost_case_id == case.id).order_by(LostFoundNotification.created_at.desc())).all()
    return [{"id": str(row.id), "report_id": str(row.report_id), "state": row.state, "created_at": row.created_at.isoformat(), "message": "A found report may match this alert. Review the evidence before contacting anyone."} for row in rows]


__all__ = ["get_current_owner", "router"]
