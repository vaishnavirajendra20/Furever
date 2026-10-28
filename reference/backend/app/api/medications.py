"""Medication endpoints. Master prompt Task 2.4.

Every route is scoped to the authenticated dog through ``get_current_dog``; a medication is
fetched by id and then checked against the caller's dog id, so no path can read or update
another dog's medication (data-access-layer enforcement, Task 2.1 requirement 6).

Duplicate detection (requirement 5): creating a medication that matches an *existing active*
medication for the same dog - same visit, same normalized name, same start date - is rejected
rather than stored twice, because re-importing the same prescription should not stack
duplicate active records.

``GET /medications/current`` is the AI Assist context surface (requirement 9): the dog's
confirmed active medications, and nothing else.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.db.session import get_db
from app.dogs.models import Dog
from app.medications.models import Medication
from app.medications.schemas import (
    MedicationCreate,
    MedicationResponse,
    MedicationStatus,
    MedicationUpdate,
)
from app.visits.models import VeterinaryVisit, VisitDocument

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/medications", tags=["medications"])

_TEXT_FIELDS = (
    "prescribing_veterinarian",
    "normalized_name",
    "brand_name",
    "strength",
    "dosage_amount",
    "dosage_unit",
    "route",
    "frequency",
    "duration",
    "instructions",
    "warnings",
)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _dedup_key(name: str | None, normalized_name: str | None) -> str | None:
    """A stable identity for the same prescription: normalized name if known, else the
    as-written name, case-folded and stripped. ``None`` when neither is present."""
    base = normalized_name or name
    return base.strip().casefold() if base else None


def _needs_review(medication: Medication) -> bool:
    # An active medication whose end date has passed is flagged, never silently
    # discontinued (requirement 4).
    return (
        medication.status == MedicationStatus.ACTIVE.value
        and medication.end_date is not None
        and medication.end_date < datetime.now(UTC).date()
    )


def _medication_response(medication: Medication) -> dict:
    return MedicationResponse(
        id=medication.id,
        dog_id=medication.dog_id,
        visit_id=medication.visit_id,
        source_document_id=medication.source_document_id,
        prescribing_veterinarian=medication.prescribing_veterinarian,
        name=medication.name,
        normalized_name=medication.normalized_name,
        brand_name=medication.brand_name,
        strength=medication.strength,
        dosage_amount=medication.dosage_amount,
        dosage_unit=medication.dosage_unit,
        route=medication.route,
        frequency=medication.frequency,
        duration=medication.duration,
        start_date=medication.start_date,
        end_date=medication.end_date,
        instructions=medication.instructions,
        warnings=medication.warnings,
        status=medication.status,
        source=medication.source,
        verification_status=medication.verification_status,
        created_at=medication.created_at,
        updated_at=medication.updated_at,
        needs_review=_needs_review(medication),
    ).model_dump(mode="json")


def _get_owned_medication(db: Session, dog: Dog, medication_id: uuid.UUID) -> Medication:
    medication = db.get(Medication, medication_id)
    if medication is None or medication.dog_id != dog.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That medication record does not exist."},
        )
    return medication


def _validate_associations(db: Session, dog: Dog, visit_id: uuid.UUID | None,
                           source_document_id: uuid.UUID | None) -> None:
    """Associations must reference records that belong to this dog - never another dog's."""
    if visit_id is not None:
        visit = db.get(VeterinaryVisit, visit_id)
        if visit is None or visit.dog_id != dog.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "not_found", "message": "That visit record does not exist."},
            )
    if source_document_id is not None:
        document = db.get(VisitDocument, source_document_id)
        if document is None or document.dog_id != dog.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "not_found", "message": "That document does not exist."},
            )


def _raise_if_duplicate(db: Session, dog: Dog, visit_id: uuid.UUID | None,
                        start_date, key: str) -> None:
    """Reject a second active record of the same prescription (requirement 5)."""
    candidates = db.scalars(
        select(Medication).where(
            Medication.dog_id == dog.id,
            Medication.status == MedicationStatus.ACTIVE.value,
            Medication.visit_id == visit_id,
            Medication.start_date == start_date,
        )
    ).all()
    for existing in candidates:
        if _dedup_key(existing.name, existing.normalized_name) == key:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "duplicate_medication",
                    "message": "This medication is already recorded as active for this dog.",
                },
            )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_medication(
    body: MedicationCreate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    name = _clean(body.name)
    if name is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "bad_request", "message": "The medication name cannot be empty."},
        )

    _validate_associations(db, dog, body.visit_id, body.source_document_id)

    key = _dedup_key(name, body.normalized_name)
    if key is not None:
        _raise_if_duplicate(db, dog, body.visit_id, body.start_date, key)

    now = datetime.now(UTC)
    medication = Medication(
        dog_id=dog.id,
        visit_id=body.visit_id,
        source_document_id=body.source_document_id,
        name=name,
        status=body.status.value,
        source=body.source.value,
        verification_status=body.verification_status.value,
        start_date=body.start_date,
        end_date=body.end_date,
        created_at=now,
        updated_at=now,
    )
    for field in _TEXT_FIELDS:
        setattr(medication, field, _clean(getattr(body, field)))

    db.add(medication)
    db.commit()
    db.refresh(medication)
    logger.info("medication.created", medication_id=str(medication.id), dog_id=str(dog.id))
    return _medication_response(medication)


@router.get("")
async def list_medications(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    medications = db.scalars(
        select(Medication)
        .where(Medication.dog_id == dog.id)
        .order_by(Medication.created_at.desc())
    ).all()
    return [_medication_response(m) for m in medications]


@router.get("/current")
async def current_medications(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    """Confirmed active medications only - the AI Assist context surface (requirement 9)."""
    medications = db.scalars(
        select(Medication)
        .where(
            Medication.dog_id == dog.id,
            Medication.status == MedicationStatus.ACTIVE.value,
            Medication.verification_status == "verified",
        )
        .order_by(Medication.name)
    ).all()
    return [_medication_response(m) for m in medications]


@router.get("/{medication_id}")
async def get_medication(
    medication_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    medication = _get_owned_medication(db, dog, medication_id)
    return _medication_response(medication)


@router.patch("/{medication_id}")
async def update_medication(
    medication_id: uuid.UUID,
    body: MedicationUpdate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    medication = _get_owned_medication(db, dog, medication_id)
    updates = body.model_dump(exclude_unset=True)

    new_visit_id = updates.get("visit_id", medication.visit_id)
    new_source_document_id = updates.get("source_document_id", medication.source_document_id)
    if "visit_id" in updates or "source_document_id" in updates:
        _validate_associations(db, dog, new_visit_id, new_source_document_id)
        medication.visit_id = new_visit_id
        medication.source_document_id = new_source_document_id

    if "name" in updates:
        name = _clean(updates["name"])
        if name is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={"code": "bad_request", "message": "The medication name cannot be empty."},
            )
        medication.name = name

    for field in _TEXT_FIELDS:
        if field in updates:
            setattr(medication, field, _clean(updates[field]))

    if "start_date" in updates:
        medication.start_date = updates["start_date"]
    if "end_date" in updates:
        medication.end_date = updates["end_date"]
    if "status" in updates and updates["status"] is not None:
        medication.status = updates["status"].value
    if "source" in updates and updates["source"] is not None:
        medication.source = updates["source"].value
    if "verification_status" in updates and updates["verification_status"] is not None:
        medication.verification_status = updates["verification_status"].value

    medication.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(medication)
    logger.info("medication.updated", medication_id=str(medication.id))
    return _medication_response(medication)


__all__ = ["router"]
