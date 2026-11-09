# Furever cold-start plan for a new PC or AI

This is the standalone resume guide for the current ten-part implementation plan. Do not
rely on chat history. Read these files in order:

1. `AGENTS.md` — safety, data, and verification rules.
2. `PROJECT_STATE.md` — authoritative current part, status, evidence, and next action.
3. `PROJECT_PLAN.md` — acceptance criteria for the ten parts.
4. `README.md` and `SETUP.md` — environment and run commands.
5. `docs/SHARED_DATASETS.md` — sources, licenses, ignored paths, and regeneration commands.
6. `docs/IDENTITY_MIGRATION_CONTRACT.md` — the Part 1 schema, route, and rollback contract.

## First commands on a fresh checkout

```powershell
git status --short
git log -1 --oneline
Get-Content AGENTS.md
Get-Content PROJECT_STATE.md -TotalCount 120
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

Frontend dependencies, the backend virtual environment, model cache, photos, databases, and
archives are local/generated artifacts. They are intentionally ignored and must not be
committed. Use only approved synthetic fixtures for demos.

## Start and inspect the application

```powershell
.\scripts\dev.ps1
```

Open `http://localhost:5173`. The public Community Registry must remain usable without a
private owner login. The private flow is entered through My Dogs, and private dog selection
must be visible whenever owner data is shown.

## Current architecture to preserve

```text
Community Registry (public/shared)
  RegistryDog → sightings/photos/observations/care history/followers

My Dogs (authenticated/private)
  OwnerAccount → many PrivateDog profiles → private records/assistant/lost cases

Lost & Found (controlled bridge)
  LostDogCase → FoundReport → advisory candidate → human confirmation → notification
```

The current repository has a legacy `dogs` table where one dog is one login identity. Treat
it as migration input, not as the target design. Before changing dog-scoped code, inventory
all consumers with:

```powershell
rg -n 'dogs\\.id|get_current_dog|dog_id|current_dog' backend frontend
```

Private records that must remain correctly scoped include assessments, medications, visits,
visit documents, scans, scan pages, extractions, moods, veterinarian records, assistant
context, and stored media. The shared `registry_dogs` tables are a separate identity domain
and must not be merged into private pets.

The route ownership matrix and complete legacy consumer inventory are maintained in
`docs/IDENTITY_MIGRATION_CONTRACT.md`; read it before changing authentication or any
dog-scoped record API.

## Implementation order

Work strictly in `PROJECT_PLAN.md` order:

1. Architecture and migration contract.
2. Owner accounts and multiple private dogs.
3. Reusable camera/photo intake.
4. Street-dog followers and naming governance.
5. Separate private/public passports and timelines.
6. Lost-dog alerts.
7. Found reports, advisory matching, and notifications.
8. Context-aware observation-only assistant.
9. Integrated UX and permissions.
10. Verification, rehearsal, and handoff.

Do not begin lost/found matching before the owner/private-dog identity boundary and camera
privacy contract are stable. Do not begin assistant context refactoring before selected
private-dog and public-registry contexts are explicit.

## Safety checks before any handoff

- Confirm the assistant receives structured observations/records only, never image bytes,
  paths, URLs, or base64.
- Confirm private medical data, exact locations, owner identity, and contact details are not
  exposed through the public registry or lost alerts.
- Confirm visual similarity produces a possible match, never automatic identity or ownership
  transfer.
- Confirm red flags force urgent guidance and cannot be downgraded by the assistant.
- Confirm missing health approval leaves the predictor abstaining.
- Run focused tests, the protected suite, frontend checks, migration rehearsal, `git diff
  --check`, and `git status --short`.
- Update `PROJECT_STATE.md` with evidence, limitations, current part, and next action.

## Cross-PC handoff format

After material work, update `PROJECT_STATE.md` with:

- Active plan and current part
- What changed and why
- Exact verification commands and results
- Any environmental limitation or skipped gate
- Dataset/model/privacy boundary status
- The single next action for the next AI or PC

Never claim a feature, migration, demo journey, health checkpoint, or field result is
complete merely because code or a script exists.
