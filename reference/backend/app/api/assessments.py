"""Assessment endpoints. Master prompt Task 2.5.

Assessments are read-only here: they are created by the triage flow
(``app.api.triage``) the moment a conversation completes, never by the owner. Every route is
scoped to the authenticated dog, and an assessment is fetched by id and checked against the
caller's dog id, so one dog's assessments can never appear in another dog's History.
"""

from __future__ import annotations

import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.assessments.models import Assessment
from app.assessments.schemas import AssessmentResponse
from app.db.session import get_db
from app.dogs.models import Dog

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/assessments", tags=["assessments"])


def _assessment_response(assessment: Assessment) -> dict:
    return AssessmentResponse(
        id=assessment.id,
        dog_id=assessment.dog_id,
        urgency=assessment.urgency,
        triggered_red_flags=assessment.triggered_red_flags,
        present_symptoms=assessment.present_symptoms,
        possible_explanations=assessment.possible_explanations,
        recommended_next_steps=assessment.recommended_next_steps,
        what_to_monitor=assessment.what_to_monitor,
        breed_context=assessment.breed_context,
        onset=assessment.onset,
        duration=assessment.duration,
        severity_trend=assessment.severity_trend,
        free_text_notes=assessment.free_text_notes,
        source=assessment.source,
        verification_status=assessment.verification_status,
        created_at=assessment.created_at,
    ).model_dump(mode="json")


def _get_owned_assessment(db: Session, dog: Dog, assessment_id: uuid.UUID) -> Assessment:
    assessment = db.get(Assessment, assessment_id)
    if assessment is None or assessment.dog_id != dog.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "That assessment does not exist."},
        )
    return assessment


@router.get("")
async def list_assessments(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    assessments = db.scalars(
        select(Assessment)
        .where(Assessment.dog_id == dog.id)
        .order_by(Assessment.created_at.desc())
    ).all()
    return [_assessment_response(a) for a in assessments]


@router.get("/{assessment_id}")
async def get_assessment(
    assessment_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    assessment = _get_owned_assessment(db, dog, assessment_id)
    return _assessment_response(assessment)


__all__ = ["router"]
