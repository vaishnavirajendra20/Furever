# Project State — Furever Street-Dog Registry

This file is the Git-tracked progress ledger. Update it in the same commit as each completed
part so the current position and completed work travel with the repository to every device.

## Current position

- **Active plan:** `PROJECT_PLAN.md` (3 phases, 18 parts)
- **Current part:** Part 2 — Shared registry data model and migrations
- **Status:** Ready to start
- **Last completed part:** Part 1 — Product contract and architecture reset
- **Next action:** inspect current SQLAlchemy models and Alembic migrations, then design the shared registry dog and separate contributor identity schema.
- **Last updated:** 2026-10-29

## Part completion ledger

| Part | Name | Status | Commit | Notes |
|---:|---|---|---|---|
| 1 | Product contract and architecture reset | Complete | pending | Contract and architecture/API review recorded in `PRODUCT_CONTRACT.md`; protected safety suite: 126 passed, 531 deselected. |
| 2 | Shared registry data model and migrations | Ready | — | |
| 3 | Street-dog photo ingestion and sighting workflow | Not started | — | |
| 4 | Dog re-identification MVP | Not started | — | |
| 5 | Human confirmation and identity confidence | Not started | — | |
| 6 | Registry profile, sightings, and shared history UI | Not started | — | |
| 7 | Visible-health taxonomy and evidence contract | Not started | — | |
| 8 | Skin and visible-sign dataset pipeline | Not started | — | |
| 9 | Visual health screening models | Not started | — | |
| 10 | Health observations in the dog care passport | Not started | — | |
| 11 | Safe AI health chatbot | Not started | — | |
| 12 | Vet, rescue, and emergency escalation | Not started | — | |
| 13 | Multi-user permissions, privacy, and moderation | Not started | — | |
| 14 | Full end-to-end integration and data migration | Not started | — | |
| 15 | Performance, offline resilience, and deployment | Not started | — | |
| 16 | Evaluation, field pilot, and safety sign-off | Not started | — | |
| 17 | Accessibility, UX polish, and competition presentation | Not started | — | |
| 18 | Final release and competition package | Not started | — | |

## Durable decisions and constraints

- The product is a shared street-dog registry and care passport.
- Dog identity is separate from contributor accounts.
- Identity matches remain reviewable; uncertain matches can be rejected or marked new.
- AI health output describes observations and possible concerns, never a confirmed diagnosis.
- The assistant must not prescribe medication or provide dosage instructions.
- The LLM receives validated structured observations, never raw images, image bytes, paths,
  or base64.
- Every part's implementation, verification result, decision, and commit must be recorded
  here before moving the current position forward.

## Part 1 working record

- **Baseline reviewed:** current `dogs` model combines dog profile fields and login credentials; visits, medications, and assessments are dog-scoped. CV, triage, OCR, and vet lookup already exist.
- **Deliverable drafted:** `PRODUCT_CONTRACT.md` includes brief, glossary, feature disposition, role boundaries, data provenance, initial threat model, system diagram, and photo-to-profile acceptance scenario.
- **Verification:** API/architecture review completed against `backend/app/main.py`, `backend/app/dogs/models.py`, `backend/app/api/dogs.py`, `backend/app/assessments/models.py`, `backend/app/visits/models.py`, and `backend/app/medications/models.py`. Routes and current dog-scoped ownership support the documented migration direction. `git diff --check` passed. Protected tests: `HF_HUB_OFFLINE=1 .venv\\Scripts\\python.exe -m pytest -m protected --ignore tests/test_triage_ollama_live.py --ignore tests/test_vet_live.py` — **126 passed, 531 deselected**.
- **Completion:** Part 1 acceptance contract, domain glossary, feature disposition, role boundaries, data ownership/provenance, initial threat model, architecture diagram, and vertical-slice acceptance flow are recorded in `PRODUCT_CONTRACT.md`.
- **Last updated:** 2026-10-29

## Update procedure for every device

Before starting work, check `git status` and read this file. After finishing a part, update
the status, commit hash, notes, current part, next action, and date; commit those updates
with the part's code. Push the commit to the shared remote when the user wants it available
on other devices. On another device, pull the latest branch before resuming. Do not rely on
chat history or local-only memory for project progress.
