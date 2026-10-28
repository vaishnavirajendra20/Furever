# Furever — Street-Dog Care Registry Master Plan

**Purpose:** cold-start plan for continuing this project in a new chat.

**End state:** a complete working application that identifies and registers street dogs
from photographs, matches later photographs to the same dog, exposes a permission-aware
care history, detects visually observable health concerns, and provides safe AI guidance
that escalates serious concerns to veterinarians or rescue organizations without
diagnosing or prescribing.

**Plan shape:** 3 phases × 6 parts = 18 parts. Every part must be verified, documented,
and committed before the next part begins.

**Progress tracking:** `PROJECT_STATE.md` is the authoritative cross-device record for the
active phase and part. Update it whenever a part or phase is completed, and commit the
update with that work. Do not mark work complete until its acceptance criteria and
verification pass.

**Current baseline:** the existing project already contains dog detection and segmentation,
breed classification, dog-scoped medical records, OCR for veterinary documents, symptom
triage, red-flag safety logic, and nearby-vet lookup. The existing `PROJECT_ROADMAP.md`
and `PROJECT_STATE.md` remain valuable historical references, but this document is the
authoritative plan for the street-dog registry direction.

---

## Cold-start instructions for a new chat

Paste or adapt the following at the beginning of a new chat:

> We are working on the Furever project in this repository. Read these files before doing
> anything: `CLAUDE.md`, `PROJECT_PLAN.md`, `PROJECT_STATE.md`,
> and the relevant part below. Do not modify files until you state a concrete plan and
> identify the part's acceptance criteria. We are building a shared street-dog care
> registry, not a private pet-profile app.
>
> The current task is **Part [N]: [name]**. First inspect the existing implementation and
> Git status. Preserve working features. Follow the project's five-step workflow:
> orient, plan and ask, build, verify, record. At the end, run the required checks, update
> the project state/roadmap records, and commit the completed part.
>
> Non-negotiable safety rules: the LLM never receives raw images, image paths, bytes, or
> base64; it receives only validated structured observations. The system must not claim a
> definitive diagnosis, prescribe medication, provide dosage instructions, or replace a
> veterinarian. Serious or uncertain cases must be escalated to a qualified professional.

### How to start a part

1. Read the part in this document and its listed dependencies.
2. Inspect the current code, tests, database migrations, and Git status.
3. State the exact files/components expected to change before building.
4. Ask only questions that would materially change the design; otherwise choose and record
   a safe default.
5. Implement the smallest complete slice, then verify it with tests and measured examples.
6. Update `PROJECT_STATE.md` and this plan's progress checklist, then commit the part.

### Definition of complete

The project is complete only when Parts 1–18 are finished, the end-to-end flow works from
photo capture through registry lookup and care guidance, the core metrics are measured,
the safety suites pass, the competition demo is repeatable, and the final Git tree is
clean.

---

# Phase 1 — Shared Street-Dog Registry Foundation

**Phase outcome:** the application can create a shared street-dog identity, accept
community sightings, and retrieve the same dog from a later photograph with a human
confirmation step. No health diagnosis is required yet.

## Part 1 — Product contract and architecture reset

**Objective:** replace the private-pet framing with a street-dog care-passport contract
without breaking the existing CV, history, triage, and vet features.

**Work:** define the canonical concepts: registry dog, contributor, sighting, observation,
medical record, AI assessment, veterinarian-confirmed record, and rescue organization.
Document which existing features are retained, adapted, or retired. Define public,
contributor, volunteer, veterinarian, and administrator boundaries.

**Deliverables:** updated product brief, domain glossary, system diagram, data ownership
rules, threat model, and a vertical-slice acceptance test for “photo → match/register →
profile.”

**Exit criteria:** no ambiguity remains between a human account and a street-dog identity;
all later parts have a stable vocabulary; the existing no-diagnosis and image-isolation
rules are preserved.

**Verification:** architecture review, API contract review, and tests proving existing
protected safety behavior remains unchanged.

**Dependencies:** current codebase and `PROJECT_STATE.md`.

**Part 1 record:** `PRODUCT_CONTRACT.md` contains the product and architecture contract;
progress and verification are tracked in `PROJECT_STATE.md`.

## Part 2 — Shared registry data model and migrations

**Objective:** create durable entities for dogs that are independent of contributor login
accounts.

**Work:** add the registry dog, dog aliases, reference photos, sightings, locations with
privacy precision, distinguishing marks, sterilization/vaccination status, care events,
and provenance/verification fields. Preserve existing veterinarian-confirmed visits and
AI assessments, but attach them to the registry dog identity rather than only a private
profile.

**Deliverables:** SQLAlchemy models, Alembic migrations, schemas, indexes, repository
interfaces, seed/demo data, and ownership/visibility rules.

**Exit criteria:** a registry dog can exist without a contributor account; every medical
or community record has source, timestamp, verification status, and audit information;
records cannot be attached to the wrong dog through an API-supplied identifier alone.

**Verification:** migration-up/down checks, ownership tests, duplicate constraints,
authorization tests, and database integrity tests.

**Dependencies:** Part 1; existing dogs, visits, assessments, scans, and medication models.

## Part 3 — Street-dog photo ingestion and sighting workflow

**Objective:** support fast, mobile-friendly capture of a street-dog photo and creation of
a sighting without requiring a full account setup.

**Work:** add camera/file ingestion, quality checks, GPS consent and manual neighborhood
fallback, approximate location storage, privacy-preserving metadata handling, duplicate
photo detection, and a “new dog or search existing dogs” workflow.

**Deliverables:** upload/sighting API, consent screens, location policy, mobile capture
screen, pending-sighting state, and safe deletion/retention behavior.

**Exit criteria:** a user can submit a sighting anonymously or as a contributor; raw GPS
is not exposed unnecessarily; EXIF/GPS stripping and image-retention rules are enforced;
the workflow works on a phone-sized screen.

**Verification:** file-validation tests, metadata-stripping tests, consent tests,
anonymous-submission tests, and browser smoke test.

**Dependencies:** Parts 1–2; existing image-ingestion and ephemeral-session code.

## Part 4 — Dog re-identification MVP

**Objective:** match a new photograph to likely existing registry dogs.

**Work:** build a retrieval pipeline using the existing dog detector/segmenter, dog crops,
visual embeddings, coat/marking features, and a searchable index. Support multiple
reference photos per dog and a “no confident match” result. Keep breed classification as
supporting metadata, never as identity.

**Deliverables:** embedding extraction, index/storage layer, candidate search API, match
score schema, threshold configuration, and top-k candidate UI.

**Exit criteria:** the system returns ranked candidates plus “new dog/uncertain” when the
threshold is not met; it never silently merges a photo into a registry dog; all matches
are reproducible from stored evidence.

**Verification:** initial same-dog/different-dog benchmark, rank-1/rank-5 accuracy,
false-match rate, new-dog rejection rate, and latency measurement.

**Dependencies:** Parts 2–3; existing detection, segmentation, and feature pipeline.

## Part 5 — Human confirmation and identity confidence

**Objective:** make identity matching safe enough for real community use.

**Work:** add candidate comparison views, side-by-side reference images, visible marks,
collar/ear-notch/scar confirmation, contributor confirmation, volunteer review, conflict
resolution, merge/split workflows, and an immutable match audit trail.

**Deliverables:** confirmation API/UI, match decisions, reviewer roles, merge/split rules,
confidence language, and a correction workflow.

**Exit criteria:** automatic matching is advisory; a user can reject a wrong candidate;
conflicting submissions are reviewable; merges are reversible or fully audited; the UI
never presents an uncertain match as fact.

**Verification:** adversarial matching tests, authorization tests, merge/split tests,
human-review scenarios, and false-positive review of the benchmark set.

**Dependencies:** Part 4 and registry permissions from Part 2.

## Part 6 — Registry profile, sightings, and shared history UI

**Objective:** make the core street-dog value visible and usable.

**Work:** build the care-passport profile: photos, aliases, neighborhood, sightings,
distinguishing features, sterilization/vaccination status, verified vet history, community
reports, unresolved care needs, and last-seen information. Separate verified records,
community reports, AI observations, and unverified claims visually.

**Deliverables:** profile screen, sighting timeline, search/results screen, contributor
submission flow, record provenance components, and responsive mobile layout.

**Exit criteria:** a second person can find the same dog, understand its history, add a
sighting, and distinguish confirmed facts from reports within a short flow.

**Verification:** end-to-end browser test with two contributors and one dog; accessibility
checks; no cross-dog data leakage; responsive layout review.

**Dependencies:** Parts 2–5.

### Phase 1 completion gate

Demonstrate three photos of one street dog from different angles and photographers. The
system must retrieve one profile, allow confirmation, show existing history, and reject a
photo of a different dog or label it uncertain. Record baseline re-identification metrics.

---

# Phase 2 — Visual Health Intelligence and Safe Assistance

**Phase outcome:** the application can record visual health observations, identify
potentially serious visible concerns with calibrated uncertainty, and guide users through
a safe non-prescriptive conversation.

## Part 7 — Visible-health taxonomy and evidence contract

**Objective:** define what the system is allowed to observe from images and how those
observations are represented.

**Work:** create a veterinary-reviewed or veterinary-informed taxonomy of visible signs:
hair loss, redness, crusting, scaling, wounds, swelling, discharge, eye/ear changes,
visible parasites, body-condition concerns, and mobility/posture observations. Separate
observation, possible explanation, urgency, and confirmed diagnosis.

**Deliverables:** health-observation schema, label definitions, annotation guide,
confidence/quality rules, structured Evidence Packet extension, and prohibited-output list.

**Exit criteria:** every health result can be phrased as an observation; no schema field
allows an AI result to masquerade as a veterinarian-confirmed diagnosis or prescription.

**Verification:** schema tests, terminology review, adversarial wording tests, and
protected tests for diagnosis/prescription leakage.

**Dependencies:** Phase 1; existing Evidence Packet, triage, and output-filter design.

## Part 8 — Skin and visible-sign dataset pipeline

**Objective:** create a measured data path for visual health screening.

**Work:** define data sources and licensing, collect or commission representative images,
annotate signs and affected regions, include healthy negatives and confusing lookalikes,
record image quality and dog context, and create train/validation/test splits without
leakage.

**Deliverables:** dataset card, annotation tooling, manifests, quality policy, privacy
policy, and reproducible preprocessing/evaluation scripts.

**Exit criteria:** the dataset covers common lighting, coat colors, camera quality, and
street conditions; every label has provenance; private images are handled lawfully; the
test set is frozen before model selection.

**Verification:** split-leak checks, annotator agreement, class-balance report, licensing
review, and a baseline classifier/detector measurement.

**Dependencies:** Part 7; no model should be trusted before this part is complete.

## Part 9 — Visual health screening models

**Objective:** build the first usable model for visible health signs.

**Work:** start with conservative sign detection/classification rather than disease
diagnosis. Add region localization where useful, quality gating, open-set/unknown handling,
and a clear abstention path for poor or ambiguous images.

**Deliverables:** trained model or measured baseline, inference stage, thresholds,
calibration report, overlay/visual evidence, and model card.

**Exit criteria:** the model can say “not enough evidence” and “visible sign detected”;
performance is measured on held-out data; the UI never claims a definitive disease from
the image alone.

**Verification:** sensitivity, specificity, precision, calibration, subgroup analysis,
false-positive review, false-negative review, and inference latency/VRAM measurements.

**Dependencies:** Parts 7–8; existing model-manager/GPU lease rules.

## Part 10 — Health observations in the dog care passport

**Objective:** connect visual screening to the shared dog record without contaminating
verified medical history.

**Work:** store image-based observations as AI-generated, time-stamped, source-linked
records. Add user confirmation, volunteer review, vet verification, issue status, repeat
observation comparison, and escalation state.

**Deliverables:** migrations, API endpoints, observation timeline, evidence viewer,
verification states, and record-linking rules.

**Exit criteria:** an AI observation is visibly separate from a confirmed diagnosis;
users can correct or dispute it; only authorized professionals can mark a medical record
verified; evidence remains traceable to the original sighting.

**Verification:** provenance tests, access-control tests, correction/audit tests, and
cross-dog isolation tests.

**Dependencies:** Parts 2, 6, 7, and 9.

## Part 11 — Safe AI health chatbot

**Objective:** provide a useful conversational assistant for health concerns while keeping
the system medically and legally cautious.

**Work:** feed the chatbot only structured observations, user text, verified history, and
approved context. Add question selection, explanation generation, uncertainty language,
red-flag escalation, multilingual/plain-language support where feasible, and a strict
non-prescription output filter.

**Deliverables:** chatbot service, conversation state machine, prompt/contracts, fallback
behavior without an LLM, safe-response filter, and chat UI attached to the dog profile.

**Exit criteria:** the assistant can explain what was observed, ask useful follow-ups,
recommend contacting a vet/rescue group, and state uncertainty. It cannot diagnose,
prescribe, give dosage instructions, or override deterministic emergency rules.

**Verification:** protected red-flag suite, prompt-injection tests, prescription/dosage
tests, hallucination tests, no-image-to-LLM guard tests, and live/stubbed conversation tests.

**Dependencies:** Parts 7, 9, and 10; existing triage engine and LLM guard.

## Part 12 — Vet, rescue, and emergency escalation

**Objective:** turn serious observations into appropriate real-world action.

**Work:** connect urgency levels to nearby vets, animal-rescue contacts, emergency
instructions, shareable care summaries, and consented contact/report workflows. Add a
clear “contact a professional now” path for high-risk signs.

**Deliverables:** escalation policy, vet/rescue directory interface, location consent,
shareable summary, contact buttons, and emergency UX copy.

**Exit criteria:** serious cases produce prominent, actionable escalation; routine cases do
not create unnecessary panic; no automated treatment advice is presented as professional
care.

**Verification:** red-flag end-to-end tests, location/privacy tests, offline fallback,
live-service failure handling, and human review of emergency copy.

**Dependencies:** Parts 10–11; existing vet-location service.

### Phase 2 completion gate

Demonstrate a street-dog photo with a visible concern, show the observation and confidence,
explain that it is not a diagnosis, run the chat safely, and escalate a serious scenario
to a vet/rescue contact. Demonstrate that a normal/uncertain image abstains instead of
inventing a disease.

---

# Phase 3 — Integration, Trust, and Competition Readiness

**Phase outcome:** the product is a coherent, secure, tested, performant, and presentable
application that can be demonstrated end-to-end.

## Part 13 — Multi-user permissions, privacy, and moderation

**Objective:** make shared records safe for community deployment.

**Work:** implement contributor, volunteer, veterinarian, rescue, and administrator roles;
consent and visibility controls; report abuse; duplicate/conflict moderation; data export
and deletion; retention; audit logging; rate limiting; and protection of precise locations
for vulnerable dogs.

**Deliverables:** authorization matrix, privacy settings, moderation queue, audit events,
data-retention rules, abuse controls, and threat-model update.

**Exit criteria:** users see only allowed data; sensitive location details are protected;
record changes are attributable; a reported or malicious submission cannot silently alter
verified medical history.

**Verification:** authorization matrix tests, API fuzzing, rate-limit tests, audit-log
tests, deletion/export tests, and privacy review.

**Dependencies:** all registry and health records from Phases 1–2.

## Part 14 — Full end-to-end integration and data migration

**Objective:** join all subsystems into one coherent product flow.

**Work:** integrate capture, matching, confirmation, profile, sightings, medical history,
visual observations, chatbot, escalation, OCR records, and vet lookup. Migrate or adapt
the existing private-dog records without losing provenance. Remove or redirect obsolete
flows only after replacement coverage exists.

**Deliverables:** integrated API contract, migration scripts, joined frontend navigation,
empty/error/loading states, demo seed data, and end-to-end scenario suite.

**Exit criteria:** a new user can complete the whole flow without developer intervention;
existing medical-history functionality still works; no route or state transition leaves a
user stranded.

**Verification:** clean-install migration, full browser journey, API contract tests,
regression suite, and two-person same-dog scenario.

**Dependencies:** Parts 1–13.

## Part 15 — Performance, offline resilience, and deployment

**Objective:** make the demo and real-world field workflow reliable on the target hardware
and network conditions.

**Work:** measure photo-to-match latency, memory/VRAM, index search time, chatbot latency,
concurrent users, image compression, retry behavior, offline queueing, service startup,
health checks, backup/restore, and deployment reproducibility.

**Deliverables:** performance budget, profiling report, deployment scripts, health checks,
offline/error UX, backup plan, and capacity notes.

**Exit criteria:** the application meets an agreed demo latency budget, degrades honestly
when models/services are unavailable, does not oversubscribe the GPU silently, and can be
restarted from documented steps.

**Verification:** cold-start test, repeated-photo soak test, failure injection, VRAM check,
network loss test, backup restore, and deployment rehearsal.

**Dependencies:** Part 14; existing hardware and environment constraints in `CLAUDE.md`.

## Part 16 — Evaluation, field pilot, and safety sign-off

**Objective:** prove the system works for the actual competition promise, not only for
unit tests.

**Work:** assemble a small field pilot with multiple photographers and real street-dog
conditions. Measure identity matching, new-dog rejection, health-sign screening, abstention,
urgency escalation, usability, and record correctness. Obtain veterinary or rescue review
of health wording and emergency behavior where possible.

**Deliverables:** evaluation protocol, anonymized pilot set, scorecard, error taxonomy,
safety sign-off checklist, known-limitations document, and remediation list.

**Exit criteria:** the team can state measured strengths and weaknesses honestly; no known
critical safety failure remains unresolved; competition claims are backed by evidence.

**Verification:** independent replay of the pilot, protected safety suite, red-team prompts,
manual review of false matches/false negatives, and acceptance sign-off.

**Dependencies:** Parts 9, 11, 13–15.

## Part 17 — Accessibility, UX polish, and competition presentation

**Objective:** make the product understandable and impressive within a short judging demo.

**Work:** simplify first-use capture, improve loading/error/uncertain states, add accessible
labels and keyboard support, verify mobile layout, refine visual distinction between
observed/reported/verified information, and prepare the narrative around impact and safety.

**Deliverables:** polished demo flow, accessibility checklist, seeded demo profiles, short
pitch, architecture diagram, one-page safety explanation, screenshots/video, and judge FAQ.

**Exit criteria:** a judge can understand the problem, take or upload a photo, see a match,
view the care history, and understand the health limitation without narration filling every
gap.

**Verification:** usability rehearsal with someone unfamiliar with the project,
accessibility scan, mobile browser test, and timed demo rehearsal.

**Dependencies:** Part 16; all user-visible flows must be stable.

## Part 18 — Final release and competition package

**Objective:** freeze, verify, and package the complete working project.

**Work:** finalize documentation, setup instructions, architecture, model cards, dataset
cards, limitations, licensing, privacy statement, demo data, release checklist, and
competition submission materials. Freeze the final evaluation numbers and Git revision.

**Deliverables:** release candidate, reproducible setup, final demo script, submission
description, technical appendix, known-limitations list, and tagged Git release.

**Exit criteria:** a fresh environment can run the documented demo; all required tests pass
or have explicitly documented environmental exceptions; Git is clean; no unreviewed
diagnostic claims or unsafe chatbot behavior remain.

**Verification:** clean-machine rehearsal, final regression, security/privacy checklist,
license review, final demo, and reviewer sign-off.

**Dependencies:** Parts 1–17.

### Phase 3 completion gate

Run the complete competition scenario from a clean start:

1. Photograph a street dog.
2. Match it to an existing profile or register it as new.
3. Confirm identity with visible distinguishing marks.
4. View shared sightings and verified care history.
5. Add a new observation or veterinary record with provenance.
6. Ask the AI assistant about a visible concern.
7. Show cautious language and no prescription/diagnosis.
8. Escalate a serious case to a vet or rescue contact.
9. Repeat the same flow with a different dog and demonstrate safe rejection.

---

## Cross-part non-negotiable rules

1. The LLM receives structured, validated observations only; never raw images, paths, bytes,
   or base64.
2. AI output is decision support, not a diagnosis.
3. The assistant must not prescribe medication, provide dosage instructions, or recommend
   treatment as a substitute for a veterinarian.
4. Deterministic red-flag rules establish the minimum urgency; an LLM may not downgrade it.
5. A visual health model may report observable signs and uncertainty, not definitive disease.
6. Identity matching is advisory until a human confirms it, unless an explicitly measured
   high-confidence policy says otherwise.
7. “Unknown,” “not enough evidence,” and “new dog” are valid results, never failures to be
   hidden.
8. Every record has provenance, timestamp, source, and verification status.
9. Precise location is consent-gated and minimized.
10. Model claims are backed by held-out evaluation and field-like examples.
11. Existing protected tests must remain intact; a failing safety test is fixed in calling
    code, never bypassed.
12. A part is complete only after verification, state/record updates, and a Git commit.

## Final success definition

Furever is complete when it is no longer primarily a private dog-health assistant. It is a
shared, permission-aware street-dog care registry where a photograph creates continuity of
identity and care, visual AI reports cautious evidence rather than diagnoses, the chatbot
helps people act safely, and the system reliably connects serious cases to professionals.
