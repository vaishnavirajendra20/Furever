"""Authenticated owners and their private dog profiles.

The legacy ``dogs`` table represents one dog per login. These tables establish the target
identity model for the ten-part plan: one owner account can manage many private dogs. The
legacy link is retained during the migration so existing dog-scoped records remain
traceable while later parts move them to ``private_dog_id``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OwnerAccount(Base):
    __tablename__ = "owner_accounts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    login_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    password_salt: Mapped[str] = mapped_column(String, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDog(Base):
    __tablename__ = "private_dogs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("owner_accounts.id"), nullable=False, index=True
    )
    # Temporary bridge for records that still use the legacy ``dogs`` identity.
    legacy_dog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("dogs.id"), nullable=True, unique=True, index=True
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    breed: Mapped[str | None] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    sex: Mapped[str | None] = mapped_column(String, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    medical_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    sharing_mode: Mapped[str] = mapped_column(String, nullable=False, default="private")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogMember(Base):
    __tablename__ = "private_dog_members"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    owner_account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("owner_accounts.id"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String, nullable=False, default="caregiver")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    __table_args__ = (UniqueConstraint("private_dog_id", "owner_account_id"),)


class PrivateDogPhoto(Base):
    __tablename__ = "private_dog_photos"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    sha256: Mapped[str] = mapped_column(String, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    analysis_state: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    analysis_id: Mapped[str | None] = mapped_column(String, nullable=True)
    analysis_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ai_breed: Mapped[str | None] = mapped_column(String, nullable=True)
    ai_decision: Mapped[str | None] = mapped_column(String, nullable=True)
    owner_confirmed_breed: Mapped[str | None] = mapped_column(String, nullable=True)
    owner_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    identity_embedding_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_state: Mapped[str] = mapped_column(String, nullable=False, default="no_reference")
    identity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    identity_reference_photo_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("private_dog_photos.id"), nullable=True)
    identity_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    identity_user_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogCareEvent(Base):
    __tablename__ = "private_dog_care_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    event_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="owner_entered")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="owner_entered")
    visibility: Mapped[str] = mapped_column(String, nullable=False, default="private")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogReminder(Base):
    __tablename__ = "private_dog_reminders"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class LostDogCase(Base):
    __tablename__ = "lost_dog_cases"
    __table_args__ = (UniqueConstraint("public_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    public_code: Mapped[str] = mapped_column(String, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="active", index=True)
    public_name: Mapped[str | None] = mapped_column(String, nullable=True)
    public_markings: Mapped[str | None] = mapped_column(Text, nullable=True)
    general_area: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_method: Mapped[str] = mapped_column(String, nullable=False, default="platform_relay")
    selected_photo_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class LostDogCaseAudit(Base):
    __tablename__ = "lost_dog_case_audit"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("lost_dog_cases.id"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["OwnerAccount", "PrivateDog", "PrivateDogMember", "PrivateDogPhoto", "PrivateDogCareEvent", "PrivateDogReminder", "LostDogCase", "LostDogCaseAudit"]
