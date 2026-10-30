from datetime import UTC, datetime

from app.registry.governance import (
    AbuseReport, RateLimiter, Role, audit_digest, can, export_subject,
    moderation_decision, privacy_safe_location, retention_expiry, visible,
)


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
