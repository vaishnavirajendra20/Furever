"""Save a confirmed extraction into History and Current Medication. Master prompt Task 3.4.

This is the step that upgrades *extracted-but-unverified* document text into the dog's real
medical record, and it runs only after the owner has reviewed and confirmed the extraction
on the review screen (Rule 6: extraction is not verification). One call does, in a single
transaction:

* create the ``VeterinaryVisit`` (``source="document_extraction"``,
  ``verification_status="verified"`` - the owner has verified it against the source document);
* preserve every scanned page as a ``VisitDocument`` on disk (the original document stays
  available for the owner to inspect - requirement 11);
* create a ``Medication`` for each extracted medication;
* stamp the ``Extraction`` with ``visit_id`` and ``status="confirmed"``, which is also what
  makes a second confirm idempotent (requirement 7: no duplicate visit/medication).

Safety rule (requirement 4): a medication is only *activated* when its essential
prescription instructions are complete - a name, a dose amount, and a frequency. Anything
less is stored as ``status="unconfirmed"`` / ``verification_status="unverified"`` so it can
never be mistaken for a verified prescription. Strength is kept separate from dose (never
conflated), and a missing/unparseable value stays ``None`` rather than being invented.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, date, datetime, time

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.extractions.models import Extraction
from app.extractions.schemas import ExtractionData, ExtractionStatus
from app.medications.models import Medication
from app.scans import storage as scans_storage
from app.scans.models import DocumentScan, ScanPage
from app.visits import storage as visits_storage
from app.visits.models import VeterinaryVisit, VisitAuditEntry, VisitDocument

logger = structlog.get_logger(__name__)

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _parse_date(value: str | None) -> date | None:
    """Best-effort parse of an extracted date string; ``None`` when it cannot be read.

    Only unambiguous formats are accepted - a bare ``14/10/2026`` is deliberately *not*
    parsed because day/month order is unknowable. The raw string is preserved in the
    extraction's own JSON, so nothing is lost; an unparseable date simply stays ``None``
    here for the owner to enter by hand (unknown stays unknown, never a guess).
    """
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _parse_visit_datetime(value: str | None) -> datetime | None:
    parsed = _parse_date(value)
    return datetime.combine(parsed, time.min) if parsed is not None else None


def _join_lines(lines: list[str]) -> str | None:
    joined = "\n".join(line.strip() for line in lines if line and line.strip())
    return joined or None


def _medication_complete(name: str | None, med) -> bool:  # noqa: ANN001 - ExtractedMedication
    """Whether a medication's essential prescription instructions are unambiguous.

    Activation requires a name, a dose amount, and a frequency. The dose amount may embed
    its unit (e.g. "one tablet"), so ``dosage_unit`` is deliberately not required - a
    missing unit does not make "one tablet twice daily" ambiguous. Strength, route, and
    duration are non-essential: their absence does not block activation.
    """
    return bool(name and med.dosage_amount and med.frequency)


def _visit_snapshot(visit: VeterinaryVisit) -> str:
    return json.dumps(
        {
            "source": visit.source,
            "verification_status": visit.verification_status,
            "veterinarian_name": visit.veterinarian_name,
            "clinic_name": visit.clinic_name,
            "visit_date": visit.visit_date.isoformat() if visit.visit_date else None,
            "diagnosis": visit.diagnosis,
        },
        default=str,
    )


def _fill_visit(visit: VeterinaryVisit, data: ExtractionData) -> None:
    visit.veterinarian_name = _clean(data.veterinarian_name)
    visit.clinic_name = _clean(data.clinic_name)
    visit.clinic_address = _clean(data.clinic_address)
    visit.clinic_phone = _clean(data.clinic_phone)
    visit.clinic_email = _clean(data.clinic_email)
    visit.veterinarian_registration_id = _clean(data.veterinarian_registration_id)
    visit.visit_date = _parse_visit_datetime(data.visit_date)
    visit.reason_for_visit = _clean(data.reason_for_visit)
    visit.symptoms_reported = _clean(data.symptoms_reported)
    # Only the document's *confirmed* diagnosis reaches ``diagnosis``; differential
    # diagnoses stay in the extraction's own JSON (never a confirmed fact, Rule 7).
    visit.diagnosis = _clean(data.diagnosis)
    visit.examination_findings = _clean(data.examination_findings)
    visit.tests_and_results = _join_lines(data.tests_and_results)
    visit.treatments_prescribed = _clean(data.treatments_prescribed)
    visit.follow_up_recommendations = _clean(data.follow_up_recommendations)
    visit.follow_up_appointment_date = _parse_date(data.follow_up_appointment_date)


def _preserve_documents(
    db: Session, dog_id: uuid.UUID, scan_id: uuid.UUID, visit_id: uuid.UUID, now: datetime
) -> list[VisitDocument]:
    """Copy every scanned page into durable visit-document storage and link it to the visit."""
    scan = db.get(DocumentScan, scan_id)
    if scan is None:
        return []
    pages = db.scalars(
        select(ScanPage).where(ScanPage.scan_id == scan.id).order_by(ScanPage.page_number)
    ).all()

    documents: list[VisitDocument] = []
    for page in pages:
        source = scans_storage.scan_page_path(dog_id, scan.id, page.stored_filename)
        try:
            content = scans_storage.read(source)
        except FileNotFoundError:
            # A page whose file vanished (external tampering) is skipped rather than
            # failing the whole save; the OCR text and metadata are still in the scan.
            logger.warning(
                "extraction.save.missing_page",
                scan_id=str(scan.id),
                page_id=str(page.id),
            )
            continue

        stored_filename = str(uuid.uuid4())
        visits_storage.save(content, visits_storage.document_path(dog_id, visit_id, stored_filename))
        documents.append(
            VisitDocument(
                visit_id=visit_id,
                dog_id=dog_id,
                original_filename=page.original_filename,
                stored_filename=stored_filename,
                content_type=page.content_type,
                sha256=page.sha256,
                size_bytes=page.size_bytes,
                created_at=now,
            )
        )
    for document in documents:
        db.add(document)
    db.flush()  # assign document ids so medications can reference the first one
    return documents


def _summary(visit: VeterinaryVisit, medications: list[Medication], documents: list[VisitDocument]) -> dict:
    return {
        "visit_id": str(visit.id),
        "document_count": len(documents),
        "medication_count": sum(1 for m in medications if m.status == "active"),
        "unconfirmed_medication_count": sum(
            1 for m in medications if m.status == "unconfirmed"
        ),
    }


def save_confirmed_extraction(
    db: Session, extraction: Extraction, data: ExtractionData
) -> dict:
    """Persist a confirmed extraction to History/Medication in one transaction.

    Returns a summary dict. Idempotent: a re-confirmed extraction returns the summary of the
    visit it already produced rather than creating a second one (requirement 7).
    """
    if extraction.visit_id is not None:
        visit = db.get(VeterinaryVisit, extraction.visit_id)
        if visit is not None:
            existing_medications = list(
                db.scalars(select(Medication).where(Medication.visit_id == visit.id)).all()
            )
            existing_documents = list(
                db.scalars(select(VisitDocument).where(VisitDocument.visit_id == visit.id)).all()
            )
            return _summary(visit, existing_medications, existing_documents)

    now = datetime.now(UTC)
    dog_id = extraction.dog_id

    visit = VeterinaryVisit(
        dog_id=dog_id,
        source="document_extraction",
        verification_status="verified",
        created_at=now,
        updated_at=now,
    )
    _fill_visit(visit, data)
    db.add(visit)
    db.flush()  # assign visit.id for the audit entry and the FK'd records below

    db.add(
        VisitAuditEntry(
            visit_id=visit.id,
            action="created",
            snapshot_json=_visit_snapshot(visit),
            recorded_at=now,
        )
    )

    documents = _preserve_documents(db, dog_id, extraction.scan_id, visit.id, now)
    first_document_id = documents[0].id if documents else None

    medications: list[Medication] = []
    for med in data.medications:
        name = _clean(med.name_as_written or med.normalized_name or med.brand_name)
        if not name:
            logger.info("extraction.save.skipped_medication", reason="no_name")
            continue
        complete = _medication_complete(name, med)
        medications.append(
            Medication(
                dog_id=dog_id,
                visit_id=visit.id,
                source_document_id=first_document_id,
                prescribing_veterinarian=_clean(data.veterinarian_name),
                name=name,
                normalized_name=_clean(med.normalized_name),
                brand_name=_clean(med.brand_name),
                strength=_clean(med.strength),
                dosage_amount=_clean(med.dosage_amount),
                dosage_unit=_clean(med.dosage_unit),
                route=_clean(med.route),
                frequency=_clean(med.frequency),
                duration=_clean(med.duration),
                start_date=_parse_date(med.start_date),
                end_date=_parse_date(med.end_date),
                instructions=_clean(med.instructions),
                warnings=_clean(med.warnings),
                status="active" if complete else "unconfirmed",
                source="prescription_extraction",
                verification_status="verified" if complete else "unverified",
                created_at=now,
                updated_at=now,
            )
        )
    for medication in medications:
        db.add(medication)

    extraction.visit_id = visit.id
    extraction.status = ExtractionStatus.CONFIRMED.value
    extraction.updated_at = now

    db.commit()
    logger.info(
        "extraction.saved",
        extraction_id=str(extraction.id),
        visit_id=str(visit.id),
        documents=len(documents),
        medications=len(medications),
    )
    return _summary(visit, medications, documents)


__all__ = ["save_confirmed_extraction"]
