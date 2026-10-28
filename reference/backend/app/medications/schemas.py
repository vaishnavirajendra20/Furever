"""Medication request/response contracts. Master prompt Task 2.4.

``name`` is required on create (a medication without a name is meaningless); every other
field is optional and stays ``None`` when the owner does not have it - nothing is invented
(requirement 8). ``status`` defaults to "active" and ``verification_status`` to "verified"
for a hand-entered record, which is the owner's own account of what the dog is taking; the
"prescription extraction / unverified" values are what Part 3's OCR path will set.

``needs_review`` in the response is *computed*, never stored: an active medication whose
``end_date`` has passed is flagged for review rather than silently marked discontinued
(requirement 4).
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class MedicationStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    DISCONTINUED = "discontinued"
    UNCONFIRMED = "unconfirmed"


class MedicationSource(StrEnum):
    MANUAL_ENTRY = "manual_entry"
    PRESCRIPTION_EXTRACTION = "prescription_extraction"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"


class MedicationCreate(BaseModel):
    visit_id: UUID | None = None
    source_document_id: UUID | None = None
    prescribing_veterinarian: str | None = Field(default=None, max_length=200)
    name: str = Field(min_length=1, max_length=200, description="The name as written.")
    normalized_name: str | None = Field(default=None, max_length=200)
    brand_name: str | None = Field(default=None, max_length=200)
    strength: str | None = Field(default=None, max_length=120)
    dosage_amount: str | None = Field(default=None, max_length=120)
    dosage_unit: str | None = Field(default=None, max_length=80)
    route: str | None = Field(default=None, max_length=120)
    frequency: str | None = Field(default=None, max_length=200)
    duration: str | None = Field(default=None, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    instructions: str | None = None
    warnings: str | None = None
    status: MedicationStatus = MedicationStatus.ACTIVE
    source: MedicationSource = MedicationSource.MANUAL_ENTRY
    verification_status: VerificationStatus = VerificationStatus.VERIFIED


class MedicationUpdate(BaseModel):
    """Partial update; only provided fields change (``exclude_unset``)."""

    visit_id: UUID | None = None
    source_document_id: UUID | None = None
    prescribing_veterinarian: str | None = Field(default=None, max_length=200)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    normalized_name: str | None = Field(default=None, max_length=200)
    brand_name: str | None = Field(default=None, max_length=200)
    strength: str | None = Field(default=None, max_length=120)
    dosage_amount: str | None = Field(default=None, max_length=120)
    dosage_unit: str | None = Field(default=None, max_length=80)
    route: str | None = Field(default=None, max_length=120)
    frequency: str | None = Field(default=None, max_length=200)
    duration: str | None = Field(default=None, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    instructions: str | None = None
    warnings: str | None = None
    status: MedicationStatus | None = None
    source: MedicationSource | None = None
    verification_status: VerificationStatus | None = None


class MedicationResponse(BaseModel):
    id: UUID
    dog_id: UUID
    visit_id: UUID | None
    source_document_id: UUID | None
    prescribing_veterinarian: str | None
    name: str
    normalized_name: str | None
    brand_name: str | None
    strength: str | None
    dosage_amount: str | None
    dosage_unit: str | None
    route: str | None
    frequency: str | None
    duration: str | None
    start_date: date | None
    end_date: date | None
    instructions: str | None
    warnings: str | None
    status: str
    source: str
    verification_status: str
    created_at: datetime
    updated_at: datetime
    # Computed: active but its end date has passed - flagged, not auto-discontinued.
    needs_review: bool


__all__ = [
    "MedicationCreate",
    "MedicationResponse",
    "MedicationSource",
    "MedicationStatus",
    "MedicationUpdate",
    "VerificationStatus",
]
