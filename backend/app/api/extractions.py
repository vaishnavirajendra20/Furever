"""Structured extraction endpoints. Master prompt Task 3.3.

Extraction turns a scan's OCR text into structured fields via the local LLM, then the owner
reviews and corrects them on the review screen before anything is saved (saving to
History/Medication is Task 3.4). Every route is scoped to the authenticated dog.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dogs import get_current_dog
from app.db.session import get_db
from app.dogs.models import Dog
from app.extractions import extractor, save
from app.extractions.models import Extraction
from app.extractions.schemas import ExtractionData, ExtractionResponse, ExtractionStatus
from app.llm.client import OllamaUnavailableError
from app.scans.models import DocumentScan, ScanPage

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["extractions"])


def _problem(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _get_owned_scan(db: Session, dog: Dog, scan_id: uuid.UUID) -> DocumentScan:
    scan = db.get(DocumentScan, scan_id)
    if scan is None or scan.dog_id != dog.id:
        raise _problem(status.HTTP_404_NOT_FOUND, "not_found", "That scan does not exist.")
    return scan


def _get_owned_extraction(db: Session, dog: Dog, extraction_id: uuid.UUID) -> Extraction:
    extraction = db.get(Extraction, extraction_id)
    if extraction is None or extraction.dog_id != dog.id:
        raise _problem(
            status.HTTP_404_NOT_FOUND, "not_found", "That extraction does not exist."
        )
    return extraction


def _extraction_response(extraction: Extraction, dog: Dog) -> dict:
    data = ExtractionData.model_validate(extraction.data)
    return ExtractionResponse(
        id=extraction.id,
        scan_id=extraction.scan_id,
        dog_id=extraction.dog_id,
        status=extraction.status,
        data=data,
        mismatch_fields=extractor.detect_mismatches(data, dog),
        visit_id=extraction.visit_id,
        created_at=extraction.created_at,
        updated_at=extraction.updated_at,
    ).model_dump(mode="json")


def _scan_ocr_text(scan: DocumentScan, db: Session) -> str:
    pages = db.scalars(
        select(ScanPage).where(ScanPage.scan_id == scan.id).order_by(ScanPage.page_number)
    ).all()
    texts = [p.ocr_text for p in pages if p.ocr_text and p.ocr_text.strip()]
    return "\n\n".join(texts)


@router.post("/scans/{scan_id}/extract")
async def create_extraction(
    scan_id: uuid.UUID,
    response: Response,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    scan = _get_owned_scan(db, dog, scan_id)

    existing = db.scalar(select(Extraction).where(Extraction.scan_id == scan.id))
    if existing is not None:
        return _extraction_response(existing, dog)

    ocr_text = _scan_ocr_text(scan, db)
    if not ocr_text:
        raise _problem(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "no_text",
            "No text could be read from this document, so there is nothing to extract. "
            "Please enter the details by hand.",
        )

    try:
        data = await extractor.extract_fields(ocr_text, dog=dog)
    except OllamaUnavailableError:
        raise _problem(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "extraction_unavailable",
            "Document reading is not available right now. Please try again, or enter the "
            "details by hand.",
        ) from None

    now = datetime.now(UTC)
    extraction = Extraction(
        scan_id=scan.id,
        dog_id=dog.id,
        data=data.model_dump(),
        status=ExtractionStatus.DRAFT.value,
        created_at=now,
        updated_at=now,
    )
    db.add(extraction)
    db.commit()
    db.refresh(extraction)
    logger.info(
        "extraction.created",
        extraction_id=str(extraction.id),
        scan_id=str(scan.id),
        dog_id=str(dog.id),
    )
    response.status_code = status.HTTP_201_CREATED
    return _extraction_response(extraction, dog)


@router.get("/extractions/{extraction_id}")
async def get_extraction(
    extraction_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    extraction = _get_owned_extraction(db, dog, extraction_id)
    return _extraction_response(extraction, dog)


@router.patch("/extractions/{extraction_id}")
async def update_extraction(
    extraction_id: uuid.UUID,
    body: ExtractionData,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    """Replace the extraction's structured data with the owner's corrected version.

    The whole ``ExtractionData`` is provided (not a partial patch) so the review screen's
    edits are a single, validated replacement. The document-to-dog mismatch is recomputed
    from the corrected data in the response.
    """
    extraction = _get_owned_extraction(db, dog, extraction_id)
    extraction.data = body.model_dump()
    extraction.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(extraction)
    logger.info("extraction.updated", extraction_id=str(extraction.id))
    return _extraction_response(extraction, dog)


@router.post("/extractions/{extraction_id}/confirm")
async def confirm_extraction(
    extraction_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    """The owner has reviewed and approved the structured data (Rule 6).

    Confirming now *saves* the reviewed record (Task 3.4): it writes the veterinary visit
    into History, preserves the original document pages, and creates medication records -
    all in one transaction, so a failure leaves nothing half-written. A document that still
    refers to a different dog is refused until the owner resolves the mismatch (Rule 8).
    """
    extraction = _get_owned_extraction(db, dog, extraction_id)
    data = ExtractionData.model_validate(extraction.data)

    mismatches = extractor.detect_mismatches(data, dog)
    if mismatches:
        raise _problem(
            status.HTTP_409_CONFLICT,
            "document_mismatch",
            "This document appears to be for a different dog. Please correct the patient "
            "details, or sign in as the correct dog, before saving.",
        )

    summary = save.save_confirmed_extraction(db, extraction, data)
    payload = _extraction_response(extraction, dog)
    payload["saved"] = summary
    logger.info(
        "extraction.confirmed",
        extraction_id=str(extraction.id),
        visit_id=summary["visit_id"],
    )
    return payload


@router.delete("/extractions/{extraction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_extraction(
    extraction_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> None:
    """Cancel the import - discard the extraction draft (the scan and its pages remain)."""
    extraction = _get_owned_extraction(db, dog, extraction_id)
    db.delete(extraction)
    db.commit()
    logger.info("extraction.cancelled", extraction_id=str(extraction_id))


__all__ = ["router"]
