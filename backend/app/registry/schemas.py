"""Validated contracts for registry records.

These contracts deliberately separate a public registry code from internal UUIDs. API
handlers in later parts can resolve the code, enforce permissions, and only then call the
repository with a server-resolved ``dog_id``.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evidence import HealthObservation, HealthSign, HealthUrgency, ObservationExtent


class RegistryHealthObservationCreate(HealthObservation):
    """Persist one validated Part 9 observation against registry evidence."""

    photo_id: UUID
    sighting_id: UUID
    observed_at: datetime
    model_version: str | None = Field(default=None, max_length=120)


class RegistryHealthObservationBatchCreate(BaseModel):
    """Handoff contract from a screening run to one registry evidence item."""

    photo_id: UUID
    sighting_id: UUID
    observed_at: datetime
    model_version: str | None = Field(default=None, max_length=120)
    observations: list[HealthObservation] = Field(default_factory=list, max_length=12)


class RegistryHealthObservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dog_id: UUID
    photo_id: UUID
    sighting_id: UUID
    sign: HealthSign
    present: bool
    confidence: float | None
    quality_sufficient: bool
    location: str | None
    extent: ObservationExtent
    evidence_note: str | None
    possible_explanations: list[str]
    urgency: HealthUrgency
    model_version: str | None
    source: str
    verification_status: str
    issue_status: str
    escalation_state: str
    observed_at: datetime
    created_at: datetime


class HealthObservationReviewCreate(BaseModel):
    action: str = Field(
        pattern=r"^(confirm|dispute|resolve|volunteer_review|vet_verify|escalate_vet|escalate_rescue)$"
    )
    reviewer_role: str = Field(pattern=r"^(contributor|volunteer|veterinarian|administrator)$")
    reviewer_id: UUID | None = None
    note: str | None = Field(default=None, max_length=2000)


class HealthObservationReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    observation_id: UUID
    action: str
    reviewer_role: str
    reviewer_id: UUID | None
    note: str | None
    created_at: datetime


class RegistryDogCreate(BaseModel):
    public_code: str = Field(min_length=3, max_length=64, pattern=r"^[A-Z0-9-]+$")
    display_name: str | None = Field(default=None, max_length=120)
    breed_guess: str | None = Field(default=None, max_length=120)
    sex: str | None = Field(default=None, max_length=32)
    estimated_age: str | None = Field(default=None, max_length=64)
    distinguishing_marks: str | None = None


class RegistryDogRead(RegistryDogCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sterilization_status: str
    vaccination_status: str
    status: str
    created_at: datetime
    updated_at: datetime


class RegistryNameProposalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class RegistryNameCorrectionCreate(BaseModel):
    proposed_name: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=2000)


class RegistryFollowCreate(BaseModel):
    notifications_enabled: bool = True


class RegistryFollowUpdate(BaseModel):
    notifications_enabled: bool


class SightingCreate(BaseModel):
    observed_at: datetime
    location_label: str | None = Field(default=None, max_length=160)
    latitude_approx: float | None = Field(default=None, ge=-90, le=90)
    longitude_approx: float | None = Field(default=None, ge=-180, le=180)
    location_precision: str = Field(default="neighborhood", pattern=r"^(neighborhood|district|city)$")
    notes: str | None = None
    source: str = Field(default="community_report", min_length=1, max_length=64)


class SightingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dog_id: UUID
    observed_at: datetime
    location_label: str | None
    latitude_approx: float | None
    longitude_approx: float | None
    location_precision: str
    notes: str | None
    source: str
    verification_status: str
    created_at: datetime


class RegistryPhotoRead(BaseModel):
    id: UUID
    dog_id: UUID
    sighting_id: UUID
    duplicate: bool = False


class CareEventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1)
    event_at: datetime | None = None
    source: str = Field(min_length=1, max_length=64)


class ProvenanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source: str
    verification_status: str
    created_at: datetime


class MatchDecisionCreate(BaseModel):
    candidate_dog_id: UUID | None = None
    decision: str = Field(pattern=r"^(confirm|reject|new_dog|flag_conflict)$")
    reviewer_role: str = Field(pattern=r"^(contributor|volunteer|veterinarian|administrator)$")
    reviewer_id: UUID | None = None
    visible_marks: str | None = None
    notes: str | None = None


class MatchDecisionRead(MatchDecisionCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    confidence_language: str
    created_at: datetime


class MergeCreate(BaseModel):
    source_dog_id: UUID
    target_dog_id: UUID
    reviewer_role: str = Field(pattern=r"^(volunteer|veterinarian|administrator)$")
    reviewer_id: UUID | None = None
    reason: str = Field(min_length=1)


class SplitCreate(BaseModel):
    dog_id: UUID
    reviewer_role: str = Field(pattern=r"^(volunteer|veterinarian|administrator)$")
    reviewer_id: UUID | None = None
    reason: str = Field(min_length=1)


__all__ = [
    "CareEventCreate",
    "HealthObservationReviewCreate",
    "HealthObservationReviewRead",
    "MatchDecisionCreate",
    "MatchDecisionRead",
    "MergeCreate",
    "ProvenanceRead",
    "RegistryHealthObservationCreate",
    "RegistryHealthObservationBatchCreate",
    "RegistryHealthObservationRead",
    "RegistryDogCreate",
    "RegistryDogRead",
    "RegistryNameProposalCreate",
    "RegistryNameCorrectionCreate",
    "RegistryFollowCreate",
    "RegistryFollowUpdate",
    "SightingCreate",
    "SightingRead",
    "RegistryPhotoRead",
    "SplitCreate",
]
