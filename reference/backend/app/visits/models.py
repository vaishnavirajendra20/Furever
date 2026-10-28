"""Veterinary visit history and record management. Master prompt Task 2.3.

Three tables:

* ``VeterinaryVisit`` - one row per recorded veterinary visit, always owned by exactly one
  dog (``dog_id``). The ``diagnosis`` field is a *veterinarian-confirmed* diagnosis; AI
  possibilities are never stored here - they live in the triage assessment path (Tasks
  2.5/2.6) and are kept apart so the two can never be confused (requirement 7).
* ``VisitDocument`` - an original prescription/report/discharge file preserved on disk and
  linked to its visit. ``sha256`` enables duplicate detection (requirement 6).
* ``VisitAuditEntry`` - a lightweight audit trail: a JSON snapshot recorded on every
  create/update (requirement 5, "where practical").

``source`` and ``verification_status`` are plain strings here, validated at the API boundary
by ``app.visits.schemas``; they distinguish "owner entered by hand" from "extracted from a
document" and carry whether the record is verified or still awaiting review.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VeterinaryVisit(Base):
    __tablename__ = "visits"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    # -- veterinarian and clinic (requirement: mark unknown, never invent) ---------------
    # The normalized veterinarian profile this visit is linked to (Task 3.5). Null until the
    # owner links it; the original document's raw strings below are always preserved (B.8).
    veterinarian_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("veterinarians.id"), nullable=True, index=True
    )
    veterinarian_name: Mapped[str | None] = mapped_column(String, nullable=True)
    clinic_name: Mapped[str | None] = mapped_column(String, nullable=True)
    clinic_address: Mapped[str | None] = mapped_column(String, nullable=True)
    clinic_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    clinic_email: Mapped[str | None] = mapped_column(String, nullable=True)
    veterinarian_registration_id: Mapped[str | None] = mapped_column(String, nullable=True)

    # -- the visit -----------------------------------------------------------------------
    visit_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reason_for_visit: Mapped[str | None] = mapped_column(Text, nullable=True)
    symptoms_reported: Mapped[str | None] = mapped_column(Text, nullable=True)
    # A veterinarian-confirmed diagnosis, never an AI possibility (requirement 7).
    diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)
    examination_findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    tests_and_results: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatments_prescribed: Mapped[str | None] = mapped_column(Text, nullable=True)
    medication_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_appointment_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # -- provenance ----------------------------------------------------------------------
    # "manual_entry" or "document_extraction" (requirement: source of information).
    source: Mapped[str] = mapped_column(String, nullable=False)
    # "verified" or "unverified" (requirement: verification status).
    verification_status: Mapped[str] = mapped_column(String, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class VisitDocument(Base):
    __tablename__ = "visit_documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=False, index=True
    )
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    original_filename: Mapped[str] = mapped_column(String, nullable=False)
    # The on-disk name is a UUID, never the user's filename (no path traversal surface).
    stored_filename: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    sha256: Mapped[str] = mapped_column(String, nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class VisitAuditEntry(Base):
    __tablename__ = "visit_audit"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String, nullable=False)  # "created" | "updated"
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["VeterinaryVisit", "VisitAuditEntry", "VisitDocument"]
