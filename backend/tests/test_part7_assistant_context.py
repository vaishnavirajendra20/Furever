"""Part 7 private assistant context, recency, and vet history boundaries."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.accounts.models import OwnerAccount, PrivateDog, PrivateDogCareEvent, PrivateDogPhoto
from app.api.private_veterinarians import veterinarian_pet_assistant_history
from app.assessments.context import gather_private_dog_context
from app.assessments.models import PrivateAssistantCheck
from app.dogs.security import hash_password
from app.triage.assessment import _render_dog_context
from app.triage.question_selector import _render_selection_context
from app.veterinarians.models import (
    PrivateDogVeterinarianAccess,
    PrivateDogVeterinaryRecord,
    VeterinarianAccount,
)


def _run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    raise AssertionError("Expected a synchronous route coroutine.")


def _pet(db: Session, login_id: str) -> PrivateDog:
    salt, digest = hash_password("safe-test-password")
    now = datetime.now(UTC).replace(tzinfo=None)
    owner = OwnerAccount(login_id=login_id, password_hash=digest, password_salt=salt, created_at=now, updated_at=now)
    db.add(owner)
    db.flush()
    pet = PrivateDog(owner_account_id=owner.id, name="Milo", breed="Mixed", allergies="Chicken", medical_conditions="None reported", sharing_mode="private", created_at=now, updated_at=now)
    db.add(pet)
    db.commit()
    return pet


def test_private_context_is_pet_scoped_bounded_and_provenance_labelled(db_session: Session) -> None:
    pet = _pet(db_session, "part7-context-owner")
    now = datetime.now(UTC).replace(tzinfo=None)
    db_session.add_all([
        PrivateDogPhoto(private_dog_id=pet.id, storage_key="secret/photo/path.jpg", sha256="a" * 64, is_primary=True, analysis_state="complete", owner_confirmed_breed="Labrador mix", owner_confirmed_at=now, created_at=now),
        PrivateDogVeterinaryRecord(private_dog_id=pet.id, record_type="veterinary_report", veterinarian_account_id=None, visit_at=now - timedelta(days=20), original_text="Observed limping after exercise.", treatment="Rest recommended.", follow_up="Recheck if it persists.", source="veterinarian_entered", verification_status="unverified", created_at=now),
        PrivateDogVeterinaryRecord(private_dog_id=pet.id, record_type="owner_visit_summary", veterinarian_account_id=None, visit_at=now - timedelta(days=200), original_text="Owner recalls an old check-up.", treatment=None, follow_up=None, source="owner_entered", verification_status="unverified", created_at=now),
        PrivateDogVeterinaryRecord(private_dog_id=pet.id, record_type="owner_visit_summary", veterinarian_account_id=None, visit_at=now - timedelta(days=900), original_text="Too old for assistant context.", treatment=None, follow_up=None, source="owner_entered", verification_status="unverified", created_at=now),
        PrivateDogCareEvent(private_dog_id=pet.id, event_type="walk", summary="Short walk today.", event_at=now, source="owner_entered", verification_status="owner_entered", visibility="private", created_at=now),
    ])
    db_session.commit()

    context = gather_private_dog_context(db_session, pet)
    rendered = _render_dog_context(context)

    assert context["profile"]["confirmed_breed"] == "Labrador mix"
    assert [entry["temporal_status"] for entry in context["recent_visits"]] == ["recent", "historical"]
    assert "RECENT veterinary_report" in rendered
    assert "HISTORICAL owner_visit_summary" in rendered
    assert "Too old for assistant context" not in rendered
    assert "secret/photo/path.jpg" not in rendered
    assert "owner care event" in rendered
    assert "current medication record" not in rendered
    selection_context = _render_selection_context(context)
    assert "recent veterinarian record" in selection_context
    assert "Owner recalls an old check-up." in selection_context


def test_veterinarian_assistant_history_requires_current_same_pet_grant(db_session: Session) -> None:
    pet = _pet(db_session, "part7-vet-owner")
    now = datetime.now(UTC).replace(tzinfo=None)
    salt, digest = hash_password("safe-test-password")
    vet = VeterinarianAccount(veterinarian_id=uuid.uuid4(), login_id="part7-vet", password_hash=digest, password_salt=salt, created_at=now)
    # The account's FK needs a veterinarian profile, so this test exercises the handler's
    # authorization and returned data using the Part 6 model relationship.
    from app.veterinarians.models import Veterinarian

    profile = Veterinarian(full_name="Dr Test", identity_verification_status="unverified", clinic_verification_status="unverified", created_at=now, updated_at=now)
    db_session.add(profile)
    db_session.flush()
    vet.veterinarian_id = profile.id
    db_session.add(vet)
    db_session.flush()
    db_session.add(PrivateDogVeterinarianAccess(private_dog_id=pet.id, veterinarian_account_id=vet.id, granted_at=now))
    check = PrivateAssistantCheck(private_dog_id=pet.id, session_id=uuid.uuid4(), urgency="routine", triggered_red_flags=[], present_symptoms=["cough"], possible_explanations=[], recommended_next_steps=["Contact a veterinarian if symptoms continue."], what_to_monitor=[], onset=None, duration=None, severity_trend=None, free_text_notes=["private free text should not be returned"], source="ai_assessment", verification_status="unconfirmed", created_at=now)
    db_session.add(check)
    db_session.commit()

    history = _run_immediate(veterinarian_pet_assistant_history(pet.id, db_session, vet))
    assert len(history) == 1
    assert history[0]["source"] == "ai_assessment"
    assert history[0]["verification_status"] == "unconfirmed"
    assert "free_text_notes" not in history[0]

    denied = VeterinarianAccount(id=uuid.uuid4(), veterinarian_id=profile.id, login_id="part7-denied", password_hash=digest, password_salt=salt, created_at=now)
    with pytest.raises(HTTPException) as error:
        _run_immediate(veterinarian_pet_assistant_history(pet.id, db_session, denied))
    assert error.value.status_code == 404
