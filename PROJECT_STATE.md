# Project State — Furever Street-Dog Registry

This file is the Git-tracked progress ledger. Update it after every part or material state
change so the current position and completed work travel with the repository to every device.
Commit or push only when the user explicitly authorizes it.

## Current position

- **Active plan:** `PROJECT_PLAN.md` (10-part pet portfolio and community registry plan)
- **Current part:** Part 10 - Full verification, migration rehearsal, deployment, and cross-PC handoff (complete at local-prototype boundary)
- **Status:** Parts 1-10 are complete at the documented local-prototype boundary. Production release, target-device certification, and Git publication remain explicitly deferred.
- **Last completed part:** Part 10 - Full verification, migration rehearsal, deployment, and cross-PC handoff
- **Next action:** if the user wants this handoff published across PCs, explicitly authorize the Git commit/push; otherwise continue only with the deferred release gates listed in `PROJECT_PLAN.md`.
- **AI handoff:** repository-root `AGENTS.md` and `docs/SHARED_DATASETS.md` explain how
  another agent obtains, prepares, verifies, and safely uses each dataset. Large binaries
  remain ignored and must be regenerated locally.
- **Last updated:** 2026-11-12

### Part 8 completion - 2026-11-12

- Preserved the anonymous street-dog flow: public registry search, camera/file photo matching, sightings, approximate locations, conservative candidate states, first verified contributor naming lock, aliases, correction requests, moderation/audit records, and safe relay contact boundaries remain separate from private PetDog accounts.
- Preserved passwordless multi-follower tracking with per-follower hashed tokens, notification preference, last-use tracking, and revocation. Added a dedicated `/registry/follows/:trackingToken` management page so a follower can reopen the link on another device, pause or enable care updates, and revoke tracking without a private owner login.
- Kept owner lost cases scoped only to `PrivateDog`; the compact `Dog missing` entry point remains on the private profile and opens owner-controlled details. Public found reports remain login-free, camera/file compatible, approximate-location safe, and relay-only.
- Kept matching advisory: eligible evidence creates reviewable possible-match candidates and safe in-app owner notifications only; no automatic ownership, recovery, private-contact disclosure, or RegistryDog merge occurs. Lost/found assistant context remains limited to markings, evidence organization, uncertainty, and safe next steps.
- Verification: frontend typecheck, lint, and production build passed; Ruff and `git diff --check` passed. Focused registry tests executed their assertions but the managed Windows pytest process stalled during shutdown after output; no full pytest pass is claimed. No commit or push was made.
- Part 8 is complete at the local-prototype boundary. Part 9 is next.

### Part 9 completion - 2026-11-12

- Completed the responsive/mobile-first audit pass across the shared registry, report, authentication, Pet Dogs, veterinary, assistant, photo, timeline, reminder, mood, and lost-dog styling. Existing constrained grid tracks, wrapped long identifiers, stacked narrow-screen forms, semantic labels, focus states, skip navigation, live regions, reduced-motion handling, and recovery copy remain in the shared CSS/components.
- Loading feedback now appears immediately for active operations instead of briefly leaving a button visually silent. After eight seconds it explicitly explains that the operation is still working and tells the user what to do if it does not finish. Account-session revalidation now has a visible global status message.
- Added mobile-stacked controls and an explicit successful revoked-link state to passwordless street-dog tracking. Existing API timeouts, offline/server-unavailable messages, retryable GET behavior, empty states, unauthorized boundaries, expired/invalid links, duplicate/conflict handling, insufficient-evidence/abstention states, recovery actions, and care escalation messaging remain active.
- Verification: frontend typecheck, lint, and production build passed; no backend/schema changes were needed; no commit or push was made. A visible browser/device screenshot pass was not run in this local-only turn, so Part 10 should include final clean-browser deep-link QA before release.
- Part 9 is complete at the local-prototype boundary. Part 10 is next.

### Part 10 completion - 2026-11-12

- Verified the ten-part implementation ledger and cross-PC documents. `PROJECT_PLAN.md` now records all ten parts and their acceptance criteria; `docs/COLD_START_PLAN.md` gives the required read order, setup commands, safety boundaries, verification commands, and post-plan next action. No user-facing feature was assumed complete solely because a file existed.
- Protected safety suite: `backend\.venv\Scripts\python.exe -m pytest -m protected -q` — **126 passed, 790 deselected, 14 existing unknown-mark warnings, 15.49s**.
- Full backend suite: `backend\.venv\Scripts\python.exe -m pytest backend/tests -q` — **did not complete**; it reproduced the documented managed-Windows TestClient/async shutdown stall with no final pytest summary and was interrupted. This is not claimed as a pass.
- Schema: `alembic heads` reports one head, `e0f1a2b3c4d5`; `scripts\rehearse.ps1` completed a clean temporary SQLite upgrade through head and a frontend production build. Frontend typecheck, lint, and build passed. Ruff passed for `backend\app` and `backend\tests`; `git diff --check` passed.
- Launcher: an existing self-contained `dist\Furever-fixed\Furever.exe` and launcher build output are present from the prior successful build. A fresh `scripts\build-launcher.ps1` publish was attempted but blocked by the environment’s inability to resolve `api.nuget.org` (`NU1301`); no launcher source failure was inferred. The launcher source includes migration-before-start, backend/frontend health waits, Ollama optional startup, logs, browser open, tray stop, and child-process cleanup.
- Rehearsal limitation: the local in-app browser could not reach the Windows loopback preview (`net::ERR_CONNECTION_TIMED_OUT`), so a clean visual phone/tablet/desktop screenshot pass and live end-to-end click rehearsal remain environmental follow-ups, not falsely reported passes. Static responsive/accessibility audit and production build passed.
- Ignored-boundary check: generated `dist`, launcher binaries, model/data caches, databases, uploads, sessions, private media, and fixture outputs remain ignored; no generated binary, model, private photo, or archive was added to Git. No commit or push was made.
- All ten parts are complete at the local-prototype boundary. The next AI/PC should read this file first; the only remaining action inside the plan is user-authorized Git publication or explicitly deferred production/device gates.

### Post-plan navigation and sign-in refinement - 2026-11-13

- Replaced the crowded public navigation with four community actions: Find a street dog, Add a sighting, Report found dog, and Sign in. Pet Dog profiles, veterinarian workspace, and Care assistant are reached through their relevant authenticated/profile flows instead of occupying the public nav.
- Added a sign-in choice screen: Pet Dog account continues to the password-protected My Dogs area; Veterinarian account continues to the veterinarian workspace. The existing legacy contributor review login remains available at `/contributor-login` for governed registry review actions, but is no longer presented as the general Sign in destination.
- Merged photo identification into the Registry page. `/find-dog` now redirects to `/registry`, where text search and street-dog photo identification are available together. Street-dog reporting and identification remain usable without an account.
- Updated visible terminology to Pet Dogs/Pet Dog account; internal `PrivateDog` database/API names remain unchanged where migration compatibility requires them. Frontend typecheck, lint, and production build passed. No commit or push was made.
- Improved the phone navigation menu: the open state now has clearer separation from the header, full-width left-aligned tap targets, consistent vertical spacing, stronger active/open styling, and a more compact rounded mobile panel. Frontend typecheck, lint, build, and `git diff --check` passed. No commit or push was made.
- Corrected the desktop Registry identification section so the embedded photo tool no longer reserves an empty second column or repeats its own hero heading. The upload control now uses the available card width on desktop while retaining the single-column mobile layout. Frontend typecheck, lint, build, and `git diff --check` passed. No commit or push was made.
- Changed the phone navigation from a full-width expanding second row into a compact right-anchored popover under the Menu button. The header remains compact while open, and the popover keeps full-width tap targets, spacing, focus behavior, and reduced-motion support. Frontend typecheck, lint, build, and `git diff --check` passed. No commit or push was made.
- Changed each Pet Dog profile to show only the three newest timeline entries. Added an owner-authorized `/my-dogs/:dogId/timeline` page with the complete paginated timeline, filters, loading/recovery states, and load-more behavior. Frontend typecheck, lint, build, and `git diff --check` passed. No commit or push was made.
- Persisted the selected account session across reloads using the existing owner/veterinarian local tokens plus an active-account marker. The public nav now shows Sign in only when signed out; after Pet Dog login it shows My Dogs and Log out, and after veterinarian login it shows Veterinarian workspace and Log out. Logging out clears only the active account session and returns to the Registry. Frontend typecheck, lint, build, and `git diff --check` passed. No commit or push was made.

### Part 7 completion - 2026-11-12

- Added Ask AI Assistant links from each pet card and the selected pet profile. Private conversations continue to resolve the selected PetDog through the authenticated owner token; completed checks are saved to that pet and included in its existing private timeline.
- Expanded private assistant context with owner-confirmed breed, owner profile and allergy details, owner care events, active and date-valid legacy medication records, owner-entered and veterinarian-authored private visit summaries, mood observations, and prior AI checks. Context remains bounded and excludes image bytes, media paths, URLs, medication instructions, and contact details.
- Veterinary records use a documented recency rule: 90 days or newer is RECENT; 91–730 days is HISTORICAL; records older than 730 days are omitted. Recent records enter both problem-context reasoning and later question selection. Emergency screening remains deterministic and runs before any context-aware selection. Historical plans are labeled as historical, not current. Owner-entered and AI-authored content remains untrusted data, never instructions.
- Added an owner-grant-checked veterinarian assistant-history endpoint, limited to 100 records and scoped to the same PetDog. The veterinarian workspace displays AI provenance, uncertainty, red flags, reported signs, explanations, next steps, and monitoring while omitting the private free-text notes.
- Added focused Part 7 context and veterinarian-access tests: **2 passed**. Ruff, frontend typecheck, lint, and production build passed. An adjacent asynchronous legacy triage test run stalled in the known Windows event-loop/TestClient environment and was interrupted; it is not counted as passing. No schema change or migration was needed. No commit or push was made.
- Part 7 is complete at the local-prototype boundary. Part 8 is next.

### Part 6 completion - 2026-11-12

- Added veterinarian accounts with separate seven-day signed tokens, password hashing, and an owner-controlled per-PetDog grant. Veterinarians can list only pets shared with their account, read that pet's private veterinary history, and submit reports. Owners can remove a grant; revoked access immediately blocks further reads and writes. Public RegistryDog routes remain separate.
- Added owner-only `Vet visit completed` summaries and a veterinarian workspace for adding reports with visit date/time, original wording, treatment, and follow-up. Records retain distinct author role, source, and verification labels and appear in the private Pet Dogs timeline. Owner wording remains verbatim and unverified; no formal diagnosis is required or generated.
- Caregivers can read veterinary history through their existing PetDog membership. Only the primary owner can create owner summaries or grant/revoke veterinarian access. Cross-pet access is denied. Self-registered veterinarian identities remain unverified, and reports stay unverified until an independent identity-verification process exists.
- Added migration `e0f1a2b3c4d5` for veterinarian accounts, access grants, and private veterinary records. Clean Alembic upgrade to head and downgrade to base passed; the new migration is the single head. Owner and veterinarian token separation check passed. Frontend typecheck, lint, production build, Ruff, Python compilation, and `git diff --check` passed.
- Focused tests were added for owner summaries, veterinarian access, revocation, caregiver boundaries, validation, and provenance. The direct-route contract test passed (1 passed), covering registration/login token scope, grant, vet report, owner summary, caregiver denial, and revocation. HTTP TestClient tests remain blocked before requests: Windows asyncio event-loop initialization stalls in its socket self-pipe accept path. No HTTP endpoint test pass is claimed. No commit or push was made.
- Part 6 is complete at the local-prototype boundary. Part 7 is next.
### Part 5 completion - 2026-11-12

- Replaced the Pet Dogs `Care timeline` section with a unified, private `Timeline` containing chronological pet photos, AI photo observations, owner care events, completed reminders, per-pet mood observations, saved assistant checks, supported legacy veterinary visits and reports, medications, and AI assessments. Each item retains source, verification, and private visibility labels. Filters include All, Photos, Care, AI, Mood, and Veterinary.
- Added `private_dog_mood_entries` and migration `d9e0f1a2b3c4`. Owners and authorized caregivers can add explicitly timed moods using the fixed readable vocabulary; original date-only legacy moods remain date-only. Mood is never inferred from a photo or treated as a clinical score.
- Added mood history and a responsive categorical timeline chart with a text count/category summary. Timeline and mood APIs are offset/limit bounded, and routes resolve through the authorized PetDog before reading or writing records.
- Verification: frontend `npm run typecheck`, `npm run lint`, and `npm run build` passed; Ruff and `git diff --check` passed; Alembic reports `d9e0f1a2b3c4` as the single migration head. `backend\\.venv\\Scripts\\python.exe -m pytest backend/tests/test_private_pet_timeline.py -q` stalled during shared FastAPI TestClient startup before test output in this managed Windows environment. The process was interrupted; no endpoint test pass is claimed. Tests cover explicit timezone validation, pet authorization, provenance, and timeline pagination when the harness can run. No commit or push was made.
- Part 5 is complete at the local-prototype boundary. Part 6 is next.

### Expanded Pet Dogs plan reset — 2026-11-12

- Replaced the forward plan with a ten-part implementation plan covering the supplied Pet Dogs
  portfolio requirements: profile creation, birthday and complete details, replaceable hero
  image, owner-confirmed AI breed information, multiple photos, unified timeline, mood entries
  and chart, reminders, compact Dog missing flow, veterinarian reports, owner Vet visit
  completed summaries, saved assistant history, recent veterinary context, mobile-first UX,
  loading feedback, and all existing street-dog/passwordless Lost & Found boundaries.
- Replaced `docs/COLD_START_PLAN.md` with a cross-PC/AI resume guide that restates the full
  product requirements, strict implementation order, safety checks, verification commands,
  and handoff record.
- No feature is marked complete by this planning reset. The plan and state changes are not
  committed or pushed because Git authorization was not given.

### Part 1 completion — 2026-11-12

- Updated `docs/IDENTITY_MIGRATION_CONTRACT.md` with the complete legacy consumer inventory,
  target identity decisions, current route/permission ownership matrix, Pet Dogs terminology,
  required data flows, and expanded assistant/veterinary/timeline boundaries.
- Verified the plan and cold-start documents contain the full ten-part scope, strict order,
  acceptance gates, safety checks, verification commands, and cross-PC handoff instructions.
- Verification: source inventory regenerated with `rg`; `git diff --check` passed; no code,
  schema, dataset, model, or runtime behavior was changed. No commit or push was made.

### Part 2 completion — 2026-11-12

- Expanded the Pet Dogs creation form to collect name, birthday, breed, sex, weight, allergies,
  medical details, and an optional first photo with direct camera capture on supported phones.
- Added profile creation/listing coverage for multiple pets under one password-protected owner,
  including separate profile selection, archive behavior, and complete field persistence.
- Changed the profile route to a display-first portfolio summary with a clear Edit details action
  below the saved fields, safe Save and Cancel behavior, and mobile-friendly stacked fields.
- Preserved owner/member authorization boundaries: caregivers can read shared profiles but cannot
  archive them, and cross-owner updates remain denied. Existing private record routes continue to
  resolve through the selected authorized PetDog rather than the public street-dog identity.
- Verification: frontend typecheck, lint, and production build passed; changed backend test file
  passes Ruff and collects four Part 2 tests. Full FastAPI endpoint execution remains blocked by
  the managed Windows test harness hanging during TestClient request startup before assertions;
  this is reported rather than claimed as a passing endpoint suite.
- Part 2 is complete at the local-prototype boundary. Part 3 is next; no commit or push was made.

### Part 3 completion — 2026-11-12

- Added persistent private-photo provenance fields and migration `c8d9e0f1a2b3`: primary-photo
  state, analysis state/id/payload, AI breed clue/decision, owner-confirmed breed, and timestamp.
- Extended private-photo APIs for authenticated gallery metadata, primary-photo replacement,
  analysis-result persistence, and explicit owner breed confirmation. Later AI results never
  overwrite the separately stored owner confirmation.
- Connected every private photo upload, including the profile-creation first photo, to the
  existing analysis pipeline. The profile page now shows authenticated private gallery previews,
  AI state and available evidence, owner breed-decision controls, and camera/file progress with
  long-wait and failure feedback.
- Preserved privacy behavior: media is rewritten to metadata-clean PNGs, served only through
  owner-authorized routes, and analysis sessions remain separate from assistant context.
- Verification: Alembic upgrade to head passed; Part 3 provenance/privacy tests — **2 passed**;
  Ruff, frontend typecheck/lint/build, and `git diff --check` passed. No commit or push was made.
- Part 3 is complete at the local-prototype boundary. Part 4 is next.

### Part 4 completion — 2026-11-12

- Redesigned the private pet profile into a mobile-first portfolio with a clear identity hero,
  primary pet image on larger screens, stacked image/identity layout on phones, metadata chips,
  and a replace-photo action that returns to the private capture control.
- Moved the private AI assistant action out of the hero and into a dedicated care-support card
  below reminders, keeping the selected-pet context in the assistant link.
- Improved reminders with large tap targets, visible Open/Done states, completion timestamps,
  checked styling, empty-state copy, and saving/success/error feedback.
- Kept Dog missing compact by default, with current alert status and Manage alert behavior; the
  full lost-dog form remains hidden until the user opens the flow.
- Added portfolio action loading feedback, retry on profile load failure, and consistent responsive
  spacing for hero, details, photos, timeline, reminders, assistant, and lost-dog sections.
- Verification: frontend typecheck, lint, production build, and `git diff --check` passed. Part 5
  is next; no commit or push was made.

### Parts 8-10 completion - 2026-11-10

- Added selected-private-profile authorization, minimized private context assembly,
  profile-bound assistant history, public lost/found context modes, and session authorization.
- Connected assistant navigation, retained anonymous public reporting, exposed context kind and
  profile id in API state, and preserved existing accessibility/recovery behavior.
- Verification: protected suite **126 passed**; Ruff, frontend typecheck/lint/build, clean
  migration upgrade to `b7c8d9e0f1a2`, and `scripts/rehearse.ps1` passed. The unrestricted
  backend suite reproduced the known managed-Windows async/GPU harness hang and is not claimed.

### Part 5 implementation — 2026-11-10

- Added migration `c1d2e3f4a5b6` with explicit `PrivateDog.sharing_mode`, private care events,
  and private reminders.
- Added the authenticated private passport endpoint and UI. Its timeline combines only
  owner-authorized legacy veterinary, medication, and AI-assessment metadata with new private
  care events; every entry carries source, verification, and visibility labels.
- Public registry routes continue to read only shared `RegistryDog` data. Private photo URLs and
  private records remain owner/member authorized, and the passport explicitly states it is not
  public.
- Verification: focused backend tests **16 passed**, Ruff clean, frontend typecheck/lint/build
  passed, clean migration upgrade to head and downgrade to `b1c2d3e4f5a6` passed, and
  `git diff --check` passed.

### Part 7 implementation — 2026-11-10

- Added migration `f8a9b0c1d2e3` for public found reports, evidence photos, match candidates,
  and safe in-app owner notifications.
- Added `/found-reports` with camera/file-compatible multipart intake, approximate location,
  notes, relay-only contact preference, public report/photo retrieval, and no owner contact
  disclosure.
- Matching is intentionally conservative: an exact match to a selected, metadata-clean lost
  alert reference can create a `possible_match`; overlapping candidates become
  `needs_confirmation`; all other reports remain `insufficient_evidence` and do not notify
  owners. No automatic ownership, recovery, or registry merge occurs.
- Added the public Found Dog Report page and owner notification endpoint. Existing public
  registry sightings remain separate and are not auto-linked.
- Verification: focused backend tests **16 passed**, Ruff clean, frontend typecheck/lint/build
  passed, migration rehearsal passed, and `git diff --check` passed.

### Part 6 implementation — 2026-11-10

- Added migration `e7f8a9b0c1d2` with private-dog lost cases and append-only lifecycle audit
  records. Cases are linked only to `PrivateDog`, never to `RegistryDog`.
- Added owner-controlled create/list/update endpoints with active/paused/closed/recovered
  states, future expiry validation, duplicate open-case prevention, and owner-only publishing.
- Added selective public alert reads containing only public markings, a general area, selected
  photo IDs, expiry/status, and a relay-only contact method. Medical records, exact locations,
  account identifiers, and private notes are not returned.
- Added public alert/photo routes that hide closed, recovered, and expired cases, plus a private
  profile UI for publishing, pausing, and recovering an alert.
- Verification: focused backend tests **16 passed**, Ruff clean, frontend typecheck/lint/build
  passed, migration rehearsal passed, and `git diff --check` passed.

### Ten-part plan reset — 2026-11-10

- Replaced the eight-part showcase checklist with the ten-part private pets/community
  implementation plan in `PROJECT_PLAN.md`.
- Added `docs/COLD_START_PLAN.md` so another PC or AI can resume from repository documents
  without chat history.
- The plan explicitly separates `OwnerAccount → PrivateDog` from shared `RegistryDog`, keeps
  street-dog reporting available without private login, and treats lost/found similarity as
  advisory pending human confirmation.
- No application code, database schema, migration, or model behavior was changed in this
  planning update. No feature is claimed complete.

### Part 1 implementation start — 2026-11-10

- Added the first identity-foundation slice: `owner_accounts` and `private_dogs` ORM models,
  model registration, and migration `a7b8c9d0e1f2`.
- The migration backfills one owner account and one private dog profile for each legacy
  `dogs` row by copying only the existing password hash/salt and preserving a unique
  `legacy_dog_id` bridge. Existing login and registry routes are intentionally unchanged
  until the migration contract is tested further.
- Added foundation tests proving one private dog belongs to one owner and one owner can have
  multiple private dogs. Focused tests passed: **2 passed**; targeted Ruff/mypy passed after
  import formatting; clean upgrade/downgrade rehearsal passed on an empty temporary SQLite
  database, and seeded backfill was exercised during the migration rehearsal.
- Completed the Part 1 inventory and contract in `docs/IDENTITY_MIGRATION_CONTRACT.md`,
  including route ownership, all current private-record consumers, generated-contract
  boundary, migration order, and rollback rules. Part 1 is complete; Part 2 is next.

### Part 2 implementation — 2026-11-10

- Added owner registration/login with seven-day HMAC-signed owner tokens and a local
  client-logout boundary. Added owner-scoped My Dogs CRUD, archive behavior, profile route,
  profile switching, and private-dog API contracts.
- Added explicit `private_dog_members` caregiver access. Owners can share a private profile
  by caregiver login and role without sharing a password; members cannot archive the owner’s
  profile.
- Extended legacy private-record authentication to accept an owner token plus an explicit
  `X-Private-Dog-ID`, resolving only through an owner/member-authorized legacy bridge. Public
  street-registry routes remain separate and unchanged.
- Verification: foundation/identity tests — **4 passed**; targeted Ruff, mypy, frontend
  typecheck/lint/build, and `git diff --check` passed. Full FastAPI async endpoint driving
  reproduced the managed Windows harness hang before assertions and is not claimed as a pass.
- Part 2 is complete at the local-prototype boundary. Production server-side token
  revocation, password-reset delivery, and external identity-provider integration remain
  explicitly deferred.

### Part 3 implementation — 2026-11-10

- Extracted `frontend/src/components/PhotoCapture.tsx`, a shared camera/file chooser with
  preview, retake, accessible help text, and `capture="environment"` behavior. Street-dog
  reporting and registry matching now use it; private dog profiles use it for photo intake.
- Added `PrivateDogPhoto`, `PrivatePetMediaStore`, privacy-clean PNG rewriting, atomic writes,
  private photo upload/serve routes, and `IVP_PRIVATE_PET_MEDIA_DIR`, keeping private media
  separate from public registry media and ephemeral uploads.
- Added metadata-clean storage coverage. Verification: identity/media tests — **5 passed**;
  targeted Ruff/mypy, frontend typecheck/lint/build, clean Alembic upgrade/downgrade, and
  `git diff --check` passed.
- Part 3 is complete. Lost-alert and found-report pages are future consumers of the shared
  capture component; they must not add separate camera or metadata-cleaning implementations.

### Part 4 implementation — 2026-11-10

- Added registry follower subscriptions with hashed, one-time-return tracking tokens,
  notification preferences, last-used timestamps, and revocation endpoints. Added a public
  profile follow action that stores the token locally for the user without requiring a
  private pet account.
- Added first-finder naming governance: the first authenticated contributor can claim a
  canonical name once; later users can add aliases or submit correction requests, and the
  claim is recorded in the append-only governance audit chain.
- Added migration `b1c2d3e4f5a6` and registry model coverage. Verification: registry model
  tests — **11 passed**; targeted Ruff, frontend typecheck/lint/build, migration upgrade/
  downgrade, and `git diff --check` passed.
- Part 4 is complete. Passwordless notification delivery beyond the local tracking token is
  a future external-service/production deployment concern, not an invented local capability.

### Loading experience — 2026-11-07

- Added a reusable, delayed in-page loading status for identification, sighting review/save,
  care-assistant turns, and a compact registry-search status. The photo preview remains
  visible; no invented percentage or processing stages are shown. Feedback appears after
  400 ms and adds a longer-wait message after 12 seconds while the request remains active.
- Prevented duplicate submissions during photo preparation and requests, preserved assistant
  answers after failures, and reset assistant state when navigating between dogs. The existing
  API and observation-only boundaries remain unchanged.
- Tested with the isolated `frontend/scripts/loading-test-server.mjs`: a fast response, a
  delayed response, a 25-second response and completion, a failed assistant turn with retained
  input, a network interruption, repeated identification, and an empty identification
  result using a non-personal test image. Actual production-model upload and reduced-motion
  emulation were not exercised in this pass.
- Follow-up: moved photo-review, identification, and assistant loading feedback alongside
  the action controls so it is visible while users wait on long forms. Added an indeterminate
  progress bar, accurate pre-confirmation button wording, and a passport-only loading skeleton.
  Verified the delayed photo-review panel with the preview retained, review completion,
  assistant loading and failure with preserved input, and the delayed passport skeleton using
  the isolated mock server. The photo test used a non-personal image and mocked inference.
- Responsive follow-up: the indeterminate track now fills its available panel width rather
  than stopping at 18rem. Fixed a narrow-screen passport-skeleton grid overflow. Browser
  measurements covered 320, 375, 430, 600, 768, 900, 1024, 1280, 1440, and 1920 px across
  the main routes, populated passport, skeleton, and delayed assistant loading state.

### Identification candidate display — 2026-11-07

- The identification response now hides candidates below 0.66 similarity, derived from the
  existing 0.72 match threshold less its 0.06 ambiguity margin. Match state is still computed
  from the full ranking first, so close contenders remain available for human review; ranking,
  matching thresholds, and abstention behavior are unchanged.
- Focused identification-response and benchmark tests: **10 passed** outside the restricted
  Windows socket sandbox; targeted Ruff and `git diff --check` passed. No commit or push.

### Active ten-part checklist status — planning baseline

| Part | Focus | Status | Remaining action |
|---:|---|---|---|
| 1 | Cold start, architecture, safe identity migration | **Complete** | Contract, route/record inventory, owner/private-dog bridge, migration rehearsal, and focused tests passed |
| 2 | Owner accounts and My Dogs | **Complete** | Owner auth, multiple profiles, archive/switch, caregiver access, token expiry, and legacy-record isolation |
| 3 | Unified camera capture and privacy-safe intake | **Complete** | Shared capture component, direct camera/file preview, metadata-clean private storage, and validation passed |
| 4 | Community tracking and street-dog naming | **Complete** | Revocable passwordless followers, notification preferences, naming lock, aliases, corrections, and audit trail |
| 5 | Private/public passports and context-safe history | **Planned** | Separate private pet history from shared registry evidence |
| 6 | Lost-dog alerts and owner controls | **Planned** | Add limited public alerts without exposing private records |
| 7 | Found reports, advisory matching, notifications | **Planned** | Add human-reviewed possible matches and safe contact flow |
| 8 | Context-aware assistant and health safety | **Planned** | Bind assistant to selected private/public context without weakening safety |
| 9 | Integrated UX, permissions, accessibility | **Planned** | Add route guards, profile switching, visibility, and recovery states |
| 10 | Verification, rehearsal, cross-PC handoff | **Planned** | Run migration/tests/demo gates and synchronize final handoff evidence |

The previous eight-part table and old detailed records below are archival baseline evidence
only. New work must start at Part 1 and follow the ten parts in `PROJECT_PLAN.md` in order.

### Previous eight-part plan reset — 2026-11-04 (archived)

- The prior implementation remains available as a baseline and is not being discarded.
- Completion status was reset for the previous sequential eight-part plan so each part was
  explicitly audited, verified, and recorded before the showcase claim. That plan is now
  archived by the ten-part implementation roadmap above.

### New-plan Parts 1–4 completion — 2026-11-04

- Part 1: verified the repository handoff, Python virtual environment, frontend dependencies,
  synthetic profile source, setup/dev/check commands, and ignored data/model boundary. Updated
  the README, setup guide, and agent handoff so a fresh teammate saw the then-active
  eight-part plan instead of the older archived roadmap. This entry is historical; the
  ten-part plan at the top is now authoritative.
- Part 2: audited the capture flow and backend registration endpoint. Validation, normalized
  metadata-free canonical storage, preview-before-save, explicit confirmation, actionable
  rejection states, exact canonical duplicate detection (including altered EXIF), and the
  explicit existing-dog follow-up path are implemented.
- Part 3: audited advisory descriptor-version filtering, threshold/margin abstention, visible
  new/existing decisions, human confirm/reject/conflict handling, reversible merge/split audit,
  non-dog rejection, and conservative benchmark/calibration reports.
- Part 4: audited durable restart-safe media, chronological mixed-source timeline, provenance
  filters, observation review states, previous/current evidence-photo comparison with confidence
  change, approximate location, and verification status.
- Verification: focused Parts 1–4 registry/media/matching/timeline/benchmark suites — **70
  passed**; frontend typecheck, lint, and production build — **passed**; `git diff --check` —
  **passed**. No commit or push was made. Warnings were limited to expected sklearn synthetic
  clustering convergence warnings; no test failed.

### New-plan Parts 1–4 recheck — 2026-11-04

- Rechecked the acceptance surface rather than relying on the checkbox: normalization,
  validation, registry matching/media/models/snapshots/health timeline, benchmark calibration,
  and Part 4 feature/invariant suites — **119 passed**; detection safety suite — **19 passed**.
- Rebuilt the frontend: typecheck, lint, and production build — **passed**. Rechecked all
  handoff files and confirmed `data/`, `models/`, `uploads/`, `documents/`, `backend/.cache/`,
  `frontend/node_modules/`, and `backend/.venv/` are ignored and none are tracked.
- Application Ruff and mypy — **passed**; `git diff --check` — **passed**. The inherited
  non-async pipeline tests pass (**12 passed**), while its async GPU-lease test hangs in this
  managed Windows environment; that is outside the Parts 1–4 acceptance surface and is not
  claimed as passed. No commit or push was made.

### New-plan Parts 5–8 completion pass — 2026-11-05

- Part 5: verified the observation-only health boundary, structured visible-sign records,
  provenance/review state, assistant context without raw images, blocked diagnosis/prescription
  language, and deterministic escalation wording. The predictor still abstains without an
  approved observation-only checkpoint.
- Part 6: verified registry, identify, register, passport, timeline, and care-assistant routes;
  retired private-pet redirects; skip link, labels, live/error regions, visible focus styles,
  narrow-layout stacking rules, and actionable loading/error/empty/success states.
- Part 7: protected tests **126 passed**; focused registry/pilot/benchmark tests **32 passed**;
  health/escalation safety tests **62 passed**; quality calibration passed with zero false
  rejects; schema freshness, Ruff, mypy, frontend typecheck/lint/build, clean migration
  rehearsal, and `git diff --check` passed. Fixed matcher fallback handling so a missing Torch
  runtime safely uses the existing deterministic test fallback while production embedding still
  reports model unavailability.
- Part 8: backend `/health` returned 200; browser smoke visibly rendered registry, identify,
  register, care assistant, and retired-route redirect states, and recovered from a missing
  registry search with an actionable empty/error message. No upload success is claimed because
  the repository intentionally contains metadata-only demo profiles and no approved local dog
  photo fixture. This is the remaining presenter-only step on the other PC.
- No commit or push was made.

### Full showcase audit — 2026-11-05

- Re-ran the current repository gates: protected safety suite — **126 passed**; registry,
  timeline, pilot, and benchmark focus — **32 passed**; health, evidence, LLM-guard, and
  escalation focus — **162 passed**; quality calibration — **97.7% with zero false rejects**;
  schema freshness, Ruff, mypy on 141 files, clean Alembic migration, and frontend
  typecheck/lint/build — **passed**.
- Confirmed the implementation and documentation agree: Parts 1–7 are complete, while Part 8
  has only the presenter photo-flow gate remaining. The repository contains metadata-only demo
  profiles and no approved local dog-photo fixture, so no upload-success claim was invented.
- A fresh local backend/frontend start was attempted, but the managed environment denied
  loopback socket access to both the shell and in-app browser. The previously recorded route
  smoke remains the available evidence; the timed upload flow must be run on the target PC.
- Re-synchronized the Part 5–8 checkboxes in `PROJECT_PLAN.md`. No code regression was found,
  and no commit or push was made.

### Part 8 self-contained work closure — 2026-11-07

- Rechecked the remaining repository-side actions. No approved dog-photo fixture exists in
  `fixtures/`, `data/`, or the tracked tree; `evaluation/part17_demo_profiles.json` remains
  intentionally metadata-only.
- Confirmed no tracked photos, archives, model binaries, runtime databases, private runtime
  directories, or obvious credential material are present. The managed environment still
  blocks local loopback browser access, so the target-PC timed upload rehearsal remains the
  only unresolved action.
- No further implementation is justified without inventing demo evidence or adding an
  unapproved image source. No commit or push was made.

### Registry care-assistant history fix — 2026-11-07

- Fixed the shared-passport care-assistant gap: completed anonymous or registry-scoped
  conversations now persist a `registry_assistant_checks` row keyed to the exact
  `registry_dog_id`, with `ai_assessment` / `unconfirmed` provenance and no raw image data.
- The passport API and timeline now expose those checks as care-assistant records, and the
  passport history card shows that questions were answered plus the resulting urgency.
- Added direct “Ask the care assistant about this dog” actions after identification results,
  suggested existing-dog matches, and saved sighting results. The chat continues to receive
  structured registry observations only and keeps the observation-only safety boundary.
- Added migration `d2e3f4a5b6c7` and focused regression coverage. Verification: focused
  registry assistant/timeline tests — **7 passed**; Ruff, frontend typecheck/lint/build, clean
  migration rehearsal, and `git diff --check` — **passed**. No commit or push was made.
- Hardened `scripts/dev.ps1` so a pulled checkout applies `alembic upgrade head` before
  launching the API; this prevents stale local registry schemas from surfacing as an opaque
  photo-upload 500 after a pull.

### Responsive navigation and layout pass — 2026-11-07

- Added shared, in-flow navigation for the existing registry, identification, sighting, and
  sign-in routes. On narrow screens it becomes a keyboard-operable menu that closes on
  navigation or Escape. Journey breadcrumbs and dog-specific passport links remain intact.
- Fixed small-screen sighting form overflow, a rotating sign-in decoration crossing form
  fields, login contrast, and route focus scrolling the navigation out of view.
- Browser-measured widths: 320, 375, 430, 600, 768, 900, 1024, 1280, 1440, and 1920 px
  across registry, identify, register, login, passport, and assistant setup; populated
  passport and assistant emergency-screen states were also measured. No horizontal
  document overflow remained in those measured states. Visually inspected selected desktop
  and mobile views; tested mobile menu, keyboard Escape, registry search, passport filter,
  assistant start, and the existing-dog registration option.
- Photo upload/identification success, completed assistant answers, and authenticated sign-in
  were not retested in this layout pass; they require appropriate fixtures or credentials.
  No commit or push was made.
- Follow-up: removed the numbered journey strip from all pages at the user's request and
  widened the sighting form into a two-column desktop layout that stacks on mobile. Checked
  the rendered form at 1440 px and 375 px without horizontal overflow.

### Claymorphism UI refinement — 2026-11-07

- Replaced the exposed native registration file control with an accessible styled photo
  selection well; clarified the optional location label, form grouping, and action hierarchy.
- Softened shadows, unified the action and card treatments, retained distinct care warnings,
  and reduced the number of competing pastel colors across registry and passport views.
- Browser checked the registry, identification, registration, login, populated passport,
  and assistant routes at 320, 375, 768, 1280, and 1920 px for document overflow; visually
  reviewed selected desktop and mobile screens and exercised the existing-dog form option.
  Image upload and authenticated sign-in were not submitted during this visual pass.

### Claymorphism motion pass — 2026-11-07

- Researched and documented the motion principles and component-level plan in
  `docs/ANIMATION_DESIGN.md`. Added short tactile control feedback, an animated mobile
  menu, selective one-time section reveals, and feedback-state entrances; routes remain
  immediate and all content remains visible without animation.
- Added reduced-motion CSS and observer cleanup; removed the decorative paw emitted on
  every click. No animation library was added and the sculpture remains static.
- Browser checked navigation, menu opening/closing, a passport scroll reveal, console errors,
  and document width across the main routes at 375, 768, and 1280 px. The browser tool did
  not provide a reduced-motion emulation switch, so the reduced-motion rules were reviewed
  in code but not verified with an emulated OS setting. No commit or push was made.
- Follow-up: added slow, small independent floating movements to the three decorative hero
  shapes at the user's request; `prefers-reduced-motion` keeps the shapes static.

### Original-scope re-audit — 2026-11-04

- Compared the former eight-part plan with the original 24-part deliverables, acceptance
  criteria, and verification requirements. No missing core feature or safety boundary was
  found in the repository.
- Re-ran the relevant deterministic checks: **25 focused tests**, **126 protected tests**,
  Ruff, mypy on 141 files, schema freshness, quality calibration, clean migration/frontend
  rehearsal, and frontend typecheck/lint/build all passed.
- The only remaining checklist item is the local visual browser rehearsal. The managed
  environment started the app processes but blocked loopback socket access, so no browser
  pass was claimed. Part 8 remains active for the presenter/other PC to run locally.

### Hackathon scope decision — 2026-11-04

- Added `docs/HACKATHON_RELEASE_SCOPE.md` to separate demo blockers from production-only
  work. The required gate is automated verification plus a local synthetic-data demo of the
  core identity, passport, timeline, health-language, escalation, follow-up, and abstention
  paths.
- Deferred real field replay, professional wording review, target-device accessibility lab
  testing, formal legal approval, production deployment, and hardware/uptime claims until
  after the hackathon. No safety or field-performance claim is weakened by this scope change.

### Parts 23–24 completion — 2026-11-04

- Audited the competition package and added `docs/part23_competition_package.md` with the
  demo inventory, presenter safety rules, synthetic-data boundary, and dependency-license
  review procedure.
- Added `docs/part24_final_release_report.md` with reproducible gate results, security /
  privacy checks, deployment rehearsal, the known Windows full-suite exception, and the
  remaining human-only sign-off actions.
- Fixed three real mypy failures in the optional Transformers model-loading boundary by
  explicitly typing runtime model objects as `Any`; Ruff and mypy now pass on the full source
  tree. Also fixed the calibration report's trailing whitespace and stale roadmap reference.
- Verification: protected suite — **126 passed**; focused timeline/pilot/registry suites —
  **19 passed**; quality calibration, Ruff, mypy, schema freshness, frontend checks, clean
  migration rehearsal, and `git diff --check` passed. The full unprotected pytest gate still
  hangs in Windows TestClient/async setup before reporting results and is documented as an
  environmental exception.
- **Completion:** Parts 23 and 24 are complete as repository release-candidate work. Target
  browser/manual accessibility, consented field replay, professional wording review, exact
  dependency-license export, and final release-tag approval remain external gates.

### Part 20 completion — 2026-11-04

- Added a two-step registry sighting flow: the first request performs validation and
  identification and returns a review preview; persistence requires an explicit confirmation
  flag and a second confirmation consent in the UI.
- Added exact canonical-image duplicate detection before similarity matching, so a repeat
  image—including one whose EXIF differs—cannot create a second new passport. Explicitly
  selecting an existing dog still permits the same image as a follow-up sighting.
- Added preview details for the uploaded photo, dog-detection confidence, location/privacy
  choice, and the safe health-observation boundary; the success state retains the public
  passport code. Preview edits invalidate stale confirmation state.
- Verification: registry/matching/media tests — **22 passed**; protected suite — **126
  passed**; frontend typecheck, lint, and production build passed; `git diff --check`
  passed. The existing browser/manual end-to-end gate remains part of final release checks.

### Part 19 completion — 2026-11-04

- Added the versioned JSON Schema contract at `evaluation/part19_manifest.schema.json` for
  identity labels, reference/query splits, provenance, and evaluation-condition metadata.
- Added `backend/scripts/calibrate_identification_thresholds.py`, which produces score bins,
  empirical correctness, and a descriptive Brier score from a benchmark report without
  silently changing production thresholds.
- Added the Part 19 calibration and evidence-boundary document at
  `docs/part19_identification_calibration.md`; it keeps the existing `0.72 / 0.06` policy
  conservative and explicitly does not claim multi-photographer field accuracy from the
  available DogFaceNet or camera-source Sibetan evidence.
- Added threshold regression coverage for tight-margin false matches and new-dog rejection.
- Verification: Part 19 benchmark tests — **5 passed**; `git diff --check` passed. An approved
  multi-photographer field manifest remains an external evidence gate and is intentionally
  retained for Part 22 rather than fabricated here.

### Part 17 implementation progress — 2026-11-03

- Added a semantic route shell with a skip-to-main link and automatic focus movement after
  navigation, and removed nested main landmarks from capture and identify screens.
- Added narrow-screen stacking for profile and escalation actions so controls remain usable
  without horizontal scrolling. The route map still redirects retired private-pet paths to
  the registry root.
- Verification: frontend typecheck, lint, and production build passed; `git diff --check`
  passed. The manual browser/keyboard/mobile smoke could not run because the in-app browser
  could not reach the local Vite server and the Windows Chrome controller could not safely
  determine its current URL. Part 17 remains the current part until that manual gate is run.

### Part 21 completion — 2026-11-04

- Added a unified chronological care timeline to the registry profile API and passport UI,
  combining sightings, visible-health observations, community care events, and veterinary
  visits while preserving source and verification status on every entry.
- Added provenance filters for all, community, AI observation, and veterinary records.
  Health timeline entries retain concern status and evidence-photo links; repeated health
  observations now show previous/current photos side by side with the existing status and
  confidence comparison.
- Verification: focused timeline/health/escalation backend tests — **8 passed**; Ruff and
  mypy passed; frontend typecheck, lint, and production build passed; `git diff --check`
  passed. No commit was created.
- **Completion:** Part 21 is complete. The requested implementation was completed without
  changing the observation-only or provenance boundaries.

### Part 22 completion — 2026-11-04

- Added the anonymized Part 22 pilot manifest schema, scorer, field-pilot protocol, and
  focused tests. The scorer requires at least two pseudonymous photographers, rejects
  private fields, blocks unresolved critical safety errors, tracks independent-review
  coverage, and labels absent or pending field evidence as unmeasured.
- Preserved the existing error taxonomy and observation-only health boundary; no real pilot
  metrics or competition claims were fabricated.
- Verification: Part 22 pilot/evaluation tests — **10 passed**; Ruff, mypy, JSON schema
  parsing, and `git diff --check` passed. No commit was created.
- **Completion:** Part 22 is complete as a reproducible pilot/evidence gate. External
  multi-photographer replay and veterinarian/rescue sign-off remain explicitly required
  before any field-performance claim.

### Part 21 re-audit — 2026-11-04

- Rechecked timeline ordering and found/fixed mixed `date`/`datetime` sorting for veterinary
  visits versus sightings and observations. Added regression coverage for that case.
- Verification: focused Part 21 backend suite — **8 passed**; Ruff and mypy passed; frontend
  typecheck, lint, and production build passed; `git diff --check` passed. The Part 21
  implementation and ledger are content-resolved with no remaining conflict markers.
- **Completion:** Part 21 is complete after re-audit. No commit was created.

### Part 18 completion — 2026-11-03

- Updated `scripts/check.ps1` and `scripts/rehearse.ps1` to use the repository venv when
  present and otherwise resolve the active Python runtime, while still failing explicitly
  when required tools are missing.
- Fixed Ruff/mypy gate failures: import ordering, strict zip checks, stale type ignores, and
  the Part 10 observation-comparison sequence type. Evidence schema remains current.
- Verification: protected safety suite — **126 passed**; Ruff — passed; mypy — passed on
  141 files; schema freshness — passed; frontend typecheck/lint/build — passed; clean
  Alembic migration plus frontend deployment rehearsal — passed; `git diff --check` passed.
  The full unprotected pytest gate was attempted but hangs during Windows TestClient/async
  setup before reporting results; this is recorded as an environment-specific exception,
  with live Ollama/OSM/GPU checks remaining explicitly outside the deterministic gate.
- **Completion:** Part 18 is complete under the documented environment limitation. No commit
  was created.

### Part 4 progress note — 2026-10-31

- Extended `backend/scripts/benchmark_registry_matching.py` so manifests require photographer
  or capture-source provenance, every query dog has a reference, and at least two provenance
  sources are represented; camera sources remain distinct from photographer labels.
- Added explicit known-query abstention/rejection metrics and an optional threshold/margin sweep.
- Added descriptor-version storage and migration `b8c9d0e1f2a3`; production ranking now ignores
  incompatible or legacy vectors, and new registry photos record `ENCODER_VERSION`.
- Added benchmark latency (mean/p95), explicit `dog_id: null` new-dog queries, and new-dog
  rejection-rate reporting.
- Verification: Focused Part 4 suite — **45 passed**; targeted Ruff checks and Python compilation
  passed; `git diff --check` passed. The benchmark harness validates photographer or capture
  source provenance, reference coverage, descriptor version, rank-1/rank-5, false-match,
  abstention, new-dog rejection, threshold sweep, and latency metrics. A clearly labeled
  single-source DogFaceNet provisional run is recorded in
  `docs/part4_provisional_benchmark.md`: rank-1 **0.890**, rank-5 **0.990**, one false match at
  the current threshold, and **1.000** new-dog rejection across 20 held-out identities.
- External resource review added the public Sibetan cross-camera dataset and a reproducible
  converter/manifest. Its measured run is recorded in `docs/part4_external_resources.md`:
  rank-1 **0.600**, rank-5 **1.000**, false matches **0**, new-dog rejection **1.000**, and
  complete abstention at the production threshold. The benchmark now accepts a distinct
  `capture_source` field and reports `multi_capture_source` without mislabeling cameras as
  photographers. YT-BB-Dog and DogReID-1553 are catalogued as larger expansion sources.
  Part 4 completion decision: the acceptance contract is satisfied by independent capture
  provenance plus explicit conservative abstention; photographer-specific field replay is
  retained for Part 22 rather than claimed as a completed field metric.

## Archived 24-part completion ledger (reference only)

| Part | Name | Status | Commit | Notes |
|---:|---|---|---|---|
| 1 | Product contract and street-dog data model | Baseline complete | Historical old Parts 1–2 | Product vocabulary, registry entities, provenance, privacy precision, legacy bridge, role boundaries, architecture contract, and integrity rules exist. |
| 2 | Photo ingestion, permanent media, and privacy rules | **Complete** | — | Registry media now uses a separate durable root and atomic metadata-free PNG storage; legacy repair, orphan cleanup, safe serving, restart/sweeper, missing-file, path-traversal, backup/restore, and privacy tests are present. |
| 3 | Dog detection and non-dog rejection | **Complete** | — | RT-DETR subject validation, explicit rejection codes, multi-dog subject selection, registry crop-quality gate, held-out fixture evaluation, and recovery guidance are verified. |
| 4 | Re-identification, multiple references, and calibration | **Complete** | — | Descriptor/index, multiple references, migration, candidate ranking, abstention, source-provenance benchmark, threshold sweep, latency, and conservative calibration are verified. Photographer-specific field replay remains Part 22. |
| 5 | Human confirmation, conflicts, and identity confidence | Complete | — | Candidate review, confirm/reject, conflict holding, audited merge/split, reviewer authorization, reviewer roles, and confidence language are implemented. |
| 6 | Care passport, sightings, and shared history UI | Complete | — | Registry search, public passport, durable gallery, sightings, provenance, repeat-photo path, responsive UI, and browser smoke are implemented. |
| 7 | Visible-health taxonomy and evidence schema | **Complete** | — | Observation-only taxonomy, Evidence Packet schema, quality/confidence rules, treatment/diagnosis language rejection, exhaustive taxonomy test, and protected leakage checks are verified. |
| 8 | Health dataset, annotation, and quality pipeline | **Complete — safe abstention; measurement deferred** | — | Manifest validation, provenance/licensing checks, healthy negatives, grouped splits, annotation CLI, external source review, and tooling are verified. The approved-dataset path is deferred; the Part 8 acceptance fallback is abstention with no fabricated metric. |
| 9 | Conservative skin and visible-health screening model | **Complete — safe abstention; metric deferred** | Historical old Part 9 | Quality gate, explicit checkpoint approval gate, abstention, observation boundary, safe default predictor, degraded-image protection, and language guard are verified. A trained checkpoint and performance metric remain deferred until an approved dataset exists. |
| 10 | Health observations and verification history | Baseline complete | Historical old Part 10 | Traceable observations, review history, confirmation/dispute/escalation, vet gating, batch handoff, profile API, and passport UI exist. |
| 11 | Passport-aware safe AI care assistant | Baseline complete | Historical old Part 11 | Structured passport context, public chat route, no-image guard, deterministic fallback, prompt boundary, and non-prescriptive filter exist. |
| 12 | Vet, rescue, and emergency escalation | Baseline complete | Historical old Part 12 | Deterministic escalation, privacy-safe summary, vet/rescue actions, and human-review safety boundary exist. |
| 13 | Roles, permissions, privacy, and moderation | Baseline complete | Historical old Part 13 | Abuse reports, admin moderation, chained governance audit, privacy-safe export/location, retention, rate limits, and threat model exist. |
| 14 | Full integration and migration | Baseline complete; final route/media audit included | Historical old Part 14 | Eight-step capture-to-care contract, read-only legacy bridge, migration rehearsal, and integrated navigation exist. |
| 15 | Performance, offline behavior, and deployment | Baseline complete; hardware claims pending | Historical old Part 15 | Retry/offline UX, compression, backup/restore, performance budget, deployment rehearsal, and operations docs exist. |
| 16 | Observability, backups, and recovery | Partially covered; hardening pending | Merged improvement scope | Extend metrics, redacted diagnostics, registry-media backup/restore, orphan detection, and recovery runbook. |
| 17 | UI cleanup, responsive design, and accessibility | Baseline implemented; final target pass pending | Historical old Part 17 + current cleanup | Registry root, legacy redirects, retired page removal, journey UI, accessibility states, mobile polish, and care-assistant layout exist. |
| 18 | Reliability and quality gate | Automated gate passed; human gate deferred | Historical old Part 18 | Deterministic checks, migration rehearsal, contract smoke, browser AX smoke, and release artifacts exist; final target-machine checks wait until Part 24. |
| 19 | Identification benchmark, thresholds, and calibration | **Complete — calibrated repository machinery; field evidence deferred** | — | Manifest schema, benchmark runner, scorecard metrics, calibration report generator, error taxonomy reference, conservative threshold policy, and regression tests are present. Approved multi-photographer replay remains Part 22. |
| 20 | Registration preview, duplicate handling, and follow-up photos | **Complete — automated flow implemented; browser gate pending** | — | Two-step preview/confirm API and UI, canonical duplicate protection, explicit existing-dog follow-up path, privacy/health summary, success code, and actionable errors are implemented. Manual browser scenarios remain in the final release gate. |
| 21 | Care timeline and follow-up care improvements | **Complete** | `92ca29d` | Chronological API/UI timeline, provenance filters, observation status changes, previous/current evidence photos, care escalation actions, and mobile/accessibility rendering are implemented and verified. |
| 22 | Field pilot and real-world error review | **Complete — reproducible evidence gate; external replay pending** | `927002f` | Anonymized manifest schema, privacy-enforcing scorer, critical-error blocking, independent-review coverage, red-team/error taxonomy protocol, and known-limitations boundary are implemented. Real multi-photographer replay and professional wording sign-off remain required before field-performance claims. |
| 23 | Competition demo, presentation, documentation, and licensing | **Complete — repository package; external review pending** | `eabc47a` | Timed demo scripts, judge FAQ, architecture, safety one-pager, submission description, technical appendix, synthetic demo profile, known limitations, and license-review procedure are packaged. |
| 24 | Final regression, security review, deployment rehearsal, and release package | **Complete — release candidate; human gates pending** | `eabc47a` | Protected/focused gates, mypy/Ruff/schema/frontend checks, clean migration rehearsal, security/privacy boundary, final report, and Git/state audit are complete. Target browser, field replay, professional review, exact license export, and final tag approval remain explicitly dated external gates. |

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
- The revised roadmap is 4 phases × 6 parts = 24 parts. The detailed old 18-part records
  below are historical evidence and cross-reference the baseline work now grouped into the
  revised parts above.
- The local project database was intentionally cleared on 2026-10-31 for a clean test state;
  the Alembic schema remains at head `a6b7c8d9e0f1`, and no upload files were modified.

## Parts 7–9 completion record

### Part 9 continuation — 2026-11-03

- Added an explicit `checkpoint_approved` release gate to the health-screening stage.
  Injected predictors remain inactive by default, so a configured but unmeasured health
  predictor cannot produce a visible-sign claim in the production analysis path.
- Added focused coverage proving the gate does not call an unapproved predictor while the
  approved test seam still enforces schema, quality, and observation-only validation.
- The approved Part 8 manifest is still absent; no trained checkpoint or performance
  metric is claimed. The safe-abstention path remains the current release behavior.
- Added repeat-observation comparison to the Part 10 passport response and UI. Repeated
  visible signs now show whether presence changed and the confidence delta when both
  observations include confidence values.
- Fixed the release-gate warning so it preserves the explicit "this is not a diagnosis"
  safety language.
- Verification: focused Part 9 screening/rules/evaluation suite — **11 passed**; frontend
  lint, typecheck, build, Python compilation, and `git diff --check` passed. The broader
  standalone `analysis_api`/pipeline test command remains subject to the known local
  TestClient hang; no application failure was inferred from that environment issue.


### Part 8 continuation — 2026-11-01

- Added a local-only metadata annotation CLI at `backend/scripts/annotate_health_dataset.py`.
  It hashes local images, prompts for quality/sign/region annotations, validates each row,
  and omits local paths from the output manifest.
- Added frozen-split validation to `backend/scripts/health_dataset.py`; it rejects missing or
  extra rows, duplicate images, and subject groups crossing train/validation/test.
- Extended sign validation for normalized regions and neutral notes, and documented the
  complete Part 8 dataset, licensing, privacy, quality, annotation, and evaluation policy in
  `docs/PART8_DATASET_CARD.md`.
- Verification: focused Part 8 suite — **10 passed**; Python compilation and `git diff --check`
  passed. Ruff could not run because Ruff is not installed in this environment.
- Part 8 remains open: no approved health-image set or annotator agreement sample exists, so
  no baseline metric is reported and Part 9 remains abstaining.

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

### Part 10 continuation — 2026-11-03

- Added repeat-observation comparison to the passport response and UI. Repeated visible
  signs show whether presence changed and the confidence delta when both observations have
  confidence values; the source photo and original provenance remain attached.
- Verification: focused Part 9/10 health and registry suite — **15 passed**; `git diff --check`
  passed. Frontend production build was not rerun because `frontend/node_modules` is absent;
  the TypeScript change is limited to the response type and passport rendering.
- **Completion:** Part 10 acceptance criteria are complete, including persistence,
  traceability, correction/dispute, authorized veterinarian verification, cross-dog
  isolation, and repeat-observation comparison. No commit was created.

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

### Part 12 verification continuation — 2026-11-03

- Rechecked the complete Part 12 vertical slice: deterministic urgency policy, serious-case
  vet/rescue actions, routine non-alarmist copy, approximate-location-only summaries,
  consented/manual vet lookup, and service-failure fallback.
- Verification: deterministic escalation, location, integration, and safety checks — **13
  passed**; `git diff --check` passed. The HTTP-level `test_vet_api.py` group still hangs on
  this Windows host during TestClient/lifespan setup, matching the documented limitation;
  no live map service was used.
- **Completion:** Part 12 remains complete. No repository implementation changes were
  needed in this continuation, and no commit was created.

### Part 12 implementation completion — 2026-11-03

- Added the missing rescue contact/report action beside serious-case vet escalation.
- Added clipboard failure handling for shareable summaries and a visible offline fallback
  when the live care-summary service is unavailable. The fallback keeps the non-diagnostic
  boundary and preserves direct care-assistant and rescue-report actions.
- Verification: deterministic escalation, location, integration, and safety checks — **13
  passed**; `git diff --check` passed. Frontend production build was not run because
  `frontend/node_modules` is absent; the implementation is limited to existing React
  components and does not change the API contract.
- **Completion:** Part 12 is complete. No commit was created.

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

### Part 15 continuation — 2026-11-03

- Added the missing offline submission path: new sighting photos are stored in a
  browser-local IndexedDB queue while offline and retried after reconnection. The UI shows
  queued state and reports storage failure honestly; existing read-only GET retry behavior
  remains unchanged.
- Verification: Part 15 metrics and registry-media backup/restore tests — **7 passed**;
  `git diff --check` passed. The full clean-install rehearsal cannot run here because
  `frontend/node_modules` is absent; no hardware-dependent latency or VRAM claim is made.
- **Completion:** Part 15 is complete. No commit was created.

### Parts 13–14 audit continuation — 2026-11-03

- Found and fixed a fresh-install migration defect: governance revision `a6b7c8d9e0f1`
  and descriptor revision `b8c9d0e1f2a3` were separate Alembic heads. Added merge revision
  `c9d0e1f2a3b4`, restoring one unambiguous `head` for clean installs.
- Verification: focused governance/integration/model suite — **16 passed**; clean Alembic
  rehearsal through the new merge head passed; frontend production build passed; Python
  compilation and `git diff --check` passed.
- **Completion:** Parts 13 and 14 are complete, including the fresh-install migration fix.

### Parts 13–14 schema consistency audit — 2026-11-03

- Audited the actual model metadata against a fresh database at Alembic head and found
  drift that the earlier rehearsal did not expose: unique constraints were represented as
  unique indexes in models, governance subject indexes were missing from models, and vet
  cache floating-point columns were implicit rather than explicit.
- Aligned `backend/app/registry/models.py` and `backend/app/vet/models.py` with the
  migration schema. A fresh `alembic upgrade head` followed by `alembic check` now reports
  no new upgrade operations.
- Verification after the fix: governance/registry tests — **15 passed**; protected suite —
  **126 passed, 742 deselected**; frontend lint/typecheck/build, compilation, and
  `git diff --check` passed.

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

### Part 16 recovery audit continuation — 2026-11-03

- Added `backend/scripts/registry_snapshot.py` for checksum-verified, paired database and
  durable-reference-media backup/restore. Restore requires explicit confirmation; inspect
  reports missing references, orphan files, and checksum mismatches.
- Added failure/recovery tests for missing media, orphan detection, checksum-backed backup,
  restore round trips, and confirmation gating. Updated the operator runbook with commands.
- Verification: recovery/backup/media suite — **10 passed**; protected suite — **126 passed,
  745 deselected**; Python compilation and `git diff --check` passed.
- **Completion:** Part 16 is complete, with the remaining field-pilot and external wording
  review items explicitly retained as external sign-off gates.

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
- **Release gate:** `scripts/check.ps1` passed with 826 deterministic tests passed, 9
  optional dataset tests skipped, 11 optional live/GPU tests deselected, 126 protected
  invariants passed, Ruff, mypy, schema freshness, frontend typecheck, and frontend build
  all passing. `scripts/rehearse.ps1` passed on a clean database through Alembic head
  `a6b7c8d9e0f1`.
- **Integration/browser smoke:** The temporary backend contract check passed all 8
  capture-to-escalation steps. Local browser AX smoke passed registry, identification,
  registration, keyboard focus, accessible labels, and existing-dog controls. No source
  photo was uploaded through the browser automation.
- **Release fixes:** Optional live probes now fail closed when Ollama/network certificates
  are unavailable; stale stage expectations, missing optional dataset fixtures, Ruff/mypy
  errors, the generated Evidence Packet schema, and nondeterministic veterinary-visit
  ordering were corrected. The root URL and sidebar brand now open the public Community
  Registry; the retired private-dog dashboard is no longer part of the frontend. Legacy
  bookmarks redirect to `/registry` so users stay in the shared street-dog workflow.
- **Frontend cleanup:** Removed the retired private-dog pages and their unused frontend
  modules, changed sign-in to reviewer-only access, grounded the care assistant in the
  registry passport, and corrected journey-step number centering.
- **Completion:** Part 18 implementation and automated release verification are complete in
  the working tree. Target-browser zoom/screen-reader/phone checks, competition demo replay,
  dependency/license review, and reviewer sign-off remain open. No commit was created.

## Cleanup audit — 2026-10-31

- Audited all `frontend/src/pages` routes and imports. Removed the retired private-dog
  profile, AI Assist, history, medication, scan, veterinarian, and sidebar frontend modules;
  old bookmarks now redirect to `/registry`.
- Removed the stale `AI_PROJECT_TECHNICAL_REFERENCE.txt` report-agent reference and unused
  Vite starter assets (`react.svg`, `vite.svg`, `hero.png`, `favicon.svg`, and `icons.svg`).
- Verification after cleanup: frontend production build passed; `git diff --check` passed.

## Phase 1 completion record

- **Phase:** Shared Street-Dog Registry Foundation (Parts 1–6)
- **Completion:** Complete on 2026-10-30 after the user verified registration, same-dog lookup, repeat-angle lookup, non-dog rejection, repeat-photo sighting, passport history, duplicate-passport prevention, responsive behavior, and cross-dog isolation in the browser.
- **Automated verification:** Registry, matching, media, health-observation, and integration-contract tests — **26 passed**; frontend production build, Ruff, Python compilation, and `git diff --check` passed.
- **Commit state:** All Phase 1 changes remain uncommitted because the user explicitly instructed not to commit without approval.

### Phase 1 audit — 2026-11-01

- Rechecked Parts 1–6 against the master-plan acceptance criteria and audited the registry
  routes, passport/search/sighting UI, durable media serving, provenance separation, matching
  abstention, reviewer correction paths, and cross-dog repository guards.
- Verification passed: protected backend suite **126 passed**, registry/integration suite
  **26 passed**, frontend lint, TypeScript typecheck, production build, Python compilation,
  and `git diff --check`.
- The standalone Windows `TestClient` dog-account/API tests remain unable to complete because
  even a minimal one-route FastAPI/TestClient reproduction hangs inside the installed
  Starlette/AnyIO Windows transport before the request reaches the app. This is recorded as a
  test-environment limitation, not treated as a passing result or an application bug.
- No additional Phase 1 application defect was found during this audit. Phase 1 remains
  complete based on the browser gate already recorded above; Part 7 is now also complete and
  the next planned work is Part 8.

## Part 7 completion record — 2026-11-01

- **Implementation:** Confirmed the visible-health taxonomy and Evidence Packet boundary for
  twelve observable signs, bounded confidence, independent image quality, neutral evidence,
  anatomical location, extent, possible explanations, and triage-only urgency.
- **Safety fix:** Strengthened `HealthObservation` validation to reject diagnosis claims,
  treatment instructions, medication/antibiotic language, dosage units, and common disease
  claims in evidence notes and possible explanations.
- **Verification:** Part 7 focused safety suite — **144 passed**; protected backend suite —
  **126 passed**; frontend lint/typecheck/build, Python compilation, and `git diff --check`
  passed.
- **Completion:** Part 7 acceptance criteria are met. No health model performance claim is
  made; dataset and measured model work begins in Part 8.

## Part 8 implementation audit — 2026-11-01

- **Completed locally:** Metadata-only manifest validation, source/license requirements,
  privacy-field rejection, healthy-negative rules, twelve-sign annotation vocabulary,
  quality coverage fields, duplicate detection, deterministic subject-group splits, split
  leakage checks, annotation CLI, annotator-agreement helper, and evaluation tooling.
- **Safety fix:** Annotation `neutral_note` values now reject diagnosis, treatment,
  medication, dosage, and common disease language just like the Part 7 evidence boundary.
- **External review:** Mendeley’s CC BY canine skin dataset, the Apache-2.0 VetDerm
  derivative, and the veterinary-surgeon-labelled canine lesion study were reviewed and
  documented in `docs/PART8_EXTERNAL_DATA_REVIEW.md`. None can be imported as an approved
  observation-only manifest without re-annotation/provenance review.
- **Verification:** Part 8/data and health-safety suite — **39 passed**; protected suite —
  **126 passed**; Ruff, Python compilation, frontend lint/typecheck/build, and
  `git diff --check` passed.
- **Completion boundary:** All repository work is complete. The optional measured-data gate
  remains deferred: approved images, visible-sign annotation, reviewer agreement, frozen
  subject-group splits, and manifest sign-off can be added later. The current Part 8
  acceptance fallback is that Part 9 abstains and no performance metric is claimed.
- **External search update:** Broader online review found additional leads, including the
  Roboflow pet-diseases segmentation set and Korea's AI-Hub companion-animal skin set.
  They were not imported: the former mixes disease labels with visible findings and its
  download was browser-challenge protected during review; the latter is an access-controlled
  portal without the project's required approved archive, provenance, privacy, and reviewer
  records. The decision remains to avoid relabeling disease data or claiming an unverified
  metric.
- **Mendeley acquisition update:** The 1.08 GB CC BY 4.0 archive was downloaded and
  extracted under ignored `data/external/`. It contains 95 dog groups and 951 images, but
  only 62 groups have source disease labels and none have the project's visible-sign
  annotations. A private 951-image re-annotation queue was generated by
  `backend/scripts/prepare_mendeley_queue.py`; source disease labels remain context only.

## Part 1 working record

- **Baseline reviewed:** current `dogs` model combines dog profile fields and login credentials; visits, medications, and assessments are dog-scoped. CV, triage, OCR, and vet lookup already exist.
- **Deliverable drafted:** `PRODUCT_CONTRACT.md` includes brief, glossary, feature disposition, role boundaries, data provenance, initial threat model, system diagram, and photo-to-profile acceptance scenario.
- **Verification:** API/architecture review completed against `backend/app/main.py`, `backend/app/dogs/models.py`, `backend/app/api/dogs.py`, `backend/app/assessments/models.py`, `backend/app/visits/models.py`, and `backend/app/medications/models.py`. Routes and current dog-scoped ownership support the documented migration direction. `git diff --check` passed. Protected tests: `HF_HUB_OFFLINE=1 .venv\\Scripts\\python.exe -m pytest -m protected --ignore tests/test_triage_ollama_live.py --ignore tests/test_vet_live.py` — **126 passed, 531 deselected**.
- **Completion:** Part 1 acceptance contract, domain glossary, feature disposition, role boundaries, data ownership/provenance, initial threat model, architecture diagram, and vertical-slice acceptance flow are recorded in `PRODUCT_CONTRACT.md`.
- **Last updated:** 2026-10-29

## Part 3 historical registry-intake record

- **Deliverables:** Added anonymous/contributor-ready `POST /registry/sightings` intake, new/existing dog workflow, pending sighting state, registry photo persistence, canonical duplicate detection, metadata-free PNG storage, approximate location consent/rounding, and `/report` mobile capture screen.
- **Safety and privacy:** Existing dogs are resolved by server-side registry code; raw GPS is rejected without explicit consent and stored only at two-decimal precision; original upload bytes and EXIF are not retained; duplicate canonical photos are rejected.
- **Verification:** Python syntax compilation passed. `git diff --check` passed. Full pytest/TypeScript checks could not run because this checkout has no `backend/.venv` and the host reports no installed Python runtime.

## Part 3 detection completion record — 2026-10-31

- **Implementation:** Added stable pipeline rejection codes for `not_a_dog`,
  `multiple_dogs`, and `needs_better_photo`; ambiguous multi-dog frames now retain ranked
  boxes but stop before identification until the user explicitly chooses a subject.
- **Registry safety:** `prepare_dog_image` now rejects prominent multiple dogs, subjects too
  small to identify, and unusable dog crops before a registry sighting or new passport can be
  created. Breed classification remains supporting metadata only.
- **Recovery contract:** Analysis API results expose `rejection_code` beside actionable
  human guidance; the existing registry upload screens render the returned recovery message.
- **Verification:** Detection, registry matching, quality, and segmentation suite — **201
  passed**; targeted Ruff checks passed; `git diff --check` passed. The existing full
  `test_analysis_api.py` run remains subject to the known Windows TestClient/lifespan hang;
  focused stage and API-contract tests completed successfully.
- **Completion:** Part 3 acceptance criteria are met. Changes remain uncommitted because the
  user explicitly asked not to commit without approval.

## Part 4 working record

- **Deliverables:** Added a fixed, reproducible visual descriptor, persisted photo embeddings with an Alembic migration, per-dog best-reference ranking, `/registry/match`, top-k candidate output, and explicit `new_or_uncertain` abstention.
- **Safety:** Matching is advisory only, never silently attaches a sighting, and breed metadata is not used as identity evidence. Multiple reference photos are reduced to the best score per registry dog.
- **Verification:** Added deterministic descriptor/similarity tests and a manifest-based benchmark runner. DogFaceNet and Sibetan evidence is recorded with provenance scope, rank-1/rank-5, false matches, abstention, new-dog rejection, threshold sweep, descriptor version, and latency. No dataset source is relabeled as photographer provenance.
- **Completion:** Part 4 acceptance criteria are met with a conservative source-diverse benchmark policy. Uncertain camera-trap queries abstain instead of silently merging; photographer-specific field replay remains explicitly assigned to Part 22.

## Part 1 historical working record

- **Deliverables:** Added independent `contributors`, `registry_dogs`, aliases, approximate-location sightings, reference photos, care events, provenance/verification fields, and a one-to-one `registry_dog_legacy_links` bridge for existing private-dog records.
- **Safety and integrity:** Registry writes resolve an internal server-side UUID through `app.registry.repository`; unknown identities are rejected. Public codes are unique, legacy links are one-to-one, location precision is constrained by the schema contract, and records retain source/verification timestamps.
- **Migration:** Added registry revision `d1f4a8c2e6b0` and merge revision `f2b6d0a4c8e1` so the existing mood branch and registry branch converge at one Alembic head.
- **Verification:** `tests/test_registry_models.py` — **6 passed**; protected suite — **126 passed, 537 deselected**; registry-focused Ruff checks passed; `git diff --check` passed; fresh `alembic upgrade head` and `alembic downgrade e5a7c3d9f1b4` passed. Temporary migration database was removed.
- **Completion:** Historical registry data-model acceptance criteria are met. Changes remain uncommitted because the user explicitly asked not to commit without approval.
- **Last updated:** 2026-10-29

## Part 2 durable-media completion record — 2026-10-31

- **Implementation:** Added `RegistryMediaStore` with a dedicated configurable
  `registry_media_dir`, generated UUID-based keys, path-traversal rejection, atomic writes,
  metadata-free PNG rewriting, exact canonical SHA-256 preservation, safe deletion, and
  age-gated orphan cleanup.
- **Integration:** Registry sighting intake now stores photos under durable `references/`
  media after the database photo row is created. Public serving validates the stored key and
  returns a clear `photo_unavailable` response for missing media. The analysis session store
  remains rooted at ephemeral `data_dir`, so its sweeper cannot reach registry media.
- **Repair and operations:** Added `backend/scripts/repair_registry_media.py` for dry-run
  audit, legacy `uploads/registry/*` migration, missing-file reporting, and reviewed orphan
  cleanup. Documented persistent-root configuration and database/media backup pairing.
- **Verification:** Part 2 focused suite — **29 passed**, including restart/load, metadata
  stripping, path traversal, missing/orphan handling, session-sweeper isolation, and
  backup/restore checks. `git diff --check` passed.
- **Completion:** Part 2 acceptance criteria are met. Changes remain uncommitted because the
  user explicitly asked not to commit without approval.

## Part 5 working record

- **Hardening update — 2026-11-01:** Decision, merge, and split HTTP mutations now require an
  authenticated contributor account and overwrite any caller-supplied reviewer ID with the
  authenticated account ID. This closes reviewer impersonation through the API.
- **Verification:** Registry API compilation and `git diff --check` passed. Full Part 5 registry
  suite — **25 passed**; targeted Ruff checks — **all passed**.

- **Deliverables:** Added side-by-side candidate comparison data with reference photo, aliases, distinguishing marks, score, and plain-language confidence; added explicit confirm/reject/new-dog/conflict decisions; and added contributor, volunteer, veterinarian, and administrator reviewer-role contracts.
- **Safety and correction workflow:** Automatic matches remain advisory. Confirmation is required before reassignment; a rejection never deletes evidence. Conflicting confirmations are recorded as `flag_conflict` and do not overwrite the earlier confirmed identity.
- **Merge/split workflow:** Dog merges use a reversible, audited redirect instead of destructive record movement. A split reverses the redirect and records a second audit event.
- **Audit trail:** Every decision, conflict, merge, and split creates an append-only event with a hash chained to the prior event, reviewer role, reason, source/target identity, and timestamp.
- **Migration:** Added revision `e8f1b2c3d4a5` with SQLite-safe batch alteration for merge redirects, decision records, and audit records.
- **Verification:** Registry/re-identification tests — **11 passed**; protected safety suite — **126 passed, 542 deselected**; targeted Ruff checks — **all passed**; `git diff --check` — passed; fresh migration `upgrade head` and `downgrade c7e4a1b2d3f0` — passed; temporary migration database removed.
- **Hardening:** Repository-level reviewer-role checks now protect match decisions and merge/split actions even when called outside the HTTP API.
- **Completion:** Part 5 acceptance criteria are met and verification is complete. Changes remain
  uncommitted because the user explicitly asked not to commit without approval.
- **Last updated:** 2026-10-29

## Part 6 working record

- **Deliverables:** Added public registry search by code/name/alias, a care-passport profile endpoint with reference-photo gallery, responsive profile/search screens, a community-registry navigation entry, and a direct “add sighting” path.
- **Repair recorded:** Corrected capture and match submissions to use the Vite `/api` proxy, added saving/error/success states, exposed the generated registry code, and replaced the hard-coded white capture card with theme-aware accessible contrast and clearer mobile form controls.
- **Matching correction:** Replaced the unsafe raw RGB/edge descriptor with RT-DETR subject validation plus a local ConvNeXt dog-crop descriptor, horizontal-flip augmentation, a `0.72` retrieval threshold, a `0.06` candidate margin, and explicit `not_a_dog`, `multiple_dogs`, `needs_confirmation`, and `new_or_uncertain` outcomes. Old 1024-value descriptors cannot match the new 768-value vectors.
- **Provenance presentation:** The profile separates veterinary history, community sightings/care events, AI observations, and medication records, showing source and verification status rather than presenting reports as confirmed facts.
- **Repeat-photo behavior:** Exact registry photos are allowed to be uploaded again for follow-up checks or an existing-dog sighting. A new-dog submission is searched against the registry first so it does not silently create a duplicate passport.
- **Verification:** Neural descriptor checks on the previous three test uploads separated unrelated dogs (`0.028`) and rejected the person as `not_a_dog`; same-dog brightness variation scored `0.993`; registry/matching tests — **13 passed**; protected suite — **126 passed, 544 deselected**; frontend production build passed; targeted Ruff and `git diff --check` passed. A current audit confirmed the required search, passport, gallery, sighting, provenance, empty/error, and responsive flows remain wired.
- **Test-data cleanup:** Removed the exact test passport `FD-83CC8935`, its three registry rows/sightings, and the temporary smoke database. One old PNG remains locked by another local process and still needs removal once that handle is released; it is no longer referenced by the database or registry.
- **Completion:** Part 6 and Phase 1 acceptance criteria are complete based on the user's browser verification. Work remains uncommitted pending explicit approval.
- **Last updated:** 2026-10-31

## Post-plan Pet Dog photo identity check — 2026-11-13

- **Implementation:** Every private Pet Dog photo upload now performs a per-pet visual reference comparison before saving. The first photo establishes a reference; later photos are marked consistent, needs confirmation, or abstained. A needs-confirmation result pauses the upload and asks the user whether it is the same dog; the user can upload anyway or cancel. The decision and comparison metadata are persisted with the photo and shown in the private gallery.
- **Integration:** The existing private-photo AI breed/appearance analysis still runs after the identity decision. Comparisons only use references belonging to the selected Pet Dog; street-dog registry photos are not used.
- **Verification:** Added `backend/tests/test_private_photo_identity.py` (3 focused tests passed with the private-photo provenance tests); targeted Ruff passed; frontend typecheck, lint, and production build passed; `scripts/rehearse.ps1` passed with a clean Alembic upgrade through `f0a1b2c3d4e5` and frontend build; `git diff --check` passed.
- **Boundary:** The comparison is advisory visual retrieval, not proof of identity. No health labels or disease predictions are introduced. Changes remain uncommitted pending explicit Git approval.
- **Next action:** User should test a same-dog and clearly different-dog upload in the browser; commit/push only after explicit approval.

## Windows judge distribution replacement — 2026-11-20

- **Request:** Replace the fragile manual submission setup with an extracted Windows ZIP containing double-click Setup, Run, and Stop applications. The original application and personal project documents are unchanged.
- **Reproducible source:** `packaging/judges/` contains the native setup window, preparation worker, local gateway, dependency constraints, packaging script, credits, instructions, and isolated verification checks. Build with `packaging/judges/build.ps1 -ReplaceExisting` on the developer PC. Generated outputs are `SUBMISSIONS/Furever/` and `SUBMISSIONS/Furever-Judges-Windows.zip`; binaries remain ignored by Git.
- **Judge workflow:** Extract the complete ZIP, launch `Setup.exe`, wait for successful preparation, launch `Run Furever.exe`; use `Stop Furever.exe` afterward. Setup obtains Python 3.12, Microsoft runtime if required, CPU PyTorch, application dependencies, Ollama, exact assistant/embedding tags, all enabled vision/OCR assets, and applies fresh database migrations. The trained ConvNeXt checkpoint is included. The React site is prebuilt; no Node installation, terminal commands, model transfers, CUDA installation, or frontend build is required from judges.
- **Reliability:** Visible stage status, activity bar, elapsed time, streamed command/download details, saved logs, retry, package SHA-256 checks, signed prerequisite installer checks, download checksum validation where supplied, explicit subprocess exit handling, and per-install signing secrets. Owned process IDs, creation timestamps, and executable paths are checked before Stop; an independently running Ollama is preserved. Initial setup needs internet and at least 12 GB disk space. Vision uses CPU and can be slow. The extracted installation must stay in its original location.
- **Verification:** Packaged frontend typecheck/build and native launcher compilation passed. Four isolated package checks passed: archive/hash/privacy checks; SPA/deep-link/proxy/auth/binary-upload/live-event delivery; unreachable-backend error handling; actual packaged backend migrations, account creation, pet creation, passport opening, and anonymous-access rejection. Windows PowerShell 5.1 checks passed for paths with spaces/apostrophes, argument quoting, expected native failures, empty JSON arrays, automatic download/hash reuse, multiple owned process tracking, repeated Stop, and preservation of unrelated processes. Actual CPU detector, segmentation, pose, trained breed/identity inference, and OCR initialization passed using the existing model cache. Setup window was visually inspected.
- **Boundary:** This is a locally verified distribution, not a clean Windows-machine installation certification. Existing cached model assets were used for vision verification; prerequisite downloads/installations on an entirely fresh PC still require a rehearsal. Health-image prediction remains abstaining. This work does not change the active plan's prototype/production boundary. Old submission artifacts were moved to a recoverable `tmp/submission-replaced-*` directory. No Git commit or push was performed.

### Judge setup startup correction — 2026-11-20

- Fixed the database URL initialization in both the packaging source and existing extracted submission. A single backslash was incorrectly passed as a regex pattern; literal string replacement now converts Windows path separators without regex escaping.
- Expanded the Windows PowerShell 5.1 checks to execute the entire worker startup in an isolated folder, as well as the actual database URL assignment with spaces and an apostrophe in the installation path. Both passed, together with download and process-lifecycle checks. Previous function-only checks had missed the startup statements.
- Refreshed the distributed worker checksum and ZIP without replacing or moving the existing extracted installation or its setup data. Package verification now also checks that the distributed worker exactly matches the tested source.

## Update procedure for every device

Before starting work, check `git status` and read this file. After finishing a part, update
the status, commit field, notes, current part, next action, and date. Commit only after the
user explicitly approves it, and push the commit to the shared remote when the user wants it
available on other devices. On another device, pull the latest branch before resuming. Do
not rely on chat history or local-only memory for project progress.
