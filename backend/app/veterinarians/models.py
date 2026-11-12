"""Veterinarian profiles, owner ratings and treatment outcomes. Master prompt Task 3.5.

Three tables:

* ``Veterinarian`` - one row per veterinary professional. Identity and clinic information
  each carry their own verification status, so an owner-entered name is never presented as a
  verified identity, and a professional registration identifier is only trusted as such when
  ``identity_verification_status == "verified"`` (section A).
* ``VetReview`` - an owner's rating + optional written review of a veterinarian. Every review
  belongs to the ``dog_id`` that wrote it; the optional ``visit_id`` distinguishes "owner with
  a recorded visit" from an owner with no visit on record (section C, F5 - nothing here is
  ever called independently verified).
* ``TreatmentOutcome`` - an owner's follow-up report linked to one visit, not to the vet's
  whole career (section D). ``reported_at`` is a separate timestamp from ``created_at`` so an
  owner can report an outcome at several follow-up times while the report itself is still
  editable/removable.

No table here stores a dog's medical records or an owner's contact details; a review is the
owner's own words and never carries identifying information (section F).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Veterinarian(Base):
    __tablename__ = "veterinarians"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    clinic_name: Mapped[str | None] = mapped_column(String, nullable=True)
    clinic_address: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    # The professional registration identifier, exactly as provided. Only meaningful as an
    # identity signal when ``identity_verification_status`` is "verified".
    registration_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # "verified" | "unverified" - whether the vet's identity has been verified.
    identity_verification_status: Mapped[str] = mapped_column(String, nullable=False)
    # "verified" | "unverified" - whether the clinic affiliation/contact info is verified.
    clinic_verification_status: Mapped[str] = mapped_column(String, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class VetReview(Base):
    __tablename__ = "vet_reviews"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    veterinarian_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("veterinarians.id"), nullable=False, index=True
    )
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )
    # Set when the owner has a recorded visit with this vet; distinguishes "owner with a
    # recorded visit" from an owner with no visit on record (section C).
    visit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=True, index=True
    )

    overall_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    communication_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    professionalism_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarity_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accessibility_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    improvement_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    written_review: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class TreatmentOutcome(Base):
    __tablename__ = "treatment_outcomes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=False, index=True
    )
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    # One of the section D values: improved | unchanged | worsened | returned |
    # treatment_changed | follow_up_required | unknown.
    outcome: Mapped[str] = mapped_column(String, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    # When the owner observed this outcome; may differ from when they reported it.
    reported_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class VeterinarianAccount(Base):
    """Login identity for veterinarians invited to private PetDog records."""

    __tablename__ = "veterinarian_accounts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    veterinarian_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("veterinarians.id"), unique=True, nullable=False)
    login_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    password_salt: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogVeterinarianAccess(Base):
    """Owner-controlled grant for one veterinarian account and one PetDog."""

    __tablename__ = "private_dog_veterinarian_access"
    __table_args__ = (UniqueConstraint("private_dog_id", "veterinarian_account_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    veterinarian_account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("veterinarian_accounts.id"), nullable=False, index=True)
    granted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogVeterinaryRecord(Base):
    """Owner summaries and veterinarian reports with original text and provenance."""

    __tablename__ = "private_dog_veterinary_records"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    record_type: Mapped[str] = mapped_column(String, nullable=False)
    veterinarian_account_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("veterinarian_accounts.id"), nullable=True, index=True)
    visit_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    treatment: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False)
    verification_status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["TreatmentOutcome", "Veterinarian", "VetReview", "VeterinarianAccount", "PrivateDogVeterinarianAccess", "PrivateDogVeterinaryRecord"]
