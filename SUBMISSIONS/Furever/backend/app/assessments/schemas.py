"""Assessment response contracts. Master prompt Task 2.5.

Assessments are created by the triage flow, never by the owner, so there is no create or
update schema here - only the read shape the History section consumes.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AssessmentResponse(BaseModel):
    id: UUID
    dog_id: UUID
    urgency: str
    triggered_red_flags: list[str]
    present_symptoms: list[str]
    possible_explanations: list[dict]
    recommended_next_steps: list[str]
    what_to_monitor: list[str]
    breed_context: list[str]
    onset: str | None
    duration: str | None
    severity_trend: str | None
    free_text_notes: list[str]
    source: str
    verification_status: str
    created_at: datetime


__all__ = ["AssessmentResponse"]
