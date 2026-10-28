"""Document scan tables. Master prompt Task 3.2.

Two tables:

* ``DocumentScan`` - one row per uploaded document (a photograph or selected file that may
  span several page images), always owned by exactly one dog. ``status`` records the OCR
  outcome (``ocr_complete`` / ``ocr_partial`` / ``unreadable`` / ``failed``).
* ``ScanPage`` - one row per page image in a scan. Each page keeps its own on-disk image,
  its OCR text, and the confidence of that read; ``unreadable`` is set when OCR recovered
  no text at all. ``sha256`` (per page) enables duplicate detection.

OCR text is *extracted but unverified* here by design: it is a raw machine read of the
document, never a confirmed medical fact. The structured extraction and owner-review steps
that upgrade any of it to a verified record are Tasks 3.3/3.4.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DocumentScan(Base):
    __tablename__ = "document_scans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    page_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # "ocr_complete" (every page yielded text) | "ocr_partial" (some pages unreadable)
    # | "unreadable" (no page yielded text) | "failed" (OCR itself errored).
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ScanPage(Base):
    __tablename__ = "scan_pages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("document_scans.id"), nullable=False, index=True
    )
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )

    page_number: Mapped[int] = mapped_column(Integer, nullable=False)

    original_filename: Mapped[str] = mapped_column(String, nullable=False)
    # On-disk name is a UUID, never the user's filename (no path traversal surface).
    stored_filename: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    sha256: Mapped[str] = mapped_column(String, nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    unreadable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["DocumentScan", "ScanPage"]
