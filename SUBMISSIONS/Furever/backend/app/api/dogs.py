"""Dog account and profile endpoints. Master prompt Task 2.1.

``get_current_dog`` is the single enforcement point for "records belonging to one dog must
never appear in another dog's account" (Task 2.1 requirement 6): every dog-scoped endpoint
takes it as a dependency and receives the authenticated ``Dog``, so a query can only ever
run against the caller's own dog id. There is no route where a client supplies a dog id
directly - it comes from the signed bearer token alone.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.accounts.models import PrivateDog, PrivateDogMember
from app.db.session import get_db
from app.dogs.models import Dog
from app.dogs.schemas import DogCreate, DogLogin, DogProfile, DogProfileUpdate
from app.dogs.security import (
    hash_password,
    issue_token,
    verify_owner_token,
    verify_password,
    verify_token,
)

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/dogs", tags=["dogs"])


def _unauthorized(message: str = "That login is not valid. Please sign in again.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "unauthorized", "message": message},
    )


def get_current_dog(request: Request, db: Session = Depends(get_db)) -> Dog:
    """Resolve a legacy dog or an owner-selected private dog for compatibility APIs.

    New owner clients must send ``X-Private-Dog-ID`` with an owner token. The selected
    profile is checked against the owner before its temporary legacy bridge is returned,
    which keeps all existing dog-scoped record endpoints isolated during migration.
    """
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise _unauthorized()
    dog_id = verify_token(header.removeprefix("Bearer ").strip())
    if dog_id is not None:
        dog = db.get(Dog, dog_id)
    else:
        owner_id = verify_owner_token(header.removeprefix("Bearer ").strip())
        selected = request.headers.get("X-Private-Dog-ID", "")
        try:
            selected_id = uuid.UUID(selected)
        except ValueError:
            raise _unauthorized("Select one of your private dog profiles before continuing.") from None
        private_dog = db.scalar(
            select(PrivateDog).where(
                PrivateDog.id == selected_id,
                or_(
                    PrivateDog.owner_account_id == owner_id,
                    select(PrivateDogMember.id)
                    .where(
                        PrivateDogMember.private_dog_id == PrivateDog.id,
                        PrivateDogMember.owner_account_id == owner_id,
                    )
                    .exists(),
                ),
                PrivateDog.archived_at.is_(None),
            )
        ) if owner_id is not None else None
        dog = db.get(Dog, private_dog.legacy_dog_id) if private_dog and private_dog.legacy_dog_id else None
    if dog is None:
        raise _unauthorized()
    return dog


def get_optional_current_dog(request: Request, db: Session = Depends(get_db)) -> Dog | None:
    """Like ``get_current_dog``, but anonymous when no (or an invalid) token is present.

    Used by the triage flow: an authenticated dog gets its assessment saved and its profile
    context attached, while the unauthenticated triage path (still exercised by the demo and
    its tests) keeps working unchanged. Returns ``None`` rather than raising 401.
    """
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header.removeprefix("Bearer ").strip()
    dog_id = verify_token(token)
    if dog_id is not None:
        return db.get(Dog, dog_id)
    owner_id = verify_owner_token(token)
    try:
        selected_id = uuid.UUID(request.headers.get("X-Private-Dog-ID", ""))
    except ValueError:
        return None
    private_dog = db.scalar(
        select(PrivateDog).where(
            PrivateDog.id == selected_id,
            or_(
                PrivateDog.owner_account_id == owner_id,
                select(PrivateDogMember.id)
                .where(
                    PrivateDogMember.private_dog_id == PrivateDog.id,
                    PrivateDogMember.owner_account_id == owner_id,
                )
                .exists(),
            ),
            PrivateDog.archived_at.is_(None),
        )
    ) if owner_id is not None else None
    return db.get(Dog, private_dog.legacy_dog_id) if private_dog and private_dog.legacy_dog_id else None


def _profile(dog: Dog) -> dict:
    return DogProfile(
        id=dog.id,
        login_id=dog.login_id,
        name=dog.name,
        breed=dog.breed,
        date_of_birth=dog.date_of_birth,
        sex=dog.sex,
        weight_kg=dog.weight_kg,
        allergies=dog.allergies,
        medical_conditions=dog.medical_conditions,
    ).model_dump(mode="json")


def _clean(value: str | None) -> str | None:
    """Strip surrounding whitespace; a blank string means "not recorded" (None)."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: DogCreate, db: Session = Depends(get_db)) -> dict:
    login_id = body.login_id.strip()
    if db.scalar(select(Dog).where(Dog.login_id == login_id)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "login_id_taken",
                "message": "That login id is already in use. Please choose another.",
            },
        )

    salt, digest = hash_password(body.password)
    now = datetime.now(UTC)
    dog = Dog(
        login_id=login_id,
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
    db.add(dog)
    db.commit()
    db.refresh(dog)
    logger.info("dog.registered", dog_id=str(dog.id), login_id=dog.login_id)
    return {"token": issue_token(dog.id), "dog": _profile(dog)}


@router.post("/login")
async def login(body: DogLogin, db: Session = Depends(get_db)) -> dict:
    dog = db.scalar(select(Dog).where(Dog.login_id == body.login_id.strip()))
    if dog is None or not verify_password(
        body.password, salt_hex=dog.password_salt, hash_hex=dog.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "invalid_credentials",
                "message": "That login id or password is not correct.",
            },
        )
    logger.info("dog.logged_in", dog_id=str(dog.id))
    return {"token": issue_token(dog.id), "dog": _profile(dog)}


@router.get("/me")
async def me(dog: Dog = Depends(get_current_dog)) -> dict:
    return _profile(dog)


@router.patch("/me")
async def update_me(
    body: DogProfileUpdate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    updates = body.model_dump(exclude_unset=True)

    if "name" in updates:
        updates["name"] = _clean(updates["name"])
        if updates["name"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={"code": "bad_request", "message": "The dog's name cannot be empty."},
            )

    for field, value in updates.items():
        setattr(dog, field, _clean(value) if isinstance(value, str) else value)

    dog.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(dog)
    logger.info("dog.updated", dog_id=str(dog.id))
    return _profile(dog)


__all__ = ["router", "get_optional_current_dog"]
