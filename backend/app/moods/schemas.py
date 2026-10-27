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


__all__ = ["MoodUpsert", "MoodEntryResponse"]
