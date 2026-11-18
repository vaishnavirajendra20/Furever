"""Mood tracking request/response contracts."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.moods.models import MOODS

_MOOD_SET = set(MOODS)


class MoodUpsert(BaseModel):
    """Create or update a day's entry. ``entry_date`` is the owner's local calendar date."""

    mood: str = Field(min_length=1, max_length=32)
    note: str | None = Field(default=None, max_length=500)
    entry_date: date

    @field_validator("mood")
    @classmethod
    def _mood_must_be_known(cls, value: str) -> str:
        if value not in _MOOD_SET:
            raise ValueError(f"mood must be one of {', '.join(MOODS)}")
        return value


class MoodEntryResponse(BaseModel):
    id: UUID
    dog_id: UUID
    entry_date: date
    mood: str
    note: str | None
    created_at: datetime
    updated_at: datetime


class PrivateDogMoodCreate(BaseModel):
    """A mood observation with an explicit timezone-aware date and time."""

    entry_at: datetime
    mood: str = Field(min_length=1, max_length=32)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("mood")
    @classmethod
    def _private_mood_must_be_known(cls, value: str) -> str:
        if value not in _MOOD_SET:
            raise ValueError(f"mood must be one of {', '.join(MOODS)}")
        return value

    @field_validator("entry_at")
    @classmethod
    def _entry_time_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("entry_at must include a timezone offset")
        return value


class PrivateDogMoodResponse(BaseModel):
    id: UUID
    private_dog_id: UUID
    entry_at: datetime
    mood: str
    note: str | None
    source: str
    verification_status: str
    created_at: datetime


__all__ = ["MoodUpsert", "MoodEntryResponse", "PrivateDogMoodCreate", "PrivateDogMoodResponse"]
