# Project State — Furever Street-Dog Registry

This file is the Git-tracked progress ledger. Update it in the same commit as each completed
part so the current position and completed work travel with the repository to every device.

## Current position

- **Active plan:** `PROJECT_PLAN.md` (3 phases, 18 parts)
- **Current part:** Part 6 — Registry profile, sightings, and shared history UI
- **Status:** Part 6 implementation in progress; registry profile and capture UI are built, with live browser verification still pending.
- **Last completed part:** Part 5 — Human confirmation and identity confidence
- **Next action:** run the Part 6 browser/accessibility and cross-dog leakage checks, then record Phase 1 completion if all acceptance criteria pass; commit only when explicitly requested by the user.
- **Last updated:** 2026-10-29

## Part completion ledger

| Part | Name | Status | Commit | Notes |
|---:|---|---|---|---|
| 1 | Product contract and architecture reset | Complete | 9398a40 | Contract and architecture/API review recorded in `PRODUCT_CONTRACT.md`; protected safety suite: 126 passed, 531 deselected. |
| 2 | Shared registry data model and migrations | Complete | Uncommitted — awaiting explicit user approval | Registry entities, provenance, privacy precision, legacy-dog bridge, repository contracts, Alembic head merge, and integrity tests completed. Migration up/down and protected tests pass. |
| 3 | Street-dog photo ingestion and sighting workflow | Complete | Uncommitted — awaiting explicit user approval | Anonymous intake, privacy-safe image handling, pending sightings, and mobile capture are implemented; broader browser verification remains a later verification task. |
| 4 | Dog re-identification MVP | Complete | Uncommitted — awaiting explicit user approval | Deterministic descriptors, persisted embeddings, ranked candidates, top-k matching, and explicit new/uncertain abstention are implemented. |
| 5 | Human confirmation and identity confidence | Complete | Uncommitted — awaiting explicit user approval | Human decisions, comparison data, visible-mark notes, conflict holding, reversible merge/split redirects, reviewer roles, confidence language, and append-only hash-linked audit events are implemented and verified. |
| 6 | Registry profile, sightings, and shared history UI | In progress | Uncommitted — awaiting explicit user approval | Search and public profile vertical slice is implemented; browser smoke, accessibility, and cross-dog leakage verification remain. |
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

## Part 3 working record

- **Deliverables:** Added anonymous/contributor-ready `POST /registry/sightings` intake, new/existing dog workflow, pending sighting state, registry photo persistence, canonical duplicate detection, metadata-free PNG storage, approximate location consent/rounding, and `/report` mobile capture screen.
- **Safety and privacy:** Existing dogs are resolved by server-side registry code; raw GPS is rejected without explicit consent and stored only at two-decimal precision; original upload bytes and EXIF are not retained; duplicate canonical photos are rejected.
- **Verification:** Python syntax compilation passed. `git diff --check` passed. Full pytest/TypeScript checks could not run because this checkout has no `backend/.venv` and the host reports no installed Python runtime.

## Part 4 working record

- **Deliverables:** Added a fixed, reproducible visual descriptor, persisted photo embeddings with an Alembic migration, per-dog best-reference ranking, `/registry/match`, top-k candidate output, and explicit `new_or_uncertain` abstention.
- **Safety:** Matching is advisory only, never silently attaches a sighting, and breed metadata is not used as identity evidence. Multiple reference photos are reduced to the best score per registry dog.
- **Verification:** Added deterministic descriptor/similarity tests and ran `git diff --check`. Full tests and benchmark remain pending because this host has no installed Python runtime.

## Part 2 working record

- **Deliverables:** Added independent `contributors`, `registry_dogs`, aliases, approximate-location sightings, reference photos, care events, provenance/verification fields, and a one-to-one `registry_dog_legacy_links` bridge for existing private-dog records.
- **Safety and integrity:** Registry writes resolve an internal server-side UUID through `app.registry.repository`; unknown identities are rejected. Public codes are unique, legacy links are one-to-one, location precision is constrained by the schema contract, and records retain source/verification timestamps.
- **Migration:** Added registry revision `d1f4a8c2e6b0` and merge revision `f2b6d0a4c8e1` so the existing mood branch and registry branch converge at one Alembic head.
- **Verification:** `tests/test_registry_models.py` — **6 passed**; protected suite — **126 passed, 537 deselected**; registry-focused Ruff checks passed; `git diff --check` passed; fresh `alembic upgrade head` and `alembic downgrade e5a7c3d9f1b4` passed. Temporary migration database was removed.
- **Completion:** Part 2 acceptance criteria are met. Changes remain uncommitted because the user explicitly asked not to commit without approval.
- **Last updated:** 2026-10-29

## Part 5 working record

- **Deliverables:** Added side-by-side candidate comparison data with reference photo, aliases, distinguishing marks, score, and plain-language confidence; added explicit confirm/reject/new-dog/conflict decisions; and added contributor, volunteer, veterinarian, and administrator reviewer-role contracts.
- **Safety and correction workflow:** Automatic matches remain advisory. Confirmation is required before reassignment; a rejection never deletes evidence. Conflicting confirmations are recorded as `flag_conflict` and do not overwrite the earlier confirmed identity.
- **Merge/split workflow:** Dog merges use a reversible, audited redirect instead of destructive record movement. A split reverses the redirect and records a second audit event.
- **Audit trail:** Every decision, conflict, merge, and split creates an append-only event with a hash chained to the prior event, reviewer role, reason, source/target identity, and timestamp.
- **Migration:** Added revision `e8f1b2c3d4a5` with SQLite-safe batch alteration for merge redirects, decision records, and audit records.
- **Verification:** Registry/re-identification tests — **11 passed**; protected safety suite — **126 passed, 542 deselected**; targeted Ruff checks — **all passed**; `git diff --check` — passed; fresh migration `upgrade head` and `downgrade c7e4a1b2d3f0` — passed; temporary migration database removed.
- **Completion:** Part 5 acceptance criteria are met. Changes remain uncommitted because the user explicitly asked not to commit without approval.
- **Last updated:** 2026-10-29

## Part 6 working record

- **Deliverables in progress:** Added public registry search by code/name/alias, a care-passport profile endpoint, responsive profile/search screens, a community-registry navigation entry, and a direct “add sighting” path.
- **Repair recorded:** Corrected capture and match submissions to use the Vite `/api` proxy, added saving/error/success states, exposed the generated registry code, and replaced the hard-coded white capture card with theme-aware accessible contrast and clearer mobile form controls.
- **Matching correction:** Replaced permissive raw-vector cosine scoring with bounded RGB/edge distance scoring, raised the public-match threshold to `0.92`, and stopped returning below-threshold candidates as apparent matches. Added a regression test for dramatically different images.
- **Provenance presentation:** The profile separates veterinary history, community sightings/care events, AI observations, and medication records, showing source and verification status rather than presenting reports as confirmed facts.
- **Verification so far:** Frontend production build passed (`tsc -b` and Vite build); registry/matching backend tests — **12 passed**; targeted Ruff checks, endpoint-path review, and `git diff --check` passed.
- **Remaining acceptance work:** Run browser smoke with two contributors, verify no cross-dog data leakage, and perform accessibility/responsive review before marking Part 6 and Phase 1 complete.
- **Last updated:** 2026-10-29

## Update procedure for every device

Before starting work, check `git status` and read this file. After finishing a part, update
the status, commit field, notes, current part, next action, and date. Commit only after the
user explicitly approves it, and push the commit to the shared remote when the user wants it
available on other devices. On another device, pull the latest branch before resuming. Do
not rely on chat history or local-only memory for project progress.
