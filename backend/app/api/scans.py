"""Document scanning endpoints. Master prompt Task 3.2.

Every route is scoped to the authenticated dog through ``get_current_dog``. A scan accepts
one or more page images, validates each (type, size, emptiness), runs OCR locally, and
preserves the original image on disk alongside the extracted text (durable storage, never
swept).

OCR text is extracted-but-unverified by design: the structured extraction and owner review
that upgrade it to a confirmed record are Tasks 3.3/3.4.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.dogs import get_current_dog
from app.config import get_settings
from app.db.session import get_db
from app.dogs.models import Dog
from app.scans import ocr, storage
from app.scans.models import DocumentScan, ScanPage
from app.scans.schemas import ScanPageResponse, ScanStatus, ScanSummaryResponse

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/scans", tags=["scans"])

_MAX_PAGES = 20


def _problem(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _detect_image_type(data: bytes) -> str | None:
    """Return a canonical content type for a supported image, or None.

    Magic-byte sniffing (stdlib only) - deliberate, so validation does not depend on PIL or
    on a client-supplied content type that may be wrong.
    """
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"GIF8"):
        return "image/gif"
    if data.startswith(b"BM"):
        return "image/bmp"
    if data.startswith(b"II*\x00") or data.startswith(b"MM\x00*"):
        return "image/tiff"
    # ISO BMFF container: HEIC/HEIF images are "ftyp" boxes.
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "image/heic"
    return None


def _scan_summary(scan: DocumentScan) -> dict:
    return ScanSummaryResponse(
        id=scan.id,
        dog_id=scan.dog_id,
        page_count=scan.page_count,
        status=scan.status,
        created_at=scan.created_at,
    ).model_dump(mode="json")


def _scan_response(scan: DocumentScan, pages: list[ScanPage]) -> dict:
    payload = _scan_summary(scan)
    payload["pages"] = [
        ScanPageResponse(
            id=page.id,
            page_number=page.page_number,
            original_filename=page.original_filename,
            content_type=page.content_type,
            size_bytes=page.size_bytes,
            ocr_text=page.ocr_text,
            ocr_confidence=page.ocr_confidence,
            unreadable=page.unreadable,
        ).model_dump(mode="json")
        for page in pages
    ]
    return payload


def _get_owned_scan(db: Session, dog: Dog, scan_id: uuid.UUID) -> DocumentScan:
    scan = db.get(DocumentScan, scan_id)
    if scan is None or scan.dog_id != dog.id:
        raise _problem(
            status.HTTP_404_NOT_FOUND, "not_found", "That scan does not exist."
        )
    return scan


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_scan(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    settings = get_settings()

    if not files:
        raise _problem(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "no_files",
            "Choose at least one page to scan.",
        )
    if len(files) > _MAX_PAGES:
        raise _problem(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "too_many_pages",
            f"You can scan at most {_MAX_PAGES} pages at once.",
        )
    if not ocr.ocr_available():
        raise _problem(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "ocr_unavailable",
            "Document scanning is not available on this device right now. Please try again.",
        )

    # Validate every page before storing or OCR-ing anything, so a bad page in a multi-page
    # upload never leaves a half-written scan behind.
    prepared: list[tuple[str, str, bytes, str]] = []
    for file in files:
        data = await file.read(settings.max_upload_bytes + 1)
        name = file.filename or "page"

        if not data:
            raise _problem(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "empty_file",
                f"\"{name}\" is empty.",
            )
        if len(data) > settings.max_upload_bytes:
            raise _problem(
                status.HTTP_413_CONTENT_TOO_LARGE,
                "too_large",
                f"\"{name}\" is too large to scan.",
            )
        content_type = _detect_image_type(data)
        if content_type is None:
            raise _problem(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "unsupported_type",
                f"\"{name}\" is not a supported image. Please use a JPEG, PNG, or another "
                "photo of the document.",
            )

        digest = storage.sha256_of(data)
        duplicate = db.scalar(
            select(ScanPage).where(ScanPage.dog_id == dog.id, ScanPage.sha256 == digest)
        )
        if duplicate is not None:
            raise _problem(
                status.HTTP_409_CONFLICT,
                "duplicate_page",
                f"\"{name}\" has already been scanned for this dog.",
            )

        prepared.append((name, content_type, data, digest))

    now = datetime.now(UTC)
    scan = DocumentScan(
        dog_id=dog.id,
        page_count=len(prepared),
        status=ScanStatus.FAILED.value,  # overwritten below once OCR completes
        created_at=now,
    )
    db.add(scan)
    db.flush()

    readable = 0
    for index, (name, content_type, data, digest) in enumerate(prepared, start=1):
        try:
            result = await run_in_threadpool(ocr.ocr_document, data)
        except ocr.OcrUnavailableError:
            # A page that can't be OCR'd is still preserved, but flagged for review.
            result = ocr.OcrResult(text=None, confidence=None, unreadable=True)

        if result.text and not result.unreadable:
            readable += 1

        stored_filename = str(uuid.uuid4())
        storage.save(data, storage.scan_page_path(dog.id, scan.id, stored_filename))
        db.add(
            ScanPage(
                scan_id=scan.id,
                dog_id=dog.id,
                page_number=index,
                original_filename=name,
                stored_filename=stored_filename,
                content_type=content_type,
                sha256=digest,
                size_bytes=len(data),
                ocr_text=result.text,
                ocr_confidence=result.confidence,
                unreadable=result.unreadable,
                created_at=now,
            )
        )

    if readable == 0:
        scan.status = ScanStatus.UNREADABLE.value
    elif readable == len(prepared):
        scan.status = ScanStatus.OCR_COMPLETE.value
    else:
        scan.status = ScanStatus.OCR_PARTIAL.value

    db.commit()
    db.refresh(scan)
    pages = db.scalars(
        select(ScanPage).where(ScanPage.scan_id == scan.id).order_by(ScanPage.page_number)
    ).all()
    logger.info(
        "scan.created",
        scan_id=str(scan.id),
        dog_id=str(dog.id),
        pages=len(pages),
        status=scan.status,
    )
    return _scan_response(scan, list(pages))


@router.get("")
async def list_scans(
    db: Session = Depends(get_db), dog: Dog = Depends(get_current_dog)
) -> list[dict]:
    scans = db.scalars(
        select(DocumentScan)
        .where(DocumentScan.dog_id == dog.id)
        .order_by(DocumentScan.created_at.desc())
    ).all()
    return [_scan_summary(s) for s in scans]


@router.get("/{scan_id}")
async def get_scan(
    scan_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> dict:
    scan = _get_owned_scan(db, dog, scan_id)
    pages = db.scalars(
        select(ScanPage).where(ScanPage.scan_id == scan.id).order_by(ScanPage.page_number)
    ).all()
    return _scan_response(scan, list(pages))


@router.get("/{scan_id}/pages/{page_id}")
async def download_page(
    scan_id: uuid.UUID,
    page_id: uuid.UUID,
    db: Session = Depends(get_db),
    dog: Dog = Depends(get_current_dog),
) -> FileResponse:
    scan = _get_owned_scan(db, dog, scan_id)
    page = db.get(ScanPage, page_id)
    if page is None or page.scan_id != scan.id:
        raise _problem(
            status.HTTP_404_NOT_FOUND, "not_found", "That page does not exist."
        )
    path = storage.scan_page_path(dog.id, scan.id, page.stored_filename)
    if not path.is_file():
        raise _problem(
            status.HTTP_404_NOT_FOUND, "not_found", "That page is no longer available."
        )
    return FileResponse(path, media_type=page.content_type, filename=page.original_filename)


__all__ = ["router"]
