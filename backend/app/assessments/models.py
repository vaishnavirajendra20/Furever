"""AI symptom assessments. Master prompt Task 2.5.

One row per completed symptom assessment, always owned by exactly one dog (``dog_id``).
An assessment is the output of the AI triage conversation (``app.services.triage_service``),
saved the moment that conversation finishes. It is *never* a veterinary diagnosis:

* ``source`` is always ``"ai_assessment"`` and ``verification_status`` always
  ``"unconfirmed"`` - the two provenance strings together are the "clear AI-generated
  label" requirement 12 asks for, and structurally separate an assessment from a
  ``VeterinaryVisit`` (whose ``diagnosis`` is veterinarian-confirmed and whose
  ``verification_status`` is ``"verified"``). The AI's possible explanations are stored as
  ``possible_explanations``, never promoted into a ``diagnosis`` field that does not exist
  here.

``onset``, ``duration`` and ``severity_trend`` are the owner's account of the symptom
episode (requirement 5: symptom onset and duration, changes in severity). All three are
optional - a value the owner did not provide stays ``None``, nothing is invented.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Provenance constants - the AI-generated label (requirement 12).
SOURCE_AI_ASSESSMENT = "ai_assessment"
VERIFICATION_UNCONFIRMED = "unconfirmed"


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    # -- the triage result, captured at completion ------------------------------------
    urgency: Mapped[str] = mapped_column(String, nullable=False)
    triggered_red_flags: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    present_symptoms: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    # Each item: {"label", "supporting_observations", "certainty"}. Always "possible".
    possible_explanations: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    recommended_next_steps: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    what_to_monitor: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    breed_context: Mapped[list[str]] = mapped_column(JSON, nullable=False)

    # -- the symptom episode, in the owner's words (requirement 5) ----------------------
    onset: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration: Mapped[str | None] = mapped_column(Text, nullable=True)
    # "improving" | "stable" | "worsening" | "unknown".
    severity_trend: Mapped[str | None] = mapped_column(String, nullable=True)

    free_text_notes: Mapped[list[str]] = mapped_column(JSON, nullable=False)

    # -- provenance (the AI-generated label) --------------------------------------------
    source: Mapped[str] = mapped_column(String, nullable=False, default=SOURCE_AI_ASSESSMENT)
    verification_status: Mapped[str] = mapped_column(
        String, nullable=False, default=VERIFICATION_UNCONFIRMED
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class PrivateAssistantCheck(Base):
    """Safe, profile-bound history for owner profiles without a legacy bridge."""

    __tablename__ = "private_assistant_checks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    private_dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("private_dogs.id"), nullable=False, index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, unique=True)
    urgency: Mapped[str] = mapped_column(String, nullable=False)
    triggered_red_flags: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    present_symptoms: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    possible_explanations: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    recommended_next_steps: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    what_to_monitor: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    onset: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity_trend: Mapped[str | None] = mapped_column(String, nullable=True)
    free_text_notes: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False, default=SOURCE_AI_ASSESSMENT)
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default=VERIFICATION_UNCONFIRMED)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["Assessment", "PrivateAssistantCheck", "SOURCE_AI_ASSESSMENT", "VERIFICATION_UNCONFIRMED"]
