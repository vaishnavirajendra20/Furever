"""Veterinary visit history endpoints. Master prompt Task 2.3.

Every route is scoped to the authenticated dog through ``get_current_dog``; a visit is
fetched by id and then checked against the caller's dog id, so there is no path that can
read, update, or attach a document to another dog's visit (data-access-layer enforcement,
requirement 6 of Task 2.1).

Documents are stored durably (``app.visits.storage``) and deduplicated by content hash
before write; an exact re-upload of the same file is rejected rather than stored twice.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.config import get_settings
from app.db.session import get_db
from app.dogs.models import Dog
from app.veterinarians.models import TreatmentOutcome
from app.veterinarians.schemas import (
    TreatmentOutcomeCreate,
    TreatmentOutcomeResponse,
    TreatmentOutcomeUpdate,
)
from app.visits import storage
from app.visits.models import VeterinaryVisit, VisitAuditEntry, VisitDocument
from app.visits.schemas import (
    VisitCreate,
    VisitDocumentResponse,
    VisitResponse,
    VisitUpdate,
)

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/visits", tags=["visits"])

_TEXT_FIELDS = (
    "veterinarian_name",
    "clinic_name",
    "clinic_address",
    "clinic_phone",
    "clinic_email",
    "veterinarian_registration_id",
    "reason_for_visit",
    "symptoms_reported",
    "diagnosis",
    "examination_findings",
    "tests_and_results",
    "treatments_prescribed",
    "medication_instructions",
    "follow_up_recommendations",
)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _visit_response(visit: VeterinaryVisit) -> dict:
    return VisitResponse(
        id=visit.id,
        dog_id=visit.dog_id,
        veterinarian_id=visit.veterinarian_id,
        veterinarian_name=visit.veterinarian_name,
        clinic_name=visit.clinic_name,
        clinic_address=visit.clinic_address,
        clinic_phone=visit.clinic_phone,
        clinic_email=visit.clinic_email,
        veterinarian_registration_id=visit.veterinarian_registration_id,
        visit_date=visit.visit_date,
        reason_for_visit=visit.reason_for_visit,
        symptoms_reported=visit.symptoms_reported,
        diagnosis=visit.diagnosis,
        examination_findings=visit.examination_findings,
        tests_and_results=visit.tests_and_results,
        treatments_prescribed=visit.treatments_prescribed,
        medication_instructions=visit.medication_instructions,
        follow_up_recommendations=visit.follow_up_recommendations,
        follow_up_appointment_date=visit.follow_up_appointment_date,
        source=visit.source,
        verification_status=visit.verification_status,
        created_at=visit.created_at,
        updated_at=visit.updated_at,
    ).model_dump(mode="json")


def _record_audit(db: Session, visit: VeterinaryVisit, action: str) -> None:
    db.add(
        VisitAuditEntry(
            visit_id=visit.id,
            action=action,
            snapshot_json=json.dumps(_visit_response(visit)),
            recorded_at=datetime.now(UTC),
        )
    )


def _next_created_at(db: Session, dog_id: uuid.UUID) -> datetime:
    """Return a strictly increasing timestamp for one dog's visit history.

    SQLite can receive two API requests within the same clock tick. A strict timestamp
    keeps the documented newest-first ordering deterministic without exposing a database
    row identifier as a user-facing sequence.
    """
    now = datetime.now(UTC)
    latest = db.scalar(
        select(func.max(VeterinaryVisit.created_at)).where(VeterinaryVisit.dog_id == dog_id)
    )
    if latest is not None:
        if latest.tzinfo is None:
            latest = latest.replace(tzinfo=UTC)
        if now <= latest:
            now = latest + timedelta(microseconds=1)
    return now


def _get_owned_visit(db: Session, dog: Dog, visit_id: uuid.UUID) -> VeterinaryVisit:
    visit = db.get(VeterinaryVisit, visit_id)
    if visit is None or visit.dog_id != dog.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That visit record does not exist."},
        )
    return visit


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_visit(
    body: VisitCreate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    now = _next_created_at(db, dog.id)
    visit = VeterinaryVisit(
        dog_id=dog.id,
        source=body.source.value,
        verification_status=body.verification_status.value,
        created_at=now,
        updated_at=now,
    )
    visit.veterinarian_id = body.veterinarian_id
    for field in _TEXT_FIELDS:
        setattr(visit, field, _clean(getattr(body, field)))
    visit.visit_date = body.visit_date
    visit.follow_up_appointment_date = body.follow_up_appointment_date

    db.add(visit)
    db.flush()
    _record_audit(db, visit, "created")
    db.commit()
    db.refresh(visit)
    logger.info("visit.created", visit_id=str(visit.id), dog_id=str(dog.id))
    return _visit_response(visit)


@router.get("")
async def list_visits(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    visits = db.scalars(
        select(VeterinaryVisit)
        .where(VeterinaryVisit.dog_id == dog.id)
        .order_by(VeterinaryVisit.created_at.desc())
    ).all()
    return [_visit_response(v) for v in visits]


@router.get("/{visit_id}")
async def get_visit(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    visit = _get_owned_visit(db, dog, visit_id)
    documents = db.scalars(
        select(VisitDocument)
        .where(VisitDocument.visit_id == visit.id)
        .order_by(VisitDocument.created_at)
    ).all()
    payload = _visit_response(visit)
    payload["documents"] = [
        VisitDocumentResponse(
            id=doc.id,
            original_filename=doc.original_filename,
            content_type=doc.content_type,
            size_bytes=doc.size_bytes,
            created_at=doc.created_at,
        ).model_dump(mode="json")
        for doc in documents
    ]
    return payload


@router.patch("/{visit_id}")
async def update_visit(
    visit_id: uuid.UUID,
    body: VisitUpdate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    visit = _get_owned_visit(db, dog, visit_id)
    updates = body.model_dump(exclude_unset=True)

    if "veterinarian_id" in updates:
        visit.veterinarian_id = updates["veterinarian_id"]
    for field in _TEXT_FIELDS:
        if field in updates:
            updates[field] = _clean(updates[field])
            setattr(visit, field, updates[field])
    if "visit_date" in updates:
        visit.visit_date = updates["visit_date"]
    if "follow_up_appointment_date" in updates:
        visit.follow_up_appointment_date = updates["follow_up_appointment_date"]
    if "source" in updates and updates["source"] is not None:
        visit.source = updates["source"].value
    if "verification_status" in updates and updates["verification_status"] is not None:
        visit.verification_status = updates["verification_status"].value

    visit.updated_at = datetime.now(UTC)
    _record_audit(db, visit, "updated")
    db.commit()
    db.refresh(visit)
    logger.info("visit.updated", visit_id=str(visit.id))
    return _visit_response(visit)


@router.post("/{visit_id}/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    visit_id: uuid.UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    visit = _get_owned_visit(db, dog, visit_id)
    settings = get_settings()

    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail={
                "code": "too_large",
                "message": "That document is too large to upload.",
            },
        )
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "empty_file", "message": "That file is empty."},
        )

    digest = storage.sha256_of(data)

    # Duplicate detection (requirement 6): the same file must not be stored twice.
    duplicate = db.scalar(
        select(VisitDocument).where(
            VisitDocument.dog_id == dog.id, VisitDocument.sha256 == digest
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "duplicate_document",
                "message": "This document has already been uploaded for this dog.",
            },
        )

    original_filename = file.filename or "document"
    content_type = file.content_type or "application/octet-stream"
    stored_filename = str(uuid.uuid4())
    path = storage.document_path(dog.id, visit.id, stored_filename)
    storage.save(data, path)

    document = VisitDocument(
        visit_id=visit.id,
        dog_id=dog.id,
        original_filename=original_filename,
        stored_filename=stored_filename,
        content_type=content_type,
        sha256=digest,
        size_bytes=len(data),
        created_at=datetime.now(UTC),
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    logger.info(
        "visit.document_added",
        visit_id=str(visit.id),
        document_id=str(document.id),
        filename=original_filename,
    )
    return VisitDocumentResponse(
        id=document.id,
        original_filename=document.original_filename,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        created_at=document.created_at,
    ).model_dump(mode="json")


@router.get("/{visit_id}/documents/{document_id}")
async def download_document(
    visit_id: uuid.UUID,
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> FileResponse:
    visit = _get_owned_visit(db, dog, visit_id)
    document = db.get(VisitDocument, document_id)
    if document is None or document.visit_id != visit.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That document does not exist."},
        )
    path = storage.document_path(dog.id, visit.id, document.stored_filename)
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That document is no longer available."},
        )
    return FileResponse(
        path,
        media_type=document.content_type,
        filename=document.original_filename,
    )


# -- treatment outcomes (Task 3.5 section D) ------------------------------------------------


def _outcome_response(outcome: TreatmentOutcome) -> dict:
    return TreatmentOutcomeResponse(
        id=outcome.id,
        visit_id=outcome.visit_id,
        dog_id=outcome.dog_id,
        outcome=outcome.outcome,
        comments=outcome.comments,
        reported_at=outcome.reported_at,
        created_at=outcome.created_at,
    ).model_dump(mode="json")


@router.post("/{visit_id}/outcomes", status_code=status.HTTP_201_CREATED)
async def create_outcome(
    visit_id: uuid.UUID,
    body: TreatmentOutcomeCreate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    visit = _get_owned_visit(db, dog, visit_id)
    outcome = TreatmentOutcome(
        visit_id=visit.id,
        dog_id=dog.id,
        outcome=body.outcome.value,
        comments=_clean(body.comments),
        reported_at=body.reported_at,
        created_at=datetime.now(UTC),
    )
    db.add(outcome)
    db.commit()
    db.refresh(outcome)
    logger.info("outcome.created", outcome_id=str(outcome.id), visit_id=str(visit.id))
    return _outcome_response(outcome)


@router.get("/{visit_id}/outcomes")
async def list_outcomes(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> list[dict]:
    visit = _get_owned_visit(db, dog, visit_id)
    outcomes = db.scalars(
        select(TreatmentOutcome)
        .where(TreatmentOutcome.visit_id == visit.id)
        .order_by(TreatmentOutcome.created_at.desc())
    ).all()
    return [_outcome_response(o) for o in outcomes]


@router.patch("/{visit_id}/outcomes/{outcome_id}")
async def update_outcome(
    visit_id: uuid.UUID,
    outcome_id: uuid.UUID,
    body: TreatmentOutcomeUpdate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    visit = _get_owned_visit(db, dog, visit_id)
    outcome = db.get(TreatmentOutcome, outcome_id)
    if outcome is None or outcome.visit_id != visit.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That outcome report does not exist."},
        )

    updates = body.model_dump(exclude_unset=True)
    if "outcome" in updates and updates["outcome"] is not None:
        outcome.outcome = updates["outcome"].value
    if "comments" in updates:
        outcome.comments = _clean(updates["comments"])
    if "reported_at" in updates:
        outcome.reported_at = updates["reported_at"]

    db.commit()
    db.refresh(outcome)
    return _outcome_response(outcome)


@router.delete("/{visit_id}/outcomes/{outcome_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_outcome(
    visit_id: uuid.UUID,
    outcome_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> None:
    visit = _get_owned_visit(db, dog, visit_id)
    outcome = db.get(TreatmentOutcome, outcome_id)
    if outcome is None or outcome.visit_id != visit.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That outcome report does not exist."},
        )
    db.delete(outcome)
    db.commit()


__all__ = ["router"]
