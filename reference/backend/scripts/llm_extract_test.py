"""Task 3.1 — evaluate whether the existing local LLM can convert OCR text into a
structured medical record.

Feeds the OCR output from `ocr_test.py` to the already-pulled local model
`qwen2.5:3b-instruct-q4_K_M` (the project's triage model) with a JSON schema constraining
the response, mirroring exactly what `app.llm.client.OllamaClient.generate(...,
format_schema=...)` does. This is a feasibility check for Task 3.1 requirement 6 — the full
review/correction workflow is Task 3.3, not here.

Unknown fields must come back null, not invented (the master prompt's Rule 5).
"""
from __future__ import annotations

import json
import urllib.request

OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5:3b-instruct-q4_K_M"

# The OCR text recovered from the synthetic printed prescription.
OCR_TEXT = """SUNNYVALE VETERINARY CLINIC
12 Maple Street, Sunnyvale
Phone: (555) 014-8823
Veterinarian: Dr. Priya Sharma
Date: 14 October 2026
Patient: Buddy (Labrador Retriever, 4 yrs)
Diagnosis: Otitis externa (left ear)
Rx:
1. Amoxicillin-clavulanate 250 mg
   One tablet twice daily for 10 days
2. Ear cleaner (Epi-Otic) 120 ml
   Apply twice daily for 7 days
Follow-up: 24 October 2026"""

SYSTEM = (
    "You extract structured fields from the text of a veterinary prescription or visit "
    "summary, produced by OCR. Report only what is actually present in the text. For any "
    "field not clearly present, return null - never guess or invent a value. A medication's "
    "strength (concentration) is not its dose, and neither is the prescribed dose of "
    "another drug: keep them separate. Do not infer a dose from any other number on the "
    "page."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "veterinarian_name": {"type": ["string", "null"]},
        "clinic_name": {"type": ["string", "null"]},
        "clinic_address": {"type": ["string", "null"]},
        "clinic_phone": {"type": ["string", "null"]},
        "visit_date": {"type": ["string", "null"]},
        "patient_name": {"type": ["string", "null"]},
        "diagnosis": {"type": ["string", "null"]},
        "follow_up_date": {"type": ["string", "null"]},
        "medications": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name_as_written": {"type": "string"},
                    "strength": {"type": ["string", "null"]},
                    "dose": {"type": ["string", "null"]},
                    "frequency": {"type": ["string", "null"]},
                    "duration": {"type": ["string", "null"]},
                },
                "required": ["name_as_written", "strength", "dose", "frequency", "duration"],
            },
        },
        "uncertain_fields": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "veterinarian_name",
        "clinic_name",
        "clinic_address",
        "clinic_phone",
        "visit_date",
        "patient_name",
        "diagnosis",
        "follow_up_date",
        "medications",
        "uncertain_fields",
    ],
}


def main() -> None:
    payload = {
        "model": MODEL,
        "prompt": f"OCR text of a veterinary document:\n\n{OCR_TEXT}\n\nExtract the fields.",
        "system": SYSTEM,
        "format": SCHEMA,
        "stream": False,
        "options": {"temperature": 0.1, "seed": 42},
    }
    req = urllib.request.Request(
        OLLAMA, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        body = json.loads(resp.read().decode())

    raw = body.get("response", "")
    print("=== RAW MODEL RESPONSE ===")
    print(raw)
    print("\n=== PARSED ===")
    try:
        parsed = json.loads(raw)
        print(json.dumps(parsed, indent=2, ensure_ascii=False))
    except json.JSONDecodeError as exc:
        print(f"NOT VALID JSON: {exc}")


if __name__ == "__main__":
    main()
