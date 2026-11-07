"""Shared street-dog registry domain."""

from app.registry.models import (
    CareEvent,
    Contributor,
    DogAlias,
    DogPhoto,
    MatchAuditEvent,
    MatchDecision,
    RegistryAssistantCheck,
    RegistryDog,
    RegistryDogLegacyLink,
    Sighting,
)
from app.registry.repository import (
    add_care_event,
    add_sighting,
    create_registry_dog,
    get_registry_dog,
    link_legacy_dog,
    require_registry_dog,
)

__all__ = [
    "CareEvent",
    "Contributor",
    "DogAlias",
    "DogPhoto",
    "MatchAuditEvent",
    "MatchDecision",
    "RegistryDog",
    "RegistryDogLegacyLink",
    "RegistryAssistantCheck",
    "Sighting",
    "add_care_event",
    "add_sighting",
    "create_registry_dog",
    "get_registry_dog",
    "link_legacy_dog",
    "require_registry_dog",
]
