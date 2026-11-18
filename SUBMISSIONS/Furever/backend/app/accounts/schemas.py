"""Owner-account and private-dog API contracts."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OwnerRegister(BaseModel):
    login_id: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=120)


class OwnerLogin(BaseModel):
    login_id: str
    password: str


class PrivateDogCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=32)
    weight_kg: float | None = Field(default=None, ge=0)
    allergies: str | None = None
    medical_conditions: str | None = None


class PrivateDogUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=32)
    weight_kg: float | None = Field(default=None, ge=0)
    allergies: str | None = None
    medical_conditions: str | None = None
    sharing_mode: str | None = Field(default=None, pattern="^(private|shared_with_members)$")


class OwnerProfile(BaseModel):
    id: UUID
    login_id: str
    display_name: str | None


class PrivateDogProfile(BaseModel):
    id: UUID
    name: str
    breed: str | None
    date_of_birth: date | None
    sex: str | None
    weight_kg: float | None
    allergies: str | None
    medical_conditions: str | None
    archived_at: datetime | None
    sharing_mode: str


class PrivateCareEventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1, max_length=2000)
    event_at: datetime | None = None


class PrivateReminderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_at: datetime


class PrivateReminderUpdate(BaseModel):
    completed: bool


class LostDogCaseCreate(BaseModel):
    public_name: str | None = Field(default=None, max_length=120)
    public_markings: str = Field(min_length=1, max_length=2000)
    general_area: str = Field(min_length=1, max_length=160)
    contact_method: str = Field(default="platform_relay", pattern="^(platform_relay|rescue_partner|none)$")
    photo_ids: list[UUID] = Field(default_factory=list, max_length=5)
    expires_at: datetime | None = None


class LostDogCaseUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(active|paused|closed|recovered)$")
    public_name: str | None = Field(default=None, max_length=120)
    public_markings: str | None = Field(default=None, min_length=1, max_length=2000)
    general_area: str | None = Field(default=None, min_length=1, max_length=160)
    contact_method: str | None = Field(default=None, pattern="^(platform_relay|rescue_partner|none)$")
    photo_ids: list[UUID] | None = Field(default=None, max_length=5)
    expires_at: datetime | None = None


class PrivateDogMemberCreate(BaseModel):
    login_id: str = Field(min_length=3, max_length=64)
    role: str = Field(default="caregiver", min_length=1, max_length=32)


class PrivateDogMemberProfile(BaseModel):
    login_id: str
    role: str


class PrivatePhotoAnalysisUpdate(BaseModel):
    analysis_id: str = Field(min_length=1, max_length=120)
    state: str = Field(pattern="^(running|complete|rejected|failed)$")
    packet: dict | None = None


class PrivatePhotoBreedUpdate(BaseModel):
    breed: str | None = Field(default=None, max_length=120)


__all__ = [
    "OwnerLogin",
    "OwnerProfile",
    "OwnerRegister",
    "PrivateDogCreate",
    "PrivateDogProfile",
    "PrivateDogUpdate",
    "PrivateDogMemberCreate",
    "PrivateDogMemberProfile",
    "PrivatePhotoAnalysisUpdate",
    "PrivatePhotoBreedUpdate",
    "PrivateCareEventCreate",
    "PrivateReminderCreate",
    "PrivateReminderUpdate",
    "LostDogCaseCreate",
    "LostDogCaseUpdate",
]
