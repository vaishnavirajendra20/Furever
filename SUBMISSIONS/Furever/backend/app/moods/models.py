"""Mood entry model. One row per dog per calendar day.

``entry_date`` is a plain ``Date`` with no time zone: the owner's *local* calendar day is
the meaningful unit here (a mood belongs to "today" from the owner's point of view, not
UTC's). The unique constraint ``(dog_id, entry_date)`` is what turns "save today" into an
update instead of a duplicate, at the database level rather than in application logic.

Mood is an owner observation. It is deliberately not a number and not a clinical score:
the value is one of a fixed set of labels, and nothing here implies medical meaning.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# The fixed set of moods the owner can choose from. Labels are shown in the UI; the keys
# are what is stored. Order here is the display order.
MOODS: tuple[str, ...] = ("happy", "calm", "normal", "anxious", "low_energy", "uncomfortable")


class MoodEntry(Base):
    __tablename__ = "mood_entries"
    __table_args__ = (
        UniqueConstraint("dog_id", "entry_date", name="uq_mood_dog_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    mood: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateDogMoodEntry(Base):
    """Owner-recorded mood observations tied directly to one PetDog.

    Mood is categorical and observational, never a clinical score. Unlike the legacy
    one-per-day entry, this supports multiple observations at explicitly supplied times.
    """

    __tablename__ = "private_dog_mood_entries"
    __table_args__ = (Index("ix_private_dog_moods_dog_time", "private_dog_id", "entry_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("private_dogs.id"), nullable=False, index=True
    )
    entry_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    mood: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="owner_entered")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="owner_entered")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["MoodEntry", "PrivateDogMoodEntry", "MOODS"]
