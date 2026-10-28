"""Document-scan request/response contracts. Master prompt Task 3.2."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class ScanStatus(StrEnum):
    OCR_COMPLETE = "ocr_complete"
    OCR_PARTIAL = "ocr_partial"
    UNREADABLE = "unreadable"
    FAILED = "failed"


class ScanPageResponse(BaseModel):
    id: UUID
    page_number: int
    original_filename: str
    content_type: str
    size_bytes: int
    ocr_text: str | None
    ocr_confidence: float | None
    unreadable: bool


class ScanSummaryResponse(BaseModel):
    id: UUID
    dog_id: UUID
    page_count: int
    status: str
    created_at: datetime


class ScanResponse(ScanSummaryResponse):
    pages: list[ScanPageResponse]


__all__ = [
    "ScanPageResponse",
    "ScanResponse",
    "ScanStatus",
    "ScanSummaryResponse",
]
