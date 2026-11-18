"""Public abuse-report intake for the shared registry.

Reports are append-only queue items. Moderation decisions are made by the governance
service with an administrator role; this public endpoint never accepts a role from the
client and never edits medical history.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.registry.governance import RateLimiter, create_abuse_report

router = APIRouter(prefix="/governance", tags=["governance"])
_report_limiter = RateLimiter(limit=10, window_seconds=60)


class AbuseReportCreate(BaseModel):
    reporter_id: str | None = Field(default=None, max_length=128)
    subject_type: str = Field(pattern=r"^(dog|sighting|photo|health_observation|care_event)$")
    subject_id: str = Field(min_length=1, max_length=128)
    reason: str = Field(min_length=1, max_length=64)
    details: str | None = Field(default=None, max_length=2000)


@router.post("/reports", status_code=status.HTTP_201_CREATED)
async def report_abuse(
    payload: AbuseReportCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Queue a privacy, spam, fraud, or safety report without exposing reviewer controls."""
    key = request.client.host if request.client else "unknown"
    if not _report_limiter.allow(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": "rate_limited", "message": "Too many reports. Please try again later."},
        )
    try:
        row = create_abuse_report(db, **payload.model_dump())
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_report", "message": str(exc)},
        ) from exc
    return {"report_id": str(row.id), "status": row.status, "message": "Report queued for review."}


@router.get("/reports/{report_id}")
async def report_status(report_id: UUID, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return a minimal status without exposing reporter contact data or moderation notes."""
    from app.registry.models import RegistryAbuseReport

    row = db.get(RegistryAbuseReport, report_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "report_not_found", "message": "That report could not be found."},
        )
    return {"report_id": str(row.id), "status": row.status}


__all__ = ["router"]
