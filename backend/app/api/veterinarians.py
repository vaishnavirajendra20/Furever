"""Veterinarian profiles, owner ratings and effectiveness summaries. Master prompt Task 3.5.

Every route is authenticated (the app has no anonymous access). A veterinarian profile is
"public" in the sense that any authenticated owner can read it, but it never exposes a dog's
medical records or an owner's identity (section F): the effectiveness summary is aggregate
numbers with explicit sample sizes, and reviews are shown without the reviewer's dog/visit
identity.

The summary is deliberately cautious (section E): percentages are only computed over outcome
reports that actually state a clinical result, ``None`` when there is nothing to average, and
nothing here is ever labelled a scientific success rate.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.db.session import get_db
from app.dogs.models import Dog
from app.veterinarians.matching import match_veterinarians
from app.veterinarians.models import TreatmentOutcome, Veterinarian, VetReview
from app.veterinarians.schemas import (
    VeterinarianCreate,
    VeterinarianResponse,
    VeterinarianUpdate,
    VetReviewCreate,
    VetReviewPublic,
    VetReviewResponse,
    VetReviewUpdate,
    VetSummaryResponse,
)
from app.visits.models import VeterinaryVisit

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/veterinarians", tags=["veterinarians"])

# The definitive clinical outcomes that answer "did the dog improve?".
_IMPROVED = {"improved"}
_NO_IMPROVEMENT = {"unchanged", "worsened", "returned"}
_RECENT_REVIEWS_LIMIT = 5


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _vet_response(vet: Veterinarian) -> dict:
    return VeterinarianResponse(
        id=vet.id,
        full_name=vet.full_name,
        clinic_name=vet.clinic_name,
        clinic_address=vet.clinic_address,
        phone=vet.phone,
        email=vet.email,
        registration_id=vet.registration_id,
        identity_verification_status=vet.identity_verification_status,
        clinic_verification_status=vet.clinic_verification_status,
        created_at=vet.created_at,
        updated_at=vet.updated_at,
    ).model_dump(mode="json")


def _review_response(review: VetReview) -> dict:
    return VetReviewResponse(
        id=review.id,
        veterinarian_id=review.veterinarian_id,
        dog_id=review.dog_id,
        visit_id=review.visit_id,
        overall_rating=review.overall_rating,
        communication_rating=review.communication_rating,
        professionalism_rating=review.professionalism_rating,
        clarity_rating=review.clarity_rating,
        accessibility_rating=review.accessibility_rating,
        improvement_rating=review.improvement_rating,
        written_review=review.written_review,
        created_at=review.created_at,
        updated_at=review.updated_at,
    ).model_dump(mode="json")


def _review_public(review: VetReview) -> VetReviewPublic:
    """A review without dog/visit identity, carrying only the recorded-visit provenance."""
    return VetReviewPublic(
        id=review.id,
        from_recorded_visit=review.visit_id is not None,
        overall_rating=review.overall_rating,
        communication_rating=review.communication_rating,
        professionalism_rating=review.professionalism_rating,
        clarity_rating=review.clarity_rating,
        accessibility_rating=review.accessibility_rating,
        improvement_rating=review.improvement_rating,
        written_review=review.written_review,
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


def _get_vet(db: Session, vet_id: uuid.UUID) -> Veterinarian:
    vet = db.get(Veterinarian, vet_id)
    if vet is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That veterinarian does not exist."},
        )
    return vet


def _get_own_review(db: Session, vet: Veterinarian, dog: Dog, review_id: uuid.UUID) -> VetReview:
    review = db.get(VetReview, review_id)
    if review is None or review.veterinarian_id != vet.id or review.dog_id != dog.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That review does not exist."},
        )
    return review


def _build_summary(db: Session, vet: Veterinarian) -> dict:
    visits = db.scalars(
        select(VeterinaryVisit).where(VeterinaryVisit.veterinarian_id == vet.id)
    ).all()
    visit_ids = [v.id for v in visits]

    outcomes: list[TreatmentOutcome] = []
    if visit_ids:
        outcomes = list(
            db.scalars(
                select(TreatmentOutcome).where(TreatmentOutcome.visit_id.in_(visit_ids))
            ).all()
        )

    reviews = db.scalars(
        select(VetReview)
        .where(VetReview.veterinarian_id == vet.id)
        .order_by(VetReview.created_at.desc())
    ).all()

    definitive = [o for o in outcomes if o.outcome in _IMPROVED | _NO_IMPROVEMENT]
    improved = sum(1 for o in outcomes if o.outcome in _IMPROVED)
    no_improvement = sum(1 for o in outcomes if o.outcome in _NO_IMPROVEMENT)

    improvement_percent = (improved / len(definitive) * 100) if definitive else None
    no_improvement_percent = (no_improvement / len(definitive) * 100) if definitive else None

    overall = [r.overall_rating for r in reviews if r.overall_rating is not None]
    average_overall_rating = (sum(overall) / len(overall)) if overall else None

    visit_dates = [v.visit_date for v in visits if v.visit_date is not None]
    period_from = min(visit_dates) if visit_dates else None
    period_to = max(visit_dates) if visit_dates else None

    days_to_outcome: list[float] = []
    by_visit = {v.id: v for v in visits}
    for outcome in outcomes:
        if outcome.reported_at is not None:
            visit = by_visit.get(outcome.visit_id)
            if visit is not None and visit.visit_date is not None:
                days_to_outcome.append((outcome.reported_at - visit.visit_date).total_seconds() / 86400)
    average_days_to_outcome = (sum(days_to_outcome) / len(days_to_outcome)) if days_to_outcome else None

    return VetSummaryResponse(
        veterinarian_id=vet.id,
        recorded_visit_count=len(visits),
        outcome_report_count=len(outcomes),
        review_count=len(reviews),
        improvement_percent=round(improvement_percent, 1) if improvement_percent is not None else None,
        no_improvement_percent=round(no_improvement_percent, 1)
        if no_improvement_percent is not None
        else None,
        average_overall_rating=round(average_overall_rating, 2) if average_overall_rating is not None else None,
        period_from=period_from,
        period_to=period_to,
        average_days_to_outcome=round(average_days_to_outcome, 1)
        if average_days_to_outcome is not None
        else None,
        recent_reviews=[_review_public(r) for r in reviews[:_RECENT_REVIEWS_LIMIT]],
    ).model_dump(mode="json")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_veterinarian(
    body: VeterinarianCreate,
    db: Session = Depends(get_db),
    _dog: Dog = Depends(get_current_dog),
) -> dict:
    now = datetime.now(UTC)
    vet = Veterinarian(
        full_name=body.full_name.strip(),
        clinic_name=_clean(body.clinic_name),
        clinic_address=_clean(body.clinic_address),
        phone=_clean(body.phone),
        email=_clean(body.email),
        registration_id=_clean(body.registration_id),
        identity_verification_status=body.identity_verification_status.value,
        clinic_verification_status=body.clinic_verification_status.value,
        created_at=now,
        updated_at=now,
    )
    db.add(vet)
    db.commit()
    db.refresh(vet)
    logger.info("veterinarian.created", veterinarian_id=str(vet.id))
    return _vet_response(vet)


@router.get("")
async def list_veterinarians(
    q: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
    _dog: Dog = Depends(get_current_dog),
) -> list[dict]:
    stmt = select(Veterinarian).order_by(Veterinarian.full_name)
    if q:
        needle = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            func.lower(Veterinarian.full_name).like(needle)
            | func.lower(Veterinarian.clinic_name).like(needle)
        )
    vets = db.scalars(stmt).all()
    return [_vet_response(v) for v in vets]


@router.get("/match")
async def match(
    registration_id: str | None = Query(default=None, max_length=120),
    name: str | None = Query(default=None, max_length=200),
    clinic_name: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
    _dog: Dog = Depends(get_current_dog),
) -> list[dict]:
    candidates = match_veterinarians(
        db, registration_id=registration_id, name=name, clinic_name=clinic_name
    )
    return [_vet_response(v) for v in candidates]


@router.get("/{vet_id}")
async def get_veterinarian(
    vet_id: uuid.UUID,
    db: Session = Depends(get_db),
    _dog: Dog = Depends(get_current_dog),
) -> dict:
    vet = _get_vet(db, vet_id)
    payload = _vet_response(vet)
    payload["summary"] = _build_summary(db, vet)
    return payload


@router.patch("/{vet_id}")
async def update_veterinarian(
    vet_id: uuid.UUID,
    body: VeterinarianUpdate,
    db: Session = Depends(get_db),
    _dog: Dog = Depends(get_current_dog),
) -> dict:
    vet = _get_vet(db, vet_id)
    updates = body.model_dump(exclude_unset=True)

    for field in ("full_name", "clinic_name", "clinic_address", "phone", "email", "registration_id"):
        if field in updates:
            value = updates[field]
            setattr(vet, field, value.strip() if isinstance(value, str) else value)
    if "identity_verification_status" in updates and updates["identity_verification_status"] is not None:
        vet.identity_verification_status = updates["identity_verification_status"].value
    if "clinic_verification_status" in updates and updates["clinic_verification_status"] is not None:
        vet.clinic_verification_status = updates["clinic_verification_status"].value

    vet.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(vet)
    logger.info("veterinarian.updated", veterinarian_id=str(vet.id))
    return _vet_response(vet)


@router.post("/{vet_id}/reviews", status_code=status.HTTP_201_CREATED)
async def create_review(
    vet_id: uuid.UUID,
    body: VetReviewCreate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    vet = _get_vet(db, vet_id)

    if body.visit_id is not None:
        visit = db.get(VeterinaryVisit, body.visit_id)
        if visit is None or visit.dog_id != dog.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "not_your_visit", "message": "That visit is not in this dog's history."},
            )
        if visit.veterinarian_id is not None and visit.veterinarian_id != vet.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "wrong_vet", "message": "That visit is with a different veterinarian."},
            )

    now = datetime.now(UTC)
    review = VetReview(
        veterinarian_id=vet.id,
        dog_id=dog.id,
        visit_id=body.visit_id,
        overall_rating=body.overall_rating,
        communication_rating=body.communication_rating,
        professionalism_rating=body.professionalism_rating,
        clarity_rating=body.clarity_rating,
        accessibility_rating=body.accessibility_rating,
        improvement_rating=body.improvement_rating,
        written_review=_clean(body.written_review),
        created_at=now,
        updated_at=now,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    logger.info("review.created", review_id=str(review.id), veterinarian_id=str(vet.id))
    return _review_response(review)


@router.patch("/{vet_id}/reviews/{review_id}")
async def update_review(
    vet_id: uuid.UUID,
    review_id: uuid.UUID,
    body: VetReviewUpdate,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    vet = _get_vet(db, vet_id)
    review = _get_own_review(db, vet, dog, review_id)

    updates = body.model_dump(exclude_unset=True)
    for field in (
        "overall_rating",
        "communication_rating",
        "professionalism_rating",
        "clarity_rating",
        "accessibility_rating",
        "improvement_rating",
    ):
        if field in updates:
            setattr(review, field, updates[field])
    if "written_review" in updates:
        review.written_review = _clean(updates["written_review"])

    review.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(review)
    return _review_response(review)


@router.delete("/{vet_id}/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    vet_id: uuid.UUID,
    review_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> None:
    vet = _get_vet(db, vet_id)
    review = _get_own_review(db, vet, dog, review_id)
    db.delete(review)
    db.commit()


__all__ = ["router"]
