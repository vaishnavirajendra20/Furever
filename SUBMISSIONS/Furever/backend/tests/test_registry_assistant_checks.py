from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.triage import _persist_assessment
from app.db.base import Base
from app.registry.models import RegistryAssistantCheck
from app.registry.repository import create_registry_dog
from app.schemas.triage import TriageResult, UrgencyLevel
from app.services.triage_service import TriageConversation
from app.triage.state_machine import TriageSession


def test_completed_registry_chat_is_saved_once_to_the_shared_passport() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            dog = create_registry_dog(session, public_code="FUR-ASSISTANT-1")
            conversation = TriageConversation(
                session_id=uuid4(),
                session=TriageSession(),
                result=TriageResult(
                    urgency=UrgencyLevel.SOON_ROUTINE,
                    recommended_next_steps=["Arrange a routine vet visit."],
                    what_to_monitor=["Whether the concern changes."],
                ),
                registry_dog_id=dog.id,
            )

            _persist_assessment(session, conversation)
            _persist_assessment(session, conversation)

            checks = session.query(RegistryAssistantCheck).all()
            assert len(checks) == 1
            assert checks[0].registry_dog_id == dog.id
            assert checks[0].session_id == conversation.session_id
            assert checks[0].source == "ai_assessment"
            assert checks[0].verification_status == "unconfirmed"
            assert checks[0].urgency == "soon_routine"
            assert isinstance(checks[0].created_at, datetime)
    finally:
        engine.dispose()
