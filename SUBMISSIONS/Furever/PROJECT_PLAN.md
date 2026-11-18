# Furever 10 Part Pet Portfolio and Community Registry Plan

This is the authoritative implementation plan for the next Furever scope. It incorporates the existing community street-dog registry, the owner and pet work already present, the requested pet portfolio redesign, the supplied Furever product document, and the observation-only AI assistant requirements. It replaces the previous plan as the forward acceptance checklist. Existing code is baseline material to audit; existing behavior is not complete for this plan until the relevant acceptance criteria and tests pass.

Read this file with `AGENTS.md`, `PROJECT_STATE.md`, `docs/COLD_START_PLAN.md`, `docs/SHARED_DATASETS.md`, and `docs/IDENTITY_MIGRATION_CONTRACT.md`. This plan is written so another AI or PC can resume without chat history.

## Product model

Furever has two separate but connected domains:

1. Community Registry: shared street-dog identities that can be searched, reported, followed, named under governance, and supported without a private owner account.
2. My Dogs: authenticated owner accounts containing multiple separate pet-dog profiles, private photos, AI observations, medical context, reminders, mood history, veterinary records, assistant history, and owner-controlled lost-dog alerts.

Lost & Found is a controlled bridge. A found report may produce an advisory similarity candidate, but it never transfers ownership, reveals private contact details, or automatically merges a street dog, lost alert, or pet profile.

The user-facing name for the owner area is `Pet Dogs` or `My Dogs`. Do not call the owner’s profiles `Private Dogs` in visible UI copy. Internal database/API names may retain `PrivateDog` where migration compatibility requires it, but user-facing text must say pet.

## Non-negotiable boundaries

- A street dog is a shared registry identity, not property of the first finder.
- The first verified contributor may propose the canonical street-dog name. Later contributors may add aliases or correction requests, but cannot freely rename the canonical identity.
- Street-dog reporting, searching, finding, and basic tracking remain usable without a password-protected owner account.
- Multiple people may track one street dog using revocable passwordless follower links or one-time verification. This must not create unrestricted anonymous editing accounts.
- Pet-dog owners use password-protected owner accounts. One owner account can contain many separate pet profiles. The password belongs to the owner account, never to an individual dog.
- Every pet profile, photo, medical record, mood record, assistant check, reminder, and lost alert must be scoped to the selected pet and authorized owner or caregiver.
- Pet records are private by default and must never be copied into the public registry.
- Lost/found similarity is advisory. Human owner or trusted reviewer confirmation is required before a contact, recovery, or profile link is treated as confirmed.
- Public locations are approximate. Exact locations and private contact details remain hidden.
- The assistant receives structured observations and approved record text only. It never receives raw image bytes, image paths, source URLs, or base64.
- AI output is observation-only and advisory. It must not diagnose, prescribe, give dosage instructions, invent medical facts, or downgrade deterministic red flags.
- The health predictor remains abstaining until an approved observation-only manifest and checkpoint exist. Disease labels must never be converted into visible-sign labels.
- Never commit private photos, credentials, local databases, model weights, archives, queues, or generated runtime artifacts.

## Target domain model

```text
OwnerAccount (password authentication)
├── PetDog: Milo
│   ├── profile details and owner-confirmed breed
│   ├── replaceable private photo gallery
│   ├── AI visual observation records
│   ├── mood records and mood chart data
│   ├── unified timeline
│   ├── reminders and completion state
│   ├── veterinary records and owner-entered visit summaries
│   ├── pet-specific assistant history
│   └── lost-dog cases
├── PetDog: Luna
└── PetDog: Max

RegistryDog (shared street-dog identity)
├── sightings, public reference photos, aliases, observations, care events
├── first verified naming proposal and audit history
└── passwordless followers and contributor subscriptions

LostDogCase (owner-controlled, tied to one PetDog)
└── FoundReport → advisory candidates → human confirmation → safe notification
```

## Sequential implementation parts

Every part is a gate. Do not mark a part complete merely because a route, component, table, or migration exists. Verify behavior, access control, responsive layout, tests, and the acceptance criteria before moving to the next part. Update `PROJECT_STATE.md` after every material part.

### Part 1 — Requirements contract, architecture, and cold start

Goal: make the entire expanded product scope explicit and reproducible across chats, AI agents, PCs, and Git checkouts.

- [x] Replace the old forward checklist with this ten-part plan and preserve the required street-dog/community boundaries.
- [x] Maintain the two-domain route and data-flow map: Community Registry versus My Dogs/Pet Dogs, with Lost & Found as an advisory bridge.
- [x] Inventory every existing `dogs.id` consumer and decide whether it maps to a PetDog, RegistryDog, or compatibility-only legacy record.
- [x] Define the ownership and visibility matrix for owner, invited caregiver, veterinarian, community contributor, finder, reviewer, and anonymous visitor.
- [x] Record required visible product language: Pet Dogs, pet profile, pet timeline, Ask AI Assistant, Vet visit completed, Dog missing, and AI observation labels.
- [x] Preserve that street dogs can be reported/tracked without passwords while pet profiles require password-protected owner accounts.
- [x] Document migration, rollback, privacy, data-retention, and generated-contract rules.
- [x] Keep this plan and `docs/COLD_START_PLAN.md` sufficient for a new AI to continue with no access to this conversation.

Acceptance: the repository documents contain the complete scope, route ownership matrix, identity boundaries, visible terminology, migration contract, safety rules, and exact next action. A new PC can identify the current part without guessing. Part 1 is complete; Part 2 is next.

### Part 2 — Pet accounts, profile creation, and multi-pet ownership

Goal: make Pet Dogs a real owner-managed portfolio with complete profile creation.

- [x] Keep password-protected owner registration, login, logout, token expiry, revocation, and caregiver/member permissions.
- [x] Support one owner account with multiple independent pet profiles and separate profile selection/switching.
- [x] Use `Pet Dog`/`Pet Dogs` in all visible copy; retain internal legacy naming only where technically required and document the mapping.
- [x] Build profile creation that asks for name, birthday/date of birth, breed or unknown/mix status, sex, weight, allergies, medical details, and first photo.
- [x] Allow optional fields without forcing invented information. Keep unknown values unknown.
- [x] Show profile details as a readable portfolio summary by default, not as always-editable inputs.
- [x] Add one clear Edit action below the details. Edit mode must allow changing all supported profile fields and saving/cancelling safely.
- [x] Scope every request and record to the selected PetDog and authorized account/member.
- [x] Prove that switching pets cannot leak photos, health details, reminders, assistant history, mood data, vet records, or lost cases.

Acceptance: an owner can create several pets, see each as a separate portfolio, edit one without changing another, and verify that all fields and private records remain isolated. Part 2 is complete at the local-prototype boundary; Part 3 is next.

### Part 3 — Pet photo gallery, camera capture, and owner-confirmed AI breed data

Goal: make photo intake useful for every pet while preserving privacy and honest AI output.

- [x] Support direct camera capture and file selection on supported phones, with preview, retake, validation, downscaling, metadata cleaning, and clear fallback behavior.
- [x] Let the owner add multiple photos to a pet gallery and replace the primary profile image.
- [x] Run the existing image analysis pipeline for every saved pet photo, not only community or street-dog images.
- [x] Show visible progress for upload and each long-running analysis stage, including a long-wait message and a recoverable failure state.
- [x] Surface breed clues, appearance, coat, posture, quality, and other available evidence without presenting them as facts or diagnoses.
- [x] During profile creation, let the owner confirm, correct, or leave uncertain the AI breed suggestion. Save owner-confirmed breed separately from the AI suggestion.
- [x] Never overwrite an owner-confirmed breed silently with a later AI estimate.
- [x] Preserve analysis provenance, model version, uncertainty, and abstention states.
- [x] Keep raw photos and analysis sessions private and out of assistant prompts.

Acceptance: every pet photo can be captured or selected, saved privately, analyzed, and shown with progress and honest results. Breed data is persisted only with the correct provenance and owner confirmation behavior. Part 3 is complete at the local-prototype boundary; Part 4 is next.

### Part 4 — Pet portfolio layout, responsive design, reminders, and lost-dog entry point

Goal: make the Pet Dogs experience visually coherent, mobile-first, and easy to understand.

- [x] Redesign the pet profile as a portfolio: hero area, replaceable pet image on the right on larger screens, stacked layout on phones, and clear pet identity.
- [x] Remove the assistant action from the hero image position. Place Ask AI Assistant below reminders as its own clear section/action.
- [x] Keep profile details display-first with a separate Edit action rather than showing a large editable form by default.
- [x] Improve reminder checkbox/ticking controls, checked/unchecked states, spacing, labels, completion feedback, and mobile tap targets.
- [x] Replace the large always-open lost-dog section with a compact `Dog missing` button. Clicking it opens the lost-dog details flow on the pet profile.
- [x] If an alert exists, show a compact status and `Manage alert`; do not expose the full lost form until requested.
- [x] Keep controls, cards, forms, buttons, text, and photo areas within the viewport at phone widths and usable at desktop widths.
- [x] Apply consistent spacing and typography across add-pet, details, photos, reminders, timeline, assistant, and lost-dog sections.
- [x] Add loading, saving, retry, empty, success, error, and unauthorized states to each portfolio action.

Acceptance: the pet profile looks like one coherent portfolio on phone and desktop; the lost-dog control is compact; reminders are usable; the assistant is below reminders; no page has overflow, cramped controls, or unexplained processing. Part 4 is complete at the local-prototype boundary; Part 5 is next.

### Part 5 — Unified pet timeline, photo history, mood tracking, and chart

Goal: turn the pet profile into a complete chronological record.

- [x] Rename visible Care timeline to `Timeline` for pet profiles.
- [x] Include pet photos, owner care events, mood entries, AI assistant checks, AI visual observations, veterinary reports, owner-entered vet summaries, medications, and other supported records chronologically.
- [x] Preserve source and verification labels on every entry: owner-entered, AI, veterinarian, community, verified, unconfirmed, or another valid provenance.
- [x] Provide filters/tabs comparable to the street-dog timeline, such as All, Photos, Care, AI, Mood, and Veterinary, while keeping the full All view.
- [x] Allow an owner to add a mood entry with explicit date/time and a controlled readable vocabulary. Do not infer mood from an image or invent missing history.
- [x] Store mood history per PetDog and show a graph below the mood records showing change over time.
- [x] Make the chart legible on phones and accompany it with text summaries so it is not chart-only.
- [x] Keep timeline pagination/limits safe for large histories and preserve pet isolation.

Acceptance: the timeline contains the supported pet history with filters, provenance, mood data, and a responsive chart. A veterinarian or owner can distinguish an AI observation from a veterinary record and an owner note.

### Part 6 — Veterinary records, owner visit completion, and authorized collaboration

Goal: represent veterinary care accurately and safely in the pet record.

- [x] Allow an authorized logged-in veterinarian to add a report to the correct PetDog when the owner has granted the required access.
- [x] Show authorized veterinary reports in that pet's timeline with date, author/role, source, verification status, summary, treatment, and follow-up fields as appropriate.
- [x] Add an owner action named `Vet visit completed` for recording a visit afterward.
- [x] Let the owner describe what the veterinarian said, found, prescribed, or asked them to monitor without forcing a formal diagnosis field.
- [x] Store the owner-entered summary and provenance. If AI creates a condensed summary, label it AI-generated and keep the original owner text for authorized users.
- [x] Never convert an owner summary or AI summary into a verified veterinary diagnosis.
- [x] Enforce veterinarian, owner, and caregiver permissions at route and record level.
- [x] Include loading, save, validation, conflict, retry, and unauthorized states.

Acceptance: a veterinarian or owner can add the correct type of record to the correct pet, the timeline shows it clearly, access is authorized, and provenance is never lost. Part 6 is complete at the local-prototype boundary; identity verification and production authentication hardening remain separate release gates.

### Part 7 — Pet AI assistant, saved history, and recent veterinary context

Goal: let owners ask questions about a selected pet while giving the assistant the right, recent, provenance-labelled context.

- [x] Add a visible Ask AI Assistant entry below reminders and from each pet card in the portfolio.
- [x] Start every private conversation with the selected PetDog and correct owner token.
- [x] Save completed assistant checks to that PetDog's history and show them in its timeline.
- [x] Make saved history available to an authorized veterinarian with the same pet scope.
- [x] Include selected pet profile, owner-confirmed breed, allergies, medical details, owner care events, active dated medication records, veterinary records, mood observations, and previous assistant checks in bounded context where authorized.
- [x] Define a 90-day recent / 91-730-day historical veterinary window; older records are omitted. Recent summaries enter both problem-context reasoning and context-aware question order; deterministic emergency screening stays first. Historical entries carry their date and are explicitly not current guidance.
- [x] Keep owner-entered, veterinarian-authored (unverified until independently reviewed), AI-generated, and uncertain facts distinct in prompts and the veterinarian history UI.
- [x] Preserve deterministic red-flag screening and escalation; context only influences later question order and cannot suppress or downgrade urgent warnings.
- [x] Keep raw images, paths, URLs, and base64 outside assistant context.
- [x] Keep health responses observation-only: no diagnosis, prescription, dosage, or unsafe delay. The health predictor remains abstaining without an approved observation-only manifest.
- [x] Keep visible assistant loading and save progress states in the existing private triage flow.

Acceptance: met at the local-prototype boundary; focused context and veterinarian access tests pass, and frontend/backend static checks pass. HTTP TestClient verification remains subject to the documented Windows event-loop hang.

### Part 8 — Community street dogs, passwordless tracking, naming, and Lost & Found bridge

Goal: preserve and verify the original community features while connecting them safely to pets.

- [x] Keep street-dog reporting, searching, photo matching, and basic tracking available without private login.
- [x] Support multiple passwordless followers tracking one street dog with revocable secure links or one-time verification.
- [x] Keep password-protected owner accounts and multi-pet profiles separate from street dogs.
- [x] Preserve first verified contributor naming governance, aliases, correction requests, audit history, moderation, rate limits, and safe contact handling.
- [x] Keep owner-controlled lost cases tied only to PetDog and never create or alter a public RegistryDog automatically.
- [x] Keep the compact Dog missing entry point and full owner-controlled lost-case details.
- [x] Keep public found reports camera/file compatible, approximate-location safe, and usable without private login.
- [x] Use conservative similarity and explicit abstention states. Matching cannot become automatic ownership, recovery, notification, or merge.
- [x] Notify owners only through safe in-app/relay mechanisms after a reviewable possible match, without revealing private contact details.
- [x] Keep lost/found assistant context limited to markings, evidence organization, uncertainty, and safe next steps; never use it for ownership decisions.

Acceptance: public users can use the community flow without login, multiple followers can track a street dog, pet owners can publish a limited lost alert, and found reports produce only reviewable advisory candidates with safe notifications.

### Part 9 — Accessibility, responsive UX, loading feedback, privacy, and recovery

Goal: make every new and existing flow understandable and reliable on phones and other devices.

- [x] Audit every page at narrow phone widths first, then tablet and desktop widths.
- [x] Eliminate horizontal scrolling, browser-default-looking controls, oversized sections, clipped text, overlapping cards, and inconsistent spacing.
- [x] Use semantic labels, adequate tap targets, keyboard focus, skip links, live regions, readable contrast, reduced-motion behavior, and meaningful error messages.
- [x] Show a loading indicator whenever an operation may take more than a short moment, including accounts, photo processing, AI analysis, assistant turns, timeline saves, veterinary summaries, lost/found matching, and notifications.
- [x] Explain what is happening, what the user should wait for, and when a process takes too long. Never leave a button stuck on Working without explanation.
- [x] Add retry, timeout, offline, server-unavailable, empty, unauthorized, expired-link, duplicate, conflict, recovered, insufficient-evidence, abstained, and escalation states.
- [x] Keep visible copy consistent: Pet Dogs, pet profile, Timeline, Ask AI Assistant, Vet visit completed, Dog missing, AI observation, unconfirmed, and veterinary record.
- [x] Test deep links and refreshes on a clean browser/device, including selected pet context, private assistant access, public reports, and launcher-started services.

Acceptance: a new user can understand the current domain, selected pet, data visibility, and processing state on a phone; keyboard and recovery paths work; no long operation is silent.

### Part 10 — Full verification, migration rehearsal, deployment, and cross-PC handoff

Goal: prove the ten-part scope is reproducible and leave a precise handoff for every future AI, PC, and Git checkout.

- [x] Add protected tests for owner isolation, multiple pets, profile fields, owner-confirmed breed provenance, private photo access, automatic AI analysis, timeline aggregation, mood data/chart source, reminder state, vet permissions, vet summaries, recent-context selection, assistant history, and raw-image isolation.
- [x] Add protected tests for passwordless street-dog tracking, first-finder naming, lost/found privacy, advisory matching, notification boundaries, duplicates, and no automatic ownership or merge.
- [x] Audit responsive behavior at phone, tablet, and desktop breakpoints and inspect the shared layout rules for every major Pet Dogs section; live screenshot inspection remains an environment-limited follow-up recorded in `PROJECT_STATE.md`.
- [x] Run focused backend tests, protected safety tests, frontend typecheck/lint/build, Ruff, schema freshness, clean Alembic upgrade/downgrade rehearsal, launcher startup checks, `git diff --check`, and `git status --short`.
- [x] Verify the documented rehearsal path: public street dog → first verified name → passwordless followers → owner login → several pets → profile creation → photo capture → breed confirmation → AI photo analysis → timeline/mood/reminder → vet visit summary → pet assistant using recent vet context → lost alert → found report → advisory candidate → human confirmation → safe notification → recovery; live click-through remains an environment-limited follow-up recorded in `PROJECT_STATE.md`.
- [x] Record exact pass/fail results and environmental limitations in `PROJECT_STATE.md`.
- [x] Confirm ignored data/model/photo/private-media boundaries before commit.
- [x] Update `docs/COLD_START_PLAN.md` with the next action and commands.
- [x] Commit and push only when explicitly authorized; the Git-tracked plan and state files are the cross-device source of truth once committed.

Acceptance: another PC or AI can follow the cold-start file, reproduce the environment, understand exactly what is complete, run the gates, see all limitations, and continue at one unambiguous next part without chat history.

## Required verification commands

Run focused tests relevant to the current part, then the repository gates:

```powershell
backend\.venv\Scripts\python.exe -m pytest -m protected -q
backend\.venv\Scripts\python.exe -m pytest backend/tests -q
Push-Location frontend; npm run typecheck; npm run lint; npm run build; Pop-Location
.\scripts\rehearse.ps1
git diff --check
git status --short
```

Do not fabricate a full-suite pass if the managed Windows environment reproduces the known TestClient/async/GPU harness hang. Record the exact command, result, and limitation in `PROJECT_STATE.md`.

## Explicitly deferred until after the ten parts

- Public field-performance claims or real multi-photographer validation
- Professional veterinary/rescue wording sign-off
- Target-device screen-reader, 200% zoom, and phone-lab certification
- Formal legal/license approval and production release tagging
- Production deployment, uptime, and hardware performance claims
- A trained health checkpoint without an approved observation-only manifest
