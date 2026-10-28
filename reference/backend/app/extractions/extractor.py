"""Local LLM extraction of structured medical fields from OCR text. Master prompt Task 3.3.

Separate from, and downstream of, OCR (Task 3.2): the scanner turns pixels into text, and
this module turns text into a validated ``ExtractionData`` structure. Only OCR ever sees the
image - the LLM here receives text, exactly like the existing triage extraction
(``app.triage.text_extraction``), and every call goes through the same image-isolation guard
in ``app.llm.client``.

The model returns JSON constrained by ``_RESPONSE_SCHEMA`` and the result is re-validated in
code against ``ExtractionData`` before anything trusts it. On any failure the result is an
empty (all-``None``) extraction - unknown stays unknown, never a guess - except an
unreachable LLM, which raises so the caller can tell the owner to enter details by hand.

``detect_mismatches`` is the document-to-dog check (requirement 8): it compares the
document's patient name/breed against the dog's own profile and returns the fields that
disagree, so the review screen can ask the owner to resolve them rather than silently saving
another dog's records.
"""

from __future__ import annotations

import json
import re

import structlog

from app.config import get_settings
from app.dogs.models import Dog
from app.extractions.schemas import ExtractedMedication, ExtractionData
from app.llm.client import OllamaClient

logger = structlog.get_logger(__name__)

_SYSTEM_PROMPT = (
    "You extract structured fields from the OCR text of a veterinary prescription or visit "
    "summary. Report only what is actually present in the text. For any field not clearly "
    "present, return null (or an empty list) - never guess or invent a value. A medication's "
    "strength (concentration) is NOT its dose: keep strength separate from dose amount and "
    "unit. Do not infer a dose from any other number on the page. Do not confuse a suspected "
    "or differential disease with a confirmed diagnosis - put only a diagnosis the document "
    "actually states as confirmed into 'diagnosis', and suspected alternatives into "
    "'differential_diagnoses'. For every field you could not read confidently, list its name "
    "in 'uncertain_fields'. For medications, preserve the exact wording in "
    "'name_as_written'. Set 'normalized_name' only when the generic medicine is clearly "
    "recognizable; never guess an active ingredient from a partial or unclear brand name. "
    "Keep one medication object per prescribed medicine, and do not merge nearby dose or "
    "instruction lines into the medicine name."
)

# Hand-written to control nullability precisely and to keep strength vs dose distinct.
_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "veterinarian_name": {"type": ["string", "null"]},
        "clinic_name": {"type": ["string", "null"]},
        "clinic_address": {"type": ["string", "null"]},
        "clinic_phone": {"type": ["string", "null"]},
        "clinic_email": {"type": ["string", "null"]},
        "veterinarian_registration_id": {"type": ["string", "null"]},
        "visit_date": {"type": ["string", "null"]},
        "document_type": {"type": ["string", "null"]},
        "patient_name": {"type": ["string", "null"]},
        "patient_breed": {"type": ["string", "null"]},
        "patient_age": {"type": ["string", "null"]},
        "reason_for_visit": {"type": ["string", "null"]},
        "symptoms_reported": {"type": ["string", "null"]},
        "diagnosis": {"type": ["string", "null"]},
        "differential_diagnoses": {"type": "array", "items": {"type": "string"}},
        "examination_findings": {"type": ["string", "null"]},
        "tests_and_results": {"type": "array", "items": {"type": "string"}},
        "treatments_prescribed": {"type": ["string", "null"]},
        "follow_up_recommendations": {"type": ["string", "null"]},
        "follow_up_appointment_date": {"type": ["string", "null"]},
        "medications": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name_as_written": {"type": ["string", "null"]},
                    "normalized_name": {"type": ["string", "null"]},
                    "brand_name": {"type": ["string", "null"]},
                    "strength": {"type": ["string", "null"]},
                    "dosage_amount": {"type": ["string", "null"]},
                    "dosage_unit": {"type": ["string", "null"]},
                    "route": {"type": ["string", "null"]},
                    "frequency": {"type": ["string", "null"]},
                    "duration": {"type": ["string", "null"]},
                    "start_date": {"type": ["string", "null"]},
                    "end_date": {"type": ["string", "null"]},
                    "instructions": {"type": ["string", "null"]},
                    "warnings": {"type": ["string", "null"]},
                },
                "required": ["name_as_written"],
            },
        },
        "uncertain_fields": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["uncertain_fields"],
}


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


# Conservative OCR/spelling aliases. This is deliberately a small exact-match vocabulary:
# an uncertain drug name must remain visible as-written and un-normalized for owner review.
_MEDICATION_ALIASES = {
    "amoxycillin": "amoxicillin",
    "amoxicillin": "amoxicillin",
    "amoxicillin clavulanate": "amoxicillin-clavulanate",
    "amoxicillin clavulanic acid": "amoxicillin-clavulanate",
    "co amoxiclav": "amoxicillin-clavulanate",
    "carprofen": "carprofen",
    "meloxicam": "meloxicam",
    "metronidazole": "metronidazole",
    "doxycycline": "doxycycline",
    "fenbendazole": "fenbendazole",
    "praziquantel": "praziquantel",
    "gabapentin": "gabapentin",
    "prednisolone": "prednisolone",
    "cefpodoxime": "cefpodoxime",
    "ivermectin": "ivermectin",
}


def normalize_medication_name(name: str | None) -> str | None:
    """Return a canonical generic name only for an exact, conservative match."""
    cleaned = _clean(name)
    if cleaned is None:
        return None
    key = re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()
    return _MEDICATION_ALIASES.get(key)


def _normalize_medication_fields(data: ExtractionData) -> None:
    """Fill only safe generic names; never overwrite the OCR wording or an LLM value."""
    for medication in data.medications:
        if medication.normalized_name is None:
            medication.normalized_name = normalize_medication_name(medication.name_as_written)


async def extract_fields(
    ocr_text: str,
    *,
    dog: Dog | None = None,
    client: OllamaClient | None = None,
) -> ExtractionData:
    """Run the local LLM over OCR text and return a validated ``ExtractionData``.

    ``dog`` is supplied as background only (so the model can prefer the dog's own breed/name
    when the document is ambiguous) - it never overrides what the document states. Raises
    ``OllamaUnavailableError`` if the model cannot be reached; otherwise returns a validated
    (possibly empty) extraction.
    """
    settings = get_settings()
    ollama = client or OllamaClient(model=settings.triage_llm_model)
    prompt = _build_prompt(ocr_text, dog)

    raw = await ollama.generate(prompt, system=_SYSTEM_PROMPT, format_schema=_RESPONSE_SCHEMA)

    try:
        parsed = json.loads(raw)
        data = ExtractionData.model_validate(parsed)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("extraction.malformed_response", error=str(exc), raw=raw[:200])
        return ExtractionData()

    # Normalise whitespace-only strings to None so "empty" is never confused with a value.
    for field in (
        "veterinarian_name",
        "clinic_name",
        "clinic_address",
        "clinic_phone",
        "clinic_email",
        "veterinarian_registration_id",
        "visit_date",
        "document_type",
        "patient_name",
        "patient_breed",
        "patient_age",
        "reason_for_visit",
        "symptoms_reported",
        "diagnosis",
        "examination_findings",
        "treatments_prescribed",
        "follow_up_recommendations",
        "follow_up_appointment_date",
    ):
        setattr(data, field, _clean(getattr(data, field)))
    for med in data.medications:
        for field in (
            "name_as_written",
            "normalized_name",
            "brand_name",
            "strength",
            "dosage_amount",
            "dosage_unit",
            "route",
            "frequency",
            "duration",
            "start_date",
            "end_date",
            "instructions",
            "warnings",
        ):
            setattr(med, field, _clean(getattr(med, field)))

    _normalize_medication_fields(data)
    return deterministic_fill(ocr_text, data)


_LABEL_FIELDS = {
    "veterinarian_name": "veterinarian",
    "clinic_phone": r"(?:phone|tel)",
    "visit_date": "date",
    "patient_name": "patient",
    "diagnosis": "diagnosis",
    "follow_up_appointment_date": r"follow[- ]?up",
    "document_type": r"(?:document|record|report)\s*type",
    "patient_breed": r"(?:breed|species/breed)",
    "patient_age": r"(?:age|patient age)",
    "reason_for_visit": r"(?:reason\s+for\s+visit|presenting complaint|chief complaint|visit reason|reason)",
    "symptoms_reported": r"(?:symptoms?|clinical signs?)",
    "examination_findings": r"(?:examination findings?|exam findings?|clinical findings?|examination)",
    "treatments_prescribed": r"(?:treatment|plan|prescription|medications?)",
    "follow_up_recommendations": r"(?:follow[- ]?up instructions?|recommendations?)",
}

_MEDICATION_LABEL = re.compile(r"^\s*(?:medication|medicine|drug|prescription|rx)\s*:\s*(.+?)\s*$", re.I)

_CLINIC_KEYWORDS = ("clinic", "hospital", "vet", "centre", "center", "care", "animal")

_ADDRESS_KEYWORDS = (
    "street",
    "road",
    "ave",
    "avenue",
    "lane",
    "blvd",
    "drive",
    "rd",
    "nagar",
    "marg",
    "colony",
    "main",
    "market",
)


def _labelled_value(line: str, label_re: str) -> str | None:
    match = re.match(rf"^\s*{label_re}\s*:?\s*(.+?)\s*$", line, re.IGNORECASE)
    return _clean(match.group(1)) if match else None


def deterministic_fill(ocr_text: str, data: ExtractionData) -> ExtractionData:
    """Fill clearly-labelled fields the LLM left empty, by deterministic parsing.

    The 3B model under-extracts when handed the full schema (measured: it drops the
    veterinarian/clinic/date header even when plainly written), so labelled header fields are
    also read directly - the hybrid fallback Task 3.1 requirement 7 sanctions. This only
    fills a field that is currently ``None``/empty: it never overrides the LLM, and never
    invents a value for an unlabelled line. The review screen still shows every field.
    """
    lines = ocr_text.splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        for field, label_re in _LABEL_FIELDS.items():
            if getattr(data, field) is not None:
                continue
            value = _labelled_value(line, label_re)
            if value:
                setattr(data, field, value)

    # A clear `Medication:`/`Rx:` line is useful when the local model misses a line item.
    # Keep the entire value as-written; parsing strength or dose here would risk turning a
    # number into the wrong medication instruction.
    if not data.medications:
        for line in lines:
            match = _MEDICATION_LABEL.match(line)
            if not match:
                continue
            as_written = _clean(match.group(1))
            if as_written:
                data.medications = [
                    ExtractedMedication(
                        name_as_written=as_written,
                        normalized_name=normalize_medication_name(as_written),
                    )
                ]
                break

    # Clinic name: the first line naming the practice (usually the top line of the page).
    if data.clinic_name is None:
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if any(k in stripped.lower() for k in _CLINIC_KEYWORDS):
                data.clinic_name = stripped
                break

    # Clinic address: a line with an address keyword or a leading number.
    if data.clinic_address is None:
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if any(k in stripped.lower() for k in _ADDRESS_KEYWORDS) or re.match(
                r"^\d+\s", stripped
            ):
                data.clinic_address = stripped
                break

    return data


def _build_prompt(ocr_text: str, dog: Dog | None) -> str:
    dog_context = (
        f"This dog's own profile: name '{dog.name}'"
        + (f", breed '{dog.breed}'" if dog.breed else "")
        + ". Use it only to disambiguate; never override what the document states."
        if dog is not None
        else "(no dog profile available)"
    )
    return (
        "OCR text of a veterinary document:\n\n"
        f"{ocr_text}\n\n"
        "The dog's profile for reference (the document may or may not be about this dog):\n"
        f"{dog_context}\n\n"
        "Extract the structured fields. Leave anything not clearly present as null."
    )


def _names_match(document_value: str | None, profile_value: str | None) -> bool:
    if not document_value or not profile_value:
        return True  # nothing to compare - not a mismatch
    a = document_value.strip().lower()
    b = profile_value.strip().lower()
    return a == b or a in b or b in a


def detect_mismatches(data: ExtractionData, dog: Dog | None) -> list[str]:
    """Fields where the document disagrees with the dog's own profile (requirement 8).

    Conservative: a field only counts as a mismatch when the document clearly states a
    different value - equal (or substring) values are treated as a match, so a document
    naming "Buddy" against a profile "Buddy Bear" is not flagged. Returns a list of field
    names to surface on the review screen.
    """
    if dog is None:
        return []
    mismatches: list[str] = []
    if not _names_match(data.patient_name, dog.name):
        mismatches.append("patient_name")
    if not _names_match(data.patient_breed, dog.breed):
        mismatches.append("patient_breed")
    return mismatches


__all__ = [
    "detect_mismatches",
    "deterministic_fill",
    "extract_fields",
    "normalize_medication_name",
]
