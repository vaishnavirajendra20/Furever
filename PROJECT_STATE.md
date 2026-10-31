# Project State — Furever Street-Dog Registry

This file is the Git-tracked progress ledger. Update it in the same commit as each completed
part so the current position and completed work travel with the repository to every device.

## Current position

- **Active plan:** `PROJECT_PLAN.md` (3 phases, 18 parts)
- **Current part:** Part 18 — Final release and competition package
- **Status:** Parts 13–18 release artifacts are implemented; final target-machine verification and reviewer sign-off remain pending. Part 9 remains conservatively abstaining until an approved labelled health dataset and measured checkpoint exist.
- **Last completed part:** Part 17 — Accessibility, UX polish, and competition presentation
- **Next action:** run the Part 18 release checklist on the target machine; commit only when explicitly requested by the user.
- **Last updated:** 2026-10-31

## Part completion ledger

| Part | Name | Status | Commit | Notes |
|---:|---|---|---|---|
| 1 | Product contract and architecture reset | Complete | 9398a40 | Contract and architecture/API review recorded in `PRODUCT_CONTRACT.md`; protected safety suite: 126 passed, 531 deselected. |
| 2 | Shared registry data model and migrations | Complete | Uncommitted — awaiting explicit user approval | Registry entities, provenance, privacy precision, legacy-dog bridge, repository contracts, Alembic head merge, and integrity tests completed. Migration up/down and protected tests pass. |
| 3 | Street-dog photo ingestion and sighting workflow | Complete | Uncommitted — awaiting explicit user approval | Anonymous intake, privacy-safe image handling, pending sightings, and mobile capture are implemented; broader browser verification remains a later verification task. |
| 4 | Dog re-identification MVP | Complete | Uncommitted — awaiting explicit user approval | Rebuilt after testing exposed false matches: RT-DETR dog validation/cropping, ConvNeXt dog-crop descriptors with flip augmentation, threshold/margin abstention, and incompatible-old-vector rejection are implemented. |
| 5 | Human confirmation and identity confidence | Complete | Uncommitted — awaiting explicit user approval | Human decisions, comparison data, visible-mark notes, conflict holding, reversible merge/split redirects, reviewer roles, confidence language, and append-only hash-linked audit events are implemented and verified. |
| 6 | Registry profile, sightings, and shared history UI | Complete | Uncommitted — awaiting explicit user approval | Search, public care passport, reference-photo gallery, repeat-photo sightings, duplicate-passport prevention, responsive UI, and browser smoke/accessibility/cross-dog verification completed. |
| 7 | Visible-health taxonomy and evidence contract | Complete | `5a4952c` | Observation-only health taxonomy, Evidence Packet extension, annotation guide, confidence/quality rules, and prohibited-output contract are implemented and tested. |
| 8 | Skin and visible-sign dataset pipeline | Complete | `e530573` | Dataset card, JSONL manifest validation, duplicate/provenance/licensing checks, healthy-negative rules, deterministic subject-group splits, and summary tooling are implemented and tested. No image dataset was present in this checkout, so no fabricated baseline or performance claim was made. |
| 9 | Visual health screening models | Complete | `2c2ac5f` | Quality-gated, observation-only screening stage with explicit abstention, strict predictor boundary, non-diagnostic language guard, and safe default predictor are implemented and tested. A trained-model metric remains intentionally deferred until an approved frozen Part 8 test split exists. |
| 10 | Health observations in the dog care passport | Complete | Uncommitted — awaiting explicit user approval | Added traceable registry health observations, append-only review history, confirmation/dispute/escalation actions, verified-veterinarian gating, authenticated contributor review, screening-batch handoff, profile API output, and passport UI. |
| 11 | Safe AI health chatbot | Complete | Uncommitted — awaiting explicit user approval | Existing deterministic triage and safe fallback are now connected to structured street-dog passport observations; public passport chat route, authenticated context, prompt-injection boundary, no-image guard, and non-prescriptive output filtering are implemented. |
| 12 | Vet, rescue, and emergency escalation | Complete | Part 12 implementation commit | Deterministic escalation policy, privacy-safe care summary, vet/rescue actions, and human-review safety boundary are implemented and verified. |
| 13 | Multi-user permissions, privacy, and moderation | Complete | Uncommitted — awaiting explicit user approval | Durable abuse-report queue, administrator-only moderation service, chained governance audit events, privacy-safe export/location rules, retention policy, rate limiting, threat-model update, and focused tests are complete. |
| 14 | Full end-to-end integration and data migration | Complete | Uncommitted — awaiting explicit user approval | Stable eight-step capture-to-care contract, care-summary handoff, read-only legacy bridge planner with explicit apply flag, migration documentation, clean-install migration rehearsal, and contract tests are complete. |
| 15 | Performance, offline resilience, and deployment | Complete | Uncommitted — awaiting explicit user approval | Bounded request metrics, retry/offline UX, browser photo compression, backup/restore tooling, performance budget, clean deployment rehearsal, and operations documentation are complete. Hardware-dependent photo-match/chat latency remains an explicitly unclaimed measurement. |
| 16 | Evaluation, field pilot, and safety sign-off | Complete | Uncommitted — awaiting explicit user approval | Evaluation protocol, anonymized manifest schema, scorecard runner, error taxonomy, red-team replay, safety checklist, known limitations, and remediation list are complete. External photographer/vet-rescue replay remains required before real-world claims. |
| 17 | Accessibility, UX polish, and competition presentation | Complete | Uncommitted — awaiting explicit user approval | Four-step registry journey, keyboard skip navigation, accessible labels/live states, mobile-first capture polish, demo script, judge FAQ, safety one-pager, architecture diagram, synthetic demo profiles, accessibility checklist, and visual capture plan are complete. |
| 18 | Final release and competition package | Implementation complete; verification pending | — | Added release checklist, final demo script, submission description, technical appendix, and refreshed README. Target-machine regression, clean-install rehearsal, accessibility/mobile pass, and reviewer sign-off remain open. |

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

## Parts 7–9 completion record

- **Part 7:** Added the visible-health vocabulary and structured observation contract. Health
  output is limited to visible signs, confidence, image sufficiency, extent, neutral evidence,
  possible non-diagnostic explanations, and triage urgency. Diagnosis, prescription, dosage,
  certainty, and treatment language is rejected at the schema boundary.
- **Part 8:** Added the metadata-only JSONL dataset validator, provenance and licensing checks,
  healthy-negative rules, malformed-annotation checks, duplicate image/content checks, grouped
  deterministic train/validation/test splitting, and summary tooling. The repository contains
  no approved health-image dataset, so collection and trained-baseline measurement remain a
  future data task rather than an invented result.
- **Part 9:** Integrated a quality-gated health-screening stage into the analysis pipeline. The
  default predictor abstains; supplied predictors must return validated HealthObservation items,
  cannot emit findings from degraded images, and cannot bypass the observation-only contract.
- **Verification:** Focused Parts 7–9 suite — **25 passed**; protected safety suite — **126
  passed, 558 deselected**; targeted Ruff checks — **all passed**; `git diff --check` — passed.
- **Commit state:** No new commit was created in this turn, as requested by the user.

## Part 10 completion record

- **Deliverables started:** Added migration `f1a2b3c4d5e6`, `registry_health_observations`, and
  append-only `registry_health_observation_reviews`. Each observation stores the structured
  visible sign, quality, neutral evidence, urgency, source photo, source sighting, model
  version, verification status, issue status, and escalation state.
- **Safety and correction workflow:** Repository writes reject cross-dog photo/sighting
  references. Users can confirm or dispute an observation; volunteers can review it; vet
  verification requires a veterinarian row whose identity is already marked verified; every
  action is preserved as a review row. The UI labels these as image observations, not diagnoses,
  and exposes the source photo plus vet-contact escalation.
- **API/UI:** The registry passport now returns `health_observations`; single-observation and
  screening-batch handoff endpoints are present; review mutations require the existing signed
  bearer identity and are forced to use the authenticated contributor ID. The passport displays
  evidence, provenance, status, and correction/escalation actions. The existing legacy AI triage
  history remains separate.
- **Verification:** Part 10 focused backend tests — **3 passed**; combined Parts 7–10 focused
  suite — **37 passed**; migration upgrade to head and downgrade to `e8f1b2c3d4a5` passed;
  protected safety suite — **126 passed, 561 deselected**; targeted Ruff, frontend production
  build, and `git diff --check` passed.
- **Completion:** Part 10 acceptance criteria are met. The Part 9 default predictor may still
  return an empty batch until an approved health checkpoint exists; the Part 10 persistence and
  review boundary safely handles that abstention without creating a false record.
- **Commit state:** No commit was created in this turn, as requested by the user.

## Part 11 completion record

- **Deliverables:** Connected the safe triage conversation to the shared registry through an
  optional `registry_dog_id` context. The chat receives only validated structured observations
  such as visible sign, confidence, image quality, location, urgency, and verification status;
  it never receives the source photo, URL, path, or image bytes.
- **User experience:** Added a public `/registry/dogs/{dog_id}/chat` route and an “Ask the care
  assistant” action on each passport. The existing deterministic question flow remains the
  fallback and asks follow-up questions before producing a result.
- **Safety:** Deterministic red-flag urgency remains authoritative. Possible explanations are
  grounded in the curated knowledge base, uncertainty is schema-fixed as `possible`, the output
  filter blocks definitive diagnoses, medication-plus-dosage text, and unsafe delay advice, and
  the LLM system prompt treats dog/registry fields as untrusted data rather than instructions.
  Ollama failure continues to fall back to safe deterministic explanations.
- **Verification:** Registry-context renderer test — **1 passed**; synchronous triage/LLM safety
  tests — **125 passed**; protected suite — **126 passed, 563 deselected**; backend compilation,
  targeted Ruff, frontend production build, and `git diff --check` passed.
- **Environment note:** The broader async triage test files could not be rerun on this Windows
  host because the pytest process hung while creating the asyncio socketpair before entering a
  test body. Existing protected and synchronous safety coverage passed; no live Ollama test was
  used.
- **Completion:** Part 11 acceptance criteria are met. No commit was created in this turn, as
  requested by the user.

## Part 12 completion record

- **Escalation policy:** Added a deterministic policy for urgent, soon, routine, and
  not-assessed visible observations. Serious observations prominently recommend prompt vet
  contact and local rescue/welfare support when approaching the dog may be unsafe; routine
  observations do not create unnecessary emergency language.
- **Care summary:** Added a public registry care-summary endpoint and passport panel with a
  copyable summary. It includes the dog code, observation status, approximate last reported
  area, and next action, while excluding source-photo URLs, raw coordinates, and treatment
  instructions. Unknown or resolved observations fail safe to human review.
- **Existing vet flow:** Reused the existing consent-gated vet locator, rounded coordinates,
  clinic phone/directions actions, and map-service fallback. The profile action links into
  the safe assistant/vet-finding flow; no location is requested automatically.
- **Verification:** Part 12 escalation and health-observation tests — **6 passed**; protected
  safety suite — **126 passed, 566 deselected**; targeted Ruff, frontend production build,
  and `git diff --check` passed. The existing `test_vet_api.py` group was not counted as
  passed because its Windows TestClient/lifespan process hung after starting; the new Part 12
  tests and the protected suite completed successfully without that live-client hang.
- **Completion:** Part 12 acceptance criteria are met. The implementation commit and this
  ledger update are being committed and pushed at the user's explicit request.

## Parts 13–15 completion record — 2026-10-31

- **Part 13:** Added durable `registry_abuse_reports` and `registry_audit_events` tables,
  public rate-limited report intake, administrator-only moderation service methods, chained
  audit digests, privacy-safe exports, vulnerable-location rounding, retention rules, and
  the governance threat-model document. Reports cannot rewrite verified medical history.
- **Part 14:** Corrected and expanded the integrated journey to eight real API steps,
  including the privacy-safe care summary. Added a dry-run-first legacy-dog bridge script
  with an explicit `--apply` switch; it preserves legacy rows and medical history. Added
  end-to-end scenario documentation and contract coverage.
- **Part 15:** Added one-retry handling for safe GET requests, an offline banner, browser-side
  image compression for registry capture/matching, SQLite backup/restore using the SQLite
  backup API, clean-install deployment rehearsal, request metrics, benchmark tooling, and
  an explicit performance budget. The local host prevented a live cross-process HTTP probe,
  so no hardware-dependent photo-match or chatbot latency claim is made.
- **Verification:** Focused Parts 13–15 suite — **8 passed**; protected safety suite —
  **126 passed, 574 deselected**; clean Alembic upgrade through governance revision
  `a6b7c8d9e0f1`; clean-install deployment rehearsal passed; frontend production build,
  targeted Ruff, frontend lint (pre-existing warnings only), and `git diff --check` passed.
- **Completion:** Parts 13–15 are complete in the working tree. No commit or push was made,
  consistent with the user's instruction to require explicit approval before committing.

## Part 16 completion record — 2026-10-31

- **Evaluation kit:** Added the anonymized JSONL pilot schema and scoring tool for same-dog
  retrieval, false merges, non-dog rejection, health-sign agreement/abstention, urgency
  agreement, and record correctness. The repository template is explicitly labelled as an
  example, not a field result.
- **Safety sign-off:** Added the red-team prompt set, error taxonomy, safety checklist,
  known-limitations document, and remediation list. Tightened the deterministic output
  filter to block definitive phrasing such as “this definitely confirms”. Existing image
  guard, non-prescriptive triage, red-flag floor, and observation-only boundaries remain
  protected.
- **Verification:** Part 16 plus Parts 13–15 focused tests — **14 passed**; protected safety
  suite — **126 passed, 580 deselected**; targeted Ruff and `git diff --check` passed. The
  sample manifest scores only synthetic/template cases and is not a competition metric.
- **Sign-off boundary:** Internal safety checks pass. An external multi-photographer replay
  and veterinary/rescue wording review are still required before claiming field accuracy or
  medical performance; no such results were fabricated.
- **Completion:** Part 16 implementation and internal sign-off artifacts are complete in the
  working tree. No commit or push was made, consistent with the user's instruction.

## Part 17 completion record — 2026-10-31

- **User experience:** Added a four-step registry journey across find, identify, register,
  and care passport screens; improved first-use copy, empty/loading/error states, focus
  management, required-field handling, upload descriptions, and mobile action layout.
- **Accessibility:** Added skip-to-main navigation, stable main focus target, semantic journey
  navigation, live regions, `aria-busy` states, visible focus styling, labelled upload help,
  and an accessibility release checklist.
- **Competition package:** Added the timed demo script, judge FAQ, one-page safety explanation,
  architecture diagram, synthetic demo-profile fixture, and screenshot/video capture plan.
  Synthetic profiles are clearly marked and contain no real personal data.
- **Verification:** Frontend production build passed; frontend lint passed with existing
  warnings in legacy components and no Part 17 errors; `git diff --check` passed. A local
  browser preview could not be opened because this Windows environment blocks cross-process
  localhost browser connections, so the manual browser/mobile checklist remains for the
  target machine.
- **Completion:** Part 17 implementation and presentation artifacts are complete in the
  working tree. No commit or push was made, consistent with the user's instruction.

## Part 18 working record — 2026-10-31

- **Release artifacts:** Added `docs/part18_release_checklist.md`,
  `docs/part18_final_demo_script.md`, `docs/part18_submission_description.md`, and
  `docs/part18_technical_appendix.md`.
- **Documentation repair:** Updated `README.md` so the product description, status, and
  plan references match the shared street-dog registry implemented in Parts 1–17.
- **Verification boundary:** The checklist explicitly keeps target-machine regression,
  clean-install rehearsal, accessibility/mobile review, license review, and external
  photographer/vet-rescue review open until they are actually run. No unsupported release,
  field-accuracy, or medical-performance claim was added.
- **Completion:** Part 18 implementation artifacts are complete in the working tree; final
  release verification and reviewer sign-off are pending. No commit was created.

## Cleanup audit — 2026-10-30

- Audited all `frontend/src/pages` routes and imports; every page is currently used, so no
  functional page was removed.
- Removed the stale `AI_PROJECT_TECHNICAL_REFERENCE.txt` report-agent reference and unused
  Vite starter assets (`react.svg`, `vite.svg`, `hero.png`, `favicon.svg`, and `icons.svg`).
- Verification after cleanup: frontend production build passed; `git diff --check` passed.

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
