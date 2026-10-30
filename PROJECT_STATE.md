# Project State — Furever Street-Dog Registry

This file is the Git-tracked progress ledger. Update it in the same commit as each completed
part so the current position and completed work travel with the repository to every device.

## Current position

- **Active plan:** `PROJECT_PLAN.md` (3 phases, 18 parts)
- **Current part:** Part 9 — Visual health screening models
- **Status:** Phase 1 complete; Parts 7–8 are implemented locally, and Part 9 now has a conservative abstaining screening stage.
- **Last completed part:** Part 6 — Registry profile, sightings, and shared history UI
- **Next action:** run the Part 7–9 verification in the backend environment and measure a trained baseline only after approved Part 8 data is available; commit only when explicitly requested by the user.
- **Last updated:** 2026-10-30

## Part completion ledger

| Part | Name | Status | Commit | Notes |
|---:|---|---|---|---|
| 1 | Product contract and architecture reset | Complete | 9398a40 | Contract and architecture/API review recorded in `PRODUCT_CONTRACT.md`; protected safety suite: 126 passed, 531 deselected. |
| 2 | Shared registry data model and migrations | Complete | Uncommitted — awaiting explicit user approval | Registry entities, provenance, privacy precision, legacy-dog bridge, repository contracts, Alembic head merge, and integrity tests completed. Migration up/down and protected tests pass. |
| 3 | Street-dog photo ingestion and sighting workflow | Complete | Uncommitted — awaiting explicit user approval | Anonymous intake, privacy-safe image handling, pending sightings, and mobile capture are implemented; broader browser verification remains a later verification task. |
| 4 | Dog re-identification MVP | Complete | Uncommitted — awaiting explicit user approval | Rebuilt after testing exposed false matches: RT-DETR dog validation/cropping, ConvNeXt dog-crop descriptors with flip augmentation, threshold/margin abstention, and incompatible-old-vector rejection are implemented. |
| 5 | Human confirmation and identity confidence | Complete | Uncommitted — awaiting explicit user approval | Human decisions, comparison data, visible-mark notes, conflict holding, reversible merge/split redirects, reviewer roles, confidence language, and append-only hash-linked audit events are implemented and verified. |
| 6 | Registry profile, sightings, and shared history UI | Complete | Uncommitted — awaiting explicit user approval | Search, public care passport, reference-photo gallery, repeat-photo sightings, duplicate-passport prevention, responsive UI, and browser smoke/accessibility/cross-dog verification completed. |
| 7 | Visible-health taxonomy and evidence contract | In progress | — | Observation-only health taxonomy, Evidence Packet extension, annotation guide, confidence/quality rules, and prohibited-output contract added; generated schema and tests await the backend environment. |
| 8 | Skin and visible-sign dataset pipeline | In progress | — | Dataset card, JSONL manifest validation, provenance/licensing checks, healthy-negative rules, deterministic subject-group splits, and summary tooling added; real image collection and baseline measurement await approved data. |
| 9 | Visual health screening models | In progress | — | Added a quality-gated, observation-only screening stage with explicit abstention and predictor boundary; no trained-model performance is claimed until the frozen Part 8 test split exists. |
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

## Phase 1 completion record

- **Phase:** Shared Street-Dog Registry Foundation (Parts 1–6)
- **Completion:** Complete on 2026-10-30 after the user verified registration, same-dog lookup, repeat-angle lookup, non-dog rejection, repeat-photo sighting, passport history, duplicate-passport prevention, responsive behavior, and cross-dog isolation in the browser.
- **Automated verification:** Registry/matching tests — **13 passed**; protected suite — **126 passed, 544 deselected**; frontend production build, Ruff, Python compilation, and `git diff --check` passed.
- **Commit state:** All Phase 1 changes remain uncommitted because the user explicitly instructed not to commit without approval.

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

- **Deliverables:** Added public registry search by code/name/alias, a care-passport profile endpoint with reference-photo gallery, responsive profile/search screens, a community-registry navigation entry, and a direct “add sighting” path.
- **Repair recorded:** Corrected capture and match submissions to use the Vite `/api` proxy, added saving/error/success states, exposed the generated registry code, and replaced the hard-coded white capture card with theme-aware accessible contrast and clearer mobile form controls.
- **Matching correction:** Replaced the unsafe raw RGB/edge descriptor with RT-DETR subject validation plus a local ConvNeXt dog-crop descriptor, horizontal-flip augmentation, a `0.72` retrieval threshold, a `0.06` candidate margin, and explicit `not_a_dog`, `multiple_dogs`, `needs_confirmation`, and `new_or_uncertain` outcomes. Old 1024-value descriptors cannot match the new 768-value vectors.
- **Provenance presentation:** The profile separates veterinary history, community sightings/care events, AI observations, and medication records, showing source and verification status rather than presenting reports as confirmed facts.
- **Repeat-photo behavior:** Exact registry photos are allowed to be uploaded again for follow-up checks or an existing-dog sighting. A new-dog submission is searched against the registry first so it does not silently create a duplicate passport.
- **Verification so far:** Neural descriptor checks on the previous three test uploads separated unrelated dogs (`0.028`) and rejected the person as `not_a_dog`; same-dog brightness variation scored `0.993`; registry/matching tests — **13 passed**; protected suite — **126 passed, 544 deselected**; frontend production build passed; targeted Ruff and `git diff --check` passed.
- **Test-data cleanup:** Removed the exact test passport `FD-83CC8935`, its three registry rows/sightings, and the temporary smoke database. One old PNG remains locked by another local process and still needs removal once that handle is released; it is no longer referenced by the database or registry.
- **Completion:** Part 6 and Phase 1 acceptance criteria are complete based on the user's browser verification. Work remains uncommitted pending explicit approval.
- **Last updated:** 2026-10-30

## Update procedure for every device

Before starting work, check `git status` and read this file. After finishing a part, update
the status, commit field, notes, current part, next action, and date. Commit only after the
user explicitly approves it, and push the commit to the shared remote when the user wants it
available on other devices. On another device, pull the latest branch before resuming. Do
not rely on chat history or local-only memory for project progress.
