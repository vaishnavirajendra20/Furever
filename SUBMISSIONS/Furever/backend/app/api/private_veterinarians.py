"""Owner-granted veterinarian access to private PetDog records."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import OwnerAccount, PrivateDog
from app.api.owners import _owner_dog, get_current_owner
from app.assessments.models import PrivateAssistantCheck
from app.db.session import get_db
from app.dogs.security import (
    hash_password,
    issue_veterinarian_token,
    verify_password,
    verify_veterinarian_token,
)
from app.veterinarians.models import (
    PrivateDogVeterinarianAccess,
    PrivateDogVeterinaryRecord,
    Veterinarian,
    VeterinarianAccount,
)
from app.veterinarians.private_schemas import (
    OwnerVisitSummaryCreate,
    VeterinarianGrantCreate,
    VeterinarianLogin,
    VeterinarianRegister,
    VeterinarianReportCreate,
)

router = APIRouter(tags=["private veterinary records"])


def _clean(value: str | None) -> str | None:
    return value.strip() or None if value is not None else None


def _record_response(record: PrivateDogVeterinaryRecord, *, author_name: str | None = None) -> dict:
    visit_at = record.visit_at.replace(tzinfo=UTC) if record.visit_at.tzinfo is None else record.visit_at
    return {
        "id": str(record.id),
        "private_dog_id": str(record.private_dog_id),
        "record_type": record.record_type,
        "visit_at": visit_at.isoformat(),
        "original_text": record.original_text,
        "treatment": record.treatment,
        "follow_up": record.follow_up,
        "source": record.source,
        "verification_status": record.verification_status,
        "author_role": "owner" if record.record_type == "owner_visit_summary" else "veterinarian",
        "author_name": author_name,
        "created_at": record.created_at.replace(tzinfo=UTC).isoformat() if record.created_at.tzinfo is None else record.created_at.isoformat(),
    }


def _current_veterinarian(request: Request, db: Session = Depends(get_db)) -> VeterinarianAccount:
    header = request.headers.get("Authorization", "")
    token = header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else ""
    account_id = verify_veterinarian_token(token)
    account = db.get(VeterinarianAccount, account_id) if account_id else None
    if account is None:
        raise HTTPException(status_code=401, detail={"code": "veterinarian_unauthorized", "message": "Sign in to your veterinarian account."})
    return account


@router.post("/private-veterinarians/register", status_code=status.HTTP_201_CREATED)
async def register_veterinarian(body: VeterinarianRegister, db: Session = Depends(get_db)) -> dict:
    login_id = body.login_id.strip().lower()
    if db.scalar(select(VeterinarianAccount.id).where(VeterinarianAccount.login_id == login_id)):
        raise HTTPException(status_code=409, detail={"code": "login_id_taken", "message": "That veterinarian login is already registered."})
    salt, password_hash = hash_password(body.password)
    now = datetime.now(UTC)
    profile = Veterinarian(
        full_name=body.full_name.strip(), clinic_name=_clean(body.clinic_name),
        registration_id=_clean(body.registration_id), identity_verification_status="unverified",
        clinic_verification_status="unverified", created_at=now, updated_at=now,
    )
    db.add(profile)
    db.flush()
    account = VeterinarianAccount(veterinarian_id=profile.id, login_id=login_id, password_hash=password_hash, password_salt=salt, created_at=now)
    db.add(account)
    db.commit()
    db.refresh(account)
    return {"token": issue_veterinarian_token(account.id), "login_id": account.login_id, "full_name": profile.full_name, "identity_verification_status": profile.identity_verification_status}


@router.post("/private-veterinarians/login")
async def login_veterinarian(body: VeterinarianLogin, db: Session = Depends(get_db)) -> dict:
    account = db.scalar(select(VeterinarianAccount).where(VeterinarianAccount.login_id == body.login_id.strip().lower()))
    if account is None or not verify_password(body.password, salt_hex=account.password_salt, hash_hex=account.password_hash):
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "The veterinarian login or password is incorrect."})
    profile = db.get(Veterinarian, account.veterinarian_id)
    return {"token": issue_veterinarian_token(account.id), "login_id": account.login_id, "full_name": profile.full_name if profile else "Veterinarian", "identity_verification_status": profile.identity_verification_status if profile else "unverified"}


@router.get("/private-veterinarians/me/pets")
async def list_granted_pets(db: Session = Depends(get_db), vet: VeterinarianAccount = Depends(_current_veterinarian)) -> list[dict]:
    rows = db.execute(
        select(PrivateDog, PrivateDogVeterinarianAccess.granted_at)
        .join(PrivateDogVeterinarianAccess, PrivateDogVeterinarianAccess.private_dog_id == PrivateDog.id)
        .where(PrivateDogVeterinarianAccess.veterinarian_account_id == vet.id, PrivateDog.archived_at.is_(None))
        .order_by(PrivateDog.name)
    ).all()
    return [{"id": str(dog.id), "name": dog.name, "granted_at": granted_at.replace(tzinfo=UTC).isoformat() if granted_at.tzinfo is None else granted_at.isoformat()} for dog, granted_at in rows]


def _vet_grant(db: Session, vet: VeterinarianAccount, private_dog_id: uuid.UUID) -> PrivateDog:
    dog = db.scalar(
        select(PrivateDog).join(PrivateDogVeterinarianAccess, PrivateDogVeterinarianAccess.private_dog_id == PrivateDog.id)
        .where(PrivateDog.id == private_dog_id, PrivateDog.archived_at.is_(None), PrivateDogVeterinarianAccess.veterinarian_account_id == vet.id)
    )
    if dog is None:
        raise HTTPException(status_code=404, detail={"code": "pet_access_not_found", "message": "That pet is not shared with this veterinarian account."})
    return dog


@router.post("/private-veterinarians/me/pets/{private_dog_id}/reports", status_code=status.HTTP_201_CREATED)
async def add_veterinarian_report(private_dog_id: uuid.UUID, body: VeterinarianReportCreate, db: Session = Depends(get_db), vet: VeterinarianAccount = Depends(_current_veterinarian)) -> dict:
    dog = _vet_grant(db, vet, private_dog_id)
    profile = db.get(Veterinarian, vet.veterinarian_id)
    visit_at = body.visit_at.astimezone(UTC).replace(tzinfo=None)
    now = datetime.now(UTC).replace(tzinfo=None)
    record = PrivateDogVeterinaryRecord(
        private_dog_id=dog.id, record_type="veterinary_report", veterinarian_account_id=vet.id,
        visit_at=visit_at, original_text=body.original_text.strip(), treatment=_clean(body.treatment),
        follow_up=_clean(body.follow_up), source="veterinarian_entered",
        # The profile can be self-registered; this flow has no independent identity
        # verification process, so authentication alone must never mark a report verified.
        verification_status="unverified",
        created_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _record_response(record, author_name=profile.full_name if profile else None)


@router.get("/private-veterinarians/me/pets/{private_dog_id}/records")
async def veterinarian_pet_records(private_dog_id: uuid.UUID, db: Session = Depends(get_db), vet: VeterinarianAccount = Depends(_current_veterinarian)) -> list[dict]:
    dog = _vet_grant(db, vet, private_dog_id)
    rows = db.execute(
        select(PrivateDogVeterinaryRecord, Veterinarian.full_name)
        .outerjoin(VeterinarianAccount, VeterinarianAccount.id == PrivateDogVeterinaryRecord.veterinarian_account_id)
        .outerjoin(Veterinarian, Veterinarian.id == VeterinarianAccount.veterinarian_id)
        .where(PrivateDogVeterinaryRecord.private_dog_id == dog.id)
        .order_by(PrivateDogVeterinaryRecord.visit_at.desc(), PrivateDogVeterinaryRecord.created_at.desc())
        .limit(200)
    ).all()
    return [_record_response(record, author_name=name) for record, name in rows]


@router.get("/private-veterinarians/me/pets/{private_dog_id}/assistant-history")
async def veterinarian_pet_assistant_history(private_dog_id: uuid.UUID, db: Session = Depends(get_db), vet: VeterinarianAccount = Depends(_current_veterinarian)) -> list[dict]:
    """Return completed AI checks only for pets currently shared with this account."""
    dog = _vet_grant(db, vet, private_dog_id)
    checks = db.scalars(
        select(PrivateAssistantCheck)
        .where(PrivateAssistantCheck.private_dog_id == dog.id)
        .order_by(PrivateAssistantCheck.created_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": str(check.id),
            "created_at": check.created_at.replace(tzinfo=UTC).isoformat() if check.created_at.tzinfo is None else check.created_at.isoformat(),
            "urgency": check.urgency,
            "triggered_red_flags": check.triggered_red_flags,
            "present_symptoms": check.present_symptoms,
            "possible_explanations": check.possible_explanations,
            "recommended_next_steps": check.recommended_next_steps,
            "what_to_monitor": check.what_to_monitor,
            "source": check.source,
            "verification_status": check.verification_status,
        }
        for check in checks
    ]


@router.post("/owners/private-dogs/{private_dog_id}/veterinarians", status_code=status.HTTP_201_CREATED)
async def grant_veterinarian(private_dog_id: uuid.UUID, body: VeterinarianGrantCreate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    if dog.owner_account_id != owner.id:
        raise HTTPException(status_code=403, detail={"code": "owner_permission_required", "message": "Only the pet owner can grant veterinarian access."})
    if dog.archived_at is not None:
        raise HTTPException(status_code=409, detail={"code": "pet_archived", "message": "Veterinarian access cannot be changed for an archived profile."})
    account = db.scalar(select(VeterinarianAccount).where(VeterinarianAccount.login_id == body.login_id.strip().lower()))
    if account is None:
        raise HTTPException(status_code=404, detail={"code": "veterinarian_not_found", "message": "That veterinarian account was not found. Ask them to register first."})
    existing = db.scalar(select(PrivateDogVeterinarianAccess).where(PrivateDogVeterinarianAccess.private_dog_id == dog.id, PrivateDogVeterinarianAccess.veterinarian_account_id == account.id))
    if existing:
        raise HTTPException(status_code=409, detail={"code": "access_already_granted", "message": "This veterinarian already has access to this pet."})
    grant = PrivateDogVeterinarianAccess(private_dog_id=dog.id, veterinarian_account_id=account.id, granted_at=datetime.now(UTC).replace(tzinfo=None))
    db.add(grant)
    db.commit()
    profile = db.get(Veterinarian, account.veterinarian_id)
    return {"id": str(grant.id), "login_id": account.login_id, "full_name": profile.full_name if profile else "Veterinarian", "granted_at": grant.granted_at.replace(tzinfo=UTC).isoformat()}


@router.get("/owners/private-dogs/{private_dog_id}/veterinarians")
async def list_veterinarian_grants(private_dog_id: uuid.UUID, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> list[dict]:
    dog = _owner_dog(db, owner, private_dog_id)
    if dog.owner_account_id != owner.id:
        raise HTTPException(status_code=403, detail={"code": "owner_permission_required", "message": "Only the pet owner can review veterinarian access grants."})
    rows = db.execute(
        select(PrivateDogVeterinarianAccess, VeterinarianAccount.login_id, Veterinarian.full_name)
        .join(VeterinarianAccount, VeterinarianAccount.id == PrivateDogVeterinarianAccess.veterinarian_account_id)
        .join(Veterinarian, Veterinarian.id == VeterinarianAccount.veterinarian_id)
        .where(PrivateDogVeterinarianAccess.private_dog_id == dog.id)
        .order_by(PrivateDogVeterinarianAccess.granted_at.desc())
    ).all()
    return [{"id": str(grant.id), "login_id": login_id, "full_name": full_name, "granted_at": grant.granted_at.replace(tzinfo=UTC).isoformat() if grant.granted_at.tzinfo is None else grant.granted_at.isoformat()} for grant, login_id, full_name in rows]


@router.delete("/owners/private-dogs/{private_dog_id}/veterinarians/{grant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_veterinarian(private_dog_id: uuid.UUID, grant_id: uuid.UUID, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> None:
    dog = _owner_dog(db, owner, private_dog_id)
    if dog.owner_account_id != owner.id:
        raise HTTPException(status_code=403, detail={"code": "owner_permission_required", "message": "Only the pet owner can revoke veterinarian access."})
    grant = db.scalar(select(PrivateDogVeterinarianAccess).where(PrivateDogVeterinarianAccess.id == grant_id, PrivateDogVeterinarianAccess.private_dog_id == private_dog_id))
    if dog is None or grant is None:
        raise HTTPException(status_code=404, detail={"code": "veterinarian_access_not_found", "message": "That veterinarian access grant was not found."})
    db.delete(grant)
    db.commit()


@router.get("/owners/private-dogs/{private_dog_id}/veterinary-records")
async def owner_veterinary_records(private_dog_id: uuid.UUID, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> list[dict]:
    dog = _owner_dog(db, owner, private_dog_id)
    rows = db.execute(
        select(PrivateDogVeterinaryRecord, Veterinarian.full_name)
        .outerjoin(VeterinarianAccount, VeterinarianAccount.id == PrivateDogVeterinaryRecord.veterinarian_account_id)
        .outerjoin(Veterinarian, Veterinarian.id == VeterinarianAccount.veterinarian_id)
        .where(PrivateDogVeterinaryRecord.private_dog_id == dog.id)
        .order_by(PrivateDogVeterinaryRecord.visit_at.desc(), PrivateDogVeterinaryRecord.created_at.desc())
        .limit(200)
    ).all()
    return [_record_response(record, author_name=name) for record, name in rows]


@router.post("/owners/private-dogs/{private_dog_id}/veterinary-records", status_code=status.HTTP_201_CREATED)
async def owner_visit_completed(private_dog_id: uuid.UUID, body: OwnerVisitSummaryCreate, db: Session = Depends(get_db), owner: OwnerAccount = Depends(get_current_owner)) -> dict:
    dog = _owner_dog(db, owner, private_dog_id)
    if dog.owner_account_id != owner.id:
        raise HTTPException(status_code=403, detail={"code": "owner_permission_required", "message": "Only the pet owner can record a Vet visit completed summary."})
    if dog.archived_at is not None:
        raise HTTPException(status_code=409, detail={"code": "pet_archived", "message": "A visit summary cannot be added to an archived profile."})
    visit_at = body.visit_at.astimezone(UTC).replace(tzinfo=None)
    now = datetime.now(UTC).replace(tzinfo=None)
    record = PrivateDogVeterinaryRecord(
        private_dog_id=dog.id, record_type="owner_visit_summary", veterinarian_account_id=None,
        visit_at=visit_at, original_text=body.original_text.strip(), treatment=_clean(body.treatment),
        follow_up=_clean(body.follow_up), source="owner_entered", verification_status="unverified", created_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _record_response(record)


__all__ = ["router"]
