"""Mood tracking endpoints. Scoped to the authenticated dog via ``get_current_dog``.

The unique constraint on ``(dog_id, entry_date)`` makes ``PUT /moods/today`` an idempotent
upsert: saving a mood for a day that already has one updates that entry instead of
creating a duplicate. The client supplies ``entry_date`` (the owner's local calendar day)
so the interpretation of "today" never shifts across time zones.
"""

from __future__ import annotations

from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.db.session import get_db
from app.dogs.models import Dog
from app.moods.models import MoodEntry
from app.moods.schemas import MoodEntryResponse, MoodUpsert

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/moods", tags=["moods"])


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _response(entry: MoodEntry) -> dict:
    return MoodEntryResponse(
        id=entry.id,
        dog_id=entry.dog_id,
        entry_date=entry.entry_date,
        mood=entry.mood,
        note=entry.note,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    ).model_dump(mode="json")


@router.get("")
async def list_moods(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    entries = db.scalars(
        select(MoodEntry)
        .where(MoodEntry.dog_id == dog.id)
        .order_by(MoodEntry.entry_date.desc())
    ).all()
    return [_response(entry) for entry in entries]


@router.put("/today")
async def upsert_today(
    body: MoodUpsert,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    now = datetime.now(UTC)
    entry = db.scalar(
        select(MoodEntry).where(
            MoodEntry.dog_id == dog.id, MoodEntry.entry_date == body.entry_date
        )
    )

    if entry is None:
        entry = MoodEntry(
            dog_id=dog.id,
            entry_date=body.entry_date,
            mood=body.mood,
            note=_clean(body.note),
            created_at=now,
            updated_at=now,
        )
        db.add(entry)
    else:
        entry.mood = body.mood
        entry.note = _clean(body.note)
        entry.updated_at = now

    db.commit()
    db.refresh(entry)
    logger.info(
        "mood.saved",
        dog_id=str(dog.id),
        entry_date=body.entry_date.isoformat(),
        mood=entry.mood,
    )
    return _response(entry)


__all__ = ["router"]
