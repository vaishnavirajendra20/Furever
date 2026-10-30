from datetime import UTC, datetime

import pytest

from app.registry.governance import (
    AbuseReport,
    RateLimiter,
    Role,
    audit_digest,
    can,
    create_abuse_report,
    export_subject,
    moderation_decision,
    privacy_safe_location,
    retention_expiry,
    review_abuse_report,
    visible,
)
from app.registry.models import RegistryAbuseReport, RegistryAuditEvent


def test_authorization_matrix_and_vulnerable_location() -> None:
    assert can(Role.CONTRIBUTOR, "create_report")
    assert not can(Role.CONTRIBUTOR, "moderate")
    assert visible(Role.CONTRIBUTOR, "public")
    assert not visible(Role.CONTRIBUTOR, "restricted")
    assert visible(Role.RESCUE, "restricted", vulnerable=False)
    assert not visible(Role.RESCUE, "restricted", vulnerable=True)
    assert visible(Role.ADMINISTRATOR, "restricted", vulnerable=True)


def test_location_rounding_export_and_retention() -> None:
    assert privacy_safe_location(12.9715987, 77.5945627) == (12.97, 77.59)
    assert privacy_safe_location(12.9715987, 77.5945627, vulnerable=True) == (13.0, 77.6)
    exported = export_subject([{"id": "1", "latitude": 1, "longitude": 2, "storage_key": "secret", "status": "ok"}])
    assert exported["records"] == [{"id": "1", "status": "ok"}]
    created = datetime(2026, 1, 1, tzinfo=UTC)
    assert (retention_expiry(created) - created).days == 180
    assert (retention_expiry(created, verified=True) - created).days == 2555


def test_moderation_is_hold_or_review_and_audit_is_chainable() -> None:
    report = AbuseReport("u1", "sighting", "s1", "spam", datetime.now(UTC))
    assert moderation_decision(report=report) == "hold"
    first = audit_digest({"id": "a", "action": "report"}, None)
    assert audit_digest({"id": "b", "action": "review"}, first) != first


def test_rate_limit() -> None:
    limiter = RateLimiter(limit=2, window_seconds=10)
    assert limiter.allow("u", now=0)
    assert limiter.allow("u", now=1)
    assert not limiter.allow("u", now=2)
    assert limiter.allow("u", now=11)


def test_reports_are_durable_and_admin_review_is_audited(db_session) -> None:  # noqa: ANN001
    report = create_abuse_report(
        db_session,
        reporter_id="community-1",
        subject_type="health_observation",
        subject_id="observation-1",
        reason="privacy",
        details="The location is too specific.",
    )
    assert report.status == "queued"
    assert db_session.query(RegistryAuditEvent).count() == 1

    with pytest.raises(ValueError, match="only an administrator"):
        review_abuse_report(
            db_session,
            report_id=report.id,
            reviewer_id="volunteer-1",
            reviewer_role=Role.VOLUNTEER,
            decision="hold",
        )

    reviewed = review_abuse_report(
        db_session,
        report_id=report.id,
        reviewer_id="admin-1",
        reviewer_role=Role.ADMINISTRATOR,
        decision="hold",
    )
    assert reviewed.status == "held"
    assert db_session.query(RegistryAbuseReport).count() == 1
    assert db_session.query(RegistryAuditEvent).count() == 2
    assert db_session.query(RegistryAuditEvent).all()[1].previous_digest
