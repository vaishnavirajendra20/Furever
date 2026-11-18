"""The shared medical context for AI Assist. Master prompt Task 2.6.

This is the single place that assembles the dog's own records - profile, veterinary visits,
medications and previous AI assessments - into the compact, provenance-carrying context the
AI Assist conversation receives. Task 2.6 requirement 1: one source of truth, built from the
one existing database and data-access layer (requirement 2 - no second database).

Requirements honoured here:

* **Relevant, current, dog-specific** (req 3): profile details, recent visits (including
  confirmed diagnoses, test results, treatments and follow-up instructions), current
  medications and previous AI assessments.
* **Bounded, not a dump** (req 4): each section is capped and ordered newest-first, so the AI
  gets the current and clinically relevant facts rather than every historical record.
* **Provenance on every fact** (req 5): each visit, medication and assessment carries its
  ``source`` and ``verification_status``, so the AI can tell a confirmed veterinarian
  diagnosis from an unconfirmed AI possibility.
* **Data minimisation** (req 9): contact details (clinic phone/email/address) and anything
  non-clinical are deliberately omitted from the AI context - only what the assessment
  actually needs is included.

This is input context only. It never changes urgency or red flags - those stay fully
deterministic (``app.triage.red_flags``) and are computed independently of whatever this
returns.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import PrivateDog, PrivateDogCareEvent, PrivateDogPhoto
from app.assessments.models import Assessment, PrivateAssistantCheck
from app.dogs.models import Dog
from app.medications.models import Medication
from app.moods.models import MoodEntry, PrivateDogMoodEntry
from app.veterinarians.models import PrivateDogVeterinaryRecord
from app.visits.models import VeterinaryVisit

_RECENT_VISITS_LIMIT = 5
_RECENT_ASSESSMENTS_LIMIT = 3
_RECENT_CARE_EVENTS_LIMIT = 5
_RECENT_MOODS_LIMIT = 5
_VETERINARY_RECENT_DAYS = 90
_VETERINARY_HISTORY_DAYS = 730
_MAX_CONTEXT_FIELD_CHARS = 500


def age_group_for(date_of_birth: date | None) -> str:
    """A coarse age group from the dog's date of birth, for triage context only."""
    if date_of_birth is None:
        return "unknown"
    years = (date.today() - date_of_birth).days / 365.25
    if years < 1:
        return "puppy"
    if years >= 7:
        return "senior"
    return "adult"


def _recent_visits(db: Session, dog: Dog) -> list[dict]:
    visits = db.scalars(
        select(VeterinaryVisit)
        .where(VeterinaryVisit.dog_id == dog.id)
        .order_by(VeterinaryVisit.visit_date.desc())
        .limit(_RECENT_VISITS_LIMIT)
    ).all()
    return [
        {
            "visit_date": visit.visit_date.isoformat() if visit.visit_date else None,
            "reason_for_visit": visit.reason_for_visit,
            "diagnosis": visit.diagnosis,
            "tests_and_results": visit.tests_and_results,
            "treatments_prescribed": visit.treatments_prescribed,
            "follow_up_recommendations": visit.follow_up_recommendations,
            # Provenance: "manual_entry" / "document_extraction", "verified" / "unverified".
            "source": visit.source,
            "verification_status": visit.verification_status,
            "record_type": "veterinary_visit",
            "temporal_status": _temporal_status(visit.visit_date),
            "author_role": "veterinarian" if visit.verification_status == "verified" else "record source",
        }
        for visit in visits
        if _temporal_status(visit.visit_date) != "outside_context_window"
    ]


def _current_medications(db: Session, dog: Dog) -> list[dict]:
    today = date.today()
    medications = db.scalars(
        select(Medication)
        .where(
            Medication.dog_id == dog.id,
            Medication.status == "active",
            (Medication.start_date.is_(None) | (Medication.start_date <= today)),
            (Medication.end_date.is_(None) | (Medication.end_date >= today)),
        )
        .order_by(Medication.name)
    ).all()
    return [
        {
            "name": medication.name,
            "start_date": medication.start_date.isoformat() if medication.start_date else None,
            "end_date": medication.end_date.isoformat() if medication.end_date else None,
            "source": medication.source,
            "verification_status": medication.verification_status,
        }
        for medication in medications
    ]


def _recent_assessments(db: Session, dog: Dog) -> list[dict]:
    assessments = db.scalars(
        select(Assessment)
        .where(Assessment.dog_id == dog.id)
        .order_by(Assessment.created_at.desc())
        .limit(_RECENT_ASSESSMENTS_LIMIT)
    ).all()
    return [
        {
            "created_at": assessment.created_at.isoformat(),
            "urgency": assessment.urgency,
            "present_symptoms": assessment.present_symptoms,
            # Always AI-generated and unconfirmed - never a diagnosis.
            "source": assessment.source,
            "verification_status": assessment.verification_status,
        }
        for assessment in assessments
    ]


def gather_dog_context(db: Session, dog: Dog) -> dict:
    """The dog's own medical context, ready to attach to a triage conversation."""
    return {
        "profile": {
            "name": dog.name,
            "breed": dog.breed,
            "age_group": age_group_for(dog.date_of_birth),
            "sex": dog.sex,
            "allergies": dog.allergies,
            "medical_conditions": dog.medical_conditions,
            "source": "owner_profile",
        },
        "recent_visits": _recent_visits(db, dog),
        "current_medications": _current_medications(db, dog),
        "recent_assessments": _recent_assessments(db, dog),
    }


def gather_private_dog_context(db: Session, dog: PrivateDog, legacy: Dog | None = None) -> dict:
    """Build the same minimized context from the selected private profile only."""
    confirmed_photo = db.scalar(
        select(PrivateDogPhoto)
        .where(
            PrivateDogPhoto.private_dog_id == dog.id,
            PrivateDogPhoto.owner_confirmed_breed.is_not(None),
        )
        .order_by(PrivateDogPhoto.owner_confirmed_at.desc(), PrivateDogPhoto.created_at.desc())
        .limit(1)
    )
    context = {
        "profile": {
            "name": dog.name, "breed": dog.breed,
            "breed_source": "owner_profile_unconfirmed" if dog.breed else None,
            "confirmed_breed": confirmed_photo.owner_confirmed_breed if confirmed_photo else None,
            "confirmed_breed_source": "owner_confirmed_photo_decision" if confirmed_photo else None,
            "age_group": age_group_for(dog.date_of_birth), "sex": dog.sex,
            "allergies": dog.allergies, "medical_conditions": dog.medical_conditions,
            "source": "owner_profile", "private_dog_id": str(dog.id),
        },
        "recent_visits": [], "current_medications": [], "recent_assessments": [],
        "recent_care_events": [], "mood_summary": {"source": "owner_entered", "observations": [], "text_summary": "No recent owner-recorded mood observations."},
    }
    if legacy is not None:
        legacy_context = gather_dog_context(db, legacy)
        context["recent_visits"] = legacy_context["recent_visits"]
        context["current_medications"] = legacy_context["current_medications"]
        context["recent_assessments"] = legacy_context["recent_assessments"]
    private_visits = db.scalars(
        select(PrivateDogVeterinaryRecord)
        .where(PrivateDogVeterinaryRecord.private_dog_id == dog.id)
        .order_by(PrivateDogVeterinaryRecord.visit_at.desc(), PrivateDogVeterinaryRecord.created_at.desc())
        .limit(_RECENT_VISITS_LIMIT)
    ).all()
    private_visit_entries = [
        {
            "visit_date": record.visit_at.isoformat(),
            "reason_for_visit": "Owner visit summary" if record.record_type == "owner_visit_summary" else "Veterinary report",
            "summary": _bounded(record.original_text),
            "diagnosis": None,
            "tests_and_results": None,
            "treatments_prescribed": _bounded(record.treatment),
            "follow_up_recommendations": _bounded(record.follow_up),
            "source": record.source,
            "verification_status": record.verification_status,
            "record_type": record.record_type,
            "author_role": "owner" if record.record_type == "owner_visit_summary" else "veterinarian",
            "temporal_status": _temporal_status(record.visit_at),
        }
        for record in private_visits
        if _temporal_status(record.visit_at) != "outside_context_window"
    ]
    context["recent_visits"] = sorted(
        [*context["recent_visits"], *private_visit_entries],
        key=lambda item: item.get("visit_date") or "",
        reverse=True,
    )[:_RECENT_VISITS_LIMIT]

    care_events = db.scalars(
        select(PrivateDogCareEvent)
        .where(PrivateDogCareEvent.private_dog_id == dog.id)
        .order_by(PrivateDogCareEvent.event_at.desc().nullslast(), PrivateDogCareEvent.created_at.desc())
        .limit(_RECENT_CARE_EVENTS_LIMIT)
    ).all()
    context["recent_care_events"] = [
        {
            "date": (event.event_at or event.created_at).isoformat(),
            "event_type": _bounded(event.event_type, 120),
            "summary": _bounded(event.summary),
            "source": event.source,
            "verification_status": event.verification_status,
        }
        for event in care_events
    ]

    private_checks = db.scalars(
        select(PrivateAssistantCheck)
        .where(PrivateAssistantCheck.private_dog_id == dog.id)
        .order_by(PrivateAssistantCheck.created_at.desc())
        .limit(_RECENT_ASSESSMENTS_LIMIT)
    ).all()
    context["recent_assessments"] = sorted(
        [
            *context["recent_assessments"],
            *[
                {
                    "created_at": check.created_at.isoformat(),
                    "urgency": check.urgency,
                    "present_symptoms": check.present_symptoms,
                    "source": check.source,
                    "verification_status": check.verification_status,
                }
                for check in private_checks
            ],
        ],
        key=lambda item: item.get("created_at") or "",
        reverse=True,
    )[:_RECENT_ASSESSMENTS_LIMIT]

    moods = db.scalars(
        select(PrivateDogMoodEntry)
        .where(PrivateDogMoodEntry.private_dog_id == dog.id)
        .order_by(PrivateDogMoodEntry.entry_at.desc())
        .limit(_RECENT_MOODS_LIMIT)
    ).all()
    if dog.legacy_dog_id is not None:
        legacy_moods = db.scalars(
            select(MoodEntry)
            .where(MoodEntry.dog_id == dog.legacy_dog_id)
            .order_by(MoodEntry.entry_date.desc())
            .limit(_RECENT_MOODS_LIMIT)
        ).all()
        moods = sorted(
            [*moods, *legacy_moods],
            key=lambda item: item.entry_at.isoformat() if isinstance(item, PrivateDogMoodEntry) else item.entry_date.isoformat(),
            reverse=True,
        )[:_RECENT_MOODS_LIMIT]
    observations = [
        {
            "date": mood.entry_at.isoformat() if isinstance(mood, PrivateDogMoodEntry) else mood.entry_date.isoformat(),
            "mood": mood.mood,
            "note": _bounded(mood.note, 160),
            "source": "owner_entered",
            "verification_status": "owner_entered" if isinstance(mood, PrivateDogMoodEntry) else "unverified",
        }
        for mood in moods
    ]
    context["mood_summary"] = {
        "source": "owner_entered",
        "observations": observations,
        "text_summary": f"{len(observations)} recent owner-recorded mood observation(s); categorical and non-clinical.",
    }
    return context


def _bounded(value: str | None, limit: int = _MAX_CONTEXT_FIELD_CHARS) -> str | None:
    if not value:
        return None
    return value.strip()[:limit]


def _temporal_status(value: datetime | None, *, today: date | None = None) -> str:
    """Recency rule: <=90 days is recent; 91-730 days historical; older is excluded."""
    if value is None:
        return "historical"
    record_date = value.date() if isinstance(value, datetime) else value
    current_date = today or date.today()
    age_days = (current_date - record_date).days
    if age_days < 0:
        return "date_unverified"
    if age_days <= _VETERINARY_RECENT_DAYS:
        return "recent"
    if age_days <= _VETERINARY_HISTORY_DAYS:
        return "historical"
    return "outside_context_window"


__all__ = ["age_group_for", "gather_dog_context", "gather_private_dog_context"]
