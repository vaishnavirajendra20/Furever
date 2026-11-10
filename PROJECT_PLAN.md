# Furever — 10-part private pets and community registry implementation plan

This is the authoritative forward implementation plan. It replaces the previous eight-part
hackathon showcase checklist. Existing code is baseline material to audit and migrate;
existing behavior is not complete for this plan until its acceptance criteria and tests pass.

Read this with `AGENTS.md`, `PROJECT_STATE.md`, and `docs/COLD_START_PLAN.md`. The cold-start
document is written for a new AI or teammate on another PC and does not rely on chat history.

## Product promise

Furever has two related but separate experiences:

1. The Community Registry lets people find, report, follow, and care for shared street-dog
   identities without requiring a private pet profile.
2. My Dogs lets an authenticated owner manage multiple separate private pet profiles,
   including care history, the observation-only assistant, and lost-dog alerts.

Lost & Found is a controlled bridge between these experiences. Visual similarity is advisory;
it never transfers ownership or publishes private data automatically.

## Non-negotiable boundaries

- A street dog is a shared registry identity, not owned by the first finder.
- The first verified contributor may propose the canonical street-dog name; later users may
  add aliases or corrections but cannot freely rename the dog.
- Street-dog reporting, searching, and basic tracking remain possible without a private owner
  account.
- Passwordless street-dog tracking uses revocable secure links or one-time verification; it
  must not create unrestricted anonymous editing accounts.
- A private owner account can manage many private dog profiles. The password belongs to the
  owner account, never to an individual dog.
- Private dog records, medical details, assistant history, and contact information are private
  by default and are never copied into the public registry automatically.
- Lost/found similarity produces a possible match only. Owner or trusted reviewer confirmation
  is required before contact, recovery, or any profile link.
- Precise location is opt-in for private workflows and remains approximate/public-safe in the
  community registry and lost-dog alerts.
- The assistant receives structured observations and approved record text only. It never
  receives image bytes, image paths, source URLs, or base64.
- Health output uses visible observation, possible concern, uncertainty, and escalation
  language. It never diagnoses, prescribes, gives dosage instructions, or downgrades a
  deterministic red flag.
- The health predictor abstains until an approved observation-only manifest and checkpoint
  exist. Disease labels must never be converted into visible-sign labels.
- Use synthetic/demo data for the hackathon. Never commit private photos, credentials,
  archives, queues, runtime databases, or model weights.

## Domain and identity model

```text
OwnerAccount (password/authentication)
├── PrivateDog: Bruno
│   ├── private photos, records, assistant history, reminders
│   └── lost-dog cases
├── PrivateDog: Luna
└── PrivateDog: Max

RegistryDog (shared public/community identity)
├── sightings, reference photos, aliases, observations, care events
├── naming claim and audit history
└── passwordless followers / contributor subscriptions

LostDogCase (private owner-owned case)
└── FoundReport → advisory candidates → human confirmation → notification
```

The current legacy `dogs` table is one dog per login. Part 1 must design a safe migration to
`owner_accounts` plus `private_dogs`, preserving all existing dog-scoped records by assigning
each legacy dog to an owner account with one private dog profile. Do not silently mix legacy
private records with `registry_dogs`.

## Sequential implementation parts

Every part is a gate. Do not mark a part complete because routes or tables exist; verify the
acceptance criteria, focused tests, migration behavior, and documentation.

### Part 1 — Cold start, architecture, and safe identity migration

Goal: a new AI or teammate can understand the two-domain model and implement it without
breaking existing private records or public registry safety.

- [x] Update handoff documents, route map, data-flow diagrams, and generated-contract policy.
- [x] Inventory every current `dogs.id` consumer: assessments, medications, visits, documents,
      scans, extractions, moods, veterinarian records, and assistant context.
- [x] Define `OwnerAccount`, `PrivateDog`, membership/permission, passwordless tracker,
      subscription, lost-case, found-report, candidate-match, and notification contracts.
- [x] Decide migration compatibility for local/demo accounts and document rollback/rehearsal.
- [x] Keep public `RegistryDog` and private `PrivateDog` as separate identities with no
      implicit merge.

Acceptance: the cold-start plan, schema contract, route ownership matrix, and migration design
are complete and another PC can reproduce the intended architecture.

### Part 2 — Owner accounts and My Dogs private area

Goal: one authenticated owner can securely manage multiple independent private dog profiles.

- [x] Add owner registration, login, logout, token expiry, and document the local
      password-reset/revocation boundary.
- [x] Migrate the current per-dog login model to owner account → private dog profiles.
- [x] Add create, select, edit, archive/delete, and profile-switching flows for multiple dogs.
- [x] Scope every private record/API query to the selected private dog and authorized owner or
      member; prevent cross-dog leakage.
- [x] Add caregiver/member permissions without exposing the owner password.
- [x] Preserve current private records and assistant history through the legacy bridge and
      clean migration path.

Acceptance: an owner can log in, see several separate dogs, switch profiles, and prove that
photos, records, assistant context, and history never cross between dogs.

### Part 3 — Unified camera capture and privacy-safe photo intake

Goal: every photo workflow can take a picture directly from a supported phone browser or
choose an existing file while retaining current privacy and review guarantees.

- [x] Extract existing camera-capable upload behavior into a reusable component.
- [x] Use it for street reports, registry matching, and private dog photos; the future lost
      alert and found-report pages are required to consume this component.
- [x] Provide camera/file choice, preview, retake, validation, downscaling, metadata removal,
      and clear unsupported-browser fallbacks.
- [x] Keep explicit pre-save confirmation and duplicate-safe canonical storage.
- [x] Never send the original image or storage path to the assistant.

Acceptance: each photo entry point works with direct camera capture and file fallback, shows
the exact preview before saving, and passes metadata/privacy/duplicate tests.

### Part 4 — Community tracking, contributors, and street-dog naming

Goal: multiple people can follow the same street dog without creating private ownership.

- [x] Add passwordless follower subscriptions using revocable secure links or one-time codes.
- [x] Keep anonymous reporting/search available while requiring attributable contributor
      identity for naming, identity confirmation, moderation, or sensitive actions.
- [x] Add notification preferences and unsubscribe/revoke flows.
- [x] Record the first verified naming proposal and its audit trail.
- [x] Allow aliases and correction requests without allowing arbitrary renames.
- [x] Apply abuse reports, moderation, rate limits, and privacy-safe contact handling.

Acceptance: several users can track one registry dog, receive updates, and see why its
canonical name is fixed, while no follower becomes the owner of that street dog.

### Part 5 — Private and public passports with context-safe history

Goal: existing passport/timeline strengths work for both domains without blending private
ownership records into shared community evidence.

- [x] Keep the public registry passport, sightings, provenance, approximate locations, review
      states, and follow-up comparisons intact.
- [x] Add the private-dog passport with owner-controlled photos, care notes, veterinary
      records, reminders, and sharing state.
- [x] Clearly label community, owner-entered, AI-assisted, and veterinary provenance.
- [x] Prevent public APIs from exposing private photos, records, precise locations, or owner
      contact information.
- [x] Make profile context explicit in every timeline and assistant link.

Acceptance: a presenter can open either passport and explain ownership, source, status, history,
and visibility without confusing a shared observation with a private record.

### Part 6 — Lost-dog alerts and private owner controls

Goal: an owner can safely publish a limited alert for one private dog.

- [x] Add lost-dog case creation, pause/close/recovered states, and audit history.
- [x] Let the owner choose which photos, markings, general area, and safe contact method are
      public.
- [x] Keep medical records, exact location, account identifiers, and private notes hidden.
- [x] Support updates, expiry, duplicate-alert prevention, and recovery confirmation.
- [x] Ensure marking a dog lost does not create or alter a public registry identity.

Acceptance: an owner can publish and close a safe lost alert while private profile data remains
protected and the case links only to the correct private dog.

### Part 7 — Found reports, advisory matching, and notifications

Goal: a finder can submit evidence and the system can connect a possible match to the owner
without automatic ownership claims.

- [x] Add a public found-dog report with direct camera/file capture, approximate location,
      date/time, notes, and optional contact preference.
- [x] Compare a found photo against eligible lost alerts using conservative reference evidence
      identity pipeline and explicit abstention states.
- [x] Show candidate, uncertain, different-dog, non-dog, and insufficient-evidence states.
- [x] Store match candidates and human decisions as append-only audit records.
- [x] Notify the owner only for a reviewable possible match; never expose private contact
      details before permission/confirmation.
- [x] If a public registry sighting is involved, create a reviewed link rather than an
      automatic merge.

Acceptance: a found report can produce a possible match and safe notification, while false
similarity, duplicate submissions, and unauthorized disclosure remain contained.

### Part 8 — Context-aware AI assistant and observation-only health safety

Goal: the assistant is available in every appropriate profile while preserving image isolation
and the health safety contract.

- [x] Refactor private assistant context from the current authenticated dog to the selected
      `PrivateDog` and owner-authorized records.
- [x] Preserve the existing anonymous/shared `RegistryDog` assistant path and history.
- [x] Add lost/found assistant support for markings, evidence organization, and uncertainty
      explanation, not diagnosis or ownership decisions.
- [x] Keep structured visible-sign taxonomy, evidence packets, provenance, review state,
      deterministic red flags, escalation, and abstention.
- [x] Block diagnosis, prescription, dosage, unsafe-delay, raw-image, path, URL, and base64
      leakage in every context.
- [x] Make outputs say visible observation, possible concern, uncertainty, next safe action,
      and when to seek veterinary/rescue help.

Acceptance: private, public, and lost/found assistant conversations use the correct context,
persist to the correct profile, pass protected tests, and never claim a diagnosis or downgrade
an urgent escalation.

### Part 9 — Integrated UX, permissions, accessibility, and recovery states

Goal: users can understand which domain they are in and recover from normal failures.

- [x] Add navigation for Community Registry, My Dogs, Lost & Found, login, and account settings
      without making login mandatory for public street-dog reporting.
- [x] Add profile switcher, selected-dog indicators, visibility labels, consent copy, and safe
      contact controls.
- [x] Cover loading, empty, retry, expired-link, unauthorized, possible-match, conflict,
      recovered, and escalation states.
- [x] Preserve skip links, labels, live regions, keyboard focus, reduced motion, and narrow
      layouts without horizontal scrolling.
- [x] Test private/public route guards and deep links on a fresh browser/device.

Acceptance: an unfamiliar user can complete public reporting, private profile management,
lost reporting, and found reporting without confusing ownership or visibility.

### Part 10 — Verification, migration rehearsal, demo, and cross-PC handoff

Goal: the ten-part implementation is reproducible, tested, and safe to continue on another
PC or by another AI.

- [x] Add protected tests for account isolation, multi-dog switching, tracker revocation,
      naming governance, lost/found privacy, match abstention, notification boundaries,
      camera metadata cleaning, and assistant image isolation.
- [x] Run focused registry/private/lost-found/assistant suites plus the protected safety suite.
- [x] Run Ruff, mypy, frontend typecheck/lint/build, schema freshness, clean Alembic migration,
      migration rollback rehearsal, `git diff --check`, and status review.
- [ ] Rehearse: public street dog → naming → followers → private login → multiple dogs →
      camera capture → assistant → lost alert → found report → advisory match → human
      confirmation → recovery.
- [x] Document the limits: health is observation-only, identity/lost matching is advisory and
      unmeasured in the field, and the demo uses synthetic data.
- [x] Update `PROJECT_STATE.md` after every material part and leave a clear next action.

Acceptance: another PC can follow `docs/COLD_START_PLAN.md`, reproduce the environment,
understand what is complete, run the gates, and continue without chat history.

## Required verification commands

Run focused suites relevant to the current part, then the repository gates:

```powershell
backend\.venv\Scripts\python.exe -m pytest -m protected -q
backend\.venv\Scripts\python.exe -m pytest backend/tests -q
Push-Location frontend; npm run typecheck; npm run lint; npm run build; Pop-Location
.\scripts\rehearse.ps1
git diff --check
git status --short
```

Do not fabricate a full-suite pass if the managed Windows environment reproduces the
documented TestClient/async hang. Record the exact command, result, and limitation in
`PROJECT_STATE.md`.

## Explicitly deferred until after this implementation

- Public field-performance claims or real multi-photographer validation
- Professional veterinary/rescue wording sign-off
- Target-device screen-reader, 200% zoom, and phone-lab certification
- Formal legal/license approval and production release tagging
- Production deployment, uptime, and hardware performance claims
- A trained health checkpoint without an approved observation-only manifest
