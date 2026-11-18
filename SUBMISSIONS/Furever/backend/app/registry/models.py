"""Shared dog identities and their sourced community reports."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Contributor(Base):
    __tablename__ = "contributors"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_hash: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    role: Mapped[str] = mapped_column(String, nullable=False, default="contributor")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class RegistryDog(Base):
    __tablename__ = "registry_dogs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    public_code: Mapped[str] = mapped_column(String, nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    breed_guess: Mapped[str | None] = mapped_column(String, nullable=True)
    sex: Mapped[str | None] = mapped_column(String, nullable=True)
    estimated_age: Mapped[str | None] = mapped_column(String, nullable=True)
    sterilization_status: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    vaccination_status: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    distinguishing_marks: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")
    merged_into_dog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    name_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    name_claimed_by_contributor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("contributors.id"), nullable=True, index=True
    )
    name_claimed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    __table_args__ = (UniqueConstraint("public_code"),)


class RegistryDogLegacyLink(Base):
    """Audited link from the original authenticated-dog table to a registry dog."""

    __tablename__ = "registry_dog_legacy_links"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    registry_dog_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=False, index=True
    )
    legacy_dog_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dogs.id"), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String, nullable=False)
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unverified")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    __table_args__ = (
        UniqueConstraint("registry_dog_id"),
        UniqueConstraint("legacy_dog_id"),
    )


class DogAlias(Base):
    __tablename__ = "dog_aliases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    alias: Mapped[str] = mapped_column(String, nullable=False)
    neighborhood: Mapped[str | None] = mapped_column(String, nullable=True)
    source_contributor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    __table_args__ = (
        UniqueConstraint("dog_id", "alias", "neighborhood", name="uq_dog_alias_neighborhood"),
    )


class RegistryFollowerSubscription(Base):
    __tablename__ = "registry_follower_subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RegistryNameCorrectionRequest(Base):
    __tablename__ = "registry_name_correction_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    proposed_name: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requester_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Sighting(Base):
    __tablename__ = "sightings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    contributor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True, index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location_label: Mapped[str | None] = mapped_column(String, nullable=True)
    latitude_approx: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude_approx: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_precision: Mapped[str] = mapped_column(String, nullable=False, default="neighborhood")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="community_report")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unverified")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class DogPhoto(Base):
    __tablename__ = "registry_dog_photos"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    sighting_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sightings.id"), nullable=True, index=True)
    contributor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    storage_key: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    sha256: Mapped[str] = mapped_column(String, nullable=False, index=True)
    embedding_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    descriptor_version: Mapped[str | None] = mapped_column(String, nullable=True)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="community_upload")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unverified")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class CareEvent(Base):
    __tablename__ = "registry_care_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    contributor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    event_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False)
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unverified")
    verified_by_veterinarian_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("veterinarians.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class RegistryAssistantCheck(Base):
    """A completed care-assistant conversation attached to a shared dog passport.

    This is deliberately separate from ``assessments``: that table belongs to the
    authenticated private-dog flow and requires a legacy ``dogs`` row. A shared
    registry passport can be used anonymously, so its check needs its own registry
    foreign key. The result remains an AI-generated, unconfirmed support record - it
    is never a veterinary diagnosis.
    """

    __tablename__ = "registry_assistant_checks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    registry_dog_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=False, index=True
    )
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
    source: Mapped[str] = mapped_column(String, nullable=False, default="ai_assessment")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unconfirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class RegistryHealthObservation(Base):
    """A visual health observation linked to the exact registry evidence used.

    This is deliberately not a medical diagnosis. The structured visible sign is kept
    separate from veterinary visits and carries its own verification, issue, and
    escalation states so a later reviewer can correct it without rewriting history.
    """

    __tablename__ = "registry_health_observations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dogs.id"), nullable=False, index=True)
    photo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registry_dog_photos.id"), nullable=False, index=True
    )
    sighting_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sightings.id"), nullable=False, index=True
    )
    sign: Mapped[str] = mapped_column(String, nullable=False)
    present: Mapped[bool] = mapped_column(Boolean, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_sufficient: Mapped[bool] = mapped_column(Boolean, nullable=False)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    extent: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    possible_explanations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    urgency: Mapped[str] = mapped_column(String, nullable=False, default="not_assessed")
    model_version: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="ai_health_screening")
    verification_status: Mapped[str] = mapped_column(String, nullable=False, default="unconfirmed")
    issue_status: Mapped[str] = mapped_column(String, nullable=False, default="open")
    escalation_state: Mapped[str] = mapped_column(String, nullable=False, default="not_escalated")
    verified_by_veterinarian_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("veterinarians.id"), nullable=True, index=True
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class RegistryHealthObservationReview(Base):
    """Append-only correction/review history for a visual health observation."""

    __tablename__ = "registry_health_observation_reviews"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    observation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("registry_health_observations.id"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class RegistryAbuseReport(Base):
    """A moderation queue item that never mutates the underlying care record."""

    __tablename__ = "registry_abuse_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    reporter_id: Mapped[str | None] = mapped_column(String, nullable=True)
    subject_type: Mapped[str] = mapped_column(String, nullable=False)
    subject_id: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    moderation_decision: Mapped[str | None] = mapped_column(String, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    __table_args__ = (Index("ix_registry_abuse_reports_subject", "subject_type", "subject_id"),)


class RegistryAuditEvent(Base):
    """Append-only governance event with a hash link to the previous event."""

    __tablename__ = "registry_audit_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[str | None] = mapped_column(String, nullable=True)
    actor_role: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    subject_type: Mapped[str] = mapped_column(String, nullable=False)
    subject_id: Mapped[str] = mapped_column(String, nullable=False)
    event_data: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    previous_digest: Mapped[str | None] = mapped_column(String, nullable=True)
    digest: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    __table_args__ = (Index("ix_registry_audit_events_subject", "subject_type", "subject_id"),)


class FoundDogReport(Base):
    __tablename__ = "found_dog_reports"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    public_code: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location_label: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_preference: Mapped[str] = mapped_column(String, nullable=False, default="platform_relay")
    status: Mapped[str] = mapped_column(String, nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class FoundDogPhoto(Base):
    __tablename__ = "found_dog_photos"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("found_dog_reports.id"), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    sha256: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class LostFoundMatchCandidate(Base):
    __tablename__ = "lost_found_match_candidates"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("found_dog_reports.id"), nullable=False, index=True)
    lost_case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("lost_dog_cases.id"), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String, nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    review_status: Mapped[str] = mapped_column(String, nullable=False, default="awaiting_review")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class LostFoundNotification(Base):
    __tablename__ = "lost_found_notifications"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    lost_case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("lost_dog_cases.id"), nullable=False, index=True)
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("found_dog_reports.id"), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class MatchDecision(Base):
    """A human decision about one photo-to-dog candidate pair."""

    __tablename__ = "registry_match_decisions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    photo_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("registry_dog_photos.id"), nullable=False, index=True)
    candidate_dog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=True, index=True
    )
    decision: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    visible_marks: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_language: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class MatchAuditEvent(Base):
    """Append-only audit event for decisions and reversible identity changes."""

    __tablename__ = "registry_match_audit_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    photo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("registry_dog_photos.id"), nullable=True, index=True
    )
    source_dog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=True, index=True
    )
    target_dog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("registry_dogs.id"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contributors.id"), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_hash: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

