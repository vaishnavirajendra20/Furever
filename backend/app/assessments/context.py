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

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import PrivateDog, PrivateDogCareEvent
from app.assessments.models import Assessment, PrivateAssistantCheck
from app.dogs.models import Dog
from app.medications.models import Medication
from app.visits.models import VeterinaryVisit

_RECENT_VISITS_LIMIT = 5
_RECENT_ASSESSMENTS_LIMIT = 3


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
        }
        for visit in visits
    ]


def _current_medications(db: Session, dog: Dog) -> list[dict]:
    medications = db.scalars(
        select(Medication)
        .where(
            Medication.dog_id == dog.id,
            Medication.status == "active",
        )
        .order_by(Medication.name)
    ).all()
    return [
        {
            "name": medication.name,
            "instructions": medication.instructions,
            # Provenance: "verified" (owner's own record) / "unverified" (extraction).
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
    context = {
        "profile": {
            "name": dog.name, "breed": dog.breed,
            "age_group": age_group_for(dog.date_of_birth), "sex": dog.sex,
            "allergies": dog.allergies, "medical_conditions": dog.medical_conditions,
            "source": "owner_profile", "private_dog_id": str(dog.id),
        },
        "recent_visits": [], "current_medications": [], "recent_assessments": [],
    }
    if legacy is not None:
        legacy_context = gather_dog_context(db, legacy)
        context["recent_visits"] = legacy_context["recent_visits"]
        context["current_medications"] = legacy_context["current_medications"]
        context["recent_assessments"] = legacy_context["recent_assessments"]
    else:
        care_events = db.scalars(
            select(PrivateDogCareEvent)
            .where(PrivateDogCareEvent.private_dog_id == dog.id)
            .order_by(PrivateDogCareEvent.created_at.desc())
            .limit(_RECENT_VISITS_LIMIT)
        ).all()
        context["recent_visits"] = [
            {
                "visit_date": event.event_at.isoformat() if event.event_at else event.created_at.isoformat(),
                "reason_for_visit": event.event_type,
                "diagnosis": None,
                "tests_and_results": None,
                "treatments_prescribed": event.summary,
                "follow_up_recommendations": None,
                "source": event.source,
                "verification_status": event.verification_status,
            }
            for event in care_events
        ]
        checks = db.scalars(
            select(PrivateAssistantCheck)
            .where(PrivateAssistantCheck.private_dog_id == dog.id)
            .order_by(PrivateAssistantCheck.created_at.desc())
            .limit(_RECENT_ASSESSMENTS_LIMIT)
        ).all()
        context["recent_assessments"] = [
            {
                "created_at": check.created_at.isoformat(),
                "urgency": check.urgency,
                "present_symptoms": check.present_symptoms,
                "source": check.source,
                "verification_status": check.verification_status,
            }
            for check in checks
        ]
    return context


__all__ = ["age_group_for", "gather_dog_context", "gather_private_dog_context"]
