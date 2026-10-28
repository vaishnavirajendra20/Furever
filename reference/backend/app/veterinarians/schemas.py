"""Request/response contracts for veterinarians, reviews and treatment outcomes. Task 3.5."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

_RATING_RANGE = (1, 5)


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"


class OutcomeType(StrEnum):
    IMPROVED = "improved"
    UNCHANGED = "unchanged"
    WORSENED = "worsened"
    RETURNED = "returned"
    TREATMENT_CHANGED = "treatment_changed"
    FOLLOW_UP_REQUIRED = "follow_up_required"
    UNKNOWN = "unknown"


# -- veterinarian ---------------------------------------------------------------------------


class VeterinarianCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    clinic_name: str | None = Field(default=None, max_length=200)
    clinic_address: str | None = Field(default=None, max_length=400)
    phone: str | None = Field(default=None, max_length=64)
    email: str | None = Field(default=None, max_length=200)
    registration_id: str | None = Field(default=None, max_length=120)
    identity_verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    clinic_verification_status: VerificationStatus = VerificationStatus.UNVERIFIED


class VeterinarianUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    clinic_name: str | None = Field(default=None, max_length=200)
    clinic_address: str | None = Field(default=None, max_length=400)
    phone: str | None = Field(default=None, max_length=64)
    email: str | None = Field(default=None, max_length=200)
    registration_id: str | None = Field(default=None, max_length=120)
    identity_verification_status: VerificationStatus | None = None
    clinic_verification_status: VerificationStatus | None = None


class VeterinarianResponse(BaseModel):
    id: UUID
    full_name: str
    clinic_name: str | None
    clinic_address: str | None
    phone: str | None
    email: str | None
    registration_id: str | None
    identity_verification_status: str
    clinic_verification_status: str
    created_at: datetime
    updated_at: datetime


# -- reviews --------------------------------------------------------------------------------


class VetReviewCreate(BaseModel):
    visit_id: UUID | None = None
    overall_rating: int | None = Field(default=None, ge=1, le=5)
    communication_rating: int | None = Field(default=None, ge=1, le=5)
    professionalism_rating: int | None = Field(default=None, ge=1, le=5)
    clarity_rating: int | None = Field(default=None, ge=1, le=5)
    accessibility_rating: int | None = Field(default=None, ge=1, le=5)
    improvement_rating: int | None = Field(default=None, ge=1, le=5)
    written_review: str | None = Field(default=None, max_length=2000)


class VetReviewUpdate(BaseModel):
    overall_rating: int | None = Field(default=None, ge=1, le=5)
    communication_rating: int | None = Field(default=None, ge=1, le=5)
    professionalism_rating: int | None = Field(default=None, ge=1, le=5)
    clarity_rating: int | None = Field(default=None, ge=1, le=5)
    accessibility_rating: int | None = Field(default=None, ge=1, le=5)
    improvement_rating: int | None = Field(default=None, ge=1, le=5)
    written_review: str | None = Field(default=None, max_length=2000)


class VetReviewResponse(BaseModel):
    id: UUID
    veterinarian_id: UUID
    dog_id: UUID
    visit_id: UUID | None
    overall_rating: int | None
    communication_rating: int | None
    professionalism_rating: int | None
    clarity_rating: int | None
    accessibility_rating: int | None
    improvement_rating: int | None
    written_review: str | None
    created_at: datetime
    updated_at: datetime


class VetReviewPublic(BaseModel):
    """A review as shown to another owner - no dog/visit identity (section F.3).

    ``from_recorded_visit`` carries the provenance (whether the reviewer has a recorded visit
    with this vet) without revealing which dog or visit wrote it.
    """

    id: UUID
    from_recorded_visit: bool
    overall_rating: int | None
    communication_rating: int | None
    professionalism_rating: int | None
    clarity_rating: int | None
    accessibility_rating: int | None
    improvement_rating: int | None
    written_review: str | None
    created_at: datetime
    updated_at: datetime


# -- treatment outcomes ---------------------------------------------------------------------


class TreatmentOutcomeCreate(BaseModel):
    outcome: OutcomeType
    comments: str | None = Field(default=None, max_length=2000)
    reported_at: datetime | None = None


class TreatmentOutcomeUpdate(BaseModel):
    outcome: OutcomeType | None = None
    comments: str | None = Field(default=None, max_length=2000)
    reported_at: datetime | None = None


class TreatmentOutcomeResponse(BaseModel):
    id: UUID
    visit_id: UUID
    dog_id: UUID
    outcome: str
    comments: str | None
    reported_at: datetime | None
    created_at: datetime


# -- effectiveness summary (section E) ------------------------------------------------------


class VetSummaryResponse(BaseModel):
    veterinarian_id: UUID
    # Sample sizes are always shown; a small sample is presented as insufficient, never as a
    # ranking (section E, F6).
    recorded_visit_count: int
    outcome_report_count: int
    review_count: int
    improvement_percent: float | None
    no_improvement_percent: float | None
    average_overall_rating: float | None
    period_from: datetime | None
    period_to: datetime | None
    # Mean days between a visit's date and the owner's outcome report, where both exist.
    average_days_to_outcome: float | None
    # The most recent written reviews, for the owner to read (never a ranking).
    recent_reviews: list[VetReviewPublic]


__all__ = [
    "OutcomeType",
    "TreatmentOutcomeCreate",
    "TreatmentOutcomeResponse",
    "TreatmentOutcomeUpdate",
    "VerificationStatus",
    "VetReviewCreate",
    "VetReviewPublic",
    "VetReviewResponse",
    "VetReviewUpdate",
    "VetSummaryResponse",
    "VeterinarianCreate",
    "VeterinarianResponse",
    "VeterinarianUpdate",
]
