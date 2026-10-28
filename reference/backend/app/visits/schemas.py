"""Visit request/response contracts. Master prompt Task 2.3.

Every field is optional on create/update except nothing is invented: a value the owner does
not have stays ``None`` (requirement 8). ``source`` and ``verification_status`` default to
"manual entry / verified" because a hand-entered record is the owner's own account of the
visit; the "document extraction / unverified" values are what Part 3's OCR path will set.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class VisitSource(StrEnum):
    MANUAL_ENTRY = "manual_entry"
    DOCUMENT_EXTRACTION = "document_extraction"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"


class VisitCreate(BaseModel):
    veterinarian_id: UUID | None = None
    veterinarian_name: str | None = Field(default=None, max_length=200)
    clinic_name: str | None = Field(default=None, max_length=200)
    clinic_address: str | None = Field(default=None, max_length=400)
    clinic_phone: str | None = Field(default=None, max_length=64)
    clinic_email: str | None = Field(default=None, max_length=200)
    veterinarian_registration_id: str | None = Field(default=None, max_length=120)
    visit_date: datetime | None = None
    reason_for_visit: str | None = None
    symptoms_reported: str | None = None
    diagnosis: str | None = Field(
        default=None,
        description="The veterinarian-confirmed diagnosis. AI-generated possibilities are "
        "never stored in this field.",
    )
    examination_findings: str | None = None
    tests_and_results: str | None = None
    treatments_prescribed: str | None = None
    medication_instructions: str | None = None
    follow_up_recommendations: str | None = None
    follow_up_appointment_date: date | None = None
    source: VisitSource = VisitSource.MANUAL_ENTRY
    verification_status: VerificationStatus = VerificationStatus.VERIFIED


class VisitUpdate(BaseModel):
    """Partial update; only provided fields change (``exclude_unset``)."""

    veterinarian_id: UUID | None = None
    veterinarian_name: str | None = Field(default=None, max_length=200)
    clinic_name: str | None = Field(default=None, max_length=200)
    clinic_address: str | None = Field(default=None, max_length=400)
    clinic_phone: str | None = Field(default=None, max_length=64)
    clinic_email: str | None = Field(default=None, max_length=200)
    veterinarian_registration_id: str | None = Field(default=None, max_length=120)
    visit_date: datetime | None = None
    reason_for_visit: str | None = None
    symptoms_reported: str | None = None
    diagnosis: str | None = None
    examination_findings: str | None = None
    tests_and_results: str | None = None
    treatments_prescribed: str | None = None
    medication_instructions: str | None = None
    follow_up_recommendations: str | None = None
    follow_up_appointment_date: date | None = None
    source: VisitSource | None = None
    verification_status: VerificationStatus | None = None


class VisitResponse(BaseModel):
    id: UUID
    dog_id: UUID
    veterinarian_id: UUID | None
    veterinarian_name: str | None
    clinic_name: str | None
    clinic_address: str | None
    clinic_phone: str | None
    clinic_email: str | None
    veterinarian_registration_id: str | None
    visit_date: datetime | None
    reason_for_visit: str | None
    symptoms_reported: str | None
    diagnosis: str | None
    examination_findings: str | None
    tests_and_results: str | None
    treatments_prescribed: str | None
    medication_instructions: str | None
    follow_up_recommendations: str | None
    follow_up_appointment_date: date | None
    source: str
    verification_status: str
    created_at: datetime
    updated_at: datetime


class VisitDocumentResponse(BaseModel):
    id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime


__all__ = [
    "VerificationStatus",
    "VisitCreate",
    "VisitDocumentResponse",
    "VisitResponse",
    "VisitSource",
    "VisitUpdate",
]
