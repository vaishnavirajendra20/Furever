"""Triage conversation endpoints. PROJECT_ROADMAP.md Part 9.

Requests are handled synchronously - a single LLM call per turn is a normal request/response
exchange, not the multi-second GPU pipeline `app.api.analysis` streams progress for, so there
is no job queue or SSE stream here.

Uses FastAPI's dependency injection for the service, unlike `app.api.analysis`'s direct
module-level singleton import - deliberately, so tests can substitute a `TriageService`
built with a deterministic selector and no live Ollama client, via
``app.dependency_overrides[get_triage_service]``, without needing a running Ollama server.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import LostDogCase
from app.api.dogs import get_optional_current_dog
from app.api.owners import _owner_dog, get_optional_current_owner
from app.assessments.context import age_group_for, gather_dog_context, gather_private_dog_context
from app.assessments.models import (
    SOURCE_AI_ASSESSMENT,
    VERIFICATION_UNCONFIRMED,
    Assessment,
    PrivateAssistantCheck,
)
from app.db.session import get_db
from app.dogs.models import Dog
from app.registry.models import (
    FoundDogReport,
    RegistryAssistantCheck,
    RegistryDog,
    RegistryHealthObservation,
)
from app.schemas.triage import AgeGroup, AnimalContext, SeverityTrend
from app.services.triage_service import TriageConversation, TriageService, get_triage_service
from app.triage.breed_context import select_breed_context
from app.triage.mock_verification import MOCK_PREDISPOSITIONS, MOCK_VERIFICATIONS_BY_KEY
from app.triage.ontology import ONTOLOGY, RED_FLAG_SCREEN_ORDER, get_symptom

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/triage", tags=["triage"])


class CreateSessionRequest(BaseModel):
    age_group: AgeGroup = AgeGroup.UNKNOWN
    is_pregnant_or_recently_whelped: bool = False
    mock_verification: str | None = Field(
        default=None,
        description=(
            "One of: verified_labrador, provisional_beagle, uncertain_mixed. A stand-in "
            "for Part 8's real verification result - see app.triage.mock_verification. "
            "Omit or 'none' for no breed context at all."
        ),
    )
    registry_dog_id: UUID | None = Field(
        default=None,
        description="Optional shared-registry dog whose structured visual observations ground this chat.",
    )
    private_dog_id: UUID | None = Field(default=None, description="Selected owner-authorized private profile.")
    lost_case_code: str | None = Field(default=None, description="Public lost-alert code for safe markings context.")
    found_report_code: str | None = Field(default=None, description="Public found-report code for safe evidence context.")


class EmergencyScreenRequest(BaseModel):
    present_symptom_ids: list[str] = Field(default_factory=list)
    note: str | None = Field(
        default=None,
        description=(
            "Anything the owner wants to describe in their own words. Read by an LLM to "
            "find known symptoms it mentions (app.triage.text_extraction) - a red flag "
            "described only here still reaches the same deterministic engine as a ticked "
            "box. Never itself a source of urgency."
        ),
    )


class AnswerRequest(BaseModel):
    symptom_id: str
    present: bool | None = None
    free_text: str | None = None


class OpenTextRequest(BaseModel):
    text: str | None = Field(
        default=None,
        description=(
            "What the owner wants to describe in their own words, before any specific "
            "question is asked. Read the same way as every other free-text field "
            "(app.triage.text_extraction) - a known symptom described here is recorded "
            "exactly like a ticked box, including a red flag, and is never itself a source "
            "of urgency on its own."
        ),
    )
    onset: str | None = Field(
        default=None, description="When the symptoms started, in the owner's words."
    )
    duration: str | None = Field(
        default=None, description="How long the symptoms have lasted, in the owner's words."
    )
    severity_trend: SeverityTrend | None = Field(
        default=None, description="Whether the symptoms are improving, stable, or worsening."
    )


def _bad_request(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail={"code": "bad_request", "message": message},
    )


def _require(service: TriageService, session_id: UUID) -> TriageConversation:
    conversation = service.get(session_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "not_found",
                "message": "That triage session no longer exists.",
            },
        )
    return conversation


def _authorize(
    conversation: TriageConversation,
    owner: Any,
    dog: Dog | None,
    db: Session,
) -> None:
    if conversation.private_dog_id is not None:
        if owner is None:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "private_context_forbidden",
                    "message": "This conversation belongs to another private dog profile.",
                },
            )
        try:
            _owner_dog(db, owner, conversation.private_dog_id)
        except HTTPException as exc:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "private_context_forbidden",
                    "message": "This conversation belongs to another private dog profile.",
                },
            ) from exc
    elif conversation.dog_id is not None and (dog is None or dog.id != conversation.dog_id):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "private_context_forbidden",
                "message": "This conversation belongs to another private dog profile.",
            },
        )


def _persist_assessment(db: Session, conversation: TriageConversation) -> None:
    """Save a completed check to the correct private or shared-dog history.

    Runs after each answer/screen/describe turn once the conversation has finished. A
    shared-registry chat takes precedence over the legacy private-dog path because it can
    be anonymous. The saved row is explicitly AI-generated and unconfirmed, never a
    veterinarian diagnosis.
    """
    if conversation.result is None or conversation.assessment_saved:
        return
    if conversation.registry_dog_id is None and conversation.dog_id is None and conversation.private_dog_id is None:
        return

    dumped = conversation.result.model_dump(mode="json")
    breed_context = select_breed_context(conversation.verification, conversation.predispositions)
    created_at = datetime.now(UTC)
    if conversation.registry_dog_id is not None:
        registry_check = RegistryAssistantCheck(
            registry_dog_id=conversation.registry_dog_id,
            session_id=conversation.session_id,
            urgency=dumped["urgency"],
            triggered_red_flags=dumped["triggered_red_flags"],
            present_symptoms=conversation.session.present_symptoms(),
            possible_explanations=dumped["possible_explanations"],
            recommended_next_steps=dumped["recommended_next_steps"],
            what_to_monitor=dumped["what_to_monitor"],
            onset=conversation.session.onset,
            duration=conversation.session.duration,
            severity_trend=conversation.session.severity_trend,
            free_text_notes=conversation.session.free_text_notes(),
            source=SOURCE_AI_ASSESSMENT,
            verification_status=VERIFICATION_UNCONFIRMED,
            created_at=created_at,
        )
        db.add(registry_check)
        log_context = {"registry_dog_id": str(conversation.registry_dog_id)}
    elif conversation.private_dog_id is not None:
        private_check = PrivateAssistantCheck(private_dog_id=conversation.private_dog_id, session_id=conversation.session_id, urgency=dumped["urgency"], triggered_red_flags=dumped["triggered_red_flags"], present_symptoms=conversation.session.present_symptoms(), possible_explanations=dumped["possible_explanations"], recommended_next_steps=dumped["recommended_next_steps"], what_to_monitor=dumped["what_to_monitor"], onset=conversation.session.onset, duration=conversation.session.duration, severity_trend=conversation.session.severity_trend, free_text_notes=conversation.session.free_text_notes(), source=SOURCE_AI_ASSESSMENT, verification_status=VERIFICATION_UNCONFIRMED, created_at=created_at)
        db.add(private_check)
        log_context = {"private_dog_id": str(conversation.private_dog_id)}
    else:
        assessment = Assessment(
            dog_id=conversation.dog_id,
            urgency=dumped["urgency"],
            triggered_red_flags=dumped["triggered_red_flags"],
            present_symptoms=conversation.session.present_symptoms(),
            possible_explanations=dumped["possible_explanations"],
            recommended_next_steps=dumped["recommended_next_steps"],
            what_to_monitor=dumped["what_to_monitor"],
            breed_context=breed_context,
            onset=conversation.session.onset,
            duration=conversation.session.duration,
            severity_trend=conversation.session.severity_trend,
            free_text_notes=conversation.session.free_text_notes(),
            source=SOURCE_AI_ASSESSMENT,
            verification_status=VERIFICATION_UNCONFIRMED,
            created_at=created_at,
        )
        db.add(assessment)
        log_context = {"dog_id": str(conversation.dog_id)}
    db.commit()
    conversation.assessment_saved = True
    logger.info(
        "assessment.saved",
        session_id=str(conversation.session_id),
        **log_context,
    )


async def _state(conversation: TriageConversation, service: TriageService) -> dict[str, Any]:
    pending_question = None
    if conversation.result is None:
        question = await service.pending_question(conversation)
        if question is not None:
            pending_question = {
                "kind": question.kind,
                "prompt": question.prompt,
                "options": [
                    {
                        "symptom_id": symptom_id,
                        "label": get_symptom(symptom_id).label,
                        "lay_description": get_symptom(symptom_id).lay_description,
                    }
                    for symptom_id in question.symptom_ids
                ],
            }

    result_payload = None
    if conversation.result is not None:
        breed_context = select_breed_context(conversation.verification, conversation.predispositions)
        result_payload = {
            **conversation.result.model_dump(mode="json"),
            "breed_context": breed_context,
        }

    return {
        "session_id": str(conversation.session_id),
        "urgency": conversation.session.current_urgency().value,
        "is_complete": conversation.result is not None,
        "pending_question": pending_question,
        "result": result_payload,
        "registry_context": conversation.registry_context,
        "context_kind": conversation.context_kind,
        "private_dog_id": str(conversation.private_dog_id) if conversation.private_dog_id else None,
    }


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(
    body: CreateSessionRequest,
    service: TriageService = Depends(get_triage_service),
    db: Session = Depends(get_db),
    dog: Dog | None = Depends(get_optional_current_dog),
    owner = Depends(get_optional_current_owner),
) -> dict[str, Any]:
    verification = None
    if body.mock_verification and body.mock_verification != "none":
        if body.mock_verification not in MOCK_VERIFICATIONS_BY_KEY:
            raise _bad_request(f"Unknown mock verification key '{body.mock_verification}'.")
        verification = MOCK_VERIFICATIONS_BY_KEY[body.mock_verification]

    age_group = body.age_group
    dog_context = None
    dog_id = None
    private_dog_id = None
    owner_account_id = None
    context_kind = "anonymous"
    private_dog = None
    if body.private_dog_id is not None:
        if owner is None:
            raise HTTPException(status_code=401, detail={"code": "private_context_requires_owner", "message": "Sign in to use a private dog assistant."})
        private_dog = _owner_dog(db, owner, body.private_dog_id)
        private_dog_id = private_dog.id
        owner_account_id = owner.id
        context_kind = "private_dog"
        legacy = db.get(Dog, private_dog.legacy_dog_id) if private_dog.legacy_dog_id else None
        dog_context = gather_private_dog_context(db, private_dog, legacy)
        derived_age = age_group_for(private_dog.date_of_birth)
        if derived_age != "unknown":
            age_group = AgeGroup(derived_age)
    elif dog is not None:
        # Task 2.5: attach the authenticated dog's own profile and history, and use its real
        # date of birth for age when one is known (falling back to the owner's explicit choice).
        dog_id = dog.id
        dog_context = gather_dog_context(db, dog)
        context_kind = "legacy_private"
        derived_age = age_group_for(dog.date_of_birth)
        if derived_age != "unknown":
            age_group = AgeGroup(derived_age)

    registry_context: dict[str, Any] | None = None
    if body.registry_dog_id is not None:
        registry_dog = db.get(RegistryDog, body.registry_dog_id)
        if registry_dog is None or registry_dog.status == "merged":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "registry_dog_not_found", "message": "That shared dog passport could not be found."},
            )
        observations = db.scalars(
            select(RegistryHealthObservation)
            .where(RegistryHealthObservation.dog_id == registry_dog.id)
            .order_by(RegistryHealthObservation.observed_at.desc())
            .limit(12)
        ).all()
        registry_context = {
            "dog_id": str(registry_dog.id),
            "display_name": registry_dog.display_name or registry_dog.public_code,
            "observations": [
                {
                    "sign": item.sign,
                    "present": item.present,
                    "confidence": item.confidence,
                    "quality_sufficient": item.quality_sufficient,
                    "location": item.location,
                    "urgency": item.urgency,
                    "verification_status": item.verification_status,
                    "evidence_note": item.evidence_note,
                }
                for item in observations
            ],
        }
        context_kind = "registry"

    if body.lost_case_code:
        case = db.scalar(select(LostDogCase).where(LostDogCase.public_code == body.lost_case_code, LostDogCase.status == "active"))
        if case is None:
            raise HTTPException(status_code=404, detail={"code": "lost_case_not_found", "message": "That lost alert is not available."})
        registry_context = {"lost_alert": {"public_code": case.public_code, "public_name": case.public_name, "public_markings": case.public_markings, "general_area": case.general_area, "contact_method": "platform_relay", "advisory_only": True}}
        context_kind = "lost_alert"
    if body.found_report_code:
        report = db.scalar(select(FoundDogReport).where(FoundDogReport.public_code == body.found_report_code))
        if report is None:
            raise HTTPException(status_code=404, detail={"code": "found_report_not_found", "message": "That found report is not available."})
        registry_context = {"found_report": {"public_code": report.public_code, "location_label": report.location_label, "notes": report.notes, "contact_preference": report.contact_preference, "advisory_only": True}}
        context_kind = "found_report"

    context = AnimalContext(
        age_group=age_group,
        is_pregnant_or_recently_whelped=body.is_pregnant_or_recently_whelped,
    )
    conversation = service.create(
        context=context,
        verification=verification,
        predispositions=MOCK_PREDISPOSITIONS,
        dog_id=dog_id,
        dog_context=dog_context,
        registry_dog_id=body.registry_dog_id,
        registry_context=registry_context,
        private_dog_id=private_dog_id,
        owner_account_id=owner_account_id,
        context_kind=context_kind,
    )
    logger.info(
        "triage.session.created",
        session_id=str(conversation.session_id),
        dog_id=str(dog_id) if dog_id else None,
        registry_dog_id=str(body.registry_dog_id) if body.registry_dog_id else None,
    )
    return await _state(conversation, service)


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: UUID,
    service: TriageService = Depends(get_triage_service),
    owner=Depends(get_optional_current_owner),
    dog: Dog | None = Depends(get_optional_current_dog),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    conversation = _require(service, session_id)
    _authorize(conversation, owner, dog, db)
    return await _state(conversation, service)


@router.post("/sessions/{session_id}/screen")
async def submit_screen(
    session_id: UUID,
    body: EmergencyScreenRequest,
    service: TriageService = Depends(get_triage_service),
    db: Session = Depends(get_db),
    owner=Depends(get_optional_current_owner),
    dog: Dog | None = Depends(get_optional_current_dog),
) -> dict[str, Any]:
    conversation = _require(service, session_id)
    _authorize(conversation, owner, dog, db)
    if conversation.result is not None or conversation.session.emergency_screen_done:
        return await _state(conversation, service)

    unknown = set(body.present_symptom_ids) - set(RED_FLAG_SCREEN_ORDER)
    if unknown:
        raise _bad_request(f"Unknown symptom id(s): {', '.join(sorted(unknown))}")

    await service.record_screen(conversation, set(body.present_symptom_ids), body.note)
    _persist_assessment(db, conversation)
    return await _state(conversation, service)


@router.post("/sessions/{session_id}/describe")
async def submit_open_text(
    session_id: UUID,
    body: OpenTextRequest,
    service: TriageService = Depends(get_triage_service),
    db: Session = Depends(get_db),
    owner=Depends(get_optional_current_owner),
    dog: Dog | None = Depends(get_optional_current_dog),
) -> dict[str, Any]:
    conversation = _require(service, session_id)
    _authorize(conversation, owner, dog, db)
    if conversation.result is not None or conversation.session.open_text_offered:
        return await _state(conversation, service)
    if not conversation.session.emergency_screen_done:
        raise _bad_request("The emergency screen must be answered before other questions.")

    await service.record_open_text(
        conversation,
        body.text,
        onset=body.onset,
        duration=body.duration,
        severity_trend=body.severity_trend.value if body.severity_trend else None,
    )
    _persist_assessment(db, conversation)
    return await _state(conversation, service)


@router.post("/sessions/{session_id}/answer")
async def submit_answer(
    session_id: UUID,
    body: AnswerRequest,
    service: TriageService = Depends(get_triage_service),
    db: Session = Depends(get_db),
    owner=Depends(get_optional_current_owner),
    dog: Dog | None = Depends(get_optional_current_dog),
) -> dict[str, Any]:
    conversation = _require(service, session_id)
    _authorize(conversation, owner, dog, db)
    if conversation.result is not None:
        return await _state(conversation, service)
    if not conversation.session.emergency_screen_done:
        raise _bad_request("The emergency screen must be answered before other questions.")
    if body.symptom_id not in ONTOLOGY:
        raise _bad_request(f"Unknown symptom id '{body.symptom_id}'.")

    await service.record_answer(conversation, body.symptom_id, body.present, body.free_text)
    _persist_assessment(db, conversation)
    return await _state(conversation, service)


__all__ = ["router"]
