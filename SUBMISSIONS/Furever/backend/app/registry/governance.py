"""Part 13 governance primitives for shared registry records.

This module is intentionally small and deterministic: API handlers can use these
functions without trusting client-supplied roles or exposing precise locations.
"""

from __future__ import annotations

import hashlib
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.registry.models import RegistryAbuseReport, RegistryAuditEvent


class Role(StrEnum):
    CONTRIBUTOR = "contributor"
    VOLUNTEER = "volunteer"
    VETERINARIAN = "veterinarian"
    RESCUE = "rescue"
    ADMINISTRATOR = "administrator"


class Visibility(StrEnum):
    PUBLIC = "public"
    COMMUNITY = "community"
    RESTRICTED = "restricted"


# A role may read public records, but only trusted reviewers may verify or moderate.
PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.CONTRIBUTOR: frozenset({"read_public", "create_report", "report_abuse"}),
    Role.VOLUNTEER: frozenset({"read_public", "read_community", "create_report", "review", "report_abuse"}),
    Role.VETERINARIAN: frozenset({"read_public", "read_community", "read_restricted", "create_report", "verify_health", "review", "report_abuse"}),
    Role.RESCUE: frozenset({"read_public", "read_community", "read_restricted", "create_report", "review", "report_abuse"}),
    Role.ADMINISTRATOR: frozenset({"read_public", "read_community", "read_restricted", "create_report", "verify_health", "review", "moderate", "export", "delete", "report_abuse"}),
}


def can(role: str | Role, permission: str) -> bool:
    try:
        return permission in PERMISSIONS[Role(role)]
    except (KeyError, ValueError):
        return False


def visible(role: str | Role, visibility: str | Visibility, *, vulnerable: bool = False) -> bool:
    """Return whether a role may see a record; vulnerable precise locations stay restricted."""
    try:
        level = Visibility(visibility)
    except ValueError:
        return False
    if level is Visibility.PUBLIC:
        return can(role, "read_public")
    if level is Visibility.COMMUNITY:
        return can(role, "read_community")
    try:
        role_value = Role(role)
    except ValueError:
        return False
    return role_value is Role.ADMINISTRATOR or (can(role_value, "read_restricted") and not vulnerable)


def privacy_safe_location(latitude: float, longitude: float, *, vulnerable: bool = False) -> tuple[float, float]:
    """Round locations to neighbourhood precision, never retaining raw GPS."""
    decimals = 1 if vulnerable else 2
    return round(latitude, decimals), round(longitude, decimals)


@dataclass(frozen=True)
class AbuseReport:
    reporter_id: str
    subject_type: str
    subject_id: str
    reason: str
    created_at: datetime
    status: str = "queued"


def moderation_decision(*, report: AbuseReport, malicious: bool = False) -> str:
    """Reports never mutate verified health history; moderation only holds content."""
    if malicious or report.reason.strip().lower() in {"spam", "fraud", "unsafe", "privacy"}:
        return "hold"
    return "review"


class RateLimiter:
    """Process-local fixed-window limiter; deployers can replace storage with Redis."""

    def __init__(self, limit: int = 30, window_seconds: int = 60) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, *, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        hits = self._hits[key]
        while hits and current - hits[0] >= self.window_seconds:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(current)
        return True


def retention_expiry(created_at: datetime, *, verified: bool = False) -> datetime:
    """Unverified reports expire after 180 days; verified provenance is retained 7 years."""
    days = 365 * 7 if verified else 180
    return created_at.replace(tzinfo=UTC) + timedelta(days=days)


def export_subject(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a portable export without raw coordinates or storage secrets."""
    safe = []
    for record in records:
        item = dict(record)
        item.pop("storage_key", None)
        item.pop("latitude", None)
        item.pop("longitude", None)
        safe.append(item)
    return {"version": 1, "exported_at": datetime.now(UTC).isoformat(), "records": safe}


def audit_digest(event: dict[str, Any], previous_hash: str | None) -> str:
    payload = {"previous": previous_hash, **event}
    return hashlib.sha256(repr(sorted(payload.items())).encode()).hexdigest()


def append_audit_event(
    db: Session,
    *,
    actor_id: str | None,
    actor_role: str,
    action: str,
    subject_type: str,
    subject_id: str,
    event_data: dict[str, Any] | None = None,
) -> RegistryAuditEvent:
    """Append one governance event and link it to the last event in the chain."""
    previous = db.scalar(
        select(RegistryAuditEvent).order_by(RegistryAuditEvent.created_at.desc()).limit(1)
    )
    data = event_data or {}
    event = {
        "actor_id": actor_id,
        "actor_role": actor_role,
        "action": action,
        "subject_type": subject_type,
        "subject_id": subject_id,
        "event_data": data,
    }
    row = RegistryAuditEvent(
        id=uuid.uuid4(),
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        subject_type=subject_type,
        subject_id=subject_id,
        event_data=data,
        previous_digest=previous.digest if previous else None,
        digest=audit_digest(event, previous.digest if previous else None),
        created_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    return row


def create_abuse_report(
    db: Session,
    *,
    reporter_id: str | None,
    subject_type: str,
    subject_id: str,
    reason: str,
    details: str | None = None,
) -> RegistryAbuseReport:
    """Queue a report without changing the reported registry record."""
    if subject_type not in {"dog", "sighting", "photo", "health_observation", "care_event"}:
        raise ValueError("unsupported moderation subject")
    clean_reason = reason.strip().lower()
    if not clean_reason:
        raise ValueError("moderation reason is required")
    row = RegistryAbuseReport(
        id=uuid.uuid4(),
        reporter_id=reporter_id,
        subject_type=subject_type,
        subject_id=subject_id,
        reason=clean_reason,
        details=details.strip() if details else None,
        status="queued",
        created_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    append_audit_event(
        db,
        actor_id=reporter_id,
        actor_role=Role.CONTRIBUTOR.value,
        action="abuse_report_created",
        subject_type=subject_type,
        subject_id=subject_id,
        event_data={"report_id": str(row.id), "reason": clean_reason},
    )
    return row


def review_abuse_report(
    db: Session,
    *,
    report_id: uuid.UUID,
    reviewer_id: str,
    reviewer_role: str | Role,
    decision: str,
    malicious: bool = False,
) -> RegistryAbuseReport:
    """Close or hold a moderation report only for an authorized reviewer role."""
    if not can(reviewer_role, "moderate"):
        raise ValueError("only an administrator can moderate reports")
    if decision not in {"hold", "dismiss", "remove"}:
        raise ValueError("unsupported moderation decision")
    report = db.get(RegistryAbuseReport, report_id)
    if report is None:
        raise ValueError("moderation report does not exist")
    report.status = "closed" if decision != "hold" else "held"
    report.moderation_decision = decision
    report.reviewed_by = reviewer_id
    report.reviewed_at = datetime.now(UTC)
    append_audit_event(
        db,
        actor_id=reviewer_id,
        actor_role=str(reviewer_role),
        action="abuse_report_reviewed",
        subject_type=report.subject_type,
        subject_id=report.subject_id,
        event_data={"report_id": str(report.id), "decision": decision, "malicious": malicious},
    )
    db.flush()
    return report

