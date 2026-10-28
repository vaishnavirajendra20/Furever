"""Dog medications. Master prompt Task 2.4.

One row per medication record, always owned by exactly one dog (``dog_id``). Two optional
associations:

* ``visit_id`` - the veterinary visit that produced this prescription (may be absent for a
  medication the owner records on their own).
* ``source_document_id`` - the original prescription document the medication was extracted
  from. This is Part 3's OCR path; for manual entry it stays ``None``.

``name`` is the medication name exactly as written on the prescription and is never
normalized away (requirement 6); ``normalized_name`` is stored *alongside* it when a reliable
normalization is known. ``status`` distinguishes active / completed / discontinued /
unconfirmed (Task 2.2's four states). ``source`` and ``verification_status`` mirror the visit
model: "manual entry / verified" for the owner's own record, "prescription extraction /
unverified" for what Part 3 will produce until the uncertainty is resolved (requirement 8).

No field here invents a value the owner did not provide - unknown values stay ``None``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    # -- associations -------------------------------------------------------------------
    visit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=True, index=True
    )
    source_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("visit_documents.id"), nullable=True
    )

    # -- who prescribed it --------------------------------------------------------------
    prescribing_veterinarian: Mapped[str | None] = mapped_column(String, nullable=True)

    # -- the medication, as prescribed ---------------------------------------------------
    # The name as written on the prescription - preserved verbatim (requirement 6).
    name: Mapped[str] = mapped_column(String, nullable=False)
    # A reliable normalization, when one is known (stored separately, never a replacement).
    normalized_name: Mapped[str | None] = mapped_column(String, nullable=True)
    brand_name: Mapped[str | None] = mapped_column(String, nullable=True)
    strength: Mapped[str | None] = mapped_column(String, nullable=True)
    dosage_amount: Mapped[str | None] = mapped_column(String, nullable=True)
    dosage_unit: Mapped[str | None] = mapped_column(String, nullable=True)
    route: Mapped[str | None] = mapped_column(String, nullable=True)
    frequency: Mapped[str | None] = mapped_column(String, nullable=True)
    duration: Mapped[str | None] = mapped_column(String, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    warnings: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- lifecycle -----------------------------------------------------------------------
    # "active" | "completed" | "discontinued" | "unconfirmed" (Task 2.2's four states).
    status: Mapped[str] = mapped_column(String, nullable=False)
    # "manual_entry" | "prescription_extraction".
    source: Mapped[str] = mapped_column(String, nullable=False)
    # "verified" | "unverified".
    verification_status: Mapped[str] = mapped_column(String, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["Medication"]
