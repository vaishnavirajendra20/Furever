"""Public found-dog reports with conservative, reviewable lost-case matching."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import LostDogCase, PrivateDogPhoto
from app.config import get_settings
from app.db.session import get_db
from app.registry.models import (
    FoundDogPhoto,
    FoundDogReport,
    LostFoundMatchCandidate,
    LostFoundNotification,
)
from app.registry.storage import RegistryMediaError, RegistryMediaStore

router = APIRouter(prefix="/found-reports", tags=["lost-found"])


def _report_payload(report: FoundDogReport, state: str, message: str) -> dict:
    return {"public_code": report.public_code, "status": report.status, "observed_at": report.observed_at.isoformat(), "location_label": report.location_label, "notes": report.notes, "contact_preference": report.contact_preference, "photo_url": f"/found-reports/{report.public_code}/photo", "match": {"state": state, "message": message, "automatic_matching_is_advisory": True}}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_found_report(file: UploadFile = File(...), observed_at: datetime | None = Form(default=None), location_label: str | None = Form(default=None), notes: str | None = Form(default=None), contact_preference: str = Form(default="platform_relay"), db: Session = Depends(get_db)) -> dict:
    if contact_preference not in {"platform_relay", "rescue_partner", "none"}:
        raise HTTPException(status_code=422, detail={"code": "invalid_contact_preference", "message": "Choose a supported safe contact preference."})
    data = await file.read()
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail={"code": "photo_too_large", "message": "That photo is too large."})
    now = datetime.now(UTC)
    report = FoundDogReport(public_code=f"found-{uuid.uuid4().hex[:12]}", observed_at=observed_at or now, location_label=(location_label or "").strip() or None, notes=(notes or "").strip() or None, contact_preference=contact_preference, status="open", created_at=now)
    db.add(report)
    db.flush()
    photo = FoundDogPhoto(report_id=report.id, storage_key="pending", sha256="pending", created_at=now)
    db.add(photo)
    db.flush()
    try:
        key, digest = RegistryMediaStore().save(photo.id, data)
    except RegistryMediaError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail={"code": "invalid_photo", "message": str(exc)}) from exc
    photo.storage_key = key
    photo.sha256 = digest
    cases = db.scalars(select(LostDogCase).where(LostDogCase.status == "active")).all()
    exact_cases = []
    for case in cases:
        if case.expires_at is not None and case.expires_at <= now:
            continue
        private_photo = db.scalar(select(PrivateDogPhoto).where(PrivateDogPhoto.private_dog_id == case.private_dog_id, PrivateDogPhoto.sha256 == digest))
        if private_photo is not None and str(private_photo.id) in case.selected_photo_ids:
            exact_cases.append(case)
    if len(exact_cases) == 1:
        state, message = "possible_match", "The evidence is similar to one eligible lost alert. The owner was notified for human review; no ownership decision was made."
    elif len(exact_cases) > 1:
        state, message = "needs_confirmation", "The evidence overlaps multiple eligible lost alerts. Human review is required before any contact or recovery decision."
    else:
        state, message = "insufficient_evidence", "No safe match was established. The report is saved for review; similarity alone will not claim ownership."
    for case in exact_cases:
        db.add(LostFoundMatchCandidate(report_id=report.id, lost_case_id=case.id, state=state, score=1.0, created_at=now))
        db.add(LostFoundNotification(lost_case_id=case.id, report_id=report.id, state="queued", created_at=now))
    db.commit()
    db.refresh(report)
    return _report_payload(report, state, message)


@router.get("/{public_code}")
async def get_found_report(public_code: str, db: Session = Depends(get_db)) -> dict:
    report = db.scalar(select(FoundDogReport).where(FoundDogReport.public_code == public_code))
    if report is None:
        raise HTTPException(status_code=404, detail={"code": "found_report_not_found", "message": "That found report was not found."})
    candidates = db.scalars(select(LostFoundMatchCandidate).where(LostFoundMatchCandidate.report_id == report.id)).all()
    state = candidates[0].state if candidates else "insufficient_evidence"
    return _report_payload(report, state, "This report is advisory and does not disclose private owner information.")


@router.get("/{public_code}/photo")
async def get_found_report_photo(public_code: str, db: Session = Depends(get_db)) -> FileResponse:
    report = db.scalar(select(FoundDogReport).where(FoundDogReport.public_code == public_code))
    photo = db.scalar(select(FoundDogPhoto).where(FoundDogPhoto.report_id == report.id)) if report else None
    if photo is None:
        raise HTTPException(status_code=404, detail={"code": "found_photo_not_found", "message": "That found-report photo was not found."})
    path = RegistryMediaStore().path_for(photo.storage_key)
    if not path.is_file():
        raise HTTPException(status_code=404, detail={"code": "found_photo_unavailable", "message": "That found-report photo is unavailable."})
    return FileResponse(path, media_type="image/png")
