"""Part 14 integration contract.

The individual APIs remain independently useful; this endpoint gives the frontend,
demo scripts, and contract tests one stable description of the supported journey.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/integration", tags=["integration"])

FLOW = [
    {"step": "capture", "method": "POST", "path": "/registry/sightings", "next": "matching"},
    {"step": "matching", "method": "POST", "path": "/registry/match", "next": "confirmation"},
    {"step": "confirmation", "method": "POST", "path": "/registry/photos/{photo_id}/decision", "next": "profile"},
    {"step": "profile", "method": "GET", "path": "/registry/dogs/{dog_id}", "next": "care_summary"},
    {"step": "care_summary", "method": "GET", "path": "/registry/dogs/{dog_id}/care-summary", "next": "care"},
    {"step": "care", "method": "POST", "path": "/registry/dogs/{dog_id}/health-observations", "next": "chat"},
    {"step": "chat", "method": "POST", "path": "/triage/sessions", "next": "escalation"},
    {"step": "escalation", "method": "POST", "path": "/vet/clinics", "next": "complete"},
]


@router.get("/contract")
def integration_contract() -> dict:
    """Return the supported capture-to-care flow and its honest failure behavior."""
    return {
        "version": 1,
        "name": "furever-capture-to-care",
        "flow": FLOW,
        "guarantees": [
            "uncertain matches remain pending human confirmation",
            "health observations are observations, not diagnoses",
            "precise vulnerable-dog locations are never public",
            "a failed optional service leaves the record intact and returns an actionable error",
        ],
        "migration": {
            "command": "backend/.venv/Scripts/python.exe backend/scripts/migrate_legacy_registry.py",
            "default_mode": "dry_run",
            "apply_flag": "--apply",
            "preserves_legacy_history": True,
        },
    }

