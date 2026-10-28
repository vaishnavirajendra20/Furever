"""Structured medical extraction contracts. Master prompt Task 3.3.

``ExtractionData`` is the validated shape the local LLM must return (and the owner can
correct). Every field is optional and stays ``None``/empty when the document does not state
it - nothing is invented (Rule 5). Dates are kept as the raw extracted strings rather than
parsed, so an ambiguous date is never silently resolved.

``uncertain_fields`` is the model's own list of field names it could not confidently read
(e.g. ``["medications[0].dosage_amount"]``); the review screen surfaces these for the owner.
The separate document-to-dog mismatch is *not* part of this model - it is computed server-side
from the dog's profile (see ``app.extractions.extractor.detect_mismatches``).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class ExtractedMedication(BaseModel):
    name_as_written: str | None = None
    normalized_name: str | None = None
    brand_name: str | None = None
    # strength (concentration) is deliberately separate from dosage_amount (the prescribed
    # dose) - the two must never be conflated (Rule / Task 3.3 requirement 4).
    strength: str | None = None
    dosage_amount: str | None = None
    dosage_unit: str | None = None
    route: str | None = None
    frequency: str | None = None
    duration: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    instructions: str | None = None
    warnings: str | None = None


class ExtractionData(BaseModel):
    # A. veterinarian and clinic
    veterinarian_name: str | None = None
    clinic_name: str | None = None
    clinic_address: str | None = None
    clinic_phone: str | None = None
    clinic_email: str | None = None
    veterinarian_registration_id: str | None = None
    visit_date: str | None = None
    document_type: str | None = None

    # B. patient (used for document-to-dog mismatch detection)
    patient_name: str | None = None
    patient_breed: str | None = None
    patient_age: str | None = None

    # C. clinical details
    reason_for_visit: str | None = None
    symptoms_reported: str | None = None
    # A veterinarian-confirmed diagnosis (never an AI possibility).
    diagnosis: str | None = None
    differential_diagnoses: list[str] = []
    examination_findings: str | None = None
    tests_and_results: list[str] = []
    treatments_prescribed: str | None = None
    follow_up_recommendations: str | None = None
    follow_up_appointment_date: str | None = None

    # D. medication details
    medications: list[ExtractedMedication] = []

    # E. fields the model could not confidently extract
    uncertain_fields: list[str] = []


class ExtractionStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"


class ExtractionResponse(BaseModel):
    id: UUID
    scan_id: UUID
    dog_id: UUID
    status: str
    data: ExtractionData
    # Server-computed: document fields that disagree with the dog's own profile.
    mismatch_fields: list[str]
    # The visit this extraction was saved into once confirmed (Task 3.4); null before then.
    visit_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


__all__ = [
    "ExtractedMedication",
    "ExtractionData",
    "ExtractionResponse",
    "ExtractionStatus",
]
