"""Structured extraction tables. Master prompt Task 3.3.

One ``Extraction`` row per scanned document, always owned by exactly one dog. It holds the
validated structured fields (``data``, a JSON dump of ``ExtractionData``) and a
``status`` (``draft`` while the owner reviews/corrects it, ``confirmed`` once they approve
it). The scan's OCR text and page images are the provenance; saving a confirmed extraction
into History/Medication is Task 3.4.

``data`` is *extracted but unverified*: it carries the LLM's read of the document, never a
confirmed medical fact, until the owner reviews it (master prompt Rule 6).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Extraction(Base):
    __tablename__ = "extractions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("document_scans.id"), nullable=False, unique=True, index=True
    )
    dog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dogs.id"), nullable=False, index=True
    )
    # The veterinary visit this extraction was saved into (Task 3.4). Null until the owner
    # confirms; set once, which is also what makes a second confirm idempotent (no duplicate
    # visit is created when the same extraction is re-confirmed).
    visit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("visits.id"), nullable=True, index=True
    )

    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    # "draft" | "confirmed".
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


__all__ = ["Extraction"]
