# Furever Cold Start Plan for Any AI or PC

This is the cross-device resume guide for the authoritative ten-part plan in
`PROJECT_PLAN.md`. It must be committed and pushed with the plan so another AI, chat, or PC
can continue without relying on previous conversation history.

## Current handoff status

Parts 1–10 are complete at the documented local-prototype boundary. Read `PROJECT_STATE.md`
for the exact verification results and limitations. No commit or push has been made because
Git publication requires explicit user authorization. The next action is either that
authorization, or one of the explicitly deferred production/device gates in `PROJECT_PLAN.md`.

The current public information architecture is intentionally small: the Registry combines
street-dog search and photo identification; sign-in first chooses Pet Dog account or
Veterinarian account; My Dogs and the veterinarian workspace are authenticated destinations.

## Read these files first

Read them in this order:

1. `AGENTS.md` for safety, dataset, health, and verification rules.
2. `PROJECT_STATE.md` for the authoritative current part, completed work, evidence,
   limitations, and one next action.
3. `PROJECT_PLAN.md` for all ten parts and acceptance criteria.
4. `README.md` and `SETUP.md` for environment and run commands.
5. `docs/SHARED_DATASETS.md` for sources, licenses, ignored paths, and regeneration commands.
6. `docs/IDENTITY_MIGRATION_CONTRACT.md` before changing identity, authentication, or any
   dog-scoped record.

Do not rely on chat history. Do not assume code is complete because a component, route,
migration, or script exists. Check the part’s acceptance criteria and evidence in
`PROJECT_STATE.md`.

## First commands on a fresh checkout

```powershell
git status --short
git log -1 --oneline
Get-Content AGENTS.md
Get-Content PROJECT_STATE.md -TotalCount 140
Get-Content PROJECT_PLAN.md -TotalCount 120
```

Do not reset, clean, delete, commit, or push unless explicitly authorized. Existing working
tree changes belong to the user until proven otherwise.

## Environment setup

```powershell
.\scripts\setup.ps1
.\scripts\setup_certs.ps1   # only if TLS downloads fail
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

Frontend dependencies, the backend virtual environment, model cache, photos, private media,
databases, and archives are local/generated artifacts. They are intentionally ignored and
must not be committed. Use only approved synthetic fixtures for demos.

## Start and inspect the application

```powershell
.\scripts\dev.ps1
```

Open `http://localhost:5173`. The public Community Registry must remain usable without owner
login. The owner flow is entered through My Dogs/Pet Dogs. Whenever owner data is shown, the
selected pet must be clear.

The Windows one-click launcher is built with:

```powershell
.\scripts\build-launcher.ps1
```

The launcher must apply migrations, start/reuse a healthy backend, start/reuse the frontend,
and open the site. Its logs are under `%LOCALAPPDATA%\Furever`. A launcher must not treat an
occupied port as a healthy Furever service; it must verify the backend health endpoint.

## Product requirements that must never be forgotten

### Separate domains

- Community Registry contains shared street-dog identities.
- Pet Dogs contains password-protected owner profiles.
- One owner account can manage many separate pets.
- Street-dog reporting/search/tracking must not require a private owner account.
- Multiple users can follow one street dog passwordlessly through revocable secure links or
  one-time verification.
- Street dogs are never converted into private property.
- The first verified street-dog contributor may propose the canonical name; later users use
  aliases/corrections rather than arbitrary renaming.
- Lost and found is only an advisory bridge and cannot silently merge identities.

### Pet profile and portfolio

- Visible wording must say Pet Dogs/Pet Dog, not Private Dogs.
- Profile creation collects name, birthday/date of birth, breed or unknown/mix, sex, weight,
  allergies, medical details, and an initial photo.
- The profile is display-first like a portfolio; editing happens through a clear Edit action.
- The hero has a replaceable pet image, with a responsive mobile layout.
- The assistant is not placed where the hero image belongs. Ask AI Assistant appears below
  reminders and from the pet profile.
- A compact Dog missing button opens the full lost-dog details flow.
- Reminders have polished completion controls and clear mobile tap targets.

### Photos and AI

- Every pet photo can be taken directly from a supported phone browser or selected as a file.
- Show preview, retake, validation, downscaling, metadata cleaning, and fallback behavior.
- Every saved pet photo runs through the existing image-analysis pipeline.
- Show visible progress and long-wait messaging for upload and analysis.
- Show breed clues and visual observations as advisory AI output.
- During creation, the owner confirms/corrects/declines the AI breed suggestion.
- Owner-confirmed breed and AI breed suggestion require separate provenance and must not be
  silently overwritten.
- Raw images, image paths, source URLs, and base64 never enter assistant prompts.

### Timeline, mood, reminders, and veterinary care

- Use the visible name Timeline rather than Care timeline for pets.
- Timeline contains photos, care notes, moods, AI observations, assistant checks, veterinary
  records, owner-entered vet summaries, medications, and supported history.
- Each entry shows source/verification/visibility status.
- Provide filters such as All, Photos, Care, AI, Mood, and Veterinary, while keeping All.
- Owners explicitly record mood; the system does not infer or invent mood.
- Show a responsive mood graph plus text summary.
- Include a Vet visit completed action for the owner.
- The owner can roughly describe what a veterinarian said, found, gave, prescribed, or asked
  them to monitor.
- Store the original owner text. Any AI condensed summary must be labeled AI-generated and
  must never become a verified diagnosis.
- Authorized logged-in veterinarians may add reports for the correct pet.

### Pet AI assistant

- The assistant is profile-bound to the selected pet and uses the owner token, not the
  community login token.
- Save completed assistant history to the pet and show it in the pet timeline.
- Authorized veterinarians may view that history for the same pet.
- The assistant may use the pet profile, confirmed breed, allergies, medical details, owner
  care records, current medication context, mood summaries, veterinary records, and previous
  assistant checks when authorized.
- Recent veterinary information must influence question selection and reasoning according to
  a documented recency/relevance rule.
- Old information must not be treated as current merely because it exists.
- Health output remains observation-only: visible observations, possible concerns, uncertainty,
  safe next steps, and escalation guidance only.
- Deterministic red flags cannot be downgraded.
- The health predictor abstains until the approved observation-only manifest/checkpoint exists.

## Strict implementation order

Work in order and stop at the first incomplete gate:

1. Requirements contract, architecture, and cold start.
2. Pet accounts, profile creation, and multiple-pet ownership.
3. Pet photos, camera capture, and owner-confirmed AI breed data.
4. Portfolio layout, responsive formatting, reminders, and Dog missing entry point.
5. Unified timeline, mood history, and chart.
6. Veterinary records, Vet visit completed, summaries, and permissions.
7. Pet assistant, saved history, and recent veterinary context.
8. Community street dogs, passwordless followers, naming, and Lost & Found bridge.
9. Accessibility, loading feedback, privacy, mobile behavior, and recovery states.
10. Verification, full rehearsal, deployment, and handoff.

Do not begin later work by assuming earlier parts are complete. Update `PROJECT_STATE.md` after
each material change with evidence and the single next action.

## Safety and privacy checks before handoff

- Verify selected-pet isolation on every read/write route.
- Verify public registry and lost alerts do not expose private photos, medical details, exact
  locations, account identifiers, or private contact details.
- Verify passwordless street-dog followers are revocable and cannot edit unrestricted data.
- Verify found similarity produces only advisory candidate states and never automatic ownership,
  recovery, notification, or merge.
- Verify all AI facts carry provenance and uncertainty.
- Verify recent vet context is bounded and authorized.
- Verify the assistant never receives image bytes, paths, URLs, or base64.
- Verify red flags force urgent guidance and cannot be downgraded.
- Verify health prediction remains abstaining without approved observation-only data.
- Verify loading indicators, retry states, timeout states, and long-wait copy exist for every
  operation that can take more than a short moment.
- Verify phone layouts first, then tablet and desktop, with no horizontal overflow.

## Verification commands

Run focused tests for the current part, then:

```powershell
backend\.venv\Scripts\python.exe -m pytest -m protected -q
backend\.venv\Scripts\python.exe -m pytest backend/tests -q
Push-Location frontend; npm run typecheck; npm run lint; npm run build; Pop-Location
.\scripts\rehearse.ps1
git diff --check
git status --short
```

If the managed Windows environment reproduces the known TestClient/async/GPU harness hang,
record the exact command and limitation. Never claim a full-suite pass that did not complete.

## Cross-PC handoff record

After material work, update `PROJECT_STATE.md` with:

- Active plan and current part
- What changed and why
- Exact verification commands and results
- Any skipped gate or environmental limitation
- Dataset/model/privacy boundary status
- The one next action for the next AI or PC

Commit and push the plan/state documents only when the user authorizes Git changes. Once pushed,
another AI should start with this file, `AGENTS.md`, `PROJECT_STATE.md`, and `PROJECT_PLAN.md`.
