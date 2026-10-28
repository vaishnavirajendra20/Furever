"""Dog account request/response contracts. Master prompt Task 2.1."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class DogCreate(BaseModel):
    """Registration: a new dog plus its login credentials and profile."""

    login_id: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=32)
    weight_kg: float | None = Field(default=None, ge=0)
    allergies: str | None = None
    medical_conditions: str | None = None


class DogLogin(BaseModel):
    login_id: str
    password: str


class DogProfileUpdate(BaseModel):
    """Partial profile update. Only provided fields are changed (``exclude_unset``)."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    breed: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=32)
    weight_kg: float | None = Field(default=None, ge=0)
    allergies: str | None = None
    medical_conditions: str | None = None


class DogProfile(BaseModel):
    """The dog's profile as returned to the client. No credentials are ever included."""

    id: UUID
    login_id: str
    name: str
    breed: str | None
    date_of_birth: date | None
    sex: str | None
    weight_kg: float | None
    allergies: str | None
    medical_conditions: str | None


__all__ = ["DogCreate", "DogLogin", "DogProfile", "DogProfileUpdate"]
