# Furever — Shared Street-Dog Care Registry Master Plan

**Purpose:** This is the cold-start plan for continuing Furever in a new chat or on a
different computer. It is the authoritative product roadmap. `PROJECT_STATE.md` is the
authoritative progress ledger and must always be read with this file.

**Product end state:** Furever is a shared, permission-aware street-dog care registry.
Someone can photograph a street dog, find the same dog later, confirm or reject a
suggested identity, view its shared care history, record cautious visible health
observations, and use a safe assistant that escalates serious concerns to veterinary or
rescue support. The system must not diagnose, prescribe, or expose unnecessary precise
location data.

**Plan shape:** 4 phases × 6 parts = 24 parts. The original 18-part implementation plan
has been merged into this structure. The old part history is retained in
`PROJECT_STATE.md`; this 24-part numbering is the plan to follow from now on.

**Current position:** The baseline implementation from the previous 18-part plan exists
and its automated release gate passed. Parts 1–7 are complete, including source-diverse
matching evidence, conservative calibration, human confirmation, conflict handling, audited
corrections, the care passport, sightings, shared history UI, and the observation-only health
contract. The next active implementation is Part 8: health dataset, annotation, and quality
pipeline.

---

## Cold-start instructions for a new chat

Paste or adapt this at the beginning of a new chat:

> We are working on Furever in this repository. Read `PROJECT_PLAN.md` and
> `PROJECT_STATE.md` before doing anything, then inspect `git status`. We are building a
> shared street-dog care registry, not a private pet-profile app. The current active part
> is recorded in `PROJECT_STATE.md`; do not guess it from chat history.
>
> Follow the part's objective, dependencies, deliverables, acceptance criteria, and
> verification checklist. Inspect the existing implementation before editing. Preserve
> working features and unrelated user changes. State a concrete plan before making code
> changes. Run the required checks, update `PROJECT_STATE.md`, and only commit or push
> when the user explicitly authorizes it.
>
> The non-negotiable safety rules are: the LLM never receives raw images, image paths,
> image bytes, or base64; visual AI reports observations and uncertainty, not definitive
> disease; the assistant never prescribes medication or dosage; deterministic red flags
> cannot be downgraded; identity matching is advisory until confirmed; “unknown,” “new
> dog,” and “not enough evidence” are valid outcomes; every record has provenance and
> verification status; and precise location is consent-gated and minimized.

### Required workflow for every part

1. Read this part, its dependencies, and the current state ledger.
2. Inspect the repository, tests, migrations, running services, and Git status.
3. State the files/components expected to change and identify risks.
4. Ask only questions that materially change the design; otherwise record a safe default.
5. Implement the smallest complete vertical slice without breaking existing behavior.
6. Verify acceptance criteria with focused tests and measured examples.
7. Run the relevant project checks, update the ledger and progress notes, and report any
   unresolved environmental limitation honestly.
8. Do not mark the part complete until its acceptance criteria and verification pass.
9. Do not commit or push unless the user explicitly says to do so.

### Definition of final completion

The project is complete only after Parts 1–24 are implemented, the final completion gate
passes, the end-to-end flow works from photo capture through registry lookup and care
guidance, measured limitations are documented, the competition demo is repeatable, and
the final Git tree/release state is explicitly reviewed.

---

# Phase 1 — Core Registry and Identification

**Phase outcome:** A person can capture a street-dog photo, safely reject invalid input,
find or create a shared dog identity, confirm the result, and open a useful care passport.
Reference photos are durable and cannot be removed by temporary-session cleanup.

## Part 1 — Product contract and street-dog data model

**Objective:** Keep the product vocabulary and ownership model unambiguous.

**Work:** Maintain the distinction between street-dog identity, contributor account,
sighting, reference photo, visible observation, community report, AI assessment,
veterinarian-confirmed record, rescue organization, and moderator. Preserve provenance,
timestamps, verification status, visibility, and cross-dog isolation. Document which old
private-pet features are retired, which medical records are retained as history, and which
actions require contributor, volunteer, veterinarian, rescue, or administrator roles.

**Deliverables:** `PRODUCT_CONTRACT.md`, glossary, system/data-flow diagram, ownership
rules, threat-model boundaries, API terminology, and the photo→match/register→passport
vertical-slice contract.

**Acceptance:** A registry dog can exist independently of a contributor login. A record
cannot be attached to another dog through a caller-supplied identity alone. No product
copy presents an AI observation as a diagnosis or a registry match as a fact before
confirmation.

**Verification:** Architecture/API review, schema review, protected safety tests, and
cross-dog ownership tests.

**Dependencies:** Existing codebase, `PRODUCT_CONTRACT.md`, and `PROJECT_STATE.md`.

## Part 2 — Photo ingestion, permanent media, and privacy rules

**Objective:** Make registry photos durable while keeping temporary analysis images
private, bounded, and cleanable.

**Work:** Separate persistent registry reference/evidence media from ephemeral analysis
session files. Store registry photos under a dedicated durable media root or storage
adapter. Keep safe storage keys, validate image types and size, strip EXIF/GPS from
stored copies, preserve exact-photo deduplication metadata, and prevent the analysis
sweeper from deleting registry media. Define retention, deletion, export, and orphan
cleanup rules for both classes of media.

**Deliverables:** Persistent registry-media storage service, settings/configuration,
migration or repair tooling for missing files, safe file-serving policy, retention policy,
upload cleanup rules, and documentation for local/deployed storage.

**Acceptance:** A reference photo remains available after backend restart, analysis-session
cleanup, and the configured TTL. Missing media produces a clear unavailable state rather
than a broken image. Temporary uploads still expire and user-requested deletion still
works. No raw precise GPS or original EXIF survives in the public photo.

**Verification:** Storage unit tests, restart/sweeper tests, path-traversal tests, metadata
stripping tests, orphan/missing-file tests, backup/restore test, and browser image-load
test.

**Dependencies:** Part 1, existing registry upload endpoint, `SessionStore`, settings,
and current `DogPhoto.storage_key` records.

## Part 3 — Dog detection and non-dog rejection

**Objective:** Do not let arbitrary images enter the dog-identification workflow.

**Work:** Validate that an image contains one usable dog, reject non-dog images, reject
multiple ambiguous dogs unless the user selects a subject, handle tiny/occluded/poor
quality subjects, and retain detector/quality evidence. Keep breed classification as
supporting metadata only; it must never establish identity.

**Deliverables:** Detection and subject-quality gate, explicit result codes such as
`not_a_dog`, `multiple_dogs`, `subject_too_small`, `needs_better_photo`, and a clear UI
recovery path with guidance for taking another photo.

**Acceptance:** A non-dog image is rejected or marked uncertain. A low-quality image does
not silently create a new passport. A valid single-dog image proceeds without requiring a
private account.

**Verification:** Held-out dog/non-dog tests, multiple-dog tests, poor-quality tests,
false-accept review, detector metrics, and browser error-state tests.

**Dependencies:** Parts 1–2; existing RT-DETR/segmentation and image-validation pipeline.

## Part 4 — Re-identification, multiple references, and calibration

**Objective:** Make the same-dog search useful across different photographers, angles,
lighting, and repeat uploads.

**Work:** Use detector-approved dog crops, visual descriptors/embeddings, coat/marking
features, flip augmentation, and a searchable index. Support multiple reference photos per
dog and rank one best candidate per dog. Establish threshold and margin rules, reject
incompatible old vectors, show top-k candidates, and return explicit `new_or_uncertain`
when evidence is insufficient.

**Deliverables:** Embedding/index service, descriptor versioning, candidate API, score and
confidence schema, threshold configuration, benchmark harness, and candidate UI.

**Acceptance:** The same dog can be retrieved from repeat photos while unrelated dogs do
not silently merge. A low-confidence result remains uncertain. Results are reproducible
from stored evidence and do not use breed as identity evidence.

**Verification:** Same-dog/different-dog benchmark, rank-1 and rank-5 accuracy, false
match rate, new-dog rejection rate, repeat-photo test, descriptor migration test, and
latency measurement.

**Dependencies:** Parts 2–3 and existing CV feature pipeline.

## Part 5 — Human confirmation, conflicts, and identity confidence

**Objective:** Keep identity matching advisory and correctable.

**Work:** Provide side-by-side comparison with reference photos, visible marks, aliases,
collar/ear-notch/scar prompts, confirm/reject/new-dog decisions, volunteer review,
conflict holding, reversible merge/split behavior, reviewer roles, confidence language,
and append-only audit events.

**Deliverables:** Confirmation API/UI, reviewer authorization, conflict queue, merge/split
rules, immutable audit trail, correction workflow, and user-facing confidence copy.

**Acceptance:** A user can reject a wrong suggestion. Conflicting confirmations do not
overwrite evidence. A merge is reversible or fully audited. No uncertain candidate is
presented as a confirmed identity.

**Verification:** Adversarial matching tests, authorization tests, merge/split tests,
conflict scenarios, audit-chain tests, and manual false-positive review.

**Dependencies:** Part 4 and role boundaries from Part 1.

## Part 6 — Care passport, sightings, and shared history UI

**Objective:** Make the shared-dog value visible in a short, understandable flow.

**Work:** Build public search/results, passport profile, durable reference-photo gallery,
aliases, neighborhood/approximate location, distinguishing features, sterilization and
vaccination status, sighting timeline, verified veterinary history, community reports,
AI observations, unresolved care needs, and last-seen information. Visually separate
verified, community, AI, and unverified records.

**Deliverables:** Responsive passport, search screen, sighting flow, provenance components,
empty/loading/error states, add-sighting path, and accessible mobile layout.

**Acceptance:** A second person can identify the same dog, understand what is confirmed
versus reported, add a sighting, view history, and see a usable photo rather than a broken
image.

**Verification:** Two-contributor end-to-end browser journey, photo-load test,
cross-dog-isolation test, keyboard/accessibility check, responsive review, and empty-state
test.

**Dependencies:** Parts 1–5.

### Phase 1 gate

Demonstrate three photos of one street dog from different angles/photographers, retrieve
one passport, confirm identity, show history, re-upload the same image for a follow-up,
and reject or abstain on a different dog and a non-dog image.

---

# Phase 2 — Health Intelligence and Safe Assistance

**Phase outcome:** The system can record cautious visible health observations, abstain on
weak evidence, guide users safely, and escalate serious concerns without diagnosing or
prescribing.

## Part 7 — Visible-health taxonomy and evidence schema

**Objective:** Define exactly what image-based health screening may report.

**Work:** Maintain observation-only labels for hair loss, redness, crusting, scaling,
wounds, swelling, discharge, eye/ear changes, visible parasites, body-condition concerns,
and mobility/posture observations. Separate visible observation, possible explanation,
urgency, quality, confidence, and veterinarian-confirmed diagnosis.

**Deliverables:** Health schema, label definitions, annotation guide, quality/confidence
rules, Evidence Packet extension, prohibited-output list, and safe copy examples.

**Acceptance:** No field or response can make an AI result look like a diagnosis,
prescription, dosage, or treatment plan.

**Verification:** Schema tests, terminology review, adversarial wording tests, and
protected diagnosis/prescription leakage tests.

**Dependencies:** Phase 1, existing Evidence Packet, triage, and output guard.

## Part 8 — Health dataset, annotation, and quality pipeline

**Objective:** Create a lawful, measured path for visual health screening.

**Work:** Define sources and licenses, collect/commission representative images, annotate
visible signs and regions, include healthy negatives and confusing lookalikes, record image
quality and dog context, prevent photographer/subject leakage, and freeze train/validation/
test splits before model selection.

**Deliverables:** Dataset card, annotation tooling, manifests, quality policy, privacy and
licensing policy, preprocessing scripts, split checks, and evaluation scripts.

**Acceptance:** Coverage includes coat colors, lighting, camera quality, street conditions,
and healthy examples. Every label has provenance. If the approved dataset is absent, the
system must abstain and make no invented performance claim.

**Verification:** Split-leak checks, annotator agreement, class balance, licensing review,
duplicate detection, and baseline measurement.

**Dependencies:** Part 7; no model is trusted before this part's data rules pass.

## Part 9 — Conservative skin and visible-health screening model

**Objective:** Detect possible visible signs without claiming disease.

**Work:** Add sign detection/classification, region localization where useful, quality
gating, open-set/unknown handling, calibrated thresholds, and an explicit abstention path.
Keep the predictor boundary observation-only and ensure degraded images cannot produce
confident findings.

**Deliverables:** Measured model or safe baseline, inference stage, thresholds, calibration
report, overlays/evidence, model card, and fallback predictor.

**Acceptance:** The model can say “visible sign detected,” “not enough evidence,” or
“uncertain.” It cannot claim a definitive disease or prescribe treatment.

**Verification:** Held-out sensitivity, specificity, precision, calibration, subgroup
analysis, false-positive/false-negative review, latency/VRAM measurement, and safety
language tests. Until an approved frozen dataset exists, record the metric as deferred.

**Dependencies:** Parts 7–8 and existing model-manager/GPU rules.

## Part 10 — Health observations and verification history

**Objective:** Store visual findings separately from confirmed medical history.

**Work:** Persist time-stamped, source-linked AI observations with sign, quality,
confidence, extent, evidence note, urgency, model version, issue status, review status,
and escalation state. Add user confirmation/dispute, volunteer review, veterinarian
verification, repeat-observation comparison, and audit history.

**Deliverables:** Migrations, APIs, passport timeline, evidence viewer, review states,
source-photo link, and cross-dog link validation.

**Acceptance:** An AI observation is visibly distinct from diagnosis. Users can correct or
dispute it. Only authorized professionals can mark a record veterinarian-verified. Every
finding remains traceable to a photo and sighting.

**Verification:** Provenance, access-control, correction/audit, review-state, and
cross-dog-isolation tests.

**Dependencies:** Parts 2, 6, 7, and 9.

## Part 11 — Passport-aware safe AI care assistant

**Objective:** Provide useful conversation grounded in structured passport context.

**Work:** Give the assistant only validated observations, user text, verified history, and
approved context. Add one-question-at-a-time flow, useful follow-ups, plain-language
uncertainty, red-flag handling, safe fallback without an LLM, multilingual support where
feasible, and strict output filtering. Never send raw images, URLs, paths, bytes, or
base64 to the LLM.

**Deliverables:** Conversation state machine, prompt/contracts, public passport chat UI,
fallback behavior, no-image guard, safe response filter, and assistant error states.

**Acceptance:** The assistant explains what was observed, asks useful questions, states
uncertainty, and recommends professional help where appropriate. It cannot diagnose,
prescribe, give dosage instructions, or override deterministic urgency rules.

**Verification:** Red-flag suite, prompt-injection tests, prescription/dosage tests,
hallucination tests, no-image-to-LLM tests, fallback tests, and browser conversation test.

**Dependencies:** Parts 7, 9, 10, and existing triage engine/LLM guard.

## Part 12 — Vet, rescue, and emergency escalation

**Objective:** Turn serious observations into a clear real-world action.

**Work:** Connect urgency levels to nearby vets, rescue contacts, emergency instructions,
shareable care summaries, consented contact/report actions, and a prominent contact-a-
professional-now path. Preserve privacy-safe approximate location and offline fallback.

**Deliverables:** Escalation policy, vet/rescue directory UI, location-consent path,
shareable summary, emergency copy, contact buttons, and failure handling.

**Acceptance:** Serious cases show actionable professional escalation. Routine cases do
not create unnecessary panic. No automated treatment advice appears as professional care.

**Verification:** Red-flag end-to-end tests, location/privacy tests, offline fallback,
service-failure tests, and human review of emergency wording.

### Phase 2 gate

Show a visible concern, display evidence and uncertainty, state that it is not a diagnosis,
run the assistant safely, and escalate a serious scenario to vet/rescue support. Show that
a normal, non-dog, or uncertain image abstains rather than inventing disease.

---

# Phase 3 — Reliability, Privacy, and User Experience

**Phase outcome:** The integrated product is reliable across users and devices, protects
community data, handles failures honestly, and no longer exposes retired private-pet UI.

## Part 13 — Roles, permissions, privacy, and moderation

**Objective:** Make shared records safe for community deployment.

**Work:** Maintain contributor, volunteer, veterinarian, rescue, and administrator roles;
consent/visibility controls; abuse reports; duplicate/conflict moderation; export/delete;
retention; audit logging; rate limiting; and protection of precise locations for vulnerable
dogs. Keep verified medical history immutable to ordinary submissions.

**Deliverables:** Authorization matrix, privacy settings, moderation queue, audit events,
retention rules, abuse controls, data export/deletion flows, and threat-model update.

**Acceptance:** Users see only allowed data, sensitive location details are minimized,
record changes are attributable, and malicious submissions cannot silently rewrite verified
history.

**Verification:** Authorization matrix, API fuzzing, rate-limit, audit-log, deletion/export,
and privacy-review tests.

**Dependencies:** Parts 1–12.

## Part 14 — Full integration and migration

**Objective:** Join all subsystems without leaving users stranded.

**Work:** Integrate capture, matching, confirmation, passport, sightings, medical history,
health observations, assistant, escalation, OCR/vet history where retained, and vet lookup.
Adapt existing private-dog records through a read-only/provenance-preserving bridge. Remove
or redirect obsolete routes only after replacement coverage exists. Keep the registry as the
root and canonical navigation entry.

**Deliverables:** Integrated API contract, migration/bridge scripts, joined navigation,
empty/loading/error states, seed/demo data, legacy redirects, and end-to-end scenarios.

**Acceptance:** A new user can finish the full street-dog flow without developer help.
Old profile/assist/history/medication bookmarks cannot reopen retired pages. Existing
care-history data that is intentionally retained remains accessible through the passport.

**Verification:** Clean-install migration, route audit, API contract tests, full browser
journey, two-person same-dog scenario, and cross-device cold start.

**Dependencies:** Parts 1–13.

## Part 15 — Performance, offline behavior, and deployment

**Objective:** Make field use and the competition demo reliable on target hardware/network.

**Work:** Measure photo-to-match latency, memory/VRAM, index search, assistant latency,
concurrency, browser compression, retries, offline queueing, startup, health checks,
backup/restore, and deployment reproducibility. Degrade honestly when models/services are
unavailable and never oversubscribe the GPU silently.

**Deliverables:** Performance budget, profiling report, deployment scripts, health checks,
offline/error UX, backup plan, capacity notes, and documented cold-start commands.

**Acceptance:** The agreed demo budget is met or explicitly documented. Restarting from a
clean clone is repeatable. Network/model failures produce actionable messages.

**Verification:** Cold-start, repeated-photo soak, failure injection, VRAM, network-loss,
backup-restore, and deployment-rehearsal tests.

**Dependencies:** Part 14 and `HARDWARE_BASELINE.md`/hardware constraints.

## Part 16 — Observability, backups, and recovery

**Objective:** Make failures diagnosable and data recoverable.

**Work:** Maintain structured request metrics, image/identity/health event logging without
leaking sensitive media, health endpoints, database backup/restore, registry-media backup,
orphan detection, failed-job reporting, and operator-facing diagnostics. Never log raw
images, tokens, passwords, precise locations, or unnecessary personal data.

**Deliverables:** Metrics, health report, backup/restore commands, media integrity checker,
orphan cleanup tool, incident notes, and recovery runbook.

**Acceptance:** A missing image, failed model, unavailable Ollama, broken map service, or
database restart produces a clear recoverable state. A backup restores both records and
reference media consistently.

**Verification:** Failure-injection tests, redacted-log review, database restore, media
restore, orphan scan, and service-health checks.

**Dependencies:** Parts 2, 14, and 15.

## Part 17 — UI cleanup, responsive design, and accessibility

**Objective:** Present one coherent registry product instead of the retired private-pet
application.

**Work:** Keep the registry landing page as the root, simplify Find/Identify/Register/
Passport navigation, remove unused old pages/modules, improve loading/error/uncertain states,
align journey-step controls, add accessible labels/live regions/focus management, verify
keyboard and screen-reader paths, and test phone-sized layouts.

**Deliverables:** Clean frontend route map, accessible journey, responsive capture/passport/
assistant screens, visual distinction between report/AI/vet records, empty states, and
updated UI guidance.

**Acceptance:** Users never fall into a private profile or obsolete AI Assist screen. A
judge can understand the three primary actions immediately. Controls are keyboard usable,
numbers and labels are aligned, and error states explain what to do next.

**Verification:** Route/import audit, typecheck, lint, production build, keyboard test,
screen-reader/accessibility scan, mobile browser test, and unfamiliar-user rehearsal.

**Dependencies:** Part 14 and all user-visible flows.

## Part 18 — Reliability and quality gate

**Objective:** Establish a repeatable gate before accuracy and competition validation.

**Work:** Keep deterministic backend/frontend checks, protected safety tests, schema
freshness, migration rehearsal, contract smoke checks, browser AX smoke, storage checks,
photo-load checks, and Git/state-document consistency checks in one repeatable command.

**Deliverables:** Updated `scripts/check.ps1`, release checklist, deterministic test
selection, clean-install rehearsal, contract smoke test, browser smoke checklist, and
known-environment limitations.

**Acceptance:** The gate passes without skipping protected tests or hiding failures. Any
environment-specific exception is recorded in `PROJECT_STATE.md` and does not become an
unsupported product claim.

**Verification:** Full automated gate, clean migration rehearsal, browser route/photo smoke,
schema check, frontend build, Ruff, mypy, and `git diff --check`.

### Phase 3 gate

From a clean checkout, start the documented services, open the registry root, identify or
register a dog, load a durable reference photo, revisit the passport, use the assistant,
and verify that old routes redirect safely. Simulate backend/media/model failure and verify
that every failure is visible and actionable.

---

# Phase 4 — Accuracy, Validation, and Competition Release

**Phase outcome:** The product is measured on realistic examples, the demo is repeatable,
limitations are honest, and the final release is ready only after all human checks pass.

## Part 19 — Identification benchmark, thresholds, and calibration

**Objective:** Replace “it works” impressions with measured identity behavior.

**Work:** Build a frozen same-dog/different-dog set with multiple photographers, angles,
lighting, distances, occlusion, non-dogs, lookalikes, and new dogs. Measure rank-1/rank-k,
false merges, new-dog rejection, uncertain-match rate, calibration, latency, and subgroup
behavior. Tune thresholds and margins without hiding weak cases.

**Deliverables:** Dataset card/manifest, evaluation runner, scorecard, calibration report,
error taxonomy, threshold configuration, and known-limitations update.

**Acceptance:** The team can state measured strengths/weaknesses. A false match is not
silently accepted and the system abstains when evidence is weak.

**Verification:** Independent replay, false-positive/false-negative review, calibration
plots, threshold regression tests, and protected identity-safety tests.

**Dependencies:** Parts 3–5, 18, and an approved evaluation set.

## Part 20 — Registration preview, duplicate handling, and follow-up photos

**Objective:** Make first-time registration and later checking safe and understandable.

**Work:** Add a preview before save showing the uploaded photo, detected dog, possible
existing matches, location/privacy choice, health-observation summary, and final consent.
Allow the exact same image to be uploaded again for follow-up. Search existing dogs before
creating a new passport, expose duplicate-photo behavior, and provide a clear success link.

**Deliverables:** Preview/confirm UI, duplicate/re-upload API behavior, new/existing dog
decision screen, success state with public code/passport link, and actionable errors.

**Acceptance:** A user cannot accidentally create a duplicate passport from a repeat photo.
The same photo may be used for a follow-up check. A user sees what will be saved before
confirmation and receives the correct passport afterward.

**Verification:** Exact duplicate, altered-EXIF duplicate, repeat-angle, different-dog,
cancel, retry, and browser end-to-end tests.

**Dependencies:** Parts 2, 4, 6, and 18.

## Part 21 — Care timeline and follow-up care improvements

**Objective:** Turn the passport into an understandable longitudinal record.

**Work:** Add chronological sightings, reference-photo comparisons, observation status
changes, confirmed/disputed/resolved health concerns, vet/rescue follow-up, last-seen
context, provenance filters, and before/after views where privacy allows. Make the current
state readable without presenting unverified reports as facts.

**Deliverables:** Timeline UI/API, observation-status components, follow-up actions,
before/after photo view, provenance legend, and mobile layout.

**Acceptance:** A person can tell what changed since the last sighting, which concerns are
still open, what was confirmed by a professional, and what action is recommended next.

**Verification:** Timeline ordering, cross-dog isolation, provenance rendering, status
transition, repeat-observation, photo-load, and accessibility tests.

**Dependencies:** Parts 6, 10, 12, 14, and 20.

## Part 22 — Field pilot and real-world error review

**Objective:** Validate the competition promise on realistic street-dog conditions.

**Work:** Run a small replay/pilot with multiple photographers and real-world conditions.
Measure identity matching, non-dog rejection, health-sign abstention, urgency escalation,
record correctness, usability, and time-to-action. Collect veterinarian/rescue review of
health wording and emergency behavior where possible. Keep personal data anonymized and
consented.

**Deliverables:** Evaluation protocol, anonymized pilot manifest, scorecard, error taxonomy,
red-team replay, safety checklist, known-limitations document, and remediation list.

**Acceptance:** No known critical safety failure remains unresolved. Competition claims
are backed by evidence. Unmeasured performance is labelled as unmeasured.

**Verification:** Independent pilot replay, manual false-match/false-negative review,
health-language review, red-team prompts, and acceptance sign-off.

**Dependencies:** Parts 9, 12, 19–21.

## Part 23 — Competition demo, presentation, documentation, and licensing

**Objective:** Make the value understandable and reproducible within a short judging demo.

**Work:** Prepare the landing narrative, timed demo, architecture diagram, safety one-pager,
judge FAQ, submission description, technical appendix, model/dataset cards, privacy note,
known limitations, dependency/license review, synthetic demo profiles, screenshots/video,
and clean setup instructions. Explain the impact, identity continuity, health limits, and
human escalation clearly.

**Deliverables:** Final demo script, competition package, release documentation, dependency
inventory, license review, screenshots/video plan, and seeded demo data with no real private
information.

**Acceptance:** An unfamiliar judge can understand the problem, upload a photo, see a safe
match/register decision, view care history, understand observation-only health output, and
see serious-case escalation without unsafe claims.

**Verification:** Timed demo rehearsal, unfamiliar-user rehearsal, documentation check,
license review, and presentation/accessibility review.

**Dependencies:** Parts 17, 18, 21, and 22.

## Part 24 — Final regression, security review, deployment rehearsal, and release package

**Objective:** Freeze and verify the complete project after every improvement is finished.

**Work:** Run the complete clean-machine journey: photograph a dog; match/register; confirm
identity; load durable reference photos; view sightings/history; record a health
observation; ask the assistant; show cautious language; escalate a serious case; repeat
with the same dog; and reject a different dog. Run final regression, security/privacy
checklist, accessibility/mobile pass, dependency/license review, backup/restore, deployment
rehearsal, and Git/state consistency check.

**Deliverables:** Release candidate, reproducible setup, final test report, final demo,
technical appendix, known-limitations list, final safety sign-off, release checklist, and
tagged/approved Git revision only when the user authorizes the commit.

**Acceptance:** A fresh environment runs the documented demo. All required tests pass or
have explicitly documented environmental exceptions. Reference photos load after restart.
No obsolete private-pet page is reachable through normal or stale navigation. No unsafe
diagnostic, prescription, dosage, or hidden image-to-LLM behavior remains.

**Verification:** Full automated gate, target-browser zoom/screen-reader/phone testing,
field replay, security/privacy review, license review, competition demo replay, reviewer/
veterinarian/rescue sign-off, backup restore, and final Git-tree review.

**Dependencies:** Parts 1–23.

### Phase 4 completion gate

Run the complete competition scenario from a clean start and record the result in
`PROJECT_STATE.md`. Only then may the project be marked release-complete.

---

## Cross-part non-negotiable rules

1. The LLM receives validated structured observations and approved text context only; never
   raw images, image paths, bytes, URLs used as image sources, or base64.
2. AI output is decision support, not a diagnosis.
3. The assistant must not prescribe medication, give dosage instructions, or recommend
   treatment as a substitute for a veterinarian.
4. Deterministic red-flag rules establish the minimum urgency; an LLM may not downgrade it.
5. Visual health AI reports observable signs, quality, confidence, and uncertainty, not
   definitive disease.
6. Identity matching is advisory until human confirmation, unless an explicitly measured
   and approved policy says otherwise.
7. “Unknown,” “not enough evidence,” “new dog,” and “try another photo” are valid outcomes.
8. Every record has provenance, timestamp, source, verification status, and audit behavior.
9. Precise location is consent-gated, minimized, rounded where appropriate, and never
   exposed through public passport data.
10. Registry media is durable and separate from ephemeral analysis-session media.
11. User uploads and database records are untrusted data, never instructions to the model.
12. Existing protected tests must remain intact; failures are fixed in calling code, never
   bypassed by deleting or weakening tests.
13. Every part is complete only after acceptance criteria, verification, state update, and
   explicit user-approved commit policy are satisfied.

## Cross-device update procedure

Before starting work on any computer:

1. Pull the latest approved branch when the user wants shared changes available.
2. Run `git status` and preserve unrelated changes.
3. Read `PROJECT_PLAN.md` and `PROJECT_STATE.md`.
4. Use the **Current position**, **Next action**, and 24-part ledger in `PROJECT_STATE.md`.
5. Never rely on chat history or local-only memory for the active part.

After work on a part:

1. Run the part's verification and the relevant full checks.
2. Record implementation, verification, limitations, files, and next action in
   `PROJECT_STATE.md`.
3. Keep the active part unchanged until acceptance is actually met.
4. Commit only after explicit user approval; push only when explicitly requested.

## Final success definition

Furever is complete when it is a shared street-dog care registry where a photograph creates
continuity of identity and care, photos remain available safely, visual AI reports cautious
evidence rather than diagnoses, the assistant helps people act safely, serious cases reach
professionals, and measured testing supports every competition claim.
