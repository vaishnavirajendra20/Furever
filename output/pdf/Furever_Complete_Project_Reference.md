# Furever - Complete Project Reference

Personal reference edition - 18 November 2026. Companion PDF: 196 pages.

## Contents

- [Reading this project reference](#reading-this-project-reference)
- [Product purpose, actors and domain boundaries](#product-purpose-actors-and-domain-boundaries)
- [System architecture and complete request journeys](#system-architecture-and-complete-request-journeys)
- [Working-tree findings that change how the project should be understood](#working-tree-findings-that-change-how-the-project-should-be-understood)
- [Repository structure and where to change each concern](#repository-structure-and-where-to-change-each-concern)
- [Visual design, interaction language and responsive rules](#visual-design-interaction-language-and-responsive-rules)
- [Setup, launch, operation and recovery guide](#setup-launch-operation-and-recovery-guide)
- [Every page, component and frontend workflow](#every-page-component-and-frontend-workflow)
- [Computer vision, AI reasoning and data pipeline](#computer-vision-ai-reasoning-and-data-pipeline)
- [Backend domains, permissions, storage and operations](#backend-domains-permissions-storage-and-operations)
- [Exact frontend route map](#exact-frontend-route-map)
- [Complete API endpoint and request inventory](#complete-api-endpoint-and-request-inventory)
- [Complete database and validation field dictionary](#complete-database-and-validation-field-dictionary)
- [Complete configuration reference](#complete-configuration-reference)
- [Schema migration history](#schema-migration-history)
- [Backend module-by-module implementation map](#backend-module-by-module-implementation-map)
- [Frontend file and contract map](#frontend-file-and-contract-map)
- [Visual tokens, responsive breakpoints and motion inventory](#visual-tokens-responsive-breakpoints-and-motion-inventory)
- [Dependencies, package versions and build configuration](#dependencies-package-versions-and-build-configuration)
- [Setup, dataset, training, evaluation and maintenance scripts](#setup-dataset-training-evaluation-and-maintenance-scripts)
- [Complete test coverage inventory](#complete-test-coverage-inventory)
- [Fixed symptom, condition and evidence vocabularies](#fixed-symptom-condition-and-evidence-vocabularies)
- [Supporting contract: PROJECT_PLAN.md](#supporting-contract-project_planmd)
- [Supporting contract: docs/IDENTITY_MIGRATION_CONTRACT.md](#supporting-contract-docsidentity_migration_contractmd)
- [Supporting contract: MODEL_CARD.md](#supporting-contract-model_cardmd)
- [Supporting contract: DATASET_CARD.md](#supporting-contract-dataset_cardmd)
- [Supporting contract: TEST_REPORT.md](#supporting-contract-test_reportmd)
- [Supporting contract: docs/PART7_HEALTH_EVIDENCE_CONTRACT.md](#supporting-contract-docspart7_health_evidence_contractmd)
- [Supporting contract: docs/PART8_DATASET_CARD.md](#supporting-contract-docspart8_dataset_cardmd)
- [Supporting contract: docs/PART9_HEALTH_SCREENING_MODEL_CARD.md](#supporting-contract-docspart9_health_screening_model_cardmd)
- [Supporting contract: docs/SHARED_DATASETS.md](#supporting-contract-docsshared_datasetsmd)
- [Supporting contract: docs/part19_identification_calibration.md](#supporting-contract-docspart19_identification_calibrationmd)
- [Supporting contract: docs/part15_operations.md](#supporting-contract-docspart15_operationsmd)
- [Supporting contract: HARDWARE_BASELINE.md](#supporting-contract-hardware_baselinemd)
- [Supporting contract: docs/part16_known_limitations.md](#supporting-contract-docspart16_known_limitationsmd)
- [Supporting contract: docs/part22_field_pilot.md](#supporting-contract-docspart22_field_pilotmd)
- [Supporting contract: docs/part17_accessibility_checklist.md](#supporting-contract-docspart17_accessibility_checklistmd)
- [Complete source and documentation file manifest](#complete-source-and-documentation-file-manifest)

# Reading this project reference

Edition: 18 November 2026. Prepared for the project owner as a detailed personal reference.
This document examines the current E:/Furever working tree, including uncommitted source.
The submission copy is a separate snapshot and is not used as the source of truth here.

The guide combines explanatory chapters with complete source-derived route, schema,
configuration, migration, module, dependency, visual-token and test inventories. Paths are
relative to the project root. These references let a developer find the implementation
without treating an older planning document as proof of current behavior.

The scope is application source and engineering documentation. Private pet photographs,
owner records, databases, credentials, downloaded datasets, model binary contents, caches
and third-party node_modules/virtual-environment internals are deliberately not reproduced.
They are described by purpose and lifecycle. A full source listing is not substituted for
an explanation of the system.

Status vocabulary: IMPLEMENTED means a source path exists and is described as written;
DOCUMENTED means a claim or historical result is recorded in the repository; VERIFIED IN
THIS DOCUMENT BUILD means the extraction/rendering checks were actually performed now;
OPEN means a limitation or unresolved path was found. No live endpoint, hardware speed,
model accuracy, clinical performance, or fresh application test pass is implied by this
documentation build. Historical test counts retain their dates and scope.

The current ledger marks Parts 1-10 complete at a local-prototype boundary. That is narrower
than production readiness. Navigation refinements, the full timeline page and private photo
identity checks were added afterward. The implementation remains a moving working tree.

Use the first chapters for product and workflow understanding; the audit chapters explain
individual pages, backend domains and AI internals; the reference appendices give exact
routes, fields, settings and filenames; the supporting contracts preserve important safety,
data, operations and evaluation details. The PDF has a contents list, bookmarks and page
numbers. The Markdown carries the same substantive content in an editable format.


# Product purpose, actors and domain boundaries

Furever supports continuity of care across two distinct situations. A street dog may be seen
by several unrelated community members, so its registry identity and sightings are shared.
A household may own several Pet Dogs, so its account needs separate private portfolios with
authorized caregivers and veterinary records. The product connects these situations only
through controlled lost/found evidence and advisory similarity.

An OwnerAccount is a human authentication identity. It can contain many PrivateDog records,
called Pet Dogs in the interface. A RegistryDog is a shared believed dog identity and does
not belong to the first person who names or reports it. The old Dog model remains for
compatibility with inherited visits, medication, scans and assessments. A RegistryDog legacy
link and PrivateDog legacy_dog_id preserve mappings; they do not make the domains equivalent.

Anonymous visitors can browse the registry, identify dogs by photo, submit sightings and
found reports. Passwordless street-dog followers hold revocable tracking links. Contributors
use governed identity/review functions. Pet owners use a password-protected account, and
members obtain access through an explicit per-pet membership. Veterinarians use a separate
account/token and require an owner grant for each Pet Dog. Self-registration as a veterinarian
is not proof of verified professional identity.

The first verified contributor can propose a canonical street-dog name; later users contribute
aliases or correction requests rather than freely overwriting it. A name, breed label, visual
similarity score or photograph is not ownership proof. Matches are suggestions with explicit
uncertainty. A human confirmation records a decision; merge/split and moderation operations
are audited and do not quietly erase conflicting evidence.

The care assistant is an observation-only support tool. Structured evidence, selected-pet
records and bounded recent veterinary text can inform its questions and explanations. Raw
images, image paths, media URLs and base64 do not belong in its prompt. Deterministic red flags
set a minimum urgency that generated text cannot lower. The health predictor must abstain
until an approved observation-only manifest and checkpoint exist. Disease labels cannot be
renamed into visible-sign targets to make a training dataset appear ready.

Sources: AGENTS.md; PROJECT_PLAN.md; PROJECT_STATE.md; accounts/models.py;
registry/models.py; api/owners.py; api/private_veterinarians.py; triage and llm packages.


# System architecture and complete request journeys

The client is a React/TypeScript single-page application using BrowserRouter. App.tsx mounts
AuthProvider, OfflineBanner, MainNav and the route focus shell. A route transition scrolls
to the top and focuses the main content. The client calls relative /api URLs. Vite proxies
that prefix to the FastAPI backend at 127.0.0.1:8000 and removes /api before forwarding.
The development frontend is normally on port 5173. Ollama is an optional local service on
port 11434. The database and media roots live on disk rather than in the browser bundle.

FastAPI includes independent routers for health, integration, governance, progress, analysis,
triage, clinics, legacy dogs, owners, private veterinarians, lost/found, visits, medications,
moods, assessments, scans, extractions, veterinarian directory and registry. SQLAlchemy
sessions are request-scoped. Alembic applies the schema before normal startup workflows.
The application lifespan sweeps ephemeral sessions, starts the sweeper and releases models
on shutdown. Middleware records request timing and error counts.

Street-dog path: select/capture a photo -> browser preparation -> upload validation ->
dog detection and subject checks -> model descriptor -> candidates or abstention -> user
review -> existing dog sighting or new dog registration -> durable metadata-clean media ->
passport/timeline -> cautious assistant and escalation. Searching text/code/alias is an
alternative entry to the same public passport. A result does not silently establish identity.

Pet path: choose Pet Dog account -> register/sign in -> My Dogs -> select/create a pet ->
portfolio -> private photo intake -> compare against this pet's reference vectors -> user
confirmation if different -> private save -> separate analysis upload and progress stream ->
save AI provenance -> view gallery/timeline -> confirm/correct breed if desired. Reminders,
moods, veterinary records and assistant checks attach to the selected pet UUID and access.

Veterinarian path: choose veterinarian account -> authenticate -> list granted pets ->
select pet -> read permitted records and AI history -> add veterinarian report. Owner-created
Vet visit completed summaries are a separate record type from veterinarian-authored reports.
Revoking a grant blocks subsequent authorized API access. These records are private.

Lost/found path: owner opens Dog missing -> publishes selective public markings and area ->
finder submits a photo and general area -> eligible evidence generates advisory candidates
and safe in-app notification records -> human review/contact process. Private medical history,
exact addresses and owner contact details are not part of the public matching surface.

Analysis path: POST creates an analysis session identifier; server stages emit progress;
EventSource receives stage events; client retrieves final structured evidence and warnings.
Durable photo storage and transient analysis sessions have different lifetimes. Saving a
photo, starting analysis and persisting analysis provenance are separate requests, so partial
failure must be explained rather than assumed atomic.

Operational path: setup creates environments/dependencies and schema; development script
opens service processes; the Windows tray launcher locates the repository, applies migrations,
starts/reuses services, waits for responses and opens the browser. Closing a browser tab does
not necessarily stop the servers. Stop Furever in the tray terminates launcher-owned children.


# Working-tree findings that change how the project should be understood

The source and historical documentation differ in several important places. These are recorded
here so this guide does not reproduce the earlier overstatements as verified behavior.

Private-photo identity checks use embedding(), which falls back to a classical RGB/edge
descriptor when neural weights are unavailable. Public registry matching uses the strict
production neural path. A private no-reference result is generated before any legacy
references without vectors have been backfilled. Existing gallery images with null vectors
are ignored, so uploading to an older pet can still establish a first reference.

The private checker compares the full RGB image, not prepare_dog_image()'s validated dog crop.
The upload endpoint saves needs_confirmation results even without a confirmation flag; the
pause is enforced by the browser preflight rather than a server-side rejection. The schema
stores a comparison score and reference ID but no descriptor version. It stores the user's
confirmation separately. These are implementation limits, not proof that every visually
different dog will be caught. The gallery response omits the message required by the TypeScript
identity interface, although the preflight response contains that message.

Public found-report matching currently uses the canonical image SHA-256 against photos
selected for active, unexpired lost cases. It is exact-evidence matching, not general visual
recognition of a newly photographed missing dog. Only cases with a matching selected photo
produce candidate/notification rows. A single eligible case yields possible_match, multiple
cases yield needs_confirmation, and no exact match yields insufficient_evidence. A queued
notification database row is not proof that an email, SMS or push message was delivered.

The private photo UI retains identityCheck after a confirmed save. Because the main save button
is disabled when the state is needs_confirmation, selecting another file resets the check.
Analysis is started after the durable save, and failed startup can leave a saved photo with
pending analysis until a later recovery. The photo capture can remain available during work
on pages that do not pass the disabled prop; race behavior needs browser testing.

Owner sessions persist in localStorage, but token expiry and hostname separation still apply.
localhost:5173 and 127.0.0.1:5173 are separate browser origins. Logging in on one does not log
in on the other. The launcher uses 127.0.0.1 while older setup prose uses localhost. Persisting
a token does not create a permanent session or implement server-side logout revocation.

The README says private-dog routes were retired, but current App.tsx contains active My Dogs,
private profile and timeline pages. Several legacy routes redirect to registry even though
their backend domain code remains. Retained ThemeToggle, decorative components or styles are
not automatically visible in the active shell. CSS import order means the clay layer overrides
older gold/black design tokens. The source-derived visual audit later explains this cascade.

Setup is documented but not a universally proven one-click installer: setup.ps1 expects a
specific per-user Python312 location, installs CUDA torch when torch is absent, and does not
verify that an existing torch has working CUDA. The trained breed checkpoint is excluded from
Git and is not produced by merely downloading generic model weights. A fresh machine needs
the explicit breed preparation/training or an independently distributed approved checkpoint.

The launcher accepts HTTP status codes below 500 as readiness and checks port occupancy for
frontend reuse. That is weaker than validating every model/database/optional service. Its
backend does not use --reload, so editing backend source can require a restart; frontend HMR
can update ahead of it. Logs record a historical frontend EPIPE failure; this guide does not
claim a current live reproduction or repair. Development launch paths and reusing a running
backend can lead to stale code or schema until migrations/restart are applied.

Historical Windows TestClient stalls mean the full backend regression suite has no recent
complete pass in the current ledger. The protected test and focused results remain useful
but are not equivalent to live end-to-end QA. Desktop/mobile visual, zoom and screen-reader
sign-off remain separate from static CSS inspection.

Tracked media were found in the original Git index during submission preparation even though
the product plan says private media should be ignored. The sanitized submission copy excludes
them. Adding ignore rules does not remove already tracked files or their history. This personal
reference does not reproduce their bytes, names, account identifiers or medical contents.


# Repository structure and where to change each concern

The repository is organized by a React client, a Python application, operational scripts,
and evidence/handoff documentation. The named trees below are architectural boundaries;
the complete file manifest later lists individual source files and line counts.

```text
Furever/
  frontend/
    src/App.tsx                 Active browser routes and application shell
    src/pages/                  Public registry, Pet Dogs, vet and assistant screens
    src/components/             Reusable inputs, status, navigation and care panels
    src/hooks/                  Auth, location and viewport reveal state
    src/lib/                    Typed API clients, downscaling, offline storage
    src/styles/                 Tokens, older layers, clay design and motion overrides
    src/types/                  Shared evidence types generated from JSON Schema
  backend/
    app/api/                    FastAPI route handlers and authorization entry points
    app/accounts/               Owner/PetDog records, validation and private media
    app/registry/               Community identities, retrieval, review and governance
    app/cv/                     Detection, segmentation, pose, appearance and classifier
    app/imaging/                Upload validation, normalization and quality metrics
    app/pipeline/               Stage contracts, progress, execution and model lifecycle
    app/services/               Analysis job orchestration
    app/triage/                 Fixed symptom vocabulary, questions and urgency rules
    app/llm/                    Local language model access and image boundary guard
    app/schemas/                Evidence and service request/response contracts
    app/storage/                Ephemeral analysis session storage and cleanup
    app/vet/                    Geocoding/clinic lookup, cache and attribution
    app/veterinarians/           Vet identities, grants and record models
    app/visits/, medications/,  Retained care-history domains
    moods/, assessments/        Mood and assessment persistence
    app/scans/, extractions/    Retained scan/OCR/review pipelines
    app/db/                     SQLAlchemy base, engine and session dependency
    alembic/versions/            Forward and rollback schema migrations
    scripts/                    Model/data preparation, training, calibration and repair
    tests/                      Unit, contract, safety, API and integration coverage
  shared/                       Generated cross-language JSON Schema
  scripts/                      Setup, certificates, launch, checks and backup/restore
  launcher/                     .NET Windows tray launcher source
  docs/                         Design, contracts, evaluation and cross-PC handoff
  evaluation/                   Reproducible metadata/manifest examples
  SUBMISSIONS/                  Separate sanitized submission snapshot and ZIP
  output/pdf/                   This personal reference PDF and Markdown
```

Runtime directories include uploads, documents, registry_media, private_pet_media, models,
data, backend/.cache, environments and local databases. They have operational meaning but
do not belong in an ordinary source package. The original repository's current ignore/index
state must be checked before Git publication; the architectural rule is not proof that every
historical file followed it.

For page layout, edit the route component and the final CSS layers, checking mobile before
desktop. For a record field, update ORM, Pydantic schema, migration, API serialization and
typed client together. For AI evidence, update the shared schema and generation gate as well
as Python inference and TypeScript presentation. For identity behavior, inspect matching,
repository confirmation and governance rather than changing a breed threshold. For assistant
safety, inspect ontology, deterministic urgency, state machine, context builders and output
filters; prompts alone do not establish the boundary.

For a new machine or AI, read AGENTS.md, PROJECT_STATE.md, PROJECT_PLAN.md and
docs/COLD_START_PLAN.md before changing behavior. Several old documents refer to retired
numbered roadmaps; the active ten-part plan and actual routes take precedence. Keep the
test evidence and limitations with any updated status, and publish Git changes only with
the owner's authorization. This document itself changes no application logic.


# Visual design, interaction language and responsive rules

The current design is a soft clay interface with a pale lavender ground, warm off-white cards,
pink primary emphasis, lavender comparison surfaces, mint support accents and soft inset/drop
shadows. Instrument Sans is imported from Google Fonts; a local-face alias and sans-serif
fallback handle unavailable fonts. The first paint can therefore differ without network font
access. The actual styles load theme.css, app.css, redesign.css, clay.css and motion.css in that
order. Earlier styles remain in the source, but later specificity/cascade determines the result.

Important clay tokens: ground #f1f2fa, ink #383139, secondary ink #48404b, accent #f6a3ca,
support #c0efdc, comparison #ded0f9, warm #f9e7a8, cool #c5e5fb and surface #fffdf7. Standard
body text is 16 px, small 15 px, metadata 13 px and caption 12 px; reading leading is 1.55.
Surface rounding is 38 px, hero tray rounding 70 px, pill controls 999 px, disclosure 25 px.
Main gap is 24 px, compact gap 20 px and paragraph gap 18 px. Focus uses a 3 px purple outline.
Exact token declarations, media queries and animations are inventoried later in this guide.

The registry hero combines large text and CSS clay sculpture, then search/identify tools and
results. Pet profiles use a two-column hero on wide screens with the pet image on the right;
phones stack it. Details are display-first, with an Edit action exposing a form. Timeline,
photos, veterinary care, moods, reminders and assistant use consistent surfaces, gaps and
labels. The lost-dog action expands only on request rather than reserving a full open form.

MainNav keeps public choices short. It adds My Dogs or the veterinarian workspace and Log out
for the active account. On narrow screens a compact popover anchors below Menu instead of
stretching the entire header. Active links and focus are visible, and the shell returns focus
to content after navigation. A skip link is provided for keyboard users.

PhotoCapture is a styled file input with a plus icon, file-name/selection action, guidance and
object-URL preview. capture=environment requests a rear camera where supported; it is a browser
hint, not a guarantee of a dedicated camera interface on every device. The native picker is the
fallback. Object URLs are revoked on replacement/unmount. Downscaling and server-side rewrite
are separate operations; preview alone does not establish metadata removal.

LoadingStatus appears immediately for active requests. It uses three animated dots, an
indeterminate track on panel variants, task title/detail, role=status and polite live text.
At eight seconds it explains the long wait. The bar does not indicate a measured percent and
must not be interpreted as one. Stages from server progress provide more meaningful status.
Reduced-motion overrides are declared in motion.css and theme styling.

Forms use semantic labels, error/status regions, disabled busy actions and constrained grids.
Mood history uses categorical rows rather than a misleading numerical health score and is
accompanied by text counts. Urgency has text as well as reserved warning colours. Approximate
location, AI uncertainty and record provenance should be readable without interpreting colour.
Actual mobile/browser accessibility still requires testing at the target dimensions, zoom,
keyboard and assistive technology; this reference describes source behavior, not certification.


# Setup, launch, operation and recovery guide

The supported documented workstation is Windows 11, Python 3.12, Node and npm, an NVIDIA CUDA
environment for the developed CV path, and optional Ollama. .NET 8 SDK is needed to publish
the launcher from source. Check frontend/package-lock.json package engines for the installed
Vite version: the old blanket Node 20+ prose does not express every minimum minor version.

Start from a clean source checkout or extract the source ZIP into a writable folder. Open
PowerShell at the project root. Run .\scripts\setup.ps1. It generates a certificate bundle,
locates per-user Python312, creates backend/.venv, upgrades pip, configures the CA certificate,
installs torch/torchvision from the CUDA index if absent, installs backend development
dependencies, applies Alembic migrations, installs frontend packages and runs a GPU baseline.
This can download substantial files and requires network access. A failure must be checked;
PowerShell ErrorActionPreference is not by itself a reliable native-program exit-code gate.

To start developer services run .\scripts\dev.ps1. It checks the environment, applies
migrations, starts Ollama if installed and launches backend/frontend shells. The backend
development command uses uvicorn app.main:app --reload --port 8000. The frontend uses npm run
dev. Open the same hostname consistently at port 5173. /docs on port 8000 exposes API docs;
/health reports dependency fields, and /metrics reports local request metrics.

Optional assistant models are prepared with ollama pull qwen2.5:3b-instruct-q4_K_M and
ollama pull nomic-embed-text. CV processor/weights use the local cache when their loaders
support downloading. The custom breed checkpoint requires its own preparation. Training
datasets are not a normal requirement for an ordinary judge to click through UI functions,
but trained inference artifacts must exist for the corresponding model function to work.
The model/data audit chapters explain the distinction and fallback behavior.

For the tray launcher, run .\scripts\build-launcher.ps1 after installing .NET SDK. Keep
the generated Furever.exe under the repository so its parent-directory search finds backend
and frontend. Startup applies migrations, optionally starts Ollama, starts/reuses ports,
waits up to the configured intervals, opens the browser and shows a ready balloon. Right-click
the tray icon to open the site, view logs or Stop Furever. A reused process is not necessarily
owned/stopped by this launcher instance. Logs are under LocalAppData/Furever.

Verification commands: scripts/check.ps1 runs deterministic backend tests, calibration,
protected invariants, Ruff, mypy, schema freshness, frontend typecheck and build. It does not
provide the same visual assurance as clicking the site. scripts/rehearse.ps1 uses a temporary
database for clean migrations and a frontend production build. It is a migration/build
rehearsal, even if older operations prose claims a broader smoke flow. Full tests can hang
in the documented Windows harness; record the outcome rather than reporting success early.

For failures, distinguish connection refused (no server listener), gateway errors (frontend
proxy cannot reach backend), unauthorized/expired token (sign in again), stale schema (run
migrations before restart), missing weights (prepare the exact loader checkpoint), camera
absence (use file picker), and optional LLM unavailable (deterministic fallback). Check
launcher/frontend/backend logs before assuming waiting will solve a persistent failure.

Database backups use the SQLite backup API. Durable registry snapshots must pair database
records and media; a database-only copy cannot restore referenced images. Private pet media
and veterinary documents also need an intentional backup/retention strategy. Inspect before
restore; confirmation flags are deliberately required. Session sweeps must never reach durable
media roots. Restore paths and schema compatibility must be checked before replacing data.


# Every page, component and frontend workflow

## Furever frontend source audit

Audit date: 18 November 2026. Repository: `E:/Furever`. Scope: the current working-tree frontend, excluding `SUBMISSIONS` entirely. This report describes source behavior, including existing uncommitted changes; it is not an audit of a clean Git revision or a deployed build.

All 55 files under `frontend/src` were read: 14 page modules, 15 components, five hooks, 13 library modules, five CSS files, the generated evidence types, and the two application entry files. Also inspected: `frontend/package.json`, TypeScript configurations, `vite.config.ts`, `index.html`, the frontend README, and the controlled loading-test server. Repository handoff and current-plan context were consulted. Application source was not edited. This documentation file is the only intentional change made for the audit.

Evidence convention: references identify current source files and one-based line numbers. Findings marked **implemented** follow directly from handlers, rendered elements, or CSS. **Limitation** identifies missing frontend behavior or a concrete state/cascade problem. **Backend-dependent claim** means the frontend sends a request or displays a statement, but this audit does not establish server enforcement, model accuracy, delivery, privacy guarantees, or production readiness. No browser rendering, screen-reader testing, real account mutation, model execution, or end-to-end workflow was performed.

## 1. Application structure and route inventory

The application is a React 19 / TypeScript / Vite single-page application using React Router. Runtime dependencies are React, React DOM, and React Router; there is no charting, component-system, animation, state-management, or query-cache dependency. The mood chart is authored directly as SVG. Pages are statically imported, with no route-level lazy loading or Suspense boundary. The application mounts in React StrictMode. Sources: [package.json](E:/Furever/frontend/package.json), [main.tsx:1](E:/Furever/frontend/src/main.tsx:1), [App.tsx:1](E:/Furever/frontend/src/App.tsx:1).

`BrowserRouter` wraps the legacy contributor `AuthProvider`, an offline banner, the main navigation, and a focusable main region. There is no global error boundary. On pathname changes the application scrolls to the top and focuses `main`; query-only changes do not trigger this behavior. All routes share the navigation, including account forms and assistant screens. Source: [App.tsx:24](E:/Furever/frontend/src/App.tsx:24).

| URL | Actual rendered behavior | Access / context |
| --- | --- | --- |
| `/` | Redirects to `/registry`, replacing browser history | Public |
| `/registry` | Text search plus embedded photo identification | Public |
| `/find-dog` | Redirects to `/registry`; no independent identification page at this URL | Public |
| `/report` | New/existing street-dog sighting, connected preview, explicit save consent | Public; query can initialize existing code |
| `/found-report` | Found-dog photo, general area, optional notes, advisory match response | Public |
| `/registry/dogs/:dogId` | Shared care passport, history, photos, observations, follow action | Public read; contributor token for observation review |
| `/registry/follows/:trackingToken` | Passwordless tracking preferences and revocation | Possession of link token |
| `/registry/dogs/:dogId/chat` | Guided care assistant with registry ID | Public assistant context |
| `/login` | Account-type choice, not a credential form | Public |
| `/owner-login` | Pet-owner login or registration | Owner credentials |
| `/contributor-login` | Legacy registry-review login | Separate legacy dog/contributor credentials |
| `/my-dogs` | Pet list, creation, archive, assistant entry | Requires locally stored owner token; server checks requests |
| `/my-dogs/:dogId` | Private pet portfolio and record management | Owner-token requests, selected pet ID |
| `/my-dogs/:dogId/timeline` | Full private timeline with client filters and pagination | Owner-token requests, selected pet ID |
| `/veterinarian-portal` | Veterinarian credentials or granted-pet workspace | Separate veterinarian token |
| `/triage` | Guided assistant; optional `privateDogId`, `lost`, or `found` query context | Anonymous or available contributor/owner token |
| `/profile`, `/result/*`, `/assist/*`, `/history/*`, `/scans/*`, `/veterinarians/*`, `/medication/*` | Redirect to `/registry` | Legacy paths are not working feature pages |
| Any other path | Redirect to `/registry` | No explicit 404 page |

Source for the complete route table: [App.tsx:41](E:/Furever/frontend/src/App.tsx:41). `RegistryMatchPage` remains a page-named module but is rendered inside `RegistryPage`; it is not directly registered as a route.

## 2. Shared navigation, sessions, and shell behavior

### 2.1 Navigation

The brand is a star-like glyph in a pink circular mark followed by "Furever"; clicking it opens the Registry. Three public navigation actions always exist: Find a street dog, Add a sighting, Report found dog. Signed-out navigation adds Sign in. A detected owner session adds My Dogs and Log out; a veterinarian session adds Veterinarian workspace and Log out. The active route uses React Router `NavLink`; Registry matches exactly, while account paths can remain active on descendants. There is no footer, breadcrumb system, pet switcher, notification center, account settings, or global search. Source: [MainNav.tsx:4](E:/Furever/frontend/src/components/MainNav.tsx:4).

At widths up to 760px, a Menu button opens a compact right-anchored popover. It carries `aria-expanded`, `aria-controls`, and an open/close accessible label. Following a link closes it. Changing pathname or query closes it because the recorded open location no longer matches. Escape on the toggle closes it; Escape inside the navigation closes it and restores focus to the toggle. There is no outside-click handler, focus trap, backdrop, or explicit focus transfer on opening. It is ordinary navigation, not an ARIA application menu. Sources: [MainNav.tsx:26](E:/Furever/frontend/src/components/MainNav.tsx:26), [clay.css:374](E:/Furever/frontend/src/styles/clay.css:374), [motion.css:70](E:/Furever/frontend/src/styles/motion.css:70).

**Cascade detail:** clay CSS declares the closed mobile links `display:none`, but later `motion.css` sets `.main-nav-links { display:block }` and its mobile rules hide closed links with visibility, opacity, and translation. The final closed popover is positioned and hidden; it is not simply the original display-none implementation. Desktop navigation stays in normal flow rather than sticking over content.

### 2.2 Three independent account systems

1. **Contributor/legacy dog auth:** `ivp-auth-token` is persisted by `AuthProvider`, revalidated using `GET /dogs/me`, and exposed through `useAuth`. Any revalidation failure clears this token. Registration/update/logout functions exist in the provider, but the routed contributor page only offers login. The global "Checking your sign-in" message refers to this system. Sources: [AuthProvider.tsx:14](E:/Furever/frontend/src/components/AuthProvider.tsx:14), [useAuth.ts:15](E:/Furever/frontend/src/hooks/useAuth.ts:15), [App.tsx:40](E:/Furever/frontend/src/App.tsx:40).
2. **Owner auth:** `furever-owner-token` is written directly by the owner login page and read directly by pet pages. There is no shared owner-auth provider or global owner-session revalidation. Pet pages use API responses to determine actual availability. Source: [OwnerLoginPage.tsx:19](E:/Furever/frontend/src/pages/OwnerLoginPage.tsx:19).
3. **Veterinarian auth:** `furever-veterinarian-token` and cached `furever-veterinarian-session` are managed by the veterinarian page. It validates access by fetching granted pets. Any failure fetching that list clears the local veterinarian token, including a possible temporary network/server failure. Source: [PrivateVeterinarianPage.tsx:32](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:32).

The navigation chooses an account using `furever-active-account`, then falls back to the existence of owner and veterinarian tokens. Token existence is not evidence of validity. Logout clears only the active owner/veterinarian session and the active marker, then goes to Registry. If the other account token remains, fallback can immediately show that other account. Contributor authentication is not represented by the main navigation, and its token is not cleared by main-navigation logout. Sources: [MainNav.tsx:12](E:/Furever/frontend/src/components/MainNav.tsx:12), [MainNav.tsx:38](E:/Furever/frontend/src/components/MainNav.tsx:38).

**Limitation:** veterinarian login/logout happens on the same route and updates state only within that page. `MainNav` listens for cross-document `storage` events, which same-document storage writes do not dispatch, and the page does not send a custom session event. Its navigation can therefore remain stale until another navigation or rerender. Owner login navigates and consequently refreshes the shell. Many owner/veterinarian/follow storage reads are unguarded; unlike the theme and legacy provider, these paths can throw when storage is unavailable.

## 3. Page-by-page behavior

### 3.1 Registry  -  `/registry`

Sources: [RegistryPage.tsx:10](E:/Furever/frontend/src/pages/RegistryPage.tsx:10), [RegistryMatchPage.tsx:23](E:/Furever/frontend/src/pages/RegistryMatchPage.tsx:23).

**Visible structure.** A large pink hero contains the community-registry eyebrow, "Find a street dog," explanatory text, Add a sighting action, and a decorative CSS sculpture: mint organic orb, lavender paw block, small yellow object. Below it are a search card, result area, and an identification section headed "Identify a street dog by photo." The embedded identification module hides its own hero through CSS, so the user sees one main page heading rather than two visible hero blocks.

**Text search controls and state.** The labelled text input accepts registry code, name, or neighbourhood alias. Search submits `GET /registry/dogs?query=...`. A ref rejects overlapping requests; loading disables the input and submit button. An inline live loading status appears. Before searching, the empty state invites a search; after a zero-result search, it suggests checking the code or adding a sighting. Returned cards link to the passport and show code, display name or unnamed fallback, distinguishing marks or fallback, and aliases. No result thumbnails, map, filters, sorting, count, debounce, pagination, or browse-on-load request exists. Empty queries are not blocked client-side.

**Failure behavior.** Errors appear in an alert. Existing results are not cleared at search start or on failure, so an error can coexist with results from a previous query. The query/results are component state, not URL parameters or persisted state; leaving and returning loses them. Text-search matching semantics are server-dependent.

**Photo identification.** The shared picker accepts one camera/file image and shows a local square preview. Selecting another image clears old result/error. Identify dog validates presence, downsizes when applicable, posts multipart data to `/registry/match`, and displays a loading panel. It prevents duplicate in-flight requests and disables photo selection while searching. On success the result section receives programmatic focus and is also a polite live region.

**Result states and actions.** `candidates` maps to "Possible registry match"; `needs_confirmation` to "Needs a human check"; `new_or_uncertain` to "No safe match found." It displays dog-detection percentage and the server message. Each candidate shows registry code, name, visual similarity percentage, Open passport, and an assistant link. Only the new/uncertain state offers Register as a new dog. Candidate reference-photo ID and the returned threshold are not displayed; there is no side-by-side candidate image, manual candidate confirmation operation, subject selection, or automatic merge.

**Claims versus implementation.** "We check the dog itself, not the background" and rejection of people/scenery/multiple prominent dogs are backend/model claims. The frontend sends a file and renders the response; it does not perform those classifications. Similarity is labelled as a suggestion and the disclaimer asks people to compare visible marks. Detection confidence and similarity are separate displayed values, not an ownership probability. A photo does not carry over automatically when the user chooses registration.

### 3.2 Street-dog sighting  -  `/report`

Source: [SightingCapturePage.tsx:11](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:11).

**Visual structure.** A wide rounded cream tray has the title "Register a street dog," introductory text, a substantial dashed photo well on the left, and workflow/privacy/review controls on the right. The columns stack at 760px. A selected preview appears below the picker. This page can update an existing passport despite its registration-oriented heading.

**Inputs.** Photo; New dog / Existing dog radio choices; Registry code when existing; optional neighbourhood; approximate-location consent checkbox. Query parameters initialize workflow and code: either `workflow=existing` or any `code` selects the existing branch. Changing photo, workflow, code, neighbourhood, or location consent invalidates the prior review and save consent. The radios are controlled independently but lack a shared HTML `name`, so native radio-group arrow-key behavior is not established.

**Two-stage submission.** A ref prevents concurrent submits. Missing photo produces an alert. A connected first request sends `/registry/sightings` with `confirm=false`. An `existing_match` response shows the first candidate and a message; otherwise a `preview` response enables a review section. Review shows filename, dog-detection confidence (zero/missing uses "passed"), locally entered neighbourhood, and backend health summary. A second explicit consent checkbox must be checked before Confirm and save. The second request sends `confirm=true`; controls are disabled while submitting. A successful save shows registry code and links to passport and assistant. It does not navigate automatically or clear the selected file.

**Existing-passport detour limitation.** "Use this passport" links to the same `/report` component with new query parameters. Workflow/code state is initialized only by `useState`; there is no query-change synchronization. Moving to the suggested code without unmounting can therefore leave the previous workflow/code in place. Source: [SightingCapturePage.tsx:12](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:12), [SightingCapturePage.tsx:177](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:177).

**Privacy precision.** No GPS request occurs here. The payload includes the neighbourhood whenever nonempty, even if location consent is false; it also sends the consent boolean. Server enforcement determines whether the label is retained. Review displays the local neighbourhood rather than the returned `location_label`, so it can visually suggest sharing even when consent is off. "Original metadata is not retained" describes intended saved-copy handling; the frontend optimizer does not always rewrite the original file.

**Offline workflow.** A new sighting cannot first be reviewed offline. Only a sighting already reviewed during a connected session can be confirmed into the IndexedDB queue after connection loss. The queue stores a Blob, filename, workflow, code, neighbourhood, consent, generated ID, and timestamp. The report page flushes on mount and on `online`, processing sequentially until a request throws. The app has no global queue worker or service worker; leaving this page removes its online listener. A queued request that returns a nonthrowing advisory response is still removed, because the flush does not inspect response state. There is no queue viewer, edit/delete/cancel control, expiration, idempotency key, or persisted link to a resulting passport. Sources: [SightingCapturePage.tsx:63](E:/Furever/frontend/src/pages/SightingCapturePage.tsx:63), [offlineQueue.ts:1](E:/Furever/frontend/src/lib/offlineQueue.ts:1).

**Recovery and limitations.** Messages provide preview/save/offline failure wording; a queue count is a status region. Successful queueing leaves the reviewed form available, allowing another confirmation to enqueue again. The first connected preview and later save both prepare/upload the image; there is no frontend preview token binding the two requests. Automatic queue retry depends on this page being mounted, not merely reconnection anywhere in the application.

### 3.3 Found-dog reporting  -  `/found-report`

Source: [FoundReportPage.tsx:10](E:/Furever/frontend/src/pages/FoundReportPage.tsx:10).

A pink hero says "Help reunite a dog safely." The cream form has a shared photo picker, required general area, optional notes, a loading panel, and Submit found report. General area/notes use a two-column desktop grid; the photo spans both columns; mobile is one column. The submit handler checks photo presence, prepares it, and posts multipart data to `/found-reports` with `contact_preference=platform_relay`. There is no account requirement or location permission request.

The saved result shows "Possible lost-dog match," "Needs human confirmation," or "No safe match yet," the server message, and a public reference code. It does not display candidate details or photographs, link to an owner/lost case, start a relay conversation, offer report editing/deletion, or provide a human confirmation workflow. Returned `photo_url` and `automatic_matching_is_advisory` are not used by rendering. Matching and private-contact nondisclosure are backend-dependent; the client does avoid collecting an owner phone/email here.

Only the submit button is disabled while busy; file/area/notes remain editable. Previous success is not cleared on new submission or input changes, so an old saved result may remain visible while a different report is edited or fails. Error is cleared after success, not at request start. There is no separate ref-based submission guard or offline queue.

### 3.4 Shared care passport  -  `/registry/dogs/:dogId`

Source: [RegistryProfilePage.tsx:17](E:/Furever/frontend/src/pages/RegistryProfilePage.tsx:17).

**Loading and hierarchy.** The page fetches the passport and care summary independently. Before the passport arrives it shows a live "Loading care passport" message and decorative skeleton. A profile error becomes an alert plus Back to registry. A summary error instead provides a safe fallback panel explaining contact unavailability and recommending a local vet/rescue for serious concerns. There is no dedicated retry button for these loads.

**Hero and facts.** Back link; pink hero with name/unnamed fallback, code and raw status; assistant link; Add sighting with existing code; Follow this dog. Facts show aliases, visible marks, sterilisation, vaccination. Returned breed guess, sex, estimated age, and medication collection are not surfaced in this facts section. There is no rename, alias editor, naming claim, correction request, merge, moderation queue, or audit-history control in the routed UI.

**Care action panel.** Server-provided heading/label/message/action and approximate last area appear. High priority uses `role=alert`. Conditional "Get help finding a vet" links to the assistant, where the locator is only available after a completed assessment. "Contact a rescue team" links to the sighting form; it does not call or message a rescue organization. Copy care summary uses Clipboard API, shows a temporary copied button label for 2.2 seconds, and provides manual-copy fallback text if unavailable. The fallback summary panel similarly calls a sighting link "Report to rescue team." Source: [CareEscalationPanel.tsx:17](E:/Furever/frontend/src/components/CareEscalationPanel.tsx:17).

**Timeline.** All, Community, AI, Veterinary are ordinary pressed-state filter buttons. Community includes sightings and care events; AI includes health observations and assistant checks; Veterinary includes veterinary visits. Filtering is local over the received collection. Cards show title, localized date, source/verification badge, summary, optional concern status, and evidence-photo link. No sorting is performed client-side despite copy saying records are ordered by date. No pagination/load more control exists.

**Other sections.** Recent sightings show approximate area/withheld fallback, date, notes/community fallback, provenance. Reference photos are square cropped images with date and verification captions. Care history separately repeats veterinary visits, care events, and assistant-check urgency summaries, making it partially redundant with the combined timeline. Veterinary diagnosis wording is displayed if present; this does not mean the frontend verifies the diagnosis. Visible-health cards show present/absent reliable finding, sign, date, extent, urgency, evidence note/location, comparison state/confidence delta, before/after photos, verification, issue, and escalation status. Present observations expose Confirm observed, Dispute, Suggest vet contact. Resolve and escalate-rescue are in API types but have no rendered buttons. Individual model version, quality sufficiency, confidence, and possible explanations exist in the contract but are not all displayed.

**Review behavior.** Requests use the separate contributor token and send reviewer role `contributor`. Without that token the handler sets a sign-in message; it does not navigate to the contributor login or provide that link. A review updates only the observation array, not the care summary or combined timeline. Busy state disables controls only for the currently tracked observation; the single `reviewing` string does not independently track multiple concurrent observation reviews.

**Critical message-state defect.** `if (message) return ...` precedes the loaded-page render. The follow success handler sets a nonempty message; this replaces the entire passport with an alert/back screen. Consequently the newly created Manage tracking link in the normal hero cannot be seen after successful following. The same page-wide branch handles review errors and the unauthenticated review message. It has no dismiss action. Source: [RegistryProfilePage.tsx:41](E:/Furever/frontend/src/pages/RegistryProfilePage.tsx:41).

**Follow persistence limitation.** Initial "following" state is only the existence of `furever-follow-${dogId}`. A successful follow stores the token and constructs a management URL in component state. On reload the token prevents another follow, but the URL is not reconstructed, so no management link appears. The management page does not remove this marker when revoking. The local following flag can therefore remain stale after revocation. A storage failure after server creation can also turn a successful server operation into an apparent frontend error.

### 3.5 Passwordless follow management  -  `/registry/follows/:trackingToken`

Source: [RegistryFollowPage.tsx:7](E:/Furever/frontend/src/pages/RegistryFollowPage.tsx:7).

The page loads one follow using the URL token. Initial loading has a polite status and skeleton. Failure without data shows an alert and Registry link. A loaded cream card contains back-to-dog link, dog name/code, explanation that it does not sign into a pet account, Pause care updates / Enable care updates, and Stop tracking. Updating calls PATCH and changes the local preference from the response. Busy disables both buttons but does not show the shared loading panel or a long-wait message.

Stop tracking uses a native irreversible-action confirmation, DELETEs the link, clears loaded follow data, and renders a successful revoked-link screen with a Registry link. There is no copy-link control, follow inbox, notification list, or evidence of actual notification delivery. The `revoked` response field is declared but not used to decide the loaded UI. Token changes do not explicitly clear previous page state or cancel prior requests, so same-component navigation can retain previous data transiently. Revocation does not clear the dog-specific local marker used by the passport.

### 3.6 Account choice  -  `/login`

Source: [SignInPage.tsx:3](E:/Furever/frontend/src/pages/SignInPage.tsx:3).

A centered cream auth card shows "Sign in," two linked choice cards (Pet Dog account  ->  `/owner-login`; Veterinarian account  ->  `/veterinarian-portal`), a public-flow/no-account explanation, and Back to Registry. It has no form, state, asynchronous work, or automatic redirect for existing sessions. Choice cards are two columns on desktop and stack at 760px within an approximately 32rem-wide card. The legacy contributor-review route is not offered here.

### 3.7 Owner credentials  -  `/owner-login`

Source: [OwnerLoginPage.tsx:10](E:/Furever/frontend/src/pages/OwnerLoginPage.tsx:10).

A compact auth card alternates login and registration. Both use required login (minimum three characters) and password (minimum eight) with correct username/current/new-password autocomplete. Registration adds optional owner name. The handler trims login/name, calls `/owners/login` or `/owners/register`, stores owner token plus active-account marker, and navigates to My Dogs. API errors use an alert; the immediate loading panel explains account preparation and changes wording by mode. Submit disables while busy.

There is no password visibility toggle, reset/recovery, verification flow, terms/privacy agreement, maximum input length, or already-signed-in redirect. The mode-switch button and fields remain editable while a request is busy; no independent in-flight ref exists. A storage write error is caught as a generic account-request failure even if server login succeeded. Registration returns private dogs but this page discards them and the destination loads again. There is no explicit Back link in the card; global navigation remains available.

### 3.8 Contributor-review credentials  -  `/contributor-login`

Source: [LoginPage.tsx:11](E:/Furever/frontend/src/pages/LoginPage.tsx:11).

This legacy sign-in page uses the shared contributor auth context and `/dogs/login`, not owner auth. Authenticated contributor users immediately redirect to Registry. Login ID/password require three/eight characters, carry autocomplete, and submit with busy/error/loading feedback. The page explains sign-in is for confirming, disputing, or escalating shared health observations. Back to registry is provided. It does not implement contributor registration or password recovery and is not linked by the main sign-in choice screen.

It uses `useTheme` and `StarBorder`, computing a gold/brown-or-white decoration color. The active clay stylesheet hides the star ring and restyles its button pink; an animated border is therefore not visible on this routed page. The theme hook reads/persists theme, but no toggle is rendered.

### 3.9 Pet list and creation  -  `/my-dogs`

Source: [MyDogsPage.tsx:11](E:/Furever/frontend/src/pages/MyDogsPage.tsx:11).

**Access/loading.** Missing local owner token redirects to `/login`, the chooser. With a token it fetches `/owners/private-dogs`; a cancellation flag protects the initial response after unmount. Failure shows a message but does not clear invalid credentials or redirect. An immediate loading panel appears, while an empty list can also display "You have no pet profiles yet" before loading finishes.

**Layout.** The generic pink Registry-style hero says My Dogs and includes Registry/Sign out. There is no pet-card portrait. An always-open Add a pet card precedes the pet list. The add form uses a three-track desktop grid with wide text/photo rows; it becomes one column only at 520px, so intermediate widths deserve live inspection.

**Creation fields.** Required pet name; optional birthday, breed/mix text, sex text, weight (number, minimum zero, step 0.1), allergies, medical details, first photo. Unknowns can remain blank. There is no structured breed taxonomy, sex vocabulary, future-birthday check, profile-sharing choice, or creation-time breed-confirmation step. First photo uses a native `image/*` camera/file input, not the shared preview picker; there is no preview/retake display for that initial photo.

**Creation sequence.** It creates the dog first; optionally prepares and saves the first photo, uploads it separately to generic analysis, subscribes to completion, fetches the result, and attaches the analysis to the saved photo. Only after the whole sequence succeeds does it append the dog to the local list and clear form state. The loading text is generic profile/first-photo saving; stage updates are ignored here. No atomic rollback exists: if photo upload/analysis/provenance saving fails after profile creation, the real pet may exist server-side but be absent from the current list, and retrying Create can create another profile. Analysis SSE has no page-level cancellation/deadline here. File state clears but the native file input is not explicitly reset.

**Cards and actions.** Each pet shows name, breed fallback, optional birth date, Open pet profile, Ask AI Assistant with `privateDogId`, and Archive. Archive uses native confirmation, DELETEs the selected pet, and removes its card. It has no dedicated busy disable, undo, archived list, or restore action. Sign out clears owner token and active marker, causing redirect to the chooser. No caregiver invitation/member-management UI exists despite private sharing being mentioned elsewhere.

### 3.10 Private pet portfolio  -  `/my-dogs/:dogId`

Source: [PrivateDogPage.tsx:36](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:36).

**Initial state and data.** The page reads owner token and pet ID, loads the passport, copies dog fields into edit state, and initializes timeline. It separately loads veterinary records, owner-only veterinarian grants, paginated moods, and lost cases. Mood-load rejection has no local catch on its detached promise. Lost-case failure is silently converted to an empty array. Veterinary/grant failures become top-of-page action messages. The shared initial loader waits for the passport and the chained lost-case request, not every secondary request. Missing token redirects to chooser. A fatal `error` replaces the page with Pet profile unavailable, reload-based Try again, and Back to My Dogs.

**Hero.** Pink-to-lavender gradient, very large pet name, privacy copy, breed/birthday pills, primary image on the right, Replace photo button. Primary is the flagged photo, otherwise the first. On phones up to 520px the image is visually reordered before identity text. Replace photo merely focuses the hidden file input; it does not open the camera/file picker or immediately replace a saved photo. Uploaded alternatives must be made primary via their own action. The hero shadow references undefined `--dp-shadow-soft`, so that declaration cannot supply the intended shadow. Sources: [PrivateDogPage.tsx:279](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:279), [clay.css:261](E:/Furever/frontend/src/styles/clay.css:261).

**Details display/edit.** Birthday, breed, sex, weight, allergies, medical details are display-first tiles; Edit details switches CSS visibility using `data-editing`, and an editor supports name plus those fields, Save pet details, and Cancel. Cancel restores saved dog values. Save PATCHes the dog and closes edit mode. There is no save busy state, duplicate-submit guard, success message, focus transfer, or navigation-away protection. Blank optional values become `undefined` and disappear from JSON, so the client does not explicitly request clearing a previously saved optional field. The visible summary uses local form variables; the hero uses `dog`. This split can yield differing values after certain mutations. Save failure sets fatal `error`, hiding the form rather than presenting an inline recoverable validation error. Sources: [PrivateDogPage.tsx:147](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:147), [PrivateDogPage.tsx:280](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:280).

**Photos, identity confirmation, and analysis.** A shared picker shows a local preview. Save and analyze prepares the image, POSTs a private identity check, and pauses if `needs_confirmation`. The alert states comparison can be wrong and offers Yes, upload it / Cancel. Confirmation saves with `identity_confirmed=true`; cancellation clears pending confirmation. Other check states proceed. After saving privately, the same prepared bytes go to the generic `/analysis` endpoint without an owner Authorization header, and progress arrives through unauthenticated EventSource identified by analysis ID. The completed result is fetched and saved into the private photo record. Private provenance/access enforcement of that generic analysis session is outside this frontend audit.

Stage labels are shown during analysis; a status message acknowledges private save before analysis. The normal upload button disables during upload/analysis/identity confirmation, but `PhotoCapture` itself is not passed `disabled`, so another selection can change while the old operation runs. There is no effect cleanup for the analysis subscription on leaving or changing pet. On completion the page refreshes `passport` but not its separate `timeline`, leaving new photo/AI timeline entries stale until another refresh path/reload. On stream failure it attempts to record failed analysis without a catch. On result-fetch failure it changes internal analysis stage but offers no dedicated retry/reanalyze action.

Latest AI output displays only breed clue, coat pattern/length, and breed decision with an advisory disclaimer. Full packet warnings, image quality, pose/posture, alternatives, probabilities, model/schema versions, and other provenance are not presented in that result panel, despite broader explanatory copy. Breed IDs/decisions may retain machine-style underscores. Owner confirmation is a free text field; blank saves null/uncertain, text saves a separate breed decision for that photo. It is available only for the current in-memory analysis/photo ID. Refreshing the passport after confirmation does not update `dog` or the profile edit variables; no profile-level breed synchronization is performed by this frontend.

**Gallery.** Private images are fetched using bearer-authenticated raw `fetch`, turned into object URLs, and rendered as 4:3 cropped cards. Cards show primary status, analysis state, identity state (reference, consistent, confirmed-after-warning, unavailable), AI breed, owner-confirmed breed, and Use as primary for nonprimary photos. There is no delete, full-size/lightbox, download, reorder, retry-image, or per-photo historical packet viewer. Raw photo fetch bypasses shared timeout/retry/error handling and its `Promise.all` lacks a catch; a failed/non-OK image can remain "Loading private photo…" indefinitely. URL cleanup exists, but a late fetch after cleanup can create an unreclaimed URL. The confirmation state is not explicitly cleared after confirmed upload, so a warning can remain until a new selection/cancel resets it. Sources: [PrivateDogPage.tsx:117](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:117), [PrivateDogPage.tsx:159](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:159), [PrivateDogPage.tsx:282](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:282).

**Recent timeline and care event.** The section contains an event-type input defaulting to Care note, required summary textarea, Add care event, and All/Photos/Care/AI/Mood/Veterinary pressed filters. The page filters the fetched timeline then displays three entries; this is three newest matching records if the API returned sorted data, not necessarily the global three newest. Cards preserve localized time, summary, source, verification, visibility, optional author, and an inline private photo when loaded. Add care event sends type/summary with no user-selected occurrence time, refreshes passport and timeline, clears summary, and reports success. There is no edit/delete. Full-timeline link appears when filtered results exceed three or the initial API page says more exists. Sources: [PrivateDogPage.tsx:138](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:138), [PrivateDogPage.tsx:270](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:270), [PrivateDogPage.tsx:283](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:283).

**Veterinary care.** Records distinguish Owner visit summary from Veterinary report and show original text, optional treatment/follow-up, visit date/time, author role/name, source, verification. Only `permissions.is_owner` reveals owner visit submission and veterinarian grants. Invited caregivers get explanatory read-only wording for those actions. Vet visit completed asks explicit local date/time, original account of what the veterinarian said, optional treatment/medication, optional follow-up; text limits are 5000/3000/3000. Saving converts time to ISO, refreshes records and timeline, clears text, and explicitly labels success as owner-entered/unverified. Grant access uses an existing veterinarian login ID; the local list shows full name, ID, grant date, Remove access, and a portal link. Remove access has no confirmation dialog. No record editing, professional verification process, document attachment, or grant-expiry control is rendered. Sources: [PrivateDogPage.tsx:242](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:242), [PrivateDogPage.tsx:284](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:284).

**Mood tracking.** Explicit observed date/time, one of Happy/Playful, Calm/Relaxed, Normal, Anxious/Stressed, Low Energy, Uncomfortable, and optional 500-character note. Default is Normal and local current time. Saving sends ISO time, fetches first mood page and passport, refreshes timeline, clears note, and reports a status. History shows time/date-only precision, label, note, source, verification; Load more uses returned next offset, 100 per API page. There is no mood edit/delete. Chart uses only loaded entries, sorted by time, six category rows, individual dots, endpoint dates, title/description, and a textual total/category count. It correctly avoids a clinical numeric score and does not infer mood from photographs. Date-only entries receive special noon handling in text history, but chart parsing uses `Date.parse(entry_at)`, so chart endpoint dates can shift by timezone. Chart minimum width is 30rem within an overflow-x container, meaning local horizontal scrolling is intentional on phones. Source: [PrivateDogPage.tsx:13](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:13), [PrivateDogPage.tsx:219](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:219), [PrivateDogPage.tsx:303](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:303).

**Reminders.** Required title and due datetime; Add reminder; full-row checkbox entries showing title, due or completed time, Open/Done pill. Completed entries gain pale green background and strike-through. Ticking supports completion and reopening, PATCHes, and reloads passport. State changes are server-confirmed rather than optimistic. A shared actionBusy guard prevents parallel record actions, but reminder submit/checkboxes are not visually disabled, so attempts during another action are silently ignored. Title uses placeholder instead of an explicit label; datetime has no accessible label. There is no scheduling delivery, notification permission, push/email/SMS, repeating reminder, edit/delete, due sorting/grouping, overdue display, or notification tray in the source. Completion refreshes passport but not separate timeline state, so corresponding timeline entries can remain stale. Sources: [PrivateDogPage.tsx:271](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:271), [PrivateDogPage.tsx:304](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:304).

**Assistant entry.** A lavender card below reminders says it can use this selected pet's saved medical details and recent private records and links to `/triage?privateDogId=...`. It is a route entry, not an embedded chat or general-purpose message composer. Context construction and actual history saving occur server-side. Source: [PrivateDogPage.tsx:305](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:305).

**Lost dog.** Initially compact Dog missing / Manage alert toggle. An active/paused case gives collapsed status and area. Expanded details show all fetched cases with status, general area, relay method. Active cases alone get Pause and Mark recovered buttons. When no active/paused case exists, the publication form asks required public markings, required general area, optional expiry datetime and publishes with `platform_relay`. There is no photo selector, public-name input, map, public lost-alert page, owner notification inbox, candidate inspection, relay conversation, edit-alert details, or human match-confirmation UI. Paused cases have no Resume or Mark recovered controls, yet block creation of another alert; pausing is a frontend dead end. No owner-only conditional wraps this lost section, unlike veterinary grants: any server restriction is enforced by the API. Fields lack explicit labels, disclosure lacks `aria-expanded`/`aria-controls`, and buttons are not visually disabled during shared action busy. Copy says nothing in the private profile is published to the street-dog registry; the separate limited lost-alert publication should still be understood as a deliberate outward action. Source: [PrivateDogPage.tsx:273](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:273), [PrivateDogPage.tsx:306](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:306).

**Shared state limitations.** Many record operations share one busy flag/message at the top, remote from their section. Profile save uses a separate fatal error. Photo/primary/breed/reminder operations refresh different subsets of dog/passport/timeline state. Route-ID changes do not reset loading, previous records, edit state, pending photo, moods, grants, or errors before a new load. Initial request cancellation protects some responses but mutation/SSE callbacks lack equivalent pet-generation checks. Normal back-to-list navigation unmounts the page, but same-component pet-ID navigation can transiently retain the old pet's data or receive late updates. This is a frontend state risk, not evidence of a server authorization bypass.

### 3.11 Full private timeline  -  `/my-dogs/:dogId/timeline`

Source: [PrivateDogTimelinePage.tsx:28](E:/Furever/frontend/src/pages/PrivateDogTimelinePage.tsx:28).

Missing owner token redirects to chooser. Initial data comes from the passport, which supplies pet name, first timeline collection, and has-more state. Loading is an immediate explanatory panel. The page has a back-to-pet link, a large pink hero with pet-name timeline heading, cream timeline section, All/Photos/Care/AI/Mood/Veterinary pressed-state filters, entry cards, empty-filter/empty-history text, and Load more when available.

Care includes care events and medication; AI includes `ai_*` plus assistant checks; Veterinary includes visits, reports, owner summaries. Filtering is client-side over loaded entries, not a server query across the entire history. Pagination requests offset equal to current array length with limit 50, appends results, and uses `has_more`; the API's `next_offset` is not used here. Cards show title, localized date/time (special date-only noon handling), summary, optional author, source, verification, visibility. Unlike recent profile timeline, the full page does not render photo thumbnails even when `photo_id`/`photo_url` exists.

A load-more failure sets `error`, and the top-level error return then replaces the entire loaded history with an error/back screen, hiding the inline retry context. Only the load-more button changes to Loading more; it does not use the long-wait panel. There is no timeline search/date range, jump to record, detail page, export, deletion, or persistent filter. Route-ID changes do not explicitly reset prior loading/error/data.

### 3.12 Veterinarian portal  -  `/veterinarian-portal`

Source: [PrivateVeterinarianPage.tsx:10](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:10).

**Signed-out flow.** The page header explains owner-granted access. A cream card switches Sign in / Create veterinarian account. Login ID is required, 3-64 characters; password 8-128. Registration adds required full name (160 max), optional clinic (160), optional professional registration ID (120), and explicit identity-unverified wording. Authentication POSTs to `/private-veterinarians/login` or register and stores token, returned session JSON, active account marker. It stays on this URL and shows success. Submit uses Please wait, but there is no shared loading panel during authentication and the mode toggle remains available.

**Workspace load.** A stored token triggers granted-pet loading and an explanatory loading panel. Once pets arrive, the loader stops before their records/history finish. All veterinary-record and assistant-history loads are combined in one nested `Promise.all`; one failure prevents the combined result maps being installed. During that gap, pet cards can say there are no records/checks despite data still loading. A failure of the pets request clears token/session even when caused by connectivity. No per-pet loading, refresh, retry, pagination, or polling exists.

**Session and empty state.** Shows full name and identity verification status, Sign out. With no pets it asks owners to grant access using this veterinarian's login ID. Cached session supplies display information; no dedicated "me" refresh exists. Only pet ID/name/grant date are available in granted-pet cards; no pet portrait or complete profile summary is shown.

**Per-pet content.** Private veterinary history shows record type, original text, treatment, follow-up, visit time, author, source, verification. AI assistant history shows urgency, reported signs, urgent signs, possible explanations explicitly not diagnoses, next steps, monitoring, time/source/verification; private free-text notes are not present in this contract/UI. A report form asks visit datetime, required 5000-character summary, optional 3000-character treatment and follow-up; save converts to ISO, POSTs report, reloads that pet's records, clears draft text, and reports that it saved to the private timeline.

**Significant draft-state limitation.** `visitAt`, `summary`, `treatment`, and `followUp` are single shared state values reused in every pet's form. Typing for one pet populates all forms; clicking another pet's Save submits the same draft to that other pet. The UI guard allows only one report request at a time, but only the active pet button is disabled, so other buttons look available yet handlers return. This creates a concrete wrong-pet entry risk. Use of React keys on cards does not isolate the shared state. Sources: [PrivateVeterinarianPage.tsx:22](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:22), [PrivateVeterinarianPage.tsx:56](E:/Furever/frontend/src/pages/PrivateVeterinarianPage.tsx:56).

**Other limitations.** No professional verification process, attachment, report edit/delete, selected-pet detail route, patient search, assistant-history pagination, or real-time revoke notice is implemented. Local sign out clears cached pets/records. Some terminal output appeared misencoded, but direct UTF-8 inspection confirmed normal ellipsis/middle-dot characters in this source; a mojibake defect is not established.

### 3.13 Care assistant  -  `/triage` and `/registry/dogs/:dogId/chat`

Sources: [TriagePage.tsx:26](E:/Furever/frontend/src/pages/TriagePage.tsx:26), [useTriage.ts:24](E:/Furever/frontend/src/hooks/useTriage.ts:24), [triageApi.ts:89](E:/Furever/frontend/src/lib/triageApi.ts:89).

**Context selection.** Path dog ID indicates registry context. Query can supply private pet ID, lost code, or found code. The inner conversation is keyed by the first available context identifier, so changing that key resets conversation state and protects ordinary pet switches better than the profile page. Private context reads owner token; otherwise contributor context token may be used. A private query with no owner token can fall back to a contributor token, with server rejection/authorization deciding the result. There is no frontend login guard or fetch that confirms/displays the private pet's name in assistant setup. Setup text says selected pet, but the UI primarily shows a generic Care assistant heading. If several context parameters coexist, several are sent to the backend even though one controls React key/copy precedence.

**State machine.** `setup`  ->  emergency `screen`  ->  open-text `describe`  ->  one-at-a-time `conversation`  ->  `complete`, driven by backend response. The hook has an in-flight ref and generation counter for reset/unmount; late responses after reset are ignored. Requests set `busy`, clear error, and retain current phase on failure. An `error` phase is declared and rendered but never set by the hook's catch, so normal failures use inline alerts and retry the same step. There is no streaming text, stored local session ID, session resume on reload, transcript, back/edit answer, or save draft. Although `getSession` exists in the API module, the page never calls it.

**Setup.** Age select: Not sure, Puppy under one year, Adult, Senior. Pregnant/recently whelped checkbox. Start; Back to care passport for registry context, otherwise Back to registry. Controls disable while busy and immediate loading explains work. Private context does not get a Back to this pet link; both setup and final result return to Registry. Breed/profile context is not shown or editable here.

**Emergency screen.** Server prompt, labelled symptom checkboxes with lay descriptions, optional own-words note, Continue, and AI-not-veterinarian disclaimer. Any number including zero can be selected. Note is submitted with selected IDs. Copy asserts note symptoms and urgent signs are interpreted like checkboxes; actual extraction/deterministic screening is server behavior. The frontend itself does not screen symptom content locally or show an emergency warning before a response returns.

**Describe step.** Autofocused free text, optional onset, duration, severity trend (not sure / better / same / worse), Continue, disclaimer. All may be blank; this is a skippable stage, not a general chat composer. The main textarea is wrapped in a label with no visible label text, `aria-label`, or label association to the prompt, so its accessible name is missing. Autofocus is not paired with an explicit announcement of the new question.

**Question step.** Server prompt as heading; sticky urgency badge; Yes, No, Not sure/skip chips; optional explanatory textarea. Clicking a chip submits boolean/null plus current free text. The first question option's symptom ID is assumed; a malformed empty-options response can fail at the non-null access. The free-text field is after the chips, so users must type before choosing an answer to include it. No chat bubbles/history or answer revision exists. Busy disables controls and shows a live processing panel.

**Result.** Urgency badge with icon/text: Emergency - go now; Urgent - within 24 hours; Book a routine appointment; Monitor at home. If red flags exist, an emergency paragraph appears, without enumerating their IDs on this page. Then recommended steps; embedded vet finder; optional possible explanations/supporting observations; what to monitor; optional breed-linked context; backend disclaimer; Start a new conversation; back link. Recommendations/urgency/explanations are rendered from the response; source alone does not demonstrate clinical safety, a trained health checkpoint, or guaranteed history persistence. The health predictor's repository abstention rule remains a separate backend/data constraint; this UI must not be treated as evidence of approved health metrics.

**Visual/layout difference.** Registry chat uses padded, centered `.registry-page`. Anonymous/private/lost/found assistant uses `.page`, whose padding is reset to zero by redesign CSS on the assumption an `.app-main` shell supplies padding. The current App has no `.app-main`. Those assistant variants therefore lack the same outer width/padding container as registry chat. This is a concrete source layout inconsistency requiring live viewport assessment.

### 3.14 Embedded veterinarian finder and clinic results

Sources: [TriagePage.tsx:571](E:/Furever/frontend/src/pages/TriagePage.tsx:571), [useVetLocator.ts:22](E:/Furever/frontend/src/hooks/useVetLocator.ts:22), [ClinicList.tsx:8](E:/Furever/frontend/src/components/ClinicList.tsx:8), [vetApi.ts:34](E:/Furever/frontend/src/lib/vetApi.ts:34).

This is a result-screen module, not a standalone route. Idle offers Use my location or Enter an address instead, with explanatory OpenStreetMap/approximate-location copy. Geolocation is only requested after a click, with a ten-second timeout. Coordinates are rounded to three decimals before POST `/vet/clinics`; the approximation varies with latitude. Manual text POSTs to `/vet/geocode`, then the result coordinates are rounded and searched. Emergency results set `emergency_only=true`.

The manual field has placeholder-only naming, no visible label/`aria-label`, and no form-based Enter submit. Locating/searching replaces controls with "Looking for nearby vets…" rather than shared live/long-wait loading. Error exposes Try again/reset; successful results show clinics, searched radius, backend attribution, and Search again. No user-selected radius, embedded map, appointment booking, rescue directory, or live availability verification exists.

Clinic cards show name, emergency badge, address when present, distance in metres or kilometres, open/closed/hours-vary text, optional Call (`tel:`), Directions, optional Website. External links open a new tab with `rel=noreferrer`. Empty results explicitly mention map coverage and link to Google Maps veterinary search. Returned website/directions URLs are used directly; sanitization/trust policy is backend-dependent. The statement that precise locations are never stored/shared for anything else is not established by rounding alone or by this frontend audit.

## 4. Shared component and hook coverage

The following inventory distinguishes active components from source that exists without a mounted current workflow.

| Module | Actual responsibility / reachability | Important detail |
| --- | --- | --- |
| [AuthProvider.tsx](E:/Furever/frontend/src/components/AuthProvider.tsx) | Active root contributor context | Guarded localStorage; dog-token revalidation; independent of owner/vet |
| [MainNav.tsx](E:/Furever/frontend/src/components/MainNav.tsx) | Active global header | Account detection, links, mobile popover, local logout |
| [OfflineBanner.tsx](E:/Furever/frontend/src/components/OfflineBanner.tsx) | Active root network-status banner | Uses navigator online events; claims broader offline availability than code establishes |
| [LoadingStatus.tsx](E:/Furever/frontend/src/components/LoadingStatus.tsx) | Active many operations | Immediate indeterminate dots/track; eight-second long-wait copy; panel/inline variants |
| [PhotoCapture.tsx](E:/Furever/frontend/src/components/PhotoCapture.tsx) | Active match/sighting/found/private-photo intake | Single hidden native input, capture hint, local object-URL preview, selectable replacement |
| [CareEscalationPanel.tsx](E:/Furever/frontend/src/components/CareEscalationPanel.tsx) | Active registry passport | Priority alert, route links, clipboard summary |
| [UrgencyBadge.tsx](E:/Furever/frontend/src/components/UrgencyBadge.tsx) | Active assistant | Four labelled icon states; optional sticky positioning |
| [ClinicList.tsx](E:/Furever/frontend/src/components/ClinicList.tsx) | Active assistant result | Conditional call/directions/site controls, sparse-map empty state |
| [StarBorder.tsx](E:/Furever/frontend/src/components/StarBorder.tsx) | Used by contributor login | Native button with decorative ring; clay CSS hides ring |
| [ThemeToggle.tsx](E:/Furever/frontend/src/components/ThemeToggle.tsx) | Not imported by routed UI | Moon/sun native button with accessible next-mode label; existing code does not mean toggle is visible |
| [ClickPaw.tsx](E:/Furever/frontend/src/components/ClickPaw.tsx) | Not mounted | Global pointerdown prints if used; 26px, 500ms, randomized rotation, reduced-motion guard, removal cleanup |
| [Strands.tsx](E:/Furever/frontend/src/components/Strands.tsx) | Not mounted | Decorative canvas sine strands if used; 22 default, theme colors, device-pixel scaling, animation frame/resize cleanup, static reduced-motion frame |
| [RegistryJourney.tsx](E:/Furever/frontend/src/components/RegistryJourney.tsx) | Not mounted | Find/Identify/Register/Care passport step nav; Identify target now redirects; not a visible wizard |
| [VisitForm.tsx](E:/Furever/frontend/src/components/VisitForm.tsx) | Not mounted | Legacy comprehensive optional veterinary visit form; not the active private summary form |
| [VetLinkSection.tsx](E:/Furever/frontend/src/components/VetLinkSection.tsx) | Not mounted | Legacy search/create/link normalized veterinarian; its view-profile target redirects under current routing |

`PhotoCapture` accepts JPEG/PNG/WebP/HEIC and hints rear camera through `capture=environment`. This is a browser/device hint, not a custom live camera, guaranteed chooser choice, or dedicated camera capture API. It has no drag/drop, crop/rotate, multiple selection, remove control, client size/type validation beyond `accept`, or image-decode error UI. Object URLs are revoked on change/unmount. Preview is square and `object-fit:cover`, so it can conceal frame edges relevant to evaluating evidence. Source: [PhotoCapture.tsx:14](E:/Furever/frontend/src/components/PhotoCapture.tsx:14).

`LoadingStatus` has a stale "Delayed" comment but immediately renders while active. It mounts a status live region with hidden animated dots and decorative moving track. At eight seconds it adds "Still working" and asks to keep the page open/try again if it does not finish. It is not a percent-complete display, cancel operation, watchdog, retry button, or proof of progress. It is not used on every asynchronous operation. Source: [LoadingStatus.tsx:14](E:/Furever/frontend/src/components/LoadingStatus.tsx:14).

`VisitForm`, if mounted, supports veterinarian/clinic/contact/registration, visit datetime, reason, symptoms, veterinarian-confirmed-diagnosis wording, examination, tests, treatment, medication instructions, follow-up, and follow-up date. All are optional; blanks become null. The initial values are captured once, datetime is sliced without timezone conversion, busy disables action buttons but not fields, and thrown callback errors show an alert. These are available code capabilities, not live routes. Source: [VisitForm.tsx:20](E:/Furever/frontend/src/components/VisitForm.tsx:20).

`VetLinkSection`, if mounted, uses the legacy contributor token, searches by supplied registration ID/name, supports manual creation with name/clinic/registration, then links the visit. Existing linkage opens `/veterinarians/:id`, which current routing redirects away. It has no implicit name-based merge. Search input is placeholder-only; some candidate link actions are not busy-disabled. Source: [VetLinkSection.tsx:38](E:/Furever/frontend/src/components/VetLinkSection.tsx:38).

All five hooks were read:

- [useAuth.ts](E:/Furever/frontend/src/hooks/useAuth.ts): context interface plus provider-required accessor; no independent request logic.
- [useTheme.ts](E:/Furever/frontend/src/hooks/useTheme.ts): guarded `ivp-theme` persistence, light default even with OS dark preference, sets root attribute; only contributor page currently invokes it.
- [useSectionReveals.ts](E:/Furever/frontend/src/hooks/useSectionReveals.ts): pathname-scoped intersection/mutation observers for selected substantial registry/capture/auth sections; adds a one-shot settle class; does not hide content initially; skips currently focused sections and reduced-motion users.
- [useTriage.ts](E:/Furever/frontend/src/hooks/useTriage.ts): guided request state, duplicate guard, generation reset, error retention on current step; does not persist or resume conversations.
- [useVetLocator.ts](E:/Furever/frontend/src/hooks/useVetLocator.ts): idle/locating/searching/results/error phases, click-triggered geolocation/manual fallback, rounding, reset; no cancellation/generation check on unmount or competing searches.

## 5. API, persistence, image preparation, and unused service modules

### 5.1 Shared request behavior

Source: [api.ts:195](E:/Furever/frontend/src/lib/api.ts:195).

All shared requests are relative to `/api`; Vite development proxies that prefix to `http://127.0.0.1:8000` and strips it. The production build still needs hosting rules for `/api` and BrowserRouter deep-link fallback; Vite dev configuration is not production routing. No frontend environment-specific base URL is exposed here. Source: [vite.config.ts](E:/Furever/frontend/vite.config.ts).

GET/HEAD get up to two attempts, ten seconds each, with 250ms delay on network error or first 502/503/504. Mutations get one attempt and a fifteen-second timeout. Fetch exceptions become offline/backend-unavailable wording. A structured backend `detail.message` wins; otherwise gateway errors, 5xx, and analysis/nonanalysis 404 have mapped messages. Other malformed/string/list validation responses fall back to "That photo could not be sent for analysis," which is misleading for login, grants, reminders, and other nonphoto requests. There is no dedicated generic frontend unauthorized/conflict/rate-limit branch unless the backend returns its expected message shape.

The request helper replaces any passed signal with its own controller. Timeout is cleared when response headers arrive, before `response.json()` completes; it is not a complete response-body deadline. JSON is type-asserted rather than runtime schema-validated. No common auth interceptor, token refresh, request deduplication, persistent cache, optimistic cache invalidation, or offline read store exists. A timed-out mutation may have succeeded server-side; the client has no idempotency key or reconciliation step before user retry.

### 5.2 Image processing and analysis stream

Source: [downscale.ts:12](E:/Furever/frontend/src/lib/downscale.ts:12).

`prepareForUpload` returns originals below one million bytes. For larger files it decodes with `createImageBitmap`; originals with long edge at most 2048 remain untouched. Larger decoded images become 2048px-long-edge JPEG at quality 0.92 with a `.jpg` filename. Unsupported formats/canvas/decode failures silently return the original. It never rejects for file content, size, or metadata. Consequently frontend preparation is a best-effort upload optimization, not universal metadata stripping; IndexedDB may retain original bytes and metadata. Saved-copy cleaning is a backend-dependent guarantee. HEIC browser preview/decode support varies and this code provides no conversion-specific UI.

`subscribeToProgress` uses EventSource `/analysis/:id/progress`, parses progress/completion JSON, closes on complete/error, and returns unsubscribe. There is no bearer header, heartbeat deadline, fallback polling, retry/resume, or automatic reconnect after error because it immediately closes. Malformed progress is ignored; malformed completion defaults to complete. Sources: [api.ts:405](E:/Furever/frontend/src/lib/api.ts:405), [MyDogsPage.tsx:48](E:/Furever/frontend/src/pages/MyDogsPage.tsx:48), [PrivateDogPage.tsx:179](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:179).

### 5.3 Complete library inventory

| Module | Implemented contract / current use |
| --- | --- |
| [api.ts](E:/Furever/frontend/src/lib/api.ts) | Core request/error helper; analysis upload/result/delete/overlay/subject; health/stages; registry search/profile/summary/follow/review; progress SSE. Health/stages/delete/overlay/chooseSubject are not exposed by current routed UI. |
| [ownersApi.ts](E:/Furever/frontend/src/lib/ownersApi.ts) | Active owner login/register; pet list/create/PATCH/archive; private photo identity check/upload/primary/analysis/breed; passport/timeline/moods; veterinarian grants/records; care events/reminders; lost cases. Explicit bearer and pet ID on private requests. Timeline limit 50, moods 100. |
| [privateVeterinariansApi.ts](E:/Furever/frontend/src/lib/privateVeterinariansApi.ts) | Active vet credentials, granted pets, records, assistant history, report POST. Separate API domain/token. |
| [triageApi.ts](E:/Furever/frontend/src/lib/triageApi.ts) | Active session creation/screen/describe/answer; optional token/context; GET session exists but is unused by page. Mock verification union/default remains in client, without a visible mock selector. |
| [vetApi.ts](E:/Furever/frontend/src/lib/vetApi.ts) | Active POST geocode and clinic search; coordinates stay out of these frontend request URLs. |
| [downscale.ts](E:/Furever/frontend/src/lib/downscale.ts) | Active best-effort image resizing with original fallback. |
| [offlineQueue.ts](E:/Furever/frontend/src/lib/offlineQueue.ts) | Active report-page-only IndexedDB queue, no background service. |
| [dogsApi.ts](E:/Furever/frontend/src/lib/dogsApi.ts) | Active legacy contributor login/me; legacy dog registration/PATCH available through provider but no current editor/registration page. Its nullable profile-update contract differs from owner form omission behavior. |
| [moodsApi.ts](E:/Furever/frontend/src/lib/moodsApi.ts) | Mood vocabulary/labels actively reused by private profile; legacy `/moods` list and `/moods/today` daily PUT and local-date helper have no current page consumer. Current private moods use ownersApi with explicit datetime. |
| [assessmentsApi.ts](E:/Furever/frontend/src/lib/assessmentsApi.ts) | Legacy read-only `/assessments` list/detail including onset/duration/notes/provenance; not imported by routed pages. No dedicated assessment-history page exists. |
| [extractionsApi.ts](E:/Furever/frontend/src/lib/extractionsApi.ts) | Legacy scan OCR-to-structured extraction, get/update/confirm/cancel; uncertain fields, patient mismatch, visit/medication fields in types. Not mounted into a scanning/review workflow; `/scans/*` redirects. |
| [visitsApi.ts](E:/Furever/frontend/src/lib/visitsApi.ts) | Legacy visit CRUD/link/upload-document and authenticated blob download. Only referenced by unmounted VetLinkSection; current private records use separate APIs. Download raw fetch has no shared timeout/retry. |
| [veterinariansApi.ts](E:/Furever/frontend/src/lib/veterinariansApi.ts) | Legacy normalized profile list/match/get/create/update, reviews CRUD, treatment-outcome list/create/update. Used only through unmounted VetLinkSection; no live rating/outcome directory exists. |

The generated [evidence.ts](E:/Furever/frontend/src/types/evidence.ts) describes image quality, detection/boxes, segmentation, appearance/color/coat/ears/tail, pose/keypoints/posture, morphometrics/confidences, gated depth, breed top candidate/alternatives/decision/calibration/OOD/mix, feature agreement, schema/time/stages/warnings. It is a compile-time interface, not runtime validation or proof these outputs exist. Most fields are not surfaced by the current photo UI. It contains no image-byte field by design; this alone does not prove every request/prompt boundary server-side.

## 6. Visual design and CSS cascade

### 6.1 Actual active design

Source order is authoritative: `theme.css`  ->  `app.css`  ->  `redesign.css`  ->  `clay.css`  ->  `motion.css`. Source: [main.tsx:5](E:/Furever/frontend/src/main.tsx:5).

The effective application is pastel clay-style, not the older gold/ivory glass/sidebar design described in comments. Clay tokens set lavender-grey ground `#f1f2fa`, dark plum ink `#383139`, secondary `#48404b`, pink accent `#f6a3ca`, mint `#c0efdc`, lavender `#ded0f9`, yellow `#f9e7a8`, cool blue `#c5e5fb`, and cream surface `#fffdf7`. Deep plum `#553c58` is used for some hero actions. Cream rounded trays, inset highlights, soft outer shadows, pill controls, sunken text inputs, and very large tight-letter-spaced headings dominate. Sources: [clay.css:8](E:/Furever/frontend/src/styles/clay.css:8), [clay.css:170](E:/Furever/frontend/src/styles/clay.css:170).

An external Google Fonts CSS import requests Instrument Sans weights 400/500/600/700. A locally named face first tries locally installed Instrument Sans, then the imported family, then generic sans-serif. There are no bundled font files in the inventoried frontend. Font availability/offline network behavior can change typography; source does not guarantee exact rendering. Body is 16px with line-height 1.55; small metadata ranges around 12-15px. Display headings reach roughly 5.5rem in Registry heroes and 6rem in pet heroes. Sources: [clay.css:1](E:/Furever/frontend/src/styles/clay.css:1), [clay.css:77](E:/Furever/frontend/src/styles/clay.css:77), [clay.css:263](E:/Furever/frontend/src/styles/clay.css:263).

Main registry/tool containers have width cap 80rem and responsive outer padding. Hero trays use up to 70px radius, shared surfaces 38px, small cards 25px, controls pill radius; phone overrides reduce some trays to 30/42px. Cards originally alternate mint/lavender/yellow/blue, but later `nth-child(n)` rules reset result/history/timeline/health/match cards to a quieter `#f4f0f4`. The colorful sequence is therefore not the final result-card appearance. Timeline cards lose shadows and retain a lavender left rule. Sources: [clay.css:93](E:/Furever/frontend/src/styles/clay.css:93), [clay.css:185](E:/Furever/frontend/src/styles/clay.css:185).

Primary buttons generally become pink with dark ink. Primary links inside Registry/passport heroes remain dark plum with cream text. Secondary buttons are cream; links use underlining in later Registry back/inline rules. Text fields use near-white backgrounds, a strong translucent border, 20px radius, and inset shadow. Registry input is wide; phone search stacks its button. Reference and preview images are square cropped; private gallery is 4:3; hero uses cover. Cropping is visual, not evidence selection.

### 6.2 Themes and obsolete layout

`theme.css` defines a complete gold/ivory palette and true-black dark palette; `index.html` sets remembered dark/light before paint, light by default. However clay CSS overrides key dark-root background/text/surface/primary variables back to the light pastel system. Some dark urgency/other inherited tokens survive, so selecting a remembered dark attribute does not yield the claimed complete black theme. There is no mounted theme-toggle control. Sources: [theme.css:114](E:/Furever/frontend/src/styles/theme.css:114), [clay.css:366](E:/Furever/frontend/src/styles/clay.css:366), [index.html](E:/Furever/frontend/index.html).

`redesign.css` retains full-height `.app-shell`, glass `.sidebar`, account avatar/footer controls, responsive sidebar, and `.app-main` rules. Current `App` renders none of those shell classes. Likewise dropzone, overlay picking, scan sweep/corners, pose skeleton, detailed breed alternatives, document scanner/extraction, medication cards, review ratings, ambient waves, and legacy profile-grid styling remain in `app.css` without corresponding current routed pages. They must not be presented as visible functionality. Source: [redesign.css:4](E:/Furever/frontend/src/styles/redesign.css:4), [app.css:83](E:/Furever/frontend/src/styles/app.css:83), [App.tsx:35](E:/Furever/frontend/src/App.tsx:35).

### 6.3 Responsive rules and concrete limitations

| Breakpoint / rule | Source-derived effect |
| --- | --- |
| 1100px | Registry sculpture narrows; hero gaps tighten |
| 760px | Main nav popover; Registry hero one column; sculpture smaller; sighting/found forms stack; identification grid one column; auth choice stacks; follow controls full width |
| 38rem (about 608px) | Registry profile/escalation actions stack; match cards stack; timeline heading stacks; preview max width 16rem; Registry padding 1rem |
| 600px | Intended private mood form/history stacking; history part is later overridden |
| 520px | Pet hero stacks with image first; add/details/reminder grids one column; gallery one column; assistant card stacks; reminder status wraps below copy |
| 460px | Registry hero padding and sculpture reduce; common trays use smaller padding/radius; facts become one column |
| Intrinsic sizing | Many min-width:0/max-width:100%/overflow-wrap:anywhere guards and safe auto-fit tracks prevent long IDs forcing width |

Sources: [clay.css:342](E:/Furever/frontend/src/styles/clay.css:342), [clay.css:370](E:/Furever/frontend/src/styles/clay.css:370), [app.css:1604](E:/Furever/frontend/src/styles/app.css:1604), [redesign.css:424](E:/Furever/frontend/src/styles/redesign.css:424).

Specific limitations:

- **Mood history mobile override:** the new grid row and 600px one-column rule appear before an older `.mood-history-row { display:flex }` block. The later equally specific declaration wins; there is no flex wrap or mobile flex-direction override. Grid-column rules on children do not fix flex layout. Long date/category/note/provenance rows can stay horizontal and cramped. Source: [redesign.css:433](E:/Furever/frontend/src/styles/redesign.css:433), [redesign.css:488](E:/Furever/frontend/src/styles/redesign.css:488).
- **Pet hero intermediate widths:** its right column has minimum 18rem and remains two-column until 520px, reducing copy space on small tablets/large phones. Add-pet/reminder forms likewise keep multiple columns until 520px. These are source risks, not measured overflow findings.
- **Chart scrolling:** `.mood-history-chart` has min-width 30rem and its wrapper scrolls horizontally. Any blanket "no horizontal scrolling anywhere" claim is inaccurate even if page-level overflow is controlled. Source: [redesign.css:436](E:/Furever/frontend/src/styles/redesign.css:436).
- **Action rows:** `.flow-actions` becomes a horizontal nonwrapping flex row at 480px. Pet cards can contain three substantial actions within narrower auto-fit card tracks. Intrinsic min-width guards do not establish that every such action row fits. Source: [app.css:241](E:/Furever/frontend/src/styles/app.css:241).
- **Unused tokens/classes:** `--dp-shadow-soft` is referenced but undefined; `.eyebrow`, `.registry-list-item`, and `.registry-error` occur in JSX without corresponding dedicated class rules in the five stylesheets. They inherit/base-render but do not have the bespoke styling their names might imply.
- **Urgency emphasis reduced:** clay's grouped card rule sets border zero, overriding intended emergency finder/callout border treatments and priority panel borders. Textual urgency/badges remain, but older comments about strong bordered emergency cards do not describe the final cascade. High-priority summary has an alert role regardless of visual border.

## 7. Animation and interaction audit

Active animation is mostly CSS and a small observer hook, with no animation library. Sources: [motion.css](E:/Furever/frontend/src/styles/motion.css), [useSectionReveals.ts](E:/Furever/frontend/src/hooks/useSectionReveals.ts).

- Fine-pointer hover lifts result cards 3px and many links/buttons/nav actions 2px; press moves 1px and scales selected controls to .985. Standard feedback is 180ms; press 120ms. Hoverless devices cancel most lifts. Some older clay `button:hover` rules remain broader than the later fine-pointer group; the explicit hover-none override removes common button transforms.
- Mobile nav transitions visibility/opacity and a small vertical offset over 220ms. No spring physics, drawer overlay, or route transition is present.
- Selected registry/capture/auth sections settle from 6px below with opacity .94 to 1 over 400ms when first intersecting. Observer threshold is .05, handles dynamically inserted sections via MutationObserver, disconnects on cleanup, and skips animation if focused. Content is always visible without JavaScript observer enhancement.
- Match results, capture messages, alerts, review previews, photo previews, and auth errors use a 260ms 4px feedback entrance. Not every record-success message receives this selector.
- Registry sculpture objects float only for no-preference users: 9/7/8-second independent cycles with small 5-6px offsets and preserved rotations.
- Loading dots breathe for 1.5 seconds with stagger; indeterminate 38%-wide track travels back and forth over 1.8 seconds; skeleton bars breathe over 1.8 seconds. These convey waiting, not measured progress.
- `theme.css` globally shortens animation/transitions under reduced motion; motion and clay rules additionally remove transforms/transitions or animation, and loading uses static visible indicators. Observers skip setup for reduced motion. The observer hook does not subscribe to preference changes after mount.
- Paw cursor CSS is active on body and many interactive elements, using data-URL SVG with normal cursor fallbacks; text inputs with explicit text/search/email/number types and textarea retain I-beam. Not every text-like field has explicit type, and browser cursor support varies. It is separate from click-paw prints.
- `ClickPaw` print animation, canvas `Strands`, star-ring orbit, scan sweep, and ambient waves are not active routed visuals. StarBorder is mounted but its ring is explicitly hidden. The mere existence of keyframes/styles does not mean those effects are visible.

Sources for nonactive effects: [ClickPaw.tsx:26](E:/Furever/frontend/src/components/ClickPaw.tsx:26), [Strands.tsx:32](E:/Furever/frontend/src/components/Strands.tsx:32), [clay.css:166](E:/Furever/frontend/src/styles/clay.css:166), [app.css:492](E:/Furever/frontend/src/styles/app.css:492).

## 8. Accessibility audit

### Implemented strengths

- English document language and responsive viewport metadata; native links/buttons/forms/inputs; many semantic headings, sections, legends, labels, and datetime elements.
- Global Skip to main content, focusable main, pathname navigation focus/scroll reset. Main focus outline intentionally removed while individual controls retain focus indicators. Sources: [App.tsx:30](E:/Furever/frontend/src/App.tsx:30), [app.css:15](E:/Furever/frontend/src/styles/app.css:15).
- Final general focus ring is 3px plum with 4px offset; file picker has focus-within outline; match result has focused-result styling. Sources: [clay.css:58](E:/Furever/frontend/src/styles/clay.css:58), [clay.css:225](E:/Furever/frontend/src/styles/clay.css:225).
- Loading/empty-result/status updates often use polite live regions; errors commonly use alerts; urgent care summary has alert role; identity confirmation is assertive.
- Timeline filters use `aria-pressed` and labelled groups; navigation has a labelled landmark and expanded-state control. They are not falsely implemented as incomplete ARIA tabs.
- Urgency includes icon plus explicit text, not color alone. Reminder completion includes checked native state, text, and strike-through. Provenance labels make AI/community/owner/vet distinctions visible.
- Photo alternatives identify context; decorative sculpture and loading dots are hidden from assistive technology. Chart has SVG role/name/title/description and textual counts plus separate records.
- Many buttons are at least 44-48px tall, with full-row reminder and symptom labels and mobile stacking. Reduced-motion handling is substantial.

### Source-visible gaps and unverified areas

1. Private reminder title/due and lost-case markings/area/expiry lack explicit accessible labels; placeholders are incomplete substitutes, especially datetime. The assistant description textarea and manual vet address input also lack adequate names. Sources: [PrivateDogPage.tsx:304](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:304), [PrivateDogPage.tsx:306](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:306), [TriagePage.tsx:332](E:/Furever/frontend/src/pages/TriagePage.tsx:332), [TriagePage.tsx:605](E:/Furever/frontend/src/pages/TriagePage.tsx:605).
2. Edit-details visibility and lost disclosure do not move focus to the newly opened region or expose disclosure state/target. Hiding the details section after clicking Edit can remove the focused control without a deliberate new focus destination.
3. Pathname focus reset does not handle query-only context changes or assistant step transitions. The describe textarea autofocuses, but other question/result stages do not explicitly receive focus or announce their new heading.
4. Some operations use button text only or ordinary paragraphs: veterinarian authentication/report save, follow preference save, clinic lookup, full-timeline pagination. Long-wait/status behavior is inconsistent rather than universal.
5. `registry-profile` action success can replace the whole page with an alert because it shares fatal message state. This is both a workflow and announcement-semantics problem.
6. Sighting New/Existing radios lack shared `name`. The controlled UI enforces visual exclusivity but standard grouped keyboard behavior is not provided by that alone.
7. Mood chart dots have nested titles but are not keyboard-focusable; detailed accessible exploration relies on textual history. Loaded-only chart scope should be made explicit before calling it full history.
8. Some compact controls are below the broad 44px target: timeline filter minimum is 2.3rem and clinic actions set 36px. Actual layout/zoom/touch results were not measured. Source: [app.css:1086](E:/Furever/frontend/src/styles/app.css:1086), [app.css:1512](E:/Furever/frontend/src/styles/app.css:1512).
9. No per-route document title update exists. Browser title remains "Dog Health & Vet Support," inconsistent with the Furever community/owner/vet route identities. Source: [index.html](E:/Furever/frontend/index.html).
10. No automated accessibility scanner, contrast computation, keyboard walkthrough, screen reader, 200% zoom, orientation, or physical-phone test was performed. Palette tokens, focus rules, and responsive CSS are evidence of implementation effort, not accessibility certification.

## 9. Claims, missing workflows, and prioritized findings

### 9.1 Claims that must remain qualified

| Wording / implied capability | What current frontend actually establishes |
| --- | --- |
| Existing passports remain available offline | Banner text; no service worker or persistent passport read cache in source. In-memory already-loaded content may remain, but cold offline navigation is not established. |
| Photos queue and retry when connected | Only already-reviewed sightings can queue, and only the mounted report page flushes. Found/private/match submissions do not queue. |
| Original metadata is not retained | Some files are reencoded client-side; many originals pass through and may enter local queue. Saved-file cleaning needs backend proof. |
| Dog-only/background-independent identity | API request/response and advisory copy; no frontend model evidence or accuracy validation. |
| Contact a rescue team | Navigation to Add sighting, without external contact or messaging operation. |
| Get help finding a vet | Starts guided assistant; locator appears only in final result. |
| Care-update notifications enabled | Preference PATCH; no visible inbox, push subscription, delivery channel, or delivery evidence. |
| Vet identity / verified records | UI preserves returned verification labels and registration data; no professional verification workflow is implemented. |
| Every photo shows all available AI evidence | Saves packet/status but displays a small subset; creation has no AI review/confirmation screen. |
| Full lost/found reunion workflow | Limited publication and found-report advisory result exist; candidate review, human confirmation, safe relay conversation, notification inbox are absent from routed source. |
| Private owner/caregiver isolation | Explicit scoped bearer requests and selected IDs; server authorization and data isolation need backend tests. Same-component stale state remains a frontend concern. |
| Dark mode / animated sidebar or scanner | Legacy components/styles; active clay overrides and current routes do not deliver those complete experiences. |
| Production completeness / safe health predictor | Cannot be established by source UI, static checks, plan checkboxes, or advisory copy. Dataset approval/abstention, safety, deployment, and device gates remain separate. |

### 9.2 Prioritized source findings

Priority here is practical audit triage, not a measured security severity or executed reproduction.

| Priority | Finding | Source anchor / consequence |
| --- | --- | --- |
| High | Registry follow success hides its own new management link | `RegistryProfilePage.tsx:41,82`; shared message forces early return |
| High | Vet report drafts are shared across all pet cards | `PrivateVeterinarianPage.tsx:22,56`; wrong-pet Save can submit another card's draft |
| High | Paused lost alert has no further action and blocks new alert | `PrivateDogPage.tsx:306`; no resume/recovery controls for paused status |
| High | Pet creation is partially committed before photo pipeline ends | `MyDogsPage.tsx:44`; failure hides already-created pet until reload and retry can duplicate |
| Medium | Same-route suggested sighting code is not adopted | `SightingCapturePage.tsx:14,177`; query changes do not update initialized state |
| Medium | Follow token not reconstructed, marker not cleared on revoke | `RegistryProfilePage.tsx:26,89`; return/reload can strand management access |
| Medium | Profile optional fields omit blank values | `PrivateDogPage.tsx:150`; explicit clearing is not sent |
| Medium | Owner/vet/contributor auth/navigation are separate and inconsistently reactive | `MainNav.tsx:12`, `AuthProvider.tsx:33`; token existence/stale header/logout ambiguity |
| Medium | Photo/reminder/breed refresh leaves split local state stale | `PrivateDogPage.tsx:185,210,271`; timeline/hero/detail discrepancies |
| Medium | Pet-ID changes retain old local state until new load | `PrivateDogPage.tsx:93`; no full reset/generation boundary for mutations/SSE |
| Medium | SSE operations lack overall deadline/unmount cleanup at page level | `api.ts:405`, `PrivateDogPage.tsx:182`, `MyDogsPage.tsx:49` |
| Medium | Private image errors remain loading; raw fetch lacks shared safeguards | `PrivateDogPage.tsx:117`; no visible error/retry for broken image fetch |
| Medium | Mobile mood stacking is overridden by later flex CSS | `redesign.css:433,488`; intended narrow-row grid does not win |
| Medium | Private/anonymous assistant lacks intended outer shell padding | `TriagePage.tsx:115`, `redesign.css:27`; `.app-main` is not rendered |
| Medium | Offline banner overstates cold-read and automatic retry capability | `OfflineBanner.tsx:21`, `SightingCapturePage.tsx:78` |
| Medium | Found result remains stale when inputs change/new request fails | `FoundReportPage.tsx:17`; success is not tied to visible current draft |
| Medium | Timeline pagination error discards visible history screen | `PrivateDogTimelinePage.tsx:56,67`; error branch hides load-more recovery |
| Medium | Veterinary data loader ends before histories and batches failures | `PrivateVeterinarianPage.tsx:37`; temporary false empty states/all-or-nothing data |
| Medium | Explicit labels/disclosure focus are missing in several active forms | private reminders/lost fields, assistant description, manual address |
| Medium | Error fallback is photo-specific for unrelated validation failures | `api.ts:264`; account/record errors can be misleading |
| Low | No routed 404 or per-page titles | `App.tsx:65`, `index.html`; unknown routes silently become Registry |
| Low | Dormant features/styles suggest more scope than current UI | ThemeToggle, scanner, reviews, medications, VisitForm, Strands, ClickPaw |
| Low | Undefined hero shadow and unstyled semantic classes | `clay.css:261`; incomplete visual details, not a build failure |

### 9.3 Missing current frontend capabilities worth explicitly recording

There are no current routed workflows for contributor registration, street-dog naming lock/alias submission/correction/moderation, caregiver invitation/member administration, owner notification inbox, safe relay conversation, found-report management, public lost-alert detail, lost-match human review/confirmation, medical document scan/OCR/extraction review, medication CRUD, normalized veterinarian directory/rating/outcome submission, profile export/account deletion, password recovery, or restored archived pets. Some have legacy APIs/types/styles, and some may exist server-side. Their existence elsewhere must not be converted into a claim that a current frontend user can complete them.

## 10. Verification and audit boundary

Executed against the current frontend:

- `npm run typecheck`  -  passed, exit code 0; `tsc --noEmit -p tsconfig.app.json`.
- `npm run lint`  -  passed, exit code 0; Oxlint produced no reported finding.
- `git diff --check`  -  passed, exit code 0. Git emitted existing LF-to-CRLF normalization warnings for clay/motion CSS; no whitespace error was reported.
- Initial `git status --short` established preexisting modified frontend/backend/documentation files, untracked source/migration/test/private-media files, and `SUBMISSIONS`. Those existing changes were not edited for this audit. No commit/push was made.

No production build was run during this audit, to avoid generating output for a documentation-only request. No backend/full test suite, live service startup, model request, browser screenshot, real data mutation, security penetration test, or accessibility certification is claimed. Passing static checks does not invalidate the workflow defects documented above.

### Complete source-reading ledger

All modules below were read in full, including unmounted modules. Physical source line counts total 8,742 across 55 files at inspection time.

| Area | Files |
| --- | --- |
| Entry (2) | `frontend/src/App.tsx`; `frontend/src/main.tsx` |
| Pages (14) | `FoundReportPage.tsx`; `LoginPage.tsx`; `MyDogsPage.tsx`; `OwnerLoginPage.tsx`; `PrivateDogPage.tsx`; `PrivateDogTimelinePage.tsx`; `PrivateVeterinarianPage.tsx`; `RegistryFollowPage.tsx`; `RegistryMatchPage.tsx`; `RegistryPage.tsx`; `RegistryProfilePage.tsx`; `SightingCapturePage.tsx`; `SignInPage.tsx`; `TriagePage.tsx`  -  all under `E:/Furever/frontend/src/pages/` |
| Components (15) | `AuthProvider.tsx`; `CareEscalationPanel.tsx`; `ClickPaw.tsx`; `ClinicList.tsx`; `LoadingStatus.tsx`; `MainNav.tsx`; `OfflineBanner.tsx`; `PhotoCapture.tsx`; `RegistryJourney.tsx`; `StarBorder.tsx`; `Strands.tsx`; `ThemeToggle.tsx`; `UrgencyBadge.tsx`; `VetLinkSection.tsx`; `VisitForm.tsx`  -  all under `E:/Furever/frontend/src/components/` |
| Hooks (5) | `useAuth.ts`; `useSectionReveals.ts`; `useTheme.ts`; `useTriage.ts`; `useVetLocator.ts`  -  all under `E:/Furever/frontend/src/hooks/` |
| Libraries (13) | `api.ts`; `assessmentsApi.ts`; `dogsApi.ts`; `downscale.ts`; `extractionsApi.ts`; `moodsApi.ts`; `offlineQueue.ts`; `ownersApi.ts`; `privateVeterinariansApi.ts`; `triageApi.ts`; `vetApi.ts`; `veterinariansApi.ts`; `visitsApi.ts`  -  all under `E:/Furever/frontend/src/lib/` |
| Styles (5) | `app.css` (1,613 lines); `clay.css` (414); `motion.css` (91); `redesign.css` (664); `theme.css` (292)  -  all under `E:/Furever/frontend/src/styles/` |
| Types (1) | `E:/Furever/frontend/src/types/evidence.ts` (356 lines) |

The local manual loading-test server (`E:/Furever/frontend/scripts/loading-test-server.mjs`) supplies artificial delayed/failing registry/triage responses and starts a separate Vite instance. It is a controlled fixture, not production request behavior or an automated end-to-end test. The frontend README is still generic Vite-template guidance, not a comprehensive user/deployment manual. Neither changes the route and behavior conclusions above.


# Computer vision, AI reasoning and data pipeline

## Furever backend AI architecture, data, and model audit

Audit date: 2026-11-18. Workspace: `E:\Furever`. Scope: backend AI/CV pipeline, identity matching, health screening, triage, LLM integration, imaging, configuration, model lifecycle, training/preparation/evaluation scripts, evidence contracts, and supporting persistence. `SUBMISSIONS` was excluded from content inspection.

This report describes the current working tree, including pre-existing uncommitted changes. Repository instructions and `PROJECT_STATE.md` were read before the implementation audit. The user subsequently authorized this documentation-only output. No application source, dataset, checkpoint, database, or project ledger was edited by this audit.

## 1. Executive assessment

Furever implements a local FastAPI application with several distinct AI-related workflows. The photo-analysis service runs a modular CV sequence and returns structured evidence. Public registry matching uses dog detection followed by features extracted from the locally trained breed classifier. Private pet photo checks use a related embedding helper with different validation and fallback behavior. Conversational triage combines deterministic urgency rules, a fixed symptom ontology, optional local language-model calls, and a curated condition reference. Document scanning uses local OCR followed by text extraction and owner review.

The strongest architectural boundaries are explicit missingness, typed observation records, text-only outbound LLM payload checks, advisory registry matches, and an inactive health predictor. The important qualification is that several comments and historical documents describe stronger integration than the current runtime enforces. In particular, GPU phase exclusivity is implemented but unused by application request paths; breed verification is still represented by mock results; generated triage questions are not passed through the output filter; and public health-observation creation does not prove that an observation came from the abstaining screening stage.

The project state declares Parts 1-10 complete **at the local-prototype boundary**, while production deployment, representative field performance, professional review, and device certification remain deferred. That is a ledger statement, not evidence that every current route is correct. The audit found reproducible defects and gaps below. Historical test counts and benchmark figures are attributed to their repository records and were not rerun as model-performance measurements here. [State ledger](E:/Furever/PROJECT_STATE.md:7), [plan and deferred gates](E:/Furever/PROJECT_PLAN.md), [pipeline construction](E:/Furever/backend/app/services/analysis_service.py:63).

## 2. Findings requiring attention

### F1  -  GPU exclusivity and per-analysis release are not wired into requests

**High operational impact; confirmed by source tracing.** `ModelManager.gpu_lease()` uses an asynchronous lock and releases registered models on exit. However, the analysis service calls the runner directly through `asyncio.to_thread`; neither that path nor the Ollama client acquires the lease. The service clears image artifacts, but does not call the runner's release method or `model_manager.release_all()` after a job. Application shutdown does release manager-owned models.

Registry matching additionally holds a detector and encoder in module globals, outside the manager. Those objects are not released by the manager's shutdown cleanup. The registry's loading locks protect initialization, not a common CV/LLM execution lease. Consequently, comments promising queued phase exclusivity and CV eviction before LLM generation are not runtime guarantees. Concurrent analysis jobs and Ollama may contend for memory, and registry models can remain resident independently. This is a source-based concurrency/memory risk; no load or VRAM stress run was performed. [Lease implementation](E:/Furever/backend/app/pipeline/model_manager.py:184), [actual analysis execution and cleanup](E:/Furever/backend/app/services/analysis_service.py:238), [registry model globals](E:/Furever/backend/app/registry/matching.py:55), [shutdown](E:/Furever/backend/app/main.py:78).

### F2  -  Open-ended history intake excludes emergency symptoms

**High safety impact; candidate-set exclusion confirmed in memory.** `/triage/.../describe` claims that a red flag mentioned in its text is handled like a checkbox. In practice, `record_open_text()` passes only `remaining_history_ids()` to extraction. This list contains benign history questions, excluding the emergency-screen IDs. After a user submits an empty emergency screen, a later description of collapse is therefore not eligible for extraction on this turn. Other single-answer free-text turns use the full ontology, but that does not repair the open-ended turn itself.

Separately, `vomiting_repeated` exists in the ontology and the puppy emergency rule, but belongs to neither `RED_FLAG_SCREEN_ORDER` nor `BENIGN_HISTORY_ORDER`. It has no normal fixed question and is omitted by the same describe candidate list. It can enter through full-ontology extraction or direct answer submission. This makes the documented puppy safeguard less accessible than the rule alone suggests. [Describe request claim](E:/Furever/backend/app/api/triage.py:92), [actual extraction candidates](E:/Furever/backend/app/services/triage_service.py:149), [history selection](E:/Furever/backend/app/triage/state_machine.py:161), [repeated-vomiting placement](E:/Furever/backend/app/triage/ontology.py:147), [presentation orders](E:/Furever/backend/app/triage/ontology.py:417).

### F3  -  Generated question wording bypasses output filtering

**High safety impact; reproduced with an in-memory stub.** The question-selector module says the LLM never invents phrasing, but accepts a nonempty `phrasing` string and passes it to `session.question_for()`, which uses it directly as the user-facing prompt. The returned symptom ID is checked; the wording is not. A stub response containing a valid `diarrhea` ID and the wording "Give ibuprofen and wait a week." was accepted unchanged. This was a deliberate local adversarial probe, not an observed real-model response.

Explanation filtering therefore does not cover all LLM-generated user-facing language. The prompt says urgency cannot change, but unsafe instructions can still appear in a question without changing the structured urgency value. [Selector response handling](E:/Furever/backend/app/triage/question_selector.py:105), [context-aware equivalent](E:/Furever/backend/app/triage/question_selector.py:134), [wording override](E:/Furever/backend/app/triage/state_machine.py:166).

### F4  -  Emergency responses can wait for optional LLM work

**High latency/safety concern; source-derived, not timed against Ollama.** `record_screen()` awaits extraction of any supplied note before recording the structured emergency checklist. Once complete, `_maybe_finish()` awaits explanation generation before returning the result. Explanation generation can first initialize semantic embeddings for the condition reference. Thus even an explicitly checked emergency can wait behind optional model work. The configured per-request Ollama timeout is 120 seconds; multiple sequential model calls are possible, so it is not a bound on an entire triage turn. [Screen order](E:/Furever/backend/app/services/triage_service.py:100), [completion](E:/Furever/backend/app/services/triage_service.py:178), [assessment retrieval](E:/Furever/backend/app/triage/assessment.py:105), [embedding initialization](E:/Furever/backend/app/triage/embeddings.py:48), [timeout setting](E:/Furever/backend/app/config.py:161).

### F5  -  Single health-observation creation raises a duplicate-keyword error

**High functional impact; reproduced without a database write.** The single-create payload subclasses `HealthObservation` and adds `photo_id`, `sighting_id`, `observed_at`, and `model_version`. The route passes that entire payload as `observation`. The repository dumps every payload field and expands the result into `RegistryHealthObservation(...)` while also supplying the same metadata explicitly. A stubbed repository call raised `TypeError: ... got multiple values for keyword argument 'photo_id'`. The route only catches `ValueError`, so the normal single-create path can become a server error. The batch contract uses plain `HealthObservation` items and does not have this same duplicate-field construction problem. [Payload inheritance](E:/Furever/backend/app/registry/schemas.py:18), [single route](E:/Furever/backend/app/api/registry.py:678), [constructor](E:/Furever/backend/app/registry/repository.py:320), [batch contract](E:/Furever/backend/app/registry/schemas.py:27).

### F6  -  Health model abstention does not authenticate externally supplied observations

**High provenance concern.** The shipped screening stage correctly abstains. Nevertheless, the single and batch registry health-create endpoints accept caller-supplied observations without an authentication dependency or a server-side link to an approved analysis result. Repository guards verify dog/photo/sighting consistency, but do not establish model execution or approval. Stored observations default to source `ai_health_screening` and status `unconfirmed`; the caller can supply a model-version string. Once the single-route defect is addressed, that route shares the provenance issue already present in batch creation.

The honest distinction is: the **built-in predictor** produces no health findings, while the **observation persistence API** can accept claims submitted by a caller. Approval of a future model is not enforced at this latter boundary. [Stage approval gate](E:/Furever/backend/app/pipeline/stages/health_screening.py:45), [public create endpoints](E:/Furever/backend/app/api/registry.py:678), [evidence association checks](E:/Furever/backend/app/registry/repository.py:307), [default source](E:/Furever/backend/app/registry/models.py:228).

### F7  -  Health and triage language checks are partial safeguards

**Medium/high safety limitation; selected gaps reproduced.** `HealthObservation` checks prohibited wording in `evidence_note` and `possible_explanations`, but not `location`. A health observation with `location='diagnosed with cancer'` was accepted in memory. The observation type also permits a present sign with arbitrarily low nonnegative confidence, or no confidence; the future stage does not itself apply `HealthThresholds.decide()`.

Triage's output filter blocks a listed drug name only when a dosage pattern also occurs. `check_output('Give ibuprofen', red_flag_active=True)` returned no violations. Its drug list and diagnosis/delay patterns are finite regular expressions; they are not semantic proof of safe advice. Generated explanation labels are not checked for membership in retrieved conditions, either. `certainty='possible'` constrains metadata, not all possible meanings of the label and supporting text. [Health validators](E:/Furever/backend/app/schemas/evidence.py:375), [future threshold helper](E:/Furever/backend/app/cv/health_screening.py:35), [triage filter](E:/Furever/backend/app/triage/output_filter.py:71), [explanation acceptance](E:/Furever/backend/app/triage/assessment.py:199).

### F8  -  Mixed private/public triage context is not mutually exclusive

**High isolation concern; source-derived, not exercised through HTTP.** A create-session request may include both a private pet ID and a registry dog ID. Creation gathers private medical context, then adds registry context without rejecting the combination. Completion persists to the registry first whenever `registry_dog_id` is present, including notes and explanations. Conversation access remains privately authorized, but persistence targets the public domain. The public passport currently exposes assistant-check summaries rather than the full saved private notes; the concern is cross-domain storage and possible private-context influence on public summaries, not a claim that every private field is presently displayed publicly.

Lost/found context can likewise overwrite `registry_context` while leaving underlying private or registry identifiers set. These combinations need an explicit domain policy. [Request fields](E:/Furever/backend/app/api/triage.py:53), [context assembly](E:/Furever/backend/app/api/triage.py:297), [registry/lost/found overrides](E:/Furever/backend/app/api/triage.py:319), [persistence precedence](E:/Furever/backend/app/api/triage.py:169), [public summaries](E:/Furever/backend/app/api/registry.py:436).

### F9  -  Private photo identity checks are weaker than public registry matching

The private path embeds the whole decoded photo; it does not call the dog detector or the public crop/quality validation. `embedding()` silently falls back to a 1,024-value RGB/edge descriptor when the neural runtime is unavailable. It then applies the same numeric 0.72 threshold used for the neural registry descriptor, without a separate calibration or stored descriptor version. Existing vectors from a different dimension score zero and can trigger misleading "substantially different" wording. Same-dimension model replacements are also not version-isolated.

The backend upload route stores a photo with `needs_confirmation` even when `identity_confirmed=False`; it records the flag but does not enforce the confirmation pause. The current client may provide that interaction, but it is not a backend invariant. [Private comparison](E:/Furever/backend/app/api/owners.py:149), [fallback helper](E:/Furever/backend/app/registry/matching.py:180), [upload acceptance](E:/Furever/backend/app/api/owners.py:424), [private photo fields](E:/Furever/backend/app/accounts/models.py:79).

### F10  -  Private AI analysis persistence trusts client-provided packets

Private photo upload itself does not submit a CV job. A separate PATCH accepts `analysis_id`, state, and an unrestricted dictionary packet from the authorized client, then copies its top breed and decision into AI-labelled fields. It does not resolve that ID through `AnalysisService`, validate the dictionary as `EvidencePacket`, or verify that it analyzed this photo. Thus automatic analysis is a client-orchestrated workflow, and stored AI provenance is not server-attested. Owner-confirmed breed is separately stored, which is a useful distinction. [Analysis update contract](E:/Furever/backend/app/accounts/schemas.py:106), [persistence route](E:/Furever/backend/app/api/owners.py:477).

### F11  -  Quality recovery leaves a stale usability flag

**Reproduced in memory.** A provisional frame rejection writes `image_quality.usable=False` and defers the decision. If the crop is acceptable, subject quality clears the pending reason and continues, but never restores `usable=True`. A probe confirmed `pending` cleared, `aborted=False`, and `usable=False` together. The resulting packet can contradict a completed analysis and force later health abstention. `degraded` is also accumulated with OR rather than fully recomputed, although issues are replaced. [Initial packet flag](E:/Furever/backend/app/pipeline/stages/quality.py:47), [deferral](E:/Furever/backend/app/pipeline/stages/quality.py:71), [subject update](E:/Furever/backend/app/pipeline/stages/subject_quality.py:64), [pending cleanup](E:/Furever/backend/app/pipeline/stages/subject_quality.py:119).

### F12  -  Analysis identifiers and lifecycle have gaps

`PipelineContext.analysis_id` and its default `EvidencePacket.analysis_id` are generated independently. The service supplies the former but does not overwrite the latter; an in-memory construction confirmed they differ. Polling/log correlation IDs can therefore disagree with the packet ID. Jobs and progress queues have no TTL cleanup tied to the image sweeper. Triage conversations explicitly have no sweeper. Process restart loses these in-memory records, while completed private/public assistant checks can remain in the database. [Independent defaults](E:/Furever/backend/app/pipeline/context.py:38), [service construction](E:/Furever/backend/app/services/analysis_service.py:152), [job dictionaries](E:/Furever/backend/app/services/analysis_service.py:96), [conversation store](E:/Furever/backend/app/services/triage_service.py:1).

### F13  -  Progress is a shared consumable queue, not true fan-out

The channel keeps one `asyncio.Queue` per analysis. Multiple subscribers consume from that same queue rather than each receiving every event. A completion sentinel can be consumed by only one listener; others can wait until timeout. The SSE route also emits an event named `complete` after 60 seconds without an event even if the job remains `running`. Polling must remain authoritative. [Queue implementation](E:/Furever/backend/app/pipeline/progress.py:33), [SSE timeout and final event](E:/Furever/backend/app/api/analysis.py:164).

### F14  -  Historical benchmarks do not fully reproduce public inference

The registry benchmark invokes `embedding()` directly on manifest images, without public dog preparation, and can silently use the classical fallback while reporting the fixed neural encoder version. It measures descriptor retrieval, not the full validation/detection/crop/API path. The manifest loader checks provenance-source counts globally; it does not enforce independent photographers for each identity pair or hash-based duplicate isolation. Its `known_rejection_rate` counts rejected known queries only when the correct identity occurs in the top five, excluding some retrieval failures from the numerator. [Benchmark embedding path](E:/Furever/backend/scripts/benchmark_registry_matching.py:83), [metric definitions](E:/Furever/backend/scripts/benchmark_registry_matching.py:118), [manifest checks](E:/Furever/backend/scripts/benchmark_registry_matching.py:41).

### F15  -  Current media ignore rules do not support every ledger claim

The ledger says private media remains ignored. The root `.gitignore` covers `uploads`, `documents`, data/model caches, and other listed roots, but has no `private_pet_media/` or `registry_media/` rule. The starting `git status` exposed an untracked private-media PNG. Its contents were not read. This is an accidental-publication risk, not evidence that the photo has been committed. [Ignore rules](E:/Furever/.gitignore), [configured durable roots](E:/Furever/backend/app/config.py:41), [state claim](E:/Furever/PROJECT_STATE.md).

## 3. Runtime architecture and request flows

### Application and storage

The runtime is FastAPI/Uvicorn with Pydantic contracts, synchronous SQLAlchemy sessions, Alembic migrations, SQLite by default, filesystem media, PyTorch/Transformers/timm CV, and local Ollama HTTP calls. Python is declared as 3.12.x; the audited virtual environment reports 3.12.1. PyTorch and torchvision are deliberately installed separately through the CUDA package index. Most other dependencies use lower bounds rather than an exact environment lock in `pyproject.toml`. [Dependencies](E:/Furever/backend/pyproject.toml), [database engine](E:/Furever/backend/app/db/base.py:17).

`main.py` registers public registry/lost-found routes, owner/private-veterinarian routes, legacy dog-account routes, analysis, triage, document scans/extractions, vet location, and system endpoints. Lifespan starts an image sweep and repeats it in the background; it does not warm every model or certify inference readiness. Exceptions are normalized to a code/message response. A Windows selector event-loop policy is configured. [Application lifecycle](E:/Furever/backend/app/main.py:55), [route inventory](E:/Furever/backend/app/main.py:185).

| Data class | Location/lifetime | Actual boundary |
|---|---|---|
| Analysis working image, reduced image, overlay | `uploads/<analysis UUID>/`; default TTL 3,600 seconds; sweep every 300 seconds | Explicit DELETE also clears files/job/queue; sweeper removes directories only |
| Registry references and found photos | `registry_media/references/<UUID>.png` | Durable canonical PNG, safe generated key, atomic write; no automatic session expiry |
| Private pet gallery | `private_pet_media/private/<UUID>.png` | Durable, authenticated gallery access; selected lost-case photos may be publicly served |
| Veterinary scans/documents | `documents` | Original document pages intentionally preserved; not equivalent to cleaned CV images |
| Live jobs and conversations | Process dictionaries | Lost on restart; no distributed broker or general TTL cleanup |
| Completed assistant records | SQLAlchemy database | Stored under selected private/legacy/registry domain with provenance labels |

[Session store](E:/Furever/backend/app/storage/session_store.py:73), [durable registry store](E:/Furever/backend/app/registry/storage.py:69), [private store](E:/Furever/backend/app/accounts/storage.py:29), [scan workflow](E:/Furever/backend/app/api/scans.py).

Analysis endpoints use UUID possession rather than owner authentication. The overlay has `Cache-Control: no-store`, but the analysis result endpoint does not authenticate a private owner. Therefore a private client's use of the general analysis endpoint does not make the live analysis service owner-scoped. UUIDs reduce discoverability; they are not an account authorization check. [Analysis routes](E:/Furever/backend/app/api/analysis.py:45).

### General photo-analysis sequence

1. `POST /analysis` reads at most the configured limit plus one byte; oversized uploads return 413, other invalid inputs 422.
2. Validation checks file signatures. Normalization decodes, applies EXIF orientation, converts to RGB, strips metadata, retains a full-resolution working copy, and makes a maximum-1,024-pixel-long-edge analysis copy.
3. Both copies are stored; an in-memory job and progress queue are created; the synchronous pipeline runs in a worker thread.
4. The exact stage order is quality  ->  detection  ->  segmentation  ->  subject quality  ->  pose  ->  appearance  ->  breed  ->  health screening  ->  depth.
5. A normal rejection sets `rejected`, a recovery message and rejection code; a fault sets `failed`; a successful run sets `complete`. Image artifacts are cleared afterward.
6. Clients poll, consume SSE, optionally choose a dog index and rerun the whole pipeline, retrieve an overlay, or delete the analysis.

[Submission and lifecycle](E:/Furever/backend/app/services/analysis_service.py:131), [stage order](E:/Furever/backend/app/services/analysis_service.py:81), [result states](E:/Furever/backend/app/services/analysis_service.py:238).

The runner validates declared stage ordering, not actual per-run artifact presence. Stages declare outputs that they can omit when evidence is unavailable, and consumers often explicitly handle that absence. A stage exception aborts the job; there is no general catch-and-continue fallback for missing detector, segmenter, pose, or breed weights. [Runner](E:/Furever/backend/app/pipeline/runner.py:34), [stage exception behavior](E:/Furever/backend/app/pipeline/base.py:75).

## 4. Model inventory and CV behavior

| Component | Configured/default model or method | Input/output and actual limits |
|---|---|---|
| Detection | `PekingU/rtdetr_r50vd_coco_o365`, threshold 0.42 | COCO objects and dog boxes; no separate wild-canid species classifier |
| Segmentation | `facebook/sam2.1-hiera-tiny` | Detector-box-prompted SAM masks, followed by independent heuristic quality checks |
| Pose | `usyd-community/vitpose-plus-base`, expert index 3 | AP-10K 17-landmark mapping; confidence floor 0.35; minimum six confident landmarks |
| Appearance | CPU heuristics | Masked CIELAB colors, spatial patterns, boundary/LBP coat estimates, contour ears/tail |
| Breed | Local `models/breed_classifier/convnext_tiny_finetuned.pt` | Checkpoint-defined architecture/classes/size/calibration/OOD threshold; four alternatives by default |
| Registry identity descriptor | Breed checkpoint's penultimate features | 224×224 crop and mirrored crop, normalized and averaged; no dedicated ReID training loop |
| Health | Default abstaining callable | No approved health checkpoint wired into the service |
| Depth | `depth-anything/Depth-Anything-V2-Small-hf` | Disabled; relative foreshortening signal if enabled, not physical size |
| Triage/extraction generation | `qwen2.5:3b-instruct-q4_K_M` through Ollama | Text extraction, question selection, explanation wording |
| General Ollama default | `qwen2.5:7b-instruct-q4_K_M` | Default client/health reporting target; not the model most triage calls select |
| Semantic retrieval | `nomic-embed-text` | Embeddings of condition descriptions and user notes |
| OCR | RapidOCR/ONNX Runtime | Local page-image text recognition; no reliable handwriting claim |

[Configuration](E:/Furever/backend/app/config.py:58), [detector loading](E:/Furever/backend/app/cv/detector.py:54), [SAM loading](E:/Furever/backend/app/cv/segmenter.py:37), [pose expert mapping](E:/Furever/backend/app/cv/pose.py), [breed loading](E:/Furever/backend/app/cv/breed_classifier.py:76), [descriptor construction](E:/Furever/backend/app/registry/matching.py:153).

### Imaging and quality

Accepted general-analysis formats are JPEG, PNG, WebP and HEIF-family signatures; GIF/BMP/TIFF are recognized but rejected. Animated WebP/APNG are rejected after decoding. The default upload limit is 15 MiB and the explicit decoded image ceiling is 80 million pixels. The full-resolution working image is still materialized; `_strip_metadata()` also converts image pixels into a Python list, so peak memory can exceed a simple three-bytes-per-pixel estimate. Normalization's rotation warning detects changed dimensions, so a 180-degree rotation need not produce the warning even though EXIF transpose is applied. [Validation](E:/Furever/backend/app/imaging/validation.py:24), [decode and normalization](E:/Furever/backend/app/imaging/normalize.py:75).

The quality system is heuristic and uses reject/degraded tiers. Important thresholds are short edge 160/400 pixels, primary edge-sharpness 3.9/5.7, dark luminance 22/55, bright luminance 236/205, and contrast 5/22. A more severe hard floor decides which frame-level failures can be deferred until the dog crop. Noise/color cast warn rather than reject. The source explicitly calls these provisional, based initially on synthetic fixtures; directional motion blur is a known weak spot. [Thresholds and provenance](E:/Furever/backend/app/imaging/thresholds.py:20), [metric definitions](E:/Furever/backend/app/imaging/metrics.py:128).

The public registry uses the same quality assessor on a detector crop, but rejects an unusable verdict directly rather than sharing the full pipeline's deferral logic. Private gallery storage has a different path: full reads before size checks, direct Pillow decoding and metadata rewriting, without the same explicit 80-MP/animation/orientation workflow. The durable media adapters strip metadata but do not themselves provide the complete analysis input policy. [Registry preparation](E:/Furever/backend/app/registry/matching.py:76), [private reads](E:/Furever/backend/app/api/owners.py:409), [private cleaning](E:/Furever/backend/app/accounts/storage.py:29).

### Detection, masks, pose, and appearance

General analysis ranks dogs by confidence, area and centrality after near-duplicate suppression. More than one candidate requires explicit selection. Non-dog results use `not_a_dog`; ambiguous frames use `multiple_dogs`; unusable inputs use `needs_better_photo`. An overlapping teddy-bear box warns rather than hard-rejecting. COCO lacks wolf/fox/coyote/dingo distinctions, so wild canids can be detected as dogs. [Detection stage](E:/Furever/backend/app/pipeline/stages/detection.py:155), [subject ranking](E:/Furever/backend/app/cv/subject.py:21).

SAM selects its highest predicted-IoU mask, then post-processing checks components, holes, box fill, solidity, boundary contact and fragmentation. Unusable outlines produce no mask and no breed crop; the run can continue with partial evidence. Plausible masks yield an ordinary crop and a background-suppressed crop with gray fill `(128,128,128)`, feathering, and 8% configured margin. Mask quality below 0.35 blocks shape measurements; a breed confidence cap uses a separate 0.5 mask-quality threshold. Small mask coverage below 5% degrades the general packet, while public retrieval can reject a small detection before embedding. [Masks](E:/Furever/backend/app/cv/masks.py:20), [segmentation fallback](E:/Furever/backend/app/pipeline/stages/segmentation.py:75), [crop construction](E:/Furever/backend/app/cv/crops.py:17).

View and posture labels are geometric rules rather than trained heads. Most proportions require a standing lateral dog; missing or weak landmarks produce `None`. AP-10K lacks ear and tail-tip landmarks, so contour heuristics attempt those features conservatively. These are scale-invariant projected ratios, not centimeters, pain measurements, or gait diagnosis. Color uses masked CIELAB clustering and bounded white-balance correction; coat texture/length and pattern are heuristic estimates with frequent unknowns. The enum vocabulary is broader than the subset every heuristic can produce. [Pose stage](E:/Furever/backend/app/pipeline/stages/pose.py:57), [view/posture](E:/Furever/backend/app/cv/view_posture.py:47), [morphometrics](E:/Furever/backend/app/cv/morphometrics.py:59), [contours](E:/Furever/backend/app/cv/contour_features.py:56), [appearance stage](E:/Furever/backend/app/pipeline/stages/appearance.py:35).

Depth remains built but disabled and undecided in its experiment document. Even when enabled, it runs after morphology and writes a trust warning rather than recalculating all earlier ratios. The fusion feature vector is a separate experiment with explicit missingness flags; it is not a live classifier input. [Depth gate record](E:/Furever/docs/part4_depth_gate.md), [depth stage](E:/Furever/backend/app/pipeline/stages/depth.py:48), [feature-vector contract](E:/Furever/backend/app/cv/feature_vector.py).

### Breed decisions and missing-model behavior

The classifier reads architecture, sorted class list, input size, temperature, version, and OOD energy threshold from a PyTorch checkpoint. It uses ImageNet normalization and square resize. `torch.load(..., weights_only=False)` means checkpoints are trusted executable serialization inputs, not safe arbitrary user uploads. Missing checkpoints raise `FileNotFoundError`; the main pipeline does not replace them with a heuristic breed answer. The classifier chooses CUDA whenever available even if `prefer_gpu=False`, unlike several other wrappers. [Loader](E:/Furever/backend/app/cv/breed_classifier.py:76).

Energy is `-T * logsumexp(logits/T)`. An energy score at/above the checkpoint threshold yields insufficient evidence. Otherwise top probability below 0.35 is insufficient; confident requires probability at least 0.70, margin at least 0.15, and acceptable quality. Other eligible outputs are provisional. Missing temperature defaults to 1; missing OOD threshold defaults to infinity, effectively disabling OOD rejection. The `calibrated` flag is inferred from `temperature != 1.0`, not a calibration provenance record. The FCI-group map is empty, so the implemented mixed-breed heuristic currently never flags a mix through the live stage. [Decision rule](E:/Furever/backend/app/cv/breed_decision.py:36), [energy](E:/Furever/backend/app/cv/energy.py:12), [empty grouping map](E:/Furever/backend/app/pipeline/stages/breed.py:33).

## 5. Identity and Lost & Found workflows

Public registry matching validates a dog, rejects no dog, prominent competing dogs, subject coverage below 5%, or an unusable crop, then makes a 12%-margin detection crop. It does **not** run SAM or background suppression. The breed network is reused as a feature encoder, making the descriptive name `dog-reid` a retrieval implementation label rather than evidence of identity-supervised training. Similarity is cosine clamped to `[0,1]`; vectors of different lengths score zero. [Preparation](E:/Furever/backend/app/registry/matching.py:76), [encoder](E:/Furever/backend/app/registry/matching.py:119), [similarity](E:/Furever/backend/app/registry/matching.py:213).

The query scans stored photo descriptors, reduces to the best photo per dog, and filters descriptor-version mismatches. Threshold 0.72 and margin 0.06 produce `candidates`, `needs_confirmation`, or `new_or_uncertain`; weak display candidates are hidden. Scores are similarities, not calibrated identity probabilities. Storage is a linear scan of all descriptor rows, with JSON parsing and per-dog lookups, not a vector index. Merged dogs are filtered after truncating the ranking, which can consume result slots. A fixed encoder version does not fingerprint the checkpoint; replacing the file without changing the version can mix incompatible same-dimension embeddings. [Ranking and states](E:/Furever/backend/app/api/registry.py:113), [public endpoint](E:/Furever/backend/app/api/registry.py:908).

New-dog intake checks canonical image SHA-256 for an exact duplicate and searches visual candidates before creating a passport. An existing-dog submission resolves the supplied code and saves a pending sighting; it does not establish ownership or run a same-dog acceptance policy against that selected dog. Human match decisions and merge/split operations are separate, authenticated/audited workflows. [Intake](E:/Furever/backend/app/api/registry.py:759), [decision repository](E:/Furever/backend/app/registry/repository.py).

Lost & Found is materially narrower: found reports are compared to eligible published private photos by canonical SHA-256 equality. Exactly one eligible lost case becomes a possible match; multiple cases require confirmation; no exact match yields insufficient evidence. Candidate and queued in-app notification records are created; no semantic photo search, ownership transfer, automatic recovery or external message delivery is implemented in this route. A new photograph of the same dog will normally not match this hash-only mechanism. [Found report implementation](E:/Furever/backend/app/api/lost_found.py:31).

## 6. Health observation contract and current model status

The 12 signs are hair loss, redness, crusting, scaling, wound, swelling, discharge, eye change, ear change, visible parasite, body-condition concern, and mobility/posture. Records carry present/absent, optional confidence, independent quality sufficiency, anatomical location, extent, neutral evidence, possible explanations and bounded urgency. A present sign with `quality_sufficient=False` is rejected. Disease labels must not be converted into these signs. [Evidence types](E:/Furever/backend/app/schemas/evidence.py:340), [health contract](E:/Furever/docs/PART7_HEALTH_EVIDENCE_CONTRACT.md).

The shipped stage first abstains on unusable/degraded quality, then abstains when `checkpoint_approved=False`, which is the pipeline default. It returns empty observations and an explicit warning. There is no released health weight loader or training script in this implementation. The separate thresholds helper defines positive 0.80, uncertain 0.50, minimum quality 0.70, maximum unknown 0.35, but is not connected to stage inference. Its uncertain threshold is validated but does not produce a distinct low-score branch: all nonpositive acceptable-quality cases return uncertain. [Stage](E:/Furever/backend/app/pipeline/stages/health_screening.py:33), [threshold helper](E:/Furever/backend/app/cv/health_screening.py:19), [model card](E:/Furever/docs/PART9_HEALTH_SCREENING_MODEL_CARD.md).

Stored registry observations are tied to an exact photo and sighting belonging to the dog. Reviews can confirm, dispute, resolve or escalate; independent veterinarian verification has additional identity checks. A separate deterministic care summary maps stored observation urgency to human action; it is not the same urgency engine as conversational triage. An empty observation list is not a clean bill of health. No sensitivity, specificity, calibration, subgroup or clinical-performance number is supported for the absent health model. [Persistence guards](E:/Furever/backend/app/registry/repository.py:297), [review](E:/Furever/backend/app/registry/repository.py:361), [care escalation](E:/Furever/backend/app/registry/escalation.py:31), [evaluation status](E:/Furever/docs/PART9_CALIBRATION_REPORT.md).

## 7. Triage, context, LLMs, and document extraction

### Deterministic core

Read-only inspection counted **45 ontology symptoms**, **13 emergency-screen items**, **31 benign history items**, and **99 condition-reference entries**. The ontology's remaining repeated-vomiting symptom is the omission described in F2. Triage begins with the emergency checklist, offers one open-ended description, then asks history questions. The default cap is eight counted screen/history answers; extracted history entries count toward that budget, so it is not strictly eight conversational turns. [Ontology](E:/Furever/backend/app/triage/ontology.py), [state machine](E:/Furever/backend/app/triage/state_machine.py:144).

Single-sign emergencies include collapse, seizure, respiratory distress, pale/blue gums, suspected toxin ingestion, major trauma, inability to urinate, difficulty giving birth, suspected heatstroke, uncontrolled bleeding and sudden neurological signs. Distended abdomen plus unproductive retching is a combined rule; repeated vomiting plus puppy age is another. Otherwise the maximum present symptom weight yields urgent-within-24-hours at 0.7, soon/routine at 0.35, or monitor-at-home. This is a hand-authored decision system, not a trained medical risk model. Onset/duration/trend do not modify this floor. [Rules](E:/Furever/backend/app/triage/red_flags.py:44).

Urgency, flags, next steps and monitoring are constructed deterministically by `finish()`. `escalate_only()` exists, but the assessment LLM currently supplies explanations only, not a proposed urgency. Extracted positives cannot be downgraded through `add_extracted_answers`; direct answer submission, however, can overwrite any known ontology ID and is not restricted to the pending question. This is not an immutable clinical event log. [Result construction](E:/Furever/backend/app/triage/state_machine.py:272), [extraction merge](E:/Furever/backend/app/triage/state_machine.py:251), [answer endpoint](E:/Furever/backend/app/api/triage.py:453).

### Optional model contributions and fallbacks

| Operation | Model contribution | Implemented fallback |
|---|---|---|
| Next question | Choose remaining known symptom ID and wording | Fixed ontology order for unavailable model, malformed JSON or invalid ID |
| Free-text symptoms | Up to eight known ID/boolean mentions | Empty extraction on service failure/malformed shape; manual answers remain |
| Condition retrieval | Semantic similarity of notes to reference entries | Exact symptom-overlap retrieval when semantic service is unavailable |
| Explanations | Up to three label/support lists | Filtered condition-reference descriptions, or empty explanation list |
| Document fields | Structured extraction from OCR text | Malformed result becomes empty data; unavailable model returns 503/manual-entry guidance |

[Selector](E:/Furever/backend/app/triage/question_selector.py:90), [symptom extraction](E:/Furever/backend/app/triage/text_extraction.py:63), [assessment](E:/Furever/backend/app/triage/assessment.py:86), [document extraction](E:/Furever/backend/app/extractions/extractor.py:146).

Exact condition retrieval weights shared symptoms by inverse reference frequency. Semantic matches above cosine 0.5 occupy slots first, with exact matches filling remaining slots; semantic matches can therefore displace exact candidates. First use embeds all condition descriptions sequentially and caches them globally without model/version keying or initialization locking. Only four of the 99 entries currently have nonempty structured `source_urls`; the module attributes the broader corpus to veterinary references but does not expose item-level provenance for most entries. Malformed embedding dimensions/numeric values are not comprehensively converted into the advertised empty-result fallback. [Condition reference](E:/Furever/backend/app/triage/conditions.py:28), [retrieval merge](E:/Furever/backend/app/triage/assessment.py:123), [embedding cache](E:/Furever/backend/app/triage/embeddings.py:31).

### Private/public context

Private assistant context is assembled from the authorized selected pet and optional legacy bridge. It includes profile/allergy details, separately owner-confirmed breed, up to five veterinary entries, five care events, five mood observations, three prior AI checks, and active/date-valid legacy medications. Visits up to 90 days are recent, 91-730 historical, older omitted; future dates are marked unverified and missing dates historical. The medication query is not globally count-capped, although question selection uses only five medication entries. Context is a snapshot taken at session creation. Individual text fields are often bounded, but there is no universal overall prompt token cap. [Context builder](E:/Furever/backend/app/assessments/context.py:42), [private context](E:/Furever/backend/app/assessments/context.py:152), [temporal policy](E:/Furever/backend/app/assessments/context.py:294).

Registry triage includes up to 12 stored observation records; they are descriptive context, not automatically fed into the structured urgency engine. The lost/found session branches collect markings/report data, but `_render_registry_context()` only renders an `observations` list; the current explanation prompt therefore does not render those lost/found dictionaries as intended. [Registry context collection](E:/Furever/backend/app/api/triage.py:319), [renderer](E:/Furever/backend/app/triage/assessment.py:409).

Real CV breed verification is not integrated: `VerificationResult` describes a future verifier, and triage accepts caller-selected mock Labrador/Beagle/mixed verdicts with a two-breed mock predisposition mapping. Neither `breed_reference` nor `feature_agreement` has an application producer in the audited code. These are reserved contract fields, not an operating independent verification agent. [Verification stand-in](E:/Furever/backend/app/schemas/verification.py:1), [runtime mocks](E:/Furever/backend/app/triage/mock_verification.py:42), [session mock selection](E:/Furever/backend/app/api/triage.py:284).

### Outbound text-only boundary

`OllamaClient` checks the assembled payload before generation and embedding requests. The guard rejects binary values, multimodal image keys, image data URIs, long base64-like runs and image-file paths; known vision-model tag substrings are also rejected for generation. Local probes confirmed image-path, binary and multimodal-key blocking. This is a valuable defense, but not a proof that arbitrary free text is free of private information or prompt injection. The client accepts text rather than an `EvidencePacket` type, model detection is a name heuristic, and a configurable base URL means localhost is a default rather than a transport-enforced invariant. Guard exceptions are intentionally not caught as ordinary unavailable-service fallbacks in most callers. [Client](E:/Furever/backend/app/llm/client.py:69), [guard](E:/Furever/backend/app/llm/guard.py:97).

### OCR and structured document workflow

Authenticated legacy-dog scans accept up to 20 page images, check per-page type/size, perform dog-scoped duplicate hashing, run RapidOCR locally, and preserve original pages. OCR tries original and contrast-enhanced/enlarged variants, selecting a readable result by mean confidence and text length. Recognition confidence is not a clinical field-accuracy guarantee. PDF is not a native input to this endpoint. [Scan API](E:/Furever/backend/app/api/scans.py), [OCR variants](E:/Furever/backend/app/scans/ocr.py:54).

The 3B model then extracts veterinarian/clinic/patient/visit/medication fields with nullability and uncertainty. Successful results receive conservative exact medication-name aliases and deterministic labeled-field fills; those fills do not run after the early malformed-response return. Patient-name/breed checks use equality or substring matching, so they are a convenience warning rather than robust patient identification. Owner confirmation persists visits/documents/medications and is idempotent. Legacy confirmation labels the visit `verified` because the owner checked the document, which must not be confused with independently verified veterinarian authorship. Medication activation requires a name, dose amount and frequency; other missing instructions can remain absent. [Extractor](E:/Furever/backend/app/extractions/extractor.py:146), [deterministic fills](E:/Furever/backend/app/extractions/extractor.py:259), [mismatch heuristic](E:/Furever/backend/app/extractions/extractor.py:340), [save policy](E:/Furever/backend/app/extractions/save.py:1), [confirmation API](E:/Furever/backend/app/api/extractions.py).

## 8. Data acquisition, preparation, training, and evaluation

### Breed dataset and training lifecycle

1. `fetch_breed_dataset.py` downloads Stanford Dogs, builds a 120-breed taxonomy, computes perceptual hashes, drops cross-breed exact-hash conflicts, groups within-breed hashes at Hamming distance <=6, retains representatives, and writes deterministic per-breed train/validation/test manifests with target 70/15/15 allocation.
2. `preprocess_breed_dataset.py` runs detection, SAM and background suppression, saves 320-long-edge JPEG crops, and reports skips for missing dogs/unusable masks.
3. `train_breed_baseline.py` freezes DINOv2 ViT-S/14, extracts 384-dimensional features at 518-pixel input, caches them, and trains a linear probe using AdamW, label smoothing and cosine scheduling. The default is 200 probe epochs.
4. `train_breed_finetune.py` trains a pretrained timm head for three epochs, then the full network for 15 by default, using head/backbone learning rates 1e-4/1e-5 in fine-tuning, AdamW, smoothing 0.1, cosine scheduling and CUDA mixed precision. Augmentation includes resized crop, horizontal flip and color jitter. Validation selects the best weights.
5. `calibrate_breed_classifier.py` fits one positive temperature with LBFGS on validation NLL and writes it into the checkpoint. `tune_ood_rejection.py` chooses an energy threshold using validation dogs and available OOD fixtures, defaulting to catch all known OOD examples.
6. `evaluate_breed_classifier.py` reports top-1/3/5, macro-F1, per-class/confusion data, ECE and OOD AUROC. Validation is default; test requires an explicit flag. `generate_model_card.py` produces the narrative card from reports/checkpoint metadata.

[Acquisition/dedup](E:/Furever/backend/scripts/fetch_breed_dataset.py:126), [split writing](E:/Furever/backend/scripts/fetch_breed_dataset.py:364), [preprocessing](E:/Furever/backend/scripts/preprocess_breed_dataset.py:44), [baseline](E:/Furever/backend/scripts/train_breed_baseline.py:182), [fine-tuning](E:/Furever/backend/scripts/train_breed_finetune.py:244), [calibration](E:/Furever/backend/scripts/calibrate_breed_classifier.py:42), [OOD tuning](E:/Furever/backend/scripts/tune_ood_rejection.py:81), [evaluation](E:/Furever/backend/scripts/evaluate_breed_classifier.py:280).

The dataset card records 20,360 images after dedup: 14,211 train, 3,098 validation, 3,051 test. The model's evaluated counts are lower after preprocessing: the fusion record has 14,049 train and 3,059 validation, while the final test report has 3,005 predictions. The expected `fixtures/part5` manifests and preprocessing reports are **absent in this checkout**, so those historical sample selections were not independently reconciled here. Local model files do exist: DINOv2 baseline, 224-pixel ConvNeXt, 320-pixel ConvNeXt, EfficientNetV2-S, and fusion experiment checkpoints. Presence/size was checked; weights were not loaded for inference or retrained. [Dataset card](E:/Furever/DATASET_CARD.md), [model card](E:/Furever/MODEL_CARD.md), [fusion record](E:/Furever/docs/part6_fusion_experiment.json).

### Historical reported breed results

| Run/cohort | n | Top-1 | Top-3 | Top-5 | Macro-F1 | ECE | OOD AUROC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Selected ConvNeXt validation | 3,059 | 0.8679 | 0.9634 | 0.9745 | 0.8638 | 0.0231 | 0.9861 |
| Selected ConvNeXt final test | 3,005 | 0.8679 | 0.9621 | 0.9724 | 0.8645 | 0.0286 | 0.9818 |

These numbers were read from the saved JSON reports, not newly measured. The card records temperature 0.7238, energy threshold approximately −4.8007, and only 14 OOD images. It records DINOv2 validation top-1 around 84.0%, EfficientNet around 78.6%, and 320-pixel continuation around 86.3%. Fusion reached 0.8666 versus 0.8679 on the same validation rows, a −0.0013 difference; it was not adopted. [Validation report](E:/Furever/docs/part6_final_val_report.json), [test report](E:/Furever/docs/part6_final_test_report.json), [experiment report](E:/Furever/docs/part6_fusion_experiment.json), [model card](E:/Furever/MODEL_CARD.md).

Important limits:

- Stanford Dogs is recorded as research/noncommercial data, predominantly curated purebred pet photography. These results are not street-dog identity accuracy or mixed-breed accuracy.
- Dedup groups are not demonstrated dog-identity groups. Near-duplicate detection across different breed classes is limited to equal hashes, and subject/camera independence is not established by these splits.
- Preprocessing is related to live inference, but not identical: it selects the highest detector score on original images, omits the general quality/multiple-subject path, and caches JPEG crops, while general analysis uses its 1,024-pixel copy and selected subject.
- The split generator overwrites manifests in place despite documentation saying splits must never be regenerated in place. Cached preprocessed files and baseline embeddings are reused by existence/path, not validated against a full preprocessing/checkpoint fingerprint.
- The fine-tuner's default output is `convnext_tiny_224px.pt`, while application configuration expects `convnext_tiny_finetuned.pt`; reproduction must specify the intended output or update the setting explicitly.
- Validation is used for model selection, temperature fitting and OOD threshold selection. Its calibrated metrics are not an independent held-out result. The same small OOD fixture source is reused by evaluation.
- "Test touched once" is a historical process claim in the model card, not an execution restriction; the harness allows repeated explicit test runs.
- Seeds help repeatability but do not constitute a complete deterministic-training/environment guarantee.
- `_hf_weights.py` uses a Windows PowerShell download helper and existing-file caching; model references are not universally pinned to immutable revisions or verified by cryptographic artifact manifests.

[Split overwrite](E:/Furever/backend/scripts/fetch_breed_dataset.py:364), [preprocessing cache](E:/Furever/backend/scripts/preprocess_breed_dataset.py:73), [baseline cache](E:/Furever/backend/scripts/train_breed_baseline.py:164), [fine-tuner output](E:/Furever/backend/scripts/train_breed_finetune.py:341), [weight helper](E:/Furever/backend/scripts/_hf_weights.py:18).

### Identity datasets and benchmarks

DogFaceNet preparation selects identity-folder reference/query pairs and separate unknown identities, explicitly using a single-source placeholder rather than invented photographer identities. Sibetan preparation derives camera sources from filenames and selects known identities with cross-camera images plus an unknown identity. YT-BB-Dog is an optional scale source. None establishes representative multi-photographer field performance merely by being downloadable. [DogFaceNet converter](E:/Furever/backend/scripts/prepare_dogfacenet_manifest.py:15), [Sibetan converter](E:/Furever/backend/scripts/prepare_sibetan_manifest.py:13), [dataset handoff](E:/Furever/docs/SHARED_DATASETS.md).

The recorded DogFaceNet provisional run uses 100 known identities and 20 unknown queries: rank-1 0.890, rank-5 0.990, one false match at 0.72/0.06, recorded known-query abstention 0.500 and unknown rejection 20/20. Raising threshold to 0.85 eliminated false matches on that sample but produced 0.900 recorded known-query abstention. The small Sibetan record has five known queries plus one unknown: rank-1 0.600, rank-5 1.000, and all six queries abstaining at the production policy. These are repository-recorded descriptor experiments with F14's path/metric limitations, not present-day end-to-end guarantees. [DogFaceNet record](E:/Furever/docs/part4_provisional_benchmark.md), [Sibetan record](E:/Furever/docs/part4_external_resources.md).

`calibrate_identification_thresholds.py` produces descriptive bins, empirical correctness and Brier score from benchmark results; it does not automatically change the threshold or make cosine a calibrated identity probability. Part 16 and Part 22 replay tools score supplied outcome manifests, not images or live model predictions. Their review/sign-off fields are governance metadata requiring independent evidence. [Calibration tool](E:/Furever/backend/scripts/calibrate_identification_thresholds.py:30), [pilot evaluator](E:/Furever/backend/scripts/evaluate_part22_pilot.py), [threshold policy](E:/Furever/docs/part19_identification_calibration.md).

### Health data workflow and remaining gates

The repository records the downloaded Mendeley candidate as 95 dog groups and 951 images, with disease-context labels for only 62 groups and 33 unlabeled groups. These counts are handoff records, not a recount of private imagery during this audit. `prepare_mendeley_queue.py` emits private local paths and `source_label_context`; `annotate_health_dataset.py` asks a human for visible signs/quality and omits paths and disease labels from its output. [Queue builder](E:/Furever/backend/scripts/prepare_mendeley_queue.py:27), [annotation CLI](E:/Furever/backend/scripts/annotate_health_dataset.py:27), [handoff rules](E:/Furever/AGENTS.md).

`health_dataset.py` validates metadata-only records, exact duplicate IDs/hashes, required quality keys, healthy-negative consistency, sign vocabulary, bounded optional regions and neutral-note wording. It splits whole subject groups deterministically with seed 7 and target 70/15/15, and checks split coverage/leakage. Its agreement helper is exact annotation agreement, not chance-adjusted agreement or a signed reviewer workflow. Validation checks selected top-level privacy keys, not every nested/free-text privacy possibility; unknown extra fields and unchecked quality values mean human provenance/privacy review remains essential. Sign summaries count annotations rather than necessarily positive findings. No approved manifest or training release follows automatically from this script passing. [Validator](E:/Furever/backend/scripts/health_dataset.py:52), [splits](E:/Furever/backend/scripts/health_dataset.py:122), [agreement](E:/Furever/backend/scripts/health_dataset.py:175), [dataset policy](E:/Furever/docs/PART8_DATASET_CARD.md).

`evaluate_health_screening.py` consumes precomputed binary truth/probability rows and reports sensitivity, specificity, precision, Brier, ECE, FP and FN at a supplied threshold. It does not run a health network, verify approved split membership, identify checkpoint provenance, or establish per-sign/subgroup/clinical validity. The loader checks uniqueness and value types, but undefined-class rates become zero rather than unavailable. No health metrics are claimed here. [Evaluator](E:/Furever/backend/scripts/evaluate_health_screening.py:16).

### Other preparation and operational scripts

| Scripts | Purpose and evidence boundary |
|---|---|
| `generate_fixtures.py`, `calibrate_thresholds.py` | Seeded synthetic quality/format tests and quality reports; synthetic degradation is not field validity |
| `fetch_detection_fixtures.py`, `evaluate_detection.py` | COCO-labeled photo/mask fixtures, dog detection/IoU/latency and optional soak; not an all-species safety benchmark |
| `annotate_part4.py`, `evaluate_part4.py` | Human correction UI and feature scoring; prefilled model suggestions can anchor reviewers |
| `pose_bakeoff.py` | Pose runtime/completeness comparisons; high keypoint confidence is not independently measured anatomical accuracy |
| `depth_experiment.py` | Variance-based foreshortening experiment; lower population ratio variance alone does not prove lower per-dog error |
| `extract_part4_features.py`, `train_breed_fusion.py` | Cached feature vectors and optional two-input experiment; not compatible with the plain live classifier contract |
| `export_schema.py` | Evidence JSON-schema generation and read-only freshness checking |
| `vram_benchmark.py` | Hardware allocation ceiling/report generation; not application concurrency certification |
| `repair_registry_media.py`, `registry_snapshot.py`, `database_snapshot.py` | Dry-run repair/backup/restore tooling; database/media consistency must be considered together |
| `migrate_legacy_registry.py` | Reviewed dry-run/apply bridge for legacy dogs; public profile exposure needs domain/privacy review |
| `ocr_test.py`, `llm_extract_test.py`, `_diag_ocr.py`, `_repro_confirm.py` | Diagnostics; some can copy data, invoke models or produce outputs and were not executed |

[Scripts directory](E:/Furever/backend/scripts), [feature evaluation](E:/Furever/backend/scripts/evaluate_part4.py), [media repair](E:/Furever/backend/scripts/repair_registry_media.py), [migration](E:/Furever/backend/scripts/migrate_legacy_registry.py).

## 9. Evidence contract, configuration, and service limits

The Pydantic Evidence Packet is schema version 1.1. Packet models forbid unknown fields, probabilities are bounded, absent measurements use `None`, boxes/keypoints are represented as normalized coordinates by producers, and pixels remain in the pipeline context rather than the packet. Not all geometric numeric fields have schema-level bounds, and assignment validation is not enabled globally. Flexible text/dictionary fields still require runtime guard checks before an LLM call. The committed JSON schema exactly matched the current export in the read-only check. [Packet definition](E:/Furever/backend/app/schemas/evidence.py:444), [base model](E:/Furever/backend/app/schemas/evidence.py:37), [schema artifact](E:/Furever/shared/evidence_packet.schema.json), [exporter](E:/Furever/backend/scripts/export_schema.py:26).

Configuration uses cached Pydantic settings from `IVP_` environment variables and a repository `.env`, ignoring extra keys. Selected non-secret effective values were checked: GPU preference true, depth false, the configured local ConvNeXt checkpoint, root `uploads`/registry/private media directories, and the 7B/3B/nomic model tags listed above. The development default signing secret is still configured; its value is intentionally not reproduced in this report. Loopback host/port and development CORS defaults are suitable prototype defaults, not public-release authentication hardening. Legacy dog tokens have no expiry/revocation; owner tokens are scoped and seven-day signed tokens. [Settings](E:/Furever/backend/app/config.py:18), [security](E:/Furever/backend/app/dogs/security.py:1).

`/health` always returns HTTP 200 and top-level `status='ok'`, with dependency details nested inside. It checks a simple DB query and Ollama reachability, and loosely checks the general configured model by name prefix. It does not certify schema migrations, the exact triage/embedding model tags, breed/pose/detector artifacts, or a usable approved health model. It is a diagnostic endpoint, not a reliable all-components-ready probe. [Health endpoint](E:/Furever/backend/app/api/health.py:28).

Vet location is a separate network service: Nominatim geocoding and Overpass veterinary POIs, rounded coordinates, progressive 5/15/50-km radii, rate limiting, seven-day clinic and 30-day geocode caching, bounded results, and actionable service-unavailable responses. Ranking favors emergency-capable entries when requested, then distance and completeness. Opening-hours parsing deliberately supports only a subset and returns unknown otherwise. These services provide directory information, not confirmation of availability or clinical suitability. [Provider](E:/Furever/backend/app/vet/osm_provider.py), [configuration](E:/Furever/backend/app/config.py:174), [hours parser](E:/Furever/backend/app/vet/opening_hours.py), [ranking](E:/Furever/backend/app/vet/ranking.py:20).

Metrics are bounded in-process request latency/error counters, not longitudinal model-quality monitoring. Model caches are lazy and may require first-use downloads. CPU selection exists in several wrappers, but does not make models optional: a missing runtime/checkpoint can still fail a request. There is no demonstrated multi-worker job distribution, durable task recovery, general backpressure, end-to-end timeout budget, or representative hardware certification in the audited flow. [Metrics](E:/Furever/backend/app/observability.py), [model manager](E:/Furever/backend/app/pipeline/model_manager.py:115), [analysis job storage](E:/Furever/backend/app/services/analysis_service.py:96).

## 10. Verification performed and interpretation

This audit performed source reading/searches excluding `SUBMISSIONS`, inspected selected saved reports, listed local checkpoint/cache presence, and ran narrowly scoped in-memory/read-only Python checks with bytecode writing disabled. It did not run training, download data, invoke live inference/Ollama, start a server, query private production records, or alter source/configuration/data. A bounded set of source modules was imported for contract probes; no persistence operation was performed.

Observed results:

- All **188 application/script Python files** parsed successfully with the Python AST parser.
- The generated Evidence Packet schema matched the committed schema exactly.
- Binary, multimodal-key and image-path payloads were blocked by the LLM guard.
- The health-location language gap, drug-without-dosage filter gap, independent context/packet IDs, missing emergency candidates on describe, and omitted repeated-vomiting fixed question were confirmed in memory.
- The single-observation duplicate-keyword exception was reproduced with a stub database interface; no row was written.
- A valid symptom ID with unsafe generated question wording was accepted unchanged by a stub selector response.
- A recovered subject crop cleared the provisional pending reason while leaving packet usability false.

The state ledger records a previous protected-suite result of 126 passed and an incomplete full backend run caused by a managed-Windows TestClient/async shutdown stall. Those results were **not** freshly rerun. Test source confirms that normal CV tests substitute detector, segmentation, pose, breed and depth stubs unless explicitly marked for real models; these validate contracts and orchestration, not downloaded weight quality. [Recorded checks](E:/Furever/PROJECT_STATE.md), [test substitutions](E:/Furever/backend/tests/conftest.py:204), [lease unit tests](E:/Furever/backend/tests/test_pipeline.py), [health tests](E:/Furever/backend/tests/test_health_screening_stage.py).

## 11. Practical completion boundary

The backend has substantial prototype functionality: modular CV evidence, calibrated closed-set breed inference, conservative advisory retrieval, durable cleaned media, deterministic triage floors, optional text generation with useful fallbacks, and explicit health abstention. It does not support claims of autonomous dog identification, ownership verification, trained visible-disease diagnosis, validated field triage accuracy, reliable wild-canid rejection, independent breed verification, or production GPU/resource safety.

Before stronger claims, the most consequential work is to close F1-F8, enforce server-side provenance for photo/health results, align the three identity pathways, restore frozen dataset/artifact manifests, and obtain representative independently reviewed evaluations. Keep the built-in health predictor abstaining until observation-only annotation, privacy/provenance review, subject-group splits, reviewer agreement, calibration and model approval actually exist. A file, script, type or historical "complete" entry cannot substitute for that evidence.


# Backend domains, permissions, storage and operations

## Furever backend, security, persistence, and operations audit

Audit date: 18 November 2026. Workspace: `E:/Furever`. Scope: current backend domain, API, database, security, storage, veterinary documents/OCR, lost/found, dependency setup, launcher, operations, and tests. `SUBMISSIONS` content is excluded.

## 1. Scope, evidence, and overall assessment

This is an audit of the working tree, including existing uncommitted implementation changes. It is not restricted to the last Git commit (`f78ec91`, "ui arrangement"). Existing application changes were preserved. The only authorized deliverable change is this report; no application fixes, operational migrations, real-account requests, cleanup, restore, package installation, or Git publication were performed.

Instructions and authoritative state were consulted in [AGENTS.md](E:/Furever/AGENTS.md), [PROJECT_STATE.md](E:/Furever/PROJECT_STATE.md), [PROJECT_PLAN.md](E:/Furever/PROJECT_PLAN.md), and [the cold-start guide](E:/Furever/docs/COLD_START_PLAN.md). The identity migration contract, setup documents, source, tests, migration graph, package metadata, and recovery scripts were also reviewed. References below use working-tree paths and one-based source lines where available. Findings described as source findings were not exercised against the user's running application.

**Assessment:** substantial local-prototype functionality exists, including separate owner and veterinarian tokens, multiple pets, private records, public community intake, conservative health abstention, document review, and reversible registry changes. However, important authorization, privacy, recovery, provenance, and test-isolation gaps remain. The completion ledger should not be read as proof of release readiness or proof that all checked acceptance criteria hold at the API boundary.

The state explicitly limits completion to a local prototype, records a full-suite Windows TestClient/async shutdown stall, and defers production and target-device gates. The later photo-identity entry records an additional migration beyond the earlier Part 10 head. Sources: [current state and Part 10 evidence](E:/Furever/PROJECT_STATE.md:7), [post-plan photo identity work](E:/Furever/PROJECT_STATE.md:1176).

### Verification performed during this audit

| Check | Observed result | Limits |
|---|---|---|
| Static source inventory | 149 application Python files, 76 test Python files, 30 migration files; 123 explicitly decorated API routes, plus root and framework documentation routes | Counts include existing untracked working-tree files; no generated submission copy inspected |
| Protected safety tests | **126 passed, 9 deselected in 1.88 seconds** | Four selected safety files, `--noconftest`, protected marker; not the complete application suite |
| Installed Python dependency consistency | `pip check`: **No broken requirements found** | Does not establish vulnerability status, reproducibility, GPU readiness, or undeclared runtime completeness |
| Migration graph | One working-tree head: `f0a1b2c3d4e5`; no duplicate revision identifiers | Latest migration was untracked at audit time |
| Clean Alembic upgrade and downgrade | Upgrade through `f0a1b2c3d4e5` succeeded in isolated SQLite memory; 49 tables including `alembic_version`; downgrade to base succeeded, leaving only version table | No operational database migration; no populated-data or PostgreSQL rehearsal |
| Migration versus ORM metadata | **8 differences**: remove/add index pairs for four index uniqueness declarations | Separate unique constraints exist; this is schema-definition drift, not proof those values can duplicate |
| Local database schema metadata | Root `ivp.db`: 49 tables, revision `f0a1b2c3d4e5`; `backend/ivp.db` absent | Opened read-only; no private row contents examined |
| Isolated defect probes | Caller-supplied administrator role accepted for merge; lost alert expiry read raised timezone error; invalid owner foreign key inserted with SQLite foreign keys off; mixed triage context accepted; future-dated signed owner token accepted | Synthetic in-memory records, direct route/schema execution; not HTTP end-to-end tests |

Safety test command:

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -c backend/pyproject.toml backend/tests/test_llm_guard.py backend/tests/test_triage_safety.py backend/tests/test_part4_invariants.py backend/tests/test_triage_ontology.py --noconftest -p no:cacheprovider -q -m protected
```

Python bytecode and pytest cache writing were disabled for this command. The in-memory migration harness redirected Alembic engine creation to an isolated memory engine. Its results establish SQLite migration execution, not production deployment behavior.

## 2. Priority findings

Priorities are audit recommendations: P1 means address before external use or before relying on the affected operation; P2 means a material correctness, resilience, or acceptance gap; P3 means a narrower maintainability or validation gap. They are not claims of an observed external compromise.

### F01  -  P1: registry merge/split authorization trusts a client role

`POST /registry/dogs/merge` and `/split` require a dog-authenticated caller, but copy `reviewer_role` from the submitted body into repository operations. The repository checks whether that string is in an allowed set; it does not resolve the caller's actual trusted role. The same issue permits false elevated-role attribution in match decisions. The route overwrites reviewer ID, which prevents arbitrary ID selection, but does not authenticate the role.

An isolated direct-route probe supplied `reviewer_role="administrator"` and received `status="merged"`, with no trusted-role lookup. A self-registered legacy account can satisfy the route's authentication dependency in the application. This undermines governed identity changes and the audit's role attribution. Resolve role from a server-controlled principal and test ordinary-contributor denial through HTTP.

Sources: [merge/split handlers](E:/Furever/backend/app/api/registry.py:1050), [decision handler](E:/Furever/backend/app/api/registry.py:1021), [request role fields](E:/Furever/backend/app/registry/schemas.py:168), [string-based role enforcement](E:/Furever/backend/app/registry/repository.py:33).

### F02  -  P1: ordinary pet-authenticated users can alter shared veterinarian verification

Legacy veterinarian create/update routes require `get_current_dog`, but do not require veterinarian ownership or administrator authority. Both accept identity and clinic verification status from the request. Any caller with a valid legacy dog token, or an owner token and selected accessible pet, can edit a shared veterinarian row and mark it verified. This includes profiles referenced by the newer veterinarian-account system.

The newer report flow correctly remains unverified, so this does not automatically make every private report verified. It does corrupt shared identity-verification claims. Verification fields need a distinct trusted workflow; general profile editing must not grant that capability.

Sources: [create veterinarian](E:/Furever/backend/app/api/veterinarians.py:190), [update any veterinarian](E:/Furever/backend/app/api/veterinarians.py:259), [verification request fields](E:/Furever/backend/app/veterinarians/schemas.py:32), [new report provenance](E:/Furever/backend/app/api/private_veterinarians.py:122).

### F03  -  P1: private-to-public migration utility can publish pet identities and history

`migrate_legacy_registry.py --apply` iterates every unlinked legacy `Dog` and creates a public RegistryDog plus a legacy link. It does not exclude legacy rows backing current PrivateDogs or require per-pet publication consent. New pet creation itself creates such a legacy row. Once linked, the anonymous registry profile reads veterinary visits, assessments, and medications through that legacy ID.

This is a conditional but concrete disclosure path: running that administrative utility against current pet data can expose private pet names/breed/sex and medical-history fields. The script defaults to a dry run, which is a useful protection, but reviewing a list of rows does not establish consent. Retire or narrowly scope this migration to explicitly approved community records; public serializers should not traverse private medical bridges indiscriminately.

Sources: [legacy bridge script](E:/Furever/backend/scripts/migrate_legacy_registry.py:25), [pet creation creates a legacy row](E:/Furever/backend/app/api/owners.py:270), [anonymous profile traverses link](E:/Furever/backend/app/api/registry.py:348), [privacy requirement](E:/Furever/PROJECT_PLAN.md:21).

### F04  -  P1: backup/restore wrappers target the wrong default database

Application defaults resolve to `E:/Furever/ivp.db`. Both PowerShell wrappers default to `backend\ivp.db`, which was absent locally. SQLite's `connect(source)` creates a missing source file, so the backup helper can successfully produce a snapshot of an empty, newly created database instead of the application database. The wrappers also assume the current directory is the repository root.

Resolve paths from application settings, refuse a missing source, verify expected schema and revision, and report the resolved database path before operating. Restore must use the same configuration source.

Sources: [application database setting](E:/Furever/backend/app/config.py:58), [backup wrapper](E:/Furever/scripts/backup.ps1:1), [restore wrapper](E:/Furever/scripts/restore.ps1:1), [SQLite snapshot implementation](E:/Furever/backend/scripts/database_snapshot.py:10). Default-path mismatch was confirmed from settings and read-only file/schema inspection.

### F05  -  P1: registry orphan cleanup can delete live found-report photos

FoundDogPhoto files use the same RegistryMediaStore `references/` directory as registry photos. `repair_registry_media.py` builds its live-reference set only from `DogPhoto`. With `--apply --cleanup-orphans`, a sufficiently old found-report image is therefore considered an orphan and can be deleted even though `found_dog_photos` still references it.

The registry snapshot integrity check has the same incomplete reference inventory: it only queries `registry_dog_photos`. Backup happens to copy every PNG in `references/`, but missing or corrupted found-report photos are not validated as required evidence. Inventory every table that owns that media namespace before cleanup or integrity decisions.

Sources: [found photo storage](E:/Furever/backend/app/api/lost_found.py:32), [cleanup reference collection](E:/Furever/backend/scripts/repair_registry_media.py:38), [deletion policy](E:/Furever/backend/app/registry/storage.py:128), [snapshot references](E:/Furever/backend/scripts/registry_snapshot.py:26).

### F06  -  P1: current HTTP test fixture can operate on the real configured database

The shared `client` fixture opens `TestClient(app)` without replacing `get_db`, registry `SessionLocal`, or storage roots. The separate `db_session` fixture is in-memory but is not automatically connected to that client. New account, timeline, and private-veterinary HTTP tests use `client` and fixed login IDs without their own database override. They can consequently write to the default application database and collide with prior runs. The application lifespan also sweeps the configured upload root when that client starts.

This is why the audit did not run the full HTTP suite against the working environment. Establish a per-test database and all media/session roots before app initialization, override both dependency-based and manually created sessions, and prove the operational database is untouched.

Sources: [fixtures](E:/Furever/backend/tests/conftest.py:34), [HTTP client fixture](E:/Furever/backend/tests/conftest.py:58), [account HTTP tests](E:/Furever/backend/tests/test_pet_dog_accounts.py:14), [private veterinary HTTP tests](E:/Furever/backend/tests/test_part6_private_veterinary.py:69), [startup sweep](E:/Furever/backend/app/main.py:62).

### F07  -  P1: Git boundaries do not match the handoff's ignored-media claim

`git ls-files` returned **3 tracked private-pet PNGs**, **5 tracked registry PNGs**, and **493 tracked files under launcher/bin and launcher/obj**. A further private-pet PNG was already untracked. `.gitignore` has no entries for `private_pet_media/`, `registry_media/`, or launcher `bin/obj`. Probe paths under those locations were not ignored.

This contradicts the state assertion that private media and launcher binaries remain ignored. The audit did not inspect image contents, so it does not assert that the tracked images contain personal data; their provenance must be reviewed. Explicitly authorize any eventual untracking/history cleanup separately. Add reproducible fixture locations and private-runtime exclusions before publication.

Sources: [ignore policy](E:/Furever/.gitignore), [state ignored-boundary claim](E:/Furever/PROJECT_STATE.md:44), plus read-only Git inventory. Existing tracked files remain tracked even after a later ignore rule is added.

### F08  -  P1 for external deployment: known default signing secret and incomplete session lifecycle

All account token types use one configured HMAC secret, defaulting to a committed development value. There is no startup refusal when using that value outside development. Legacy dog tokens have no expiry. Owner and veterinarian tokens expire after seven days but have no server-side revocation, password-reset flow, refresh-session inventory, or logout endpoint. Future-issued signed tokens are accepted because verification checks only whether age exceeds the TTL; an isolated probe confirmed that behavior.

Separate owner/veterinarian payload prefixes are good scope separation, and random-salt PBKDF2 plus constant-time comparison are implemented. Those controls do not remedy a known signing key. Require a deployment secret, retire or expire legacy tokens, reject future issue times beyond a small clock allowance, and provide revocation/account-recovery policy. Browser logout only removes locally stored tokens.

Sources: [signing setting](E:/Furever/backend/app/config.py:66), [passwords and token implementations](E:/Furever/backend/app/dogs/security.py:34), [owner authentication](E:/Furever/backend/app/api/owners.py:79), [client token storage/logout](E:/Furever/frontend/src/components/MainNav.tsx:14), [documented identity limitations](E:/Furever/docs/IDENTITY_MIGRATION_CONTRACT.md).

### F09  -  P1: SQLite foreign-key declarations are not enabled at connection level

The engine only configures `check_same_thread=False`; it has no SQLite connection hook issuing `PRAGMA foreign_keys=ON`. The matching memory-engine configuration reported `0`, and an invalid-owner PrivateDog insert succeeded. Database declarations alone therefore do not provide the asserted reference enforcement.

There is also an identity mismatch waiting behind enforcement: match decisions/audits declare `reviewer_id` as a contributor foreign key, but the routes supply `reviewer.id` from a legacy Dog. Health review attribution similarly uses the legacy caller identity rather than a consistently resolved reviewer principal. Fix identity mapping and validate existing rows before enabling enforcement across the application.

Sources: [engine construction](E:/Furever/backend/app/db/base.py:25), [reviewer ID assignment](E:/Furever/backend/app/api/registry.py:1021), [contributor foreign key](E:/Furever/backend/app/registry/models.py:334), [health reviewer assignment](E:/Furever/backend/app/api/registry.py:729).

### F10  -  P2: lost-alert expiry fails after SQLite datetime round-trip

LostDogCase uses a timezone-naive SQLAlchemy DateTime column. Public alert/photo handlers compare the loaded expiry directly to aware `datetime.now(UTC)`; found-report matching does the same. An isolated SQLite round-trip and public alert call reproduced `TypeError: can't compare offset-naive and offset-aware datetimes` for an otherwise valid future expiry.

Naive input expiry is also accepted by schemas and can fail the initial comparison. Normalize request and persistence time conventions, require explicit timezone where needed, and test fresh-session reads, expiration, photos, and matching.

Sources: [case datetime column](E:/Furever/backend/app/accounts/models.py:128), [expiry request fields](E:/Furever/backend/app/accounts/schemas.py:91), [create validation](E:/Furever/backend/app/api/owners.py:749), [public reads](E:/Furever/backend/app/api/owners.py:798), [found matching](E:/Furever/backend/app/api/lost_found.py:52).

### F11  -  P2: archive and caregiver capabilities are inconsistent

`_owner_dog` accepts the primary owner or any membership row, ignores membership role, and does not exclude archived pets. Profile editing, photo writes, mood/care/reminder writes, timeline reads, and explicit private triage rely on that helper. Archive hides pets from default listings and blocks selected compatibility/vet flows, but is not a general write lock. Members can also edit fields such as sharing mode without a distinct capability check.

There are member add/list endpoints but no member-removal endpoint. A caregiver's access cannot be revoked through the supplied API. `sharing_mode` is descriptive: membership authorization does not depend on it. Define an explicit capability matrix and consistent archive semantics; add revocation and test every route family after revocation/archive.

Sources: [authorization helper](E:/Furever/backend/app/api/owners.py:177), [profile editing and archive](E:/Furever/backend/app/api/owners.py:315), [member operations](E:/Furever/backend/app/api/owners.py:362), [compatibility archive exclusion](E:/Furever/backend/app/api/dogs.py:43), [vet grant/archive checks](E:/Furever/backend/app/api/private_veterinarians.py:112).

### F12  -  P2: photo AI provenance and automatic analysis are client-controlled

Private upload saves a photo but does not submit the analysis pipeline server-side. Frontend code separately uploads to the anonymous analysis API, waits for completion, and PATCHes the supplied packet onto the photo. The backend accepts an arbitrary dictionary, analysis ID, and state without validating a server job, packet schema, image binding, or caller ownership of that analysis. A client can mark invented output as saved AI analysis; a browser interruption can leave the photo pending indefinitely.

Bind photo analysis to a server-created job and persist only validated results for that photo. Preserve the existing distinction between AI breed clues and owner-confirmed breed. Also synchronize breed confirmation to the legacy bridge where compatibility APIs still read profile values; current confirmation updates the PrivateDog only.

Sources: [photo save](E:/Furever/backend/app/api/owners.py:424), [packet persistence](E:/Furever/backend/app/api/owners.py:477), [loose update contract](E:/Furever/backend/app/accounts/schemas.py:129), [breed confirmation](E:/Furever/backend/app/api/owners.py:501), [frontend orchestration](E:/Furever/frontend/src/pages/MyDogsPage.tsx:48), [pet-page orchestration](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:178).

### F13  -  P2: private photo identity checks silently use an unversioned fallback

The private route calls `embedding(image)` on the full photo. That helper catches missing neural-model availability and returns a classical low-resolution pixel/edge vector. Thus the route's intended "abstained" exception path does not cover this fallback. It can label photos consistent/needs-confirmation without the production neural model, and references have no encoder-version column. Switching between fallback and neural vectors changes dimensions and similarity behavior. The public registry correctly uses `prepare_dog_image` and `production_embedding` instead.

The private upload handler also records `identity_confirmed` but does not require confirmation when the result says `needs_confirmation`; the pause is frontend behavior. Keep that distinction explicit because the check is advisory, not identity proof. Report model/fallback provenance and separate incompatible reference versions.

Sources: [private identity helper](E:/Furever/backend/app/api/owners.py:149), [upload handling](E:/Furever/backend/app/api/owners.py:424), [fallback and production embedding](E:/Furever/backend/app/registry/matching.py:195), [private photo schema](E:/Furever/backend/app/accounts/models.py:79).

### F14  -  P2: mixed assistant contexts can route private results into public history

CreateSessionRequest permits private pet, registry dog, lost-alert, and found-report identifiers simultaneously. Creation gathers private context first, then adds/overwrites community context without enforcing exclusivity. Persistence gives `registry_dog_id` precedence, so a mixed request can save a conversation using private context into RegistryAssistantCheck instead of private history. The schema accepted simultaneous private and registry IDs in an isolated probe.

This is a source-confirmed routing/disclosure risk; no actual private conversation was disclosed during the audit. Enforce exactly one explicit context domain and recheck its visibility on every operation. Lost-alert assistant lookup also ignores expiry. Finally, `_render_registry_context` renders only an `observations` list; the `lost_alert` and `found_report` dictionaries constructed by the API are not rendered into that explanation prompt, so context construction does not prove useful lost/found reasoning.

Sources: [request contract](E:/Furever/backend/app/api/triage.py:53), [context assembly](E:/Furever/backend/app/api/triage.py:277), [persistence precedence](E:/Furever/backend/app/api/triage.py:169), [context renderer](E:/Furever/backend/app/triage/assessment.py:409).

### F15  -  P2: legacy "verified" records can be misrepresented as veterinarian-authored

Legacy visit/medication request schemas default manual entries to `verified`, and updates accept that status. Extraction confirmation also marks visits and complete medication entries verified after owner review. The newer veterinary system appropriately leaves both owner summaries and self-registered veterinarian reports unverified, but legacy context and timeline infer author role "veterinarian" from the legacy verified flag.

An owner-confirmed transcription is not independent professional authorship or identity verification. Split transcription confirmation, author role, and clinical verification into separate provenance fields. Until then, avoid deriving veterinarian authorship from a legacy status. The medication API's `/current` applies active+verified but does not apply date bounds, whereas assistant context does, creating a second definition of current medication.

Sources: [legacy visit defaults](E:/Furever/backend/app/visits/schemas.py:29), [medication defaults](E:/Furever/backend/app/medications/schemas.py:42), [extraction save](E:/Furever/backend/app/extractions/save.py:213), [timeline author inference](E:/Furever/backend/app/api/owners.py:575), [assistant context inference](E:/Furever/backend/app/assessments/context.py:67), [current medication route](E:/Furever/backend/app/api/medications.py:215).

### F16  -  P2: lost/found implements a narrow advisory prototype, not a completed recovery workflow

Matching compares the SHA-256 of a rewritten found image with selected private photos. It supports exact canonical-image overlap, not a different-camera/different-photo dog similarity search. A match creates candidate and notification rows immediately, with score 1.0 for image equality; that score is not ownership confidence. Notifications remain queued and are listed in-app. No candidate-review transition, notification acknowledgement/delivery worker, contact relay conversation, finder management credential, or found-report close/delete endpoint exists in the reviewed route inventory.

Paused lost alerts remain publicly readable because public handlers only hide closed/recovered/expired cases. Repeated found reports are not deduplicated, and creating duplicate open lost cases is protected by a pre-query rather than a database uniqueness rule. Public free-text notes/locations/markings are returned verbatim; approximate-location intent and relay enums do not redact an address or phone number a user types there.

Keep the advisory/no-transfer boundary, but label these functional limits accurately and implement reviewed recovery/contact transitions before claiming the full planned journey. Sources: [found workflow](E:/Furever/backend/app/api/lost_found.py:31), [candidate/notification tables](E:/Furever/backend/app/registry/models.py:314), [lost management and publication](E:/Furever/backend/app/api/owners.py:749), [notification listing](E:/Furever/backend/app/api/owners.py:820).

### F17  -  P2: rate limiting, resource bounds, and privacy-sensitive logging are incomplete

Abuse intake has a process-local IP limiter. Account login/registration, public analysis, found reports, aliases, follows, and health-observation writes do not share equivalent intake controls. Several private/found photo routes read the whole file before checking size, unlike the bounded reads used by analysis and registry sightings. Scans allow 20 pages of up to 15 MiB each, keep all prepared bytes, and have no aggregate request budget. Photo stores decode full images and materialize pixel lists.

The global validation handler logs `exc.errors()` including input values; invalid account fields can therefore place password input in logs. Follower management secrets are embedded in request URLs, which default server access logging may retain. Logs also retain selected filenames/login IDs and extraction response snippets. Define secret redaction, retention, URL-token handling, aggregate limits, image-dimension limits, and bounded asynchronous work admission.

Sources: [abuse limiter](E:/Furever/backend/app/api/governance.py:20), [validation logging](E:/Furever/backend/app/main.py:123), [whole-file photo reads](E:/Furever/backend/app/api/owners.py:409), [found reads](E:/Furever/backend/app/api/lost_found.py:32), [scan preparation](E:/Furever/backend/app/api/scans.py:103), [photo cleaning](E:/Furever/backend/app/accounts/storage.py:29), [token URLs](E:/Furever/backend/app/api/registry.py:506).

### F18  -  P2: filesystem/database consistency and complete disaster recovery are unproven

Private and registry photo file replacement is atomic, but a later database failure can still leave a file orphan. Visit/scan files use direct writes; extraction copies files before committing database rows. SQL rollback cannot undo those writes. Missing scan pages are skipped during confirmation, allowing a medical record to be saved without every original page.

The generic backup covers only SQLite. The registry snapshot covers SQLite plus `references/`, not private-pet photos or durable veterinary documents/scans. Restore is not atomic across database and media and does not coordinate running services or SQLite sidecars. An empty registry snapshot may not have a `media` directory even though restore unconditionally copies it. Add a complete application snapshot manifest, staged verification, service coordination, and failure/recovery tests.

Sources: [private file replace](E:/Furever/backend/app/accounts/storage.py:65), [document writes](E:/Furever/backend/app/visits/storage.py:34), [scan writes](E:/Furever/backend/app/api/scans.py:199), [extraction document preservation](E:/Furever/backend/app/extractions/save.py:143), [database-only backup](E:/Furever/backend/scripts/database_snapshot.py:10), [registry restore](E:/Furever/backend/scripts/registry_snapshot.py:86).

### F19  -  P2: launcher health and service identity checks are too permissive

`IsHealthyAsync` and `WaitForAsync` accept every status below 500, including 401 and 404. Backend reuse does not inspect the Furever response identity, schema, or required database state; frontend reuse initially checks only port occupancy. `/health` always returns HTTP 200 and top-level status `ok`, even if its database subsection reports failure, and only tests `SELECT 1`, not migration freshness.

The launcher applies migrations before deciding whether to reuse an already-running backend. That can migrate a live process's database. On startup failure it logs/shows an error but keeps the tray context and any already-started children until the user stops it. It also launches `vite.cmd` directly with `UseShellExecute=false`; that Windows invocation needs a real launcher smoke test. No runtime failure for that invocation is claimed here.

Validate exact service identity/readiness, handle occupied wrong-service ports, coordinate migration-before-process startup, and clean up partial startup. Sources: [launcher startup](E:/Furever/launcher/Program.cs:50), [wait/health checks](E:/Furever/launcher/Program.cs:115), [health response](E:/Furever/backend/app/api/health.py:25).

### F20  -  P2: setup can continue after failed native commands; dependency reproduction is incomplete

`setup.ps1` sets `$ErrorActionPreference="Stop"`, but does not consistently check native exit codes for pip, Alembic, npm, venv creation, or the GPU baseline. That preference alone does not reliably fail Windows PowerShell on nonzero native exit. The script can print "Setup complete" despite an earlier failed command. It checks only whether torch imports before skipping installation; that does not verify CUDA or compatible torchvision.

Backend dependencies are lower bounds without a Python lock; torch/torchvision are deliberately installed separately and unpinned. The frontend has a tracked package-lock, but setup uses `npm install`, not `npm ci`. Documentation says Node 20+, while the checked lock entries for Vite 8.2.2 and its React plugin require `^20.19.0 || >=22.12.0`; early Node 20 releases do not satisfy that declaration. `pip check` passed locally but is not a clean-checkout proof.

Sources: [setup](E:/Furever/scripts/setup.ps1:23), [backend dependencies](E:/Furever/backend/pyproject.toml:1), [frontend scripts](E:/Furever/frontend/package.json), [locked engine requirements](E:/Furever/frontend/package-lock.json), [setup prerequisites](E:/Furever/SETUP.md).

### F21  -  P2: protected acceptance-test coverage is overstated

Only four test source files contain protected-marker references: LLM guard, triage safety, feature invariants, and ontology (some individual protected cases). The newer account isolation, photo provenance/identity, pet timeline, veterinary grants, and recent private context tests are not marked protected. Thus 126 protected passes do not prove the newly checked Part 10 security and workflow acceptance list.

The state already admits full-suite and browser-rehearsal limitations. Fix test isolation first, then add protected HTTP regressions for the findings here and run the complete gate on a functioning harness. Sources: [Part 10 checked acceptance](E:/Furever/PROJECT_PLAN.md:207), [protected configuration](E:/Furever/backend/pyproject.toml:94), [new account tests](E:/Furever/backend/tests/test_pet_dog_accounts.py), [new veterinary tests](E:/Furever/backend/tests/test_part6_private_veterinary.py), [state limitations](E:/Furever/PROJECT_STATE.md:36).

### F22  -  P2: ephemeral file TTL does not expire in-memory jobs or conversations

The upload sweeper deletes directories only. AnalysisService retains job packets/current-run entries until explicit deletion; ProgressChannel retains queues until discard; TriageService retains conversations indefinitely and has no sweeper or delete endpoint. Expiring files does not make the packet unavailable, despite result-route wording. Restart loses all active in-memory state. Multiple API workers would each hold different jobs/conversations, and the single progress queue is consumed by subscribers rather than broadcasting independent copies.

Add bounded object lifetimes, coordinated cancellation/eviction, accurate retention copy, and explicit single-process deployment constraints or shared job storage. Sources: [file sweeper](E:/Furever/backend/app/storage/session_store.py:153), [analysis job maps](E:/Furever/backend/app/services/analysis_service.py:94), [conversation registry](E:/Furever/backend/app/services/triage_service.py:49), [progress channel](E:/Furever/backend/app/pipeline/progress.py:30).

### F23  -  P2: first verified contributor naming is only authenticated first-writer naming

The naming route resolves an authenticated legacy dog into a Contributor with role `contributor`, then locks a previously unnamed RegistryDog. There is no independent verified-contributor state or qualifying sighting check before the audit claims `first_verified_contributor=True`. Concurrent naming requests also rely on a read/check/update sequence, not a conditional claim transaction. Anonymous alias writes have no attribution or rate limit; nullable neighborhood in the composite unique constraint weakens duplicate prevention for the default null value on SQLite.

Define contributor verification separately from login, record truthful claim provenance, and make first-claim concurrency deterministic. Sources: [contributor mapping](E:/Furever/backend/app/api/registry.py:92), [name claim](E:/Furever/backend/app/api/registry.py:547), [aliases](E:/Furever/backend/app/api/registry.py:586), [alias constraint](E:/Furever/backend/app/registry/models.py:82).

### F24  -  P3: schema freshness, operational checks, and documentation need reconciliation

Clean migration/ORM comparison reported uniqueness-index drift for owner login, legacy private bridge ID, follower token hash, and found-report public code. Existing unique constraints remain relevant, but repeated autogeneration will propose unnecessary changes until definitions agree. Two migration filenames begin `a1b2c3d4e5f6`, but their actual revision variables differ; this is a confusing filename, not a duplicate-revision failure.

`check.ps1` runs backend tests, calibration, protected tests, Ruff, mypy, schema freshness, frontend typecheck and build, but omits frontend lint. `rehearse.ps1` checks clean upgrade plus frontend build, not downgrade, populated migration, backup/restore, launcher startup, or end-to-end use. No tracked CI/container deployment configuration was found in the queried standard locations. README still says private routes are retired/redirected, while current owner routes are active; SETUP/TEST_REPORT include older hackathon counts and claims. The state includes newer evidence but its top timestamp/head references require careful reading alongside the appended updates.

Sources: [migration environment](E:/Furever/backend/alembic/env.py:43), [repository gate](E:/Furever/scripts/check.ps1), [rehearsal](E:/Furever/scripts/rehearse.ps1), [README](E:/Furever/README.md:17), [historical test report](E:/Furever/TEST_REPORT.md:1).

## 3. Accounts and entity inventory

### Identity systems

| Principal/context | Credential and lookup | Ownership and important limitations |
|---|---|---|
| Legacy Dog | `/dogs/register`, `/dogs/login`; HMAC token carrying dog UUID | One dog per login; indefinite token; retained compatibility API |
| OwnerAccount | `/owners/register`, `/owners/login`; seven-day `owner:` token | One owner to many PrivateDogs; account lookup after token verification |
| Caregiver | An OwnerAccount plus PrivateDogMember | Same owner token; membership grants pet access; free-text role currently does not restrict capabilities |
| VeterinarianAccount | `/private-veterinarians/register`, `/login`; seven-day `veterinarian:` token | Links to shared Veterinarian profile; explicit per-pet grant required; registration is not professional verification |
| Contributor | Registry Contributor record; derived from legacy authenticated dog in selected routes | Not an independent hardened reviewer-account system; see F01/F23 |
| Registry follower | Random 32-byte URL-safe token, stored as SHA-256 hash | Passwordless per-subscription management, notification preference, last use, revocation; no pet ownership |
| Anonymous user | No private credential | Public registry/report/match, found reports, public alerts, analysis, anonymous/shared triage, clinic search |

Sources: [legacy resolver](E:/Furever/backend/app/api/dogs.py:43), [owners](E:/Furever/backend/app/api/owners.py:79), [veterinarian resolver](E:/Furever/backend/app/api/private_veterinarians.py:61), [followers](E:/Furever/backend/app/api/registry.py:460).

### Persistent domain entities

| Area | Entities/tables | Relationships, provenance, constraints |
|---|---|---|
| Accounts/pets | OwnerAccount, PrivateDog, PrivateDogMember | Owner FK; unique nullable legacy-dog bridge; unique pet/member pair; private sharing metadata; soft archive |
| Pet portfolio | PrivateDogPhoto, PrivateDogCareEvent, PrivateDogReminder, PrivateDogMoodEntry | Pet FKs; photo storage/hash/primary/AI/confirmed-breed/identity fields; explicit categorical mood time; reminder completion |
| Private assistant | PrivateAssistantCheck | Pet/session linkage, urgency/red flags/symptoms/explanations/next steps/monitoring/free-text notes; AI/unconfirmed provenance |
| Private veterinary | VeterinarianAccount, PrivateDogVeterinarianAccess, PrivateDogVeterinaryRecord | Unique veterinarian account/profile; unique pet/vet grant; record type separates owner summary from veterinarian report |
| Legacy care | Dog, VeterinaryVisit, VisitDocument, VisitAuditEntry, Medication, Assessment, MoodEntry | Care records still use `dogs.id`; documents partition by dog/visit; visit snapshots; one legacy mood per dog/date |
| OCR/import | DocumentScan, ScanPage, Extraction | Dog FKs; ordered pages with original file/hash/text/confidence; unique scan extraction; draft/confirmed data and resulting visit |
| Community identity | Contributor, RegistryDog, RegistryDogLegacyLink, DogAlias, Sighting, DogPhoto, CareEvent | Separate registry identity; public code; merge redirect; first naming fields; explicit bridge; approximate sightings; descriptor-versioned photos |
| Community health/assistant | RegistryHealthObservation, RegistryHealthObservationReview, RegistryAssistantCheck | Photo/sighting evidence linkage; source/verification/issue/escalation states; review history; separate shared AI checks |
| Governance/identity review | RegistryAbuseReport, RegistryAuditEvent, MatchDecision, MatchAuditEvent | Moderation queue; governance hash chain; decisions, conflicts, reassignment and reversible merges |
| Lost/found | LostDogCase, LostDogCaseAudit, FoundDogReport, FoundDogPhoto, LostFoundMatchCandidate, LostFoundNotification | Lost case tied to private pet; selected photo publication; found evidence independent; review/notification fields, with incomplete lifecycle |
| Clinic lookup caches | GeocodeCacheEntry, ClinicSearchCacheEntry | Cached text queries/rounded clinic search results with TTL |

Entity sources: [account models](E:/Furever/backend/app/accounts/models.py), [registry models](E:/Furever/backend/app/registry/models.py), [veterinary models](E:/Furever/backend/app/veterinarians/models.py), [visits](E:/Furever/backend/app/visits/models.py), [scans](E:/Furever/backend/app/scans/models.py), [extractions](E:/Furever/backend/app/extractions/models.py), [assessments](E:/Furever/backend/app/assessments/models.py), [moods](E:/Furever/backend/app/moods/models.py), [clinic cache models](E:/Furever/backend/app/vet/models.py).

## 4. Route and permission map

The frontend adds `/api` and Vite strips it before forwarding. Paths below are backend paths. The server includes all listed routers, including legacy compatibility APIs. Sources: [router registration](E:/Furever/backend/app/main.py:174), [Vite proxy](E:/Furever/frontend/vite.config.ts).

| Route family and operations | Actual authorization | Data/behavior |
|---|---|---|
| `GET /`, `/health`, `/version`, `/metrics`, `/pipeline/stages`, `/integration/contract` | Public | Service info/diagnostics/contract; health is informational, not readiness |
| `POST /analysis`; `GET /analysis/{id}`, `/overlay`, `/progress`; `POST /subject`; `DELETE /analysis/{id}` | Public; analysis UUID is effectively the capability | Shared transient image jobs; no owner/photo binding |
| `POST /dogs/register`, `/dogs/login` | Public | Legacy credentials/tokens |
| `GET/PATCH /dogs/me` | Legacy Dog, or owner token plus `X-Private-Dog-ID` resolved through membership/bridge | Compatibility profile; owner-selected pet must be active |
| `POST /owners/register`, `/owners/login`; `GET /owners/me` | Public registration/login; owner token for `me` | Multi-pet account |
| `GET/POST /owners/private-dogs`; `PATCH/DELETE /{pet}` | Owner token; membership allowed for update; primary owner required to archive | Default list excludes archive; patch helper does not |
| `POST/GET /owners/private-dogs/{pet}/members` | Primary owner | Add/list caregivers; no revoke route |
| Pet `POST /photos/check`, `/photos`, `/{photo}/primary`; `PATCH /{photo}/analysis`, `/breed`; `GET /{photo}` | Owner or member of selected pet | Photo storage and client-submitted AI provenance |
| Pet `GET /passport`, `/timeline`, `/moods`; `POST /moods`, `/care-events`, `/reminders`; `PATCH /reminders/{id}` | Owner or member | Private portfolio and care history; some lists unbounded |
| Pet `POST/GET /lost-cases`; `PATCH /owners/lost-cases/{case}`; `GET /notifications` | Primary owner for create/update/notifications; owner/member may list pet cases | Owner control is separate from registry identity |
| `GET /owners/lost-dogs/{code}` and `/photos/{id}` | Public | Selected public fields/photos; paused still visible; expiry bug |
| `POST /found-reports`; `GET /{code}`, `/{code}/photo` | Public | Found submission and advisory state; no finder management token |
| `POST /private-veterinarians/register`, `/login` | Public | Unverified professional identity |
| `GET /private-veterinarians/me/pets`; pet `POST /reports`, `GET /records`, `/assistant-history` | Veterinarian token plus current grant; active pet required | No automatic access to all pet profile/photo/document APIs |
| Pet `POST/GET /veterinarians`, `DELETE /veterinarians/{grant}` | Primary owner | Grant/list/revoke; revoked vet requests fail on fresh lookup |
| Pet `GET/POST /veterinary-records` | Owner/member read; primary owner write | Original text, treatment, follow-up, provenance |
| `GET /assessments`, `/{id}` | `get_current_dog` and same-dog record check | Legacy AI history |
| `POST/GET /visits`, `GET/PATCH /{id}`, document upload/download, outcome create/list/update/delete | `get_current_dog` and same-dog visit check | Durable records; owner-reviewed legacy verification semantics |
| `POST/GET /medications`, `/current`, `GET/PATCH /{id}` | `get_current_dog`; association ownership checks | No drug deletion route; active/verified listing differs from assistant date filtering |
| `GET /moods`, `PUT /moods/today` | `get_current_dog` | Legacy daily categorical mood |
| `POST/GET /scans`, `GET /{id}`, page download | `get_current_dog`; scan/page ownership checks | Durable original pages and local OCR |
| `POST /scans/{id}/extract`; `GET/PATCH /extractions/{id}`; `POST /confirm`; `DELETE /{id}` | `get_current_dog`; same-dog scan/extraction | Review, confirm/save, cancel draft |
| Veterinarian directory create/list/match/detail/update | `get_current_dog` | Shared directory; updates not restricted to a trusted editor |
| Veterinarian review create/update/delete | `get_current_dog`; own-review check for mutation; visit validation when attached | Cross-owner review summary omits dog/visit identifiers |
| `POST /vet/geocode`, `/vet/clinics` | Public | External provider, rounded coordinates, caches and outbound rate limits |
| Registry search/profile/care summary/escalation/photo/candidates | Public | Public passport and advisory review information |
| Registry sighting creation and photo match | Public | Confirmation preview, validation, dog crop/production descriptor, approximate location |
| Registry follow create; token-link GET/PATCH/DELETE | Public creation; bearer capability link for management | Multiple passwordless subscriptions, hashed token, revocation |
| Registry name claim | `get_current_dog` | Authenticated first claim; independent verification absent |
| Registry alias add; correction request | Alias public; correction optional legacy auth | Queue exists; no correction-resolution API in inventory |
| Registry health-observation single/batch create | Public | Schema/evidence links validated; no authenticated producer binding |
| Registry health observation review | `get_current_dog`; route restricts submitted role to contributor | Rejects asserted professional/admin roles in this specific handler |
| Registry photo decision/merge/split | `get_current_dog`; submitted role forwarded | F01 authorization defect |
| `POST /governance/reports`, `GET /reports/{id}` | Public; POST process-local IP limiter | Queue/minimal status; administrative moderation is a helper, not a supplied HTTP control panel |
| `POST /triage/sessions`; GET session; screen/describe/answer | Optional authentication on creation; private contexts checked each later call | Public/anonymous UUID sessions; no explicit delete; multiple context identifiers currently allowed |

Primary route sources: [owners](E:/Furever/backend/app/api/owners.py), [private veterinary](E:/Furever/backend/app/api/private_veterinarians.py), [registry](E:/Furever/backend/app/api/registry.py), [legacy resolver](E:/Furever/backend/app/api/dogs.py), [visits](E:/Furever/backend/app/api/visits.py), [medications](E:/Furever/backend/app/api/medications.py), [scans](E:/Furever/backend/app/api/scans.py), [extractions](E:/Furever/backend/app/api/extractions.py), [veterinarian directory](E:/Furever/backend/app/api/veterinarians.py), [triage](E:/Furever/backend/app/api/triage.py).

## 5. Persistence and migration architecture

SQLAlchemy sessions are request-scoped through `get_db` for most APIs, while registry endpoints explicitly create/close `SessionLocal`. `autoflush=False` and `expire_on_commit=False` are configured. There is no global transaction middleware; handlers commit individually, and session close rolls back unfinished work. The manual-session split matters to both testing and future tenancy controls. Sources: [engine/session factory](E:/Furever/backend/app/db/base.py:25), [request session](E:/Furever/backend/app/db/session.py:13).

Alembic loads every model family, obtains the URL from Settings, and uses SQLite batch alteration. The graph contains merged registry/mood and governance/descriptor branches. Major later steps are:

1. `a7b8c9d0e1f2`: owners, private dogs, members/photos, one-owner/one-private-dog backfill per existing legacy Dog, copying hashes/salts rather than plaintext.
2. `b1c2d3e4f5a6`: followers and naming governance.
3. `c1d2e3f4a5b6`: private events/reminders/sharing.
4. `e7f8a9b0c1d2` and `f8a9b0c1d2e3`: lost cases and found/candidate/notification tables.
5. `b7c8d9e0f1a2`: private assistant checks (the filename's older prefix differs).
6. `c8d9e0f1a2b3`: private photo analysis provenance.
7. `d9e0f1a2b3c4`: private pet mood observations.
8. `e0f1a2b3c4d5`: veterinarian accounts, pet access grants, private reports/summaries.
9. `f0a1b2c3d4e5`: private photo identity comparison fields; present locally but untracked at audit time.

Sources: [migration directory](E:/Furever/backend/alembic/versions), [owner/backfill migration](E:/Furever/backend/alembic/versions/a7b8c9d0e1f2_add_owner_accounts_and_private_dogs.py), [veterinary migration](E:/Furever/backend/alembic/versions/e0f1a2b3c4d5_add_private_veterinary_access_and_records.py), [latest local migration](E:/Furever/backend/alembic/versions/f0a1b2c3d4e5_add_private_photo_identity_checks.py).

The legacy-to-private migration is not complete in the structural sense: visits, medication, scans, extractions, legacy assessments and daily moods still point to Dog, and new pet creation generates a compatibility Dog. This is an explicit bridge design, not necessarily a defect by itself, but duplicate profile fields can diverge. Future changes must account for both writers, not simply assume every care table has `private_dog_id`.

Uniqueness protects account logins, public codes, membership/grant pairs, extraction-per-scan, and legacy daily moods. Several other invariants remain application-only: one primary photo, one open lost case, first-name claim, and canonical media duplicate policies. Concurrency tests are needed. Audit chains are application-maintained hash records, not tamper-proof external logs; simultaneous writers and database-administrator modification are outside their guarantees.

PostgreSQL portability is an intention, not verified by this audit. No PostgreSQL driver is declared in project dependencies, and only SQLite execution was tested. A connection-string change alone should not be advertised as a demonstrated migration path.

## 6. Workflow assessment

### Pet portfolio and care

Owners register/login, create multiple profiles, and access a selected pet through the owner token and route pet ID. The backend includes breed, birthday, sex, weight, allergies and medical conditions. Photos are metadata-cleaned, stored privately, and can be marked primary; owner confirmation is distinct from AI suggestion. Private timeline aggregates photos, AI observations, mood entries, care events, reminders, assistant checks, private veterinary records, and bridged legacy care. Mood is a fixed categorical vocabulary, never an inferred clinical score. Sources: [profile/portfolio handlers](E:/Furever/backend/app/api/owners.py:248), [timeline aggregation](E:/Furever/backend/app/api/owners.py:552), [mood vocabulary](E:/Furever/backend/app/moods/models.py:24).

Timeline and mood APIs cap returned page size, but offsets are unbounded and merging queries fetch `offset + limit + 1` per source. Passport loads all photos/events/reminders. Care-event ordering prioritizes non-null event dates before created-at fallback, while the final merge uses fallback time, which can undermine globally correct ordering for larger histories. There is no demonstrated high-volume pagination or stable cursor behavior under concurrent inserts.

### Veterinary collaboration

Veterinarian registration creates an unverified shared profile and a separate password account. Primary owner grants a specific account access to a specific active pet; read/report/history routes recheck that grant. Owners can revoke it. Caregivers read private veterinary records but cannot grant/revoke or add owner-only visit summaries. Reports preserve original text, treatment and follow-up, distinguish author role, and remain unverified. Veterinarians receive saved assistant summaries without private free-text notes through the dedicated history route. These are meaningful controls, while legacy shared-directory verification remains a separate weakness. Source: [private veterinary API](E:/Furever/backend/app/api/private_veterinarians.py).

### Documents, OCR, extraction, and confirmation

1. A dog-authorized caller uploads up to 20 page images. The API checks per-file size, nonemptiness, magic prefix and existing per-dog hash duplicates.
2. RapidOCR runs locally in a threadpool. It tries original and enhanced images, keeps text/confidence, and records complete/partial/unreadable scan state. Original pages remain in durable document storage.
3. Extraction concatenates OCR text and sends text plus profile reference to the local Ollama model through the text/image guard. Output is schema-validated; uncertain or absent fields stay empty. A deterministic label/medication normalization pass supplements extraction.
4. Owners can replace the structured draft. Patient name/breed mismatch is surfaced; confirmation refuses unresolved mismatches.
5. Confirmation creates a legacy visit, copies preserved pages into visit documents, creates medication records, and links the extraction to the resulting visit. Reconfirmation normally returns the existing result. Medication activation requires name, dose amount and frequency; incomplete entries remain unconfirmed.

Sources: [scan API](E:/Furever/backend/app/api/scans.py:103), [OCR](E:/Furever/backend/app/scans/ocr.py:51), [extraction API](E:/Furever/backend/app/api/extractions.py:74), [extractor](E:/Furever/backend/app/extractions/extractor.py:159), [confirmed save](E:/Furever/backend/app/extractions/save.py:213).

Additional gaps: same-batch duplicate pages are not checked against each other before persistence; header-only "image" data can pass sniffing and fail during decoding; only missing-OCR dependency failures are explicitly converted to unreadable results, while other engine/decode errors can become 500s. OCR confidence is exposed but there is no confidence-based clinical verification gate. Confirmed extraction data remains PATCHable, while subsequent confirmation returns the old visit rather than resynchronizing edits; deleting an extraction also removes its link/draft while leaving saved care records. These state transitions need an explicit immutable-confirmed or audited-correction policy. Raw documents preserve original metadata by design, unlike cleaned pet/registry photos. No malware/file-type policy is applied to generic visit-document uploads beyond size/nonempty checks; files are returned as downloads with caller-supplied content type.

### Community registry and lost/found

Public sighting intake includes a preview/confirm step, image validation, dog detection/crop, a production neural descriptor, canonical-image duplicate checks, approximate coordinates with consent, pending provenance, and no automatic identity merge. Matching provides conservative candidate states. Explicit human confirmation can reassign a photo and its sighting; conflicting confirmations are held. Registry merge/split is reversible and audited, subject to F01. The `visible`/permission helpers exist, but they do not form a universal route-level authorization layer. Sources: [intake](E:/Furever/backend/app/api/registry.py:759), [repository decisions](E:/Furever/backend/app/registry/repository.py:120), [governance helpers](E:/Furever/backend/app/registry/governance.py:34).

Public followers are independent subscriptions with hashed secrets and revocation. No outgoing delivery implementation was identified for the notification preference. Governance abuse intake stores reports and safe status responses; the administrator moderation helper is not a complete operational reviewer workflow. Health observation creation is anonymous and accepts client-supplied observation/model-version data after schema/evidence-link validation; it is not a trusted model-output ingestion channel.

Lost cases deliberately publish selected private photos and public fields without creating a RegistryDog. Found reports do not establish ownership. The practical matching/contact/recovery limitations are detailed in F10/F16. Do not equate "possible match," queued notification, or a canonical image hash with recovery or verified ownership.

### Assistant and health safety

The current HealthScreeningStage remains abstaining unless explicitly constructed with an approved checkpoint flag; the production pipeline uses its default. This honors AGENTS' requirement not to infer observation labels from disease datasets. No health performance metric was fabricated or evaluated in this audit. Source: [health screening stage](E:/Furever/backend/app/pipeline/stages/health_screening.py:32).

Private context includes selected-pet profile, confirmed-breed provenance, care, moods, current date-filtered medication names, recent veterinary records and prior AI checks. Veterinary context uses 90-day recent and 730-day historical boundaries, omits older records, and labels future dates unverified. The deterministic emergency screen precedes question selection and urgency cannot be downgraded by generated reasoning. Outbound LLM payloads reject raw bytes, multimodal keys, image data URIs, long base64, image paths and known vision-model names. The protected tests passed for the selected invariants. Sources: [context assembly](E:/Furever/backend/app/assessments/context.py:159), [recency](E:/Furever/backend/app/assessments/context.py:302), [question constraints](E:/Furever/backend/app/triage/question_selector.py:31), [payload guard](E:/Furever/backend/app/llm/guard.py:111).

This is a useful boundary, but it is pattern-based and not proof against every possible URL or instruction-injection shape. Legacy context fields and medication lists are less consistently bounded than newer private-record fields. Owner-authored text can still contain contact details, and structured data selection is not general text redaction. Mixed-domain routing must be fixed before treating the assistant's privacy boundary as complete.

## 7. Storage and privacy map

| Storage | Purpose and lifetime | Controls and remaining gaps |
|---|---|---|
| Root `ivp.db` by default | Durable account/domain/cache metadata | SQLAlchemy/Alembic; no application encryption; FK enablement and backup defaults need correction |
| `uploads/{analysis UUID}` | Normalized working image, analysis image, overlay; nominal 3600-second TTL | UUID paths; startup and five-minute background sweeps; overlay no-store; memory objects have separate unresolved lifetime |
| `registry_media/references/{UUID}.png` | Durable public registry and found evidence | Metadata-free rewrite, validated UUID key, atomic replace; cleanup/snapshot reference sets omit found table |
| `private_pet_media/private/{UUID}.png` | Durable private pet photos | Membership-checked route, metadata rewrite, safe key, atomic replace; no complete backup/erase/reconciliation workflow; no explicit no-store on private FileResponse |
| `documents/{dog}/{visit}/...` and scan storage | Durable original clinical files | Authorized download and generated storage names; raw metadata retained; direct writes; incomplete recovery coverage |
| Python process memory | Jobs, packets, queues, conversations and private context snapshots | No durable queue/shared state; object eviction/retention incomplete |
| Browser localStorage | Owner, vet and legacy tokens; follower secrets | Convenient reload persistence; readable by same-origin scripts; local logout does not revoke copied tokens |
| Local launcher/application logs | Startup/service output, validation errors and selected operational identifiers | No demonstrated rotation/redaction policy; URL capability secrets and invalid password inputs need protection |

No end-to-end account export/erasure API exists. Pet DELETE is soft archive, not deletion. Retention/export helpers in governance are utilities, not evidence of a scheduled retention job or a user-accessible deletion/export workflow. CORS defaults allow localhost frontend origins with credentials; no deployment hardening switch, reverse-proxy trust policy, universal private cache policy, or TLS termination configuration was demonstrated.

Sources: [storage settings](E:/Furever/backend/app/config.py:35), [session store](E:/Furever/backend/app/storage/session_store.py), [private media store](E:/Furever/backend/app/accounts/storage.py), [registry store](E:/Furever/backend/app/registry/storage.py), [document storage](E:/Furever/backend/app/visits/storage.py), [CORS](E:/Furever/backend/app/main.py:94), [retention/export utilities](E:/Furever/backend/app/registry/governance.py:124).

## 8. Setup, launcher, and operations

The supported path is Windows 11, Python 3.12, Node satisfying the actual locked engine constraints, optional Ollama models, and hardware capable of the CV pipeline. Setup exports the Windows certificate trust stores into a local PEM bundle and configures pip/npm certificate settings; this changes machine/user package-manager configuration. It does not disable TLS verification. Runtime libraries and model/data binaries remain machine-local inputs; cloning source alone is insufficient. Sources: [setup](E:/Furever/scripts/setup.ps1), [certificate setup](E:/Furever/scripts/setup_certs.ps1), [dataset handoff](E:/Furever/docs/SHARED_DATASETS.md).

`dev.ps1` checks the venv, applies migrations with an explicit native exit check, optionally starts Ollama, and opens backend/frontend processes. It uses development reload/Vite, does not provide the launcher's service-health coordination, and is a local development entry point. `build-launcher.ps1` publishes a self-contained .NET 8 Windows launcher into `dist/Furever`; the executable still discovers a nearby repository and depends on its Python venv, frontend node_modules, source, local files and model setup. "Self-contained" describes the .NET runtime packaging, not a standalone application installer. Sources: [dev runner](E:/Furever/scripts/dev.ps1), [build script](E:/Furever/scripts/build-launcher.ps1), [root discovery](E:/Furever/launcher/Program.cs:162), [launcher project](E:/Furever/launcher/FureverLauncher.csproj).

The launcher provides tray open/stop, child logs, browser opening, migration execution and reverse-order child-tree termination. It reuses existing services but only terminates processes it started. It has no established single-instance lock or process ownership handshake. Sequential stdout/stderr draining during migrations and fixed short readiness timeouts deserve failure-path testing. Launcher logs use `%LOCALAPPDATA%/Furever`; no log rotation is implemented in the source.

`/health` reports database, compute, Ollama server/model metadata and schema version. It checks the default 7B model setting, whereas setup recommends pulling the separate 3B triage model; it does not establish readiness of OCR, breed checkpoint, all model weights or the latest schema. `/metrics` is a process-local count/error/rolling p95 sample, useful for local diagnosis but not a production telemetry stack. Sources: [health](E:/Furever/backend/app/api/health.py), [LLM defaults](E:/Furever/backend/app/config.py), [metrics](E:/Furever/backend/app/observability.py).

Vet lookup uses OpenStreetMap Nominatim/Overpass, provider-side rate intervals, retries, rounded coordinates and TTL caches. POST avoids local coordinate query strings, and attribution is returned. Text geocode queries are stored and sent to the configured external provider, so this feature has an outbound-data boundary despite the local-first CV/LLM architecture. The contact email defaults to a development placeholder. Sources: [vet API](E:/Furever/backend/app/api/vet.py), [provider](E:/Furever/backend/app/vet/osm_provider.py), [cache](E:/Furever/backend/app/vet/cache.py).

## 9. Test coverage and missing proof

### Existing useful coverage

| Area | Source evidence | What remains unproven |
|---|---|---|
| Password/token and owner structure | `test_dogs.py`, `test_owner_private_dog_foundation.py`, `test_pet_dog_accounts.py` | Revocation, future timestamps, legacy expiry, all caregiver capabilities and archive routes |
| Private photos | `test_private_photo_provenance.py`, `test_private_photo_identity.py` | Trusted server analysis binding, fallback/version changes, HTTP access and failed-write recovery |
| Timeline/mood | `test_private_pet_timeline.py` | Stable mixed-source pagination, timezone/ordering edges, large histories |
| Veterinary grants | `test_part6_private_veterinary.py`, `test_part7_assistant_context.py` | Full isolated HTTP execution; legacy directory verification escalation |
| Registry identity | `test_registry_models.py`, matching/candidate visibility tests | Role spoofing across actual HTTP dependency chain, concurrent naming/merge decisions |
| Media/recovery | `test_registry_media.py`, `test_registry_snapshot.py` | Found/private/document coverage, empty snapshots, mid-restore failure, live-service coordination |
| OCR/import | `test_scans.py`, `test_extractions.py`, `test_extraction_save.py` | Full representative OCR/LLM fixtures on this machine; corrupt decoder/engine errors; concurrent confirm; post-confirm edits |
| Governance | `test_part13_governance.py` | Connected trusted-role workflow, scheduled retention and moderation execution |
| Safety | LLM guard, triage safety, feature invariants, ontology | Passing rules do not establish all API permission and privacy acceptance criteria |

The shared ORM test fixture creates tables from metadata, so it cannot detect Alembic/ORM drift. Repository unit tests that reject a literal disallowed role do not test whether an HTTP caller can assert an allowed role. Existing snapshot tests use a minimal registry-photo table and therefore cannot catch omitted found/private media owners. The new private identity test uses stub vectors, which is appropriate for branch behavior but not evidence of measured dog reidentification accuracy.

### Highest-value follow-up tests

1. Fail ordinary users asserting administrator/veterinarian roles on registry identity changes; authenticate role through server data.
2. Reject ordinary pet users editing shared veterinarian verification or another professional's identity.
3. Ensure legacy-public migration cannot include private pet bridges or expose their medical rows.
4. Prove all HTTP tests use isolated databases and temporary media/upload roots; repeat the suite twice without fixed-login conflicts.
5. Round-trip lost-alert aware/naive expiry through SQLite, including active/paused/closed/recovered visibility, photo reads, found matching and assistant context.
6. Test caregiver revoke, archive write lock, sharing-mode semantics and every pet-scoped permission.
7. Reject forged/mismatched analysis packet submissions; persist failed/interrupted analysis states reliably.
8. Preserve found evidence through orphan repair and validate all private/document media in backup/restore.
9. Exercise corrupt images, huge dimensions, aggregate scan limits, same-batch duplicates, OCR engine failure, concurrent confirmation and immutable/audited confirmed edits.
10. Enforce SQLite foreign keys after resolving reviewer identities; rehearse populated legacy backfill and constraints.
11. Reject mixed triage domains, expired alert context, and future-issued tokens; verify no private result lands in public history.
12. Start the actual launcher with wrong-service ports, 404/401 health responses, missing venv/node/model, failed migration, partial service startup, double launch and stop.

No browser, launcher startup, real OCR/model inference, public-network provider test, vulnerability-database scan, PostgreSQL rehearsal, or complete backend HTTP pass is claimed for this audit. The historical `TEST_REPORT.md` is explicitly from an older environment and cannot substitute for those results.

## 10. Recommended action order

1. Secure trusted-role resolution and shared veterinarian verification; quarantine the legacy-public migration path.
2. Protect operational data: fix HTTP test isolation, database path selection, found-photo cleanup, complete backups, and Git media boundaries.
3. Normalize datetime handling, enforce database references safely, and reconcile reviewer/account identities.
4. Implement member revocation and consistent archive/capability rules; enforce one assistant context and server-bound photo provenance.
5. Complete lost/found review/contact/recovery states and truthful notifications; distinguish exact-image overlap from visual dog matching.
6. Make setup fail reliably, lock dependencies, tighten launcher readiness and validate actual Windows startup/shutdown behavior.
7. Run isolated full/backend and frontend gates, populated migration and complete restore rehearsals, then reconcile acceptance checkboxes and the current handoff.

The current health predictor should remain abstaining throughout. None of these findings requires inventing health labels, training on disease categories, changing protected safety expectations, or publishing private data.

## 11. Deliverable boundary

This report records observed source behavior, isolated verification and remaining uncertainty. It does not modify project completion state, implementation, dependency setup, database contents, media, migrations or existing tests. Existing uncommitted changes and the untracked migration/test/photo were present before the report was written. Any remediation, untracking, restore, commit or push requires a separate authorized task.


# Exact frontend route map

All routes below are read from the active App.tsx declaration, including redirects.
- `path="/" element={<Navigate to="/registry" replace}`
- `path="/login" element={<SignInPage}`
- `path="/contributor-login" element={<LoginPage}`
- `path="/owner-login" element={<OwnerLoginPage}`
- `path="/veterinarian-portal" element={<PrivateVeterinarianPage}`
- `path="/my-dogs" element={<MyDogsPage}`
- `path="/my-dogs/:dogId" element={<PrivateDogPage}`
- `path="/my-dogs/:dogId/timeline" element={<PrivateDogTimelinePage}`
- `path="/report" element={<SightingCapturePage}`
- `path="/found-report" element={<FoundReportPage}`
- `path="/find-dog" element={<Navigate to="/registry" replace}`
- `path="/registry" element={<RegistryPage}`
- `path="/registry/dogs/:dogId" element={<RegistryProfilePage}`
- `path="/registry/follows/:trackingToken" element={<RegistryFollowPage}`
- `path="/registry/dogs/:dogId/chat" element={<TriagePage}`
- `path="/profile" element={<Navigate to="/registry" replace}`
- `path="/result/*" element={<Navigate to="/registry" replace}`
- `path="/assist/*" element={<Navigate to="/registry" replace}`
- `path="/triage" element={<TriagePage}`
- `path="/history/*" element={<Navigate to="/registry" replace}`
- `path="/scans/*" element={<Navigate to="/registry" replace}`
- `path="/veterinarians/*" element={<Navigate to="/registry" replace}`
- `path="/medication/*" element={<Navigate to="/registry" replace}`
- `path="*" element={<Navigate to="/registry" replace}`


# Complete API endpoint and request inventory

Inventory includes retained backend APIs even when the current navigation no longer exposes their old screens. Prefixes are read from each router. Dependencies and request annotations show the implemented contract; they do not replace a live authorization test.

## Application root and generated documentation

- GET / - application name/version and documentation/health paths, defined in backend/app/main.py.
- GET /openapi.json - FastAPI generated OpenAPI service contract.
- GET /docs - generated interactive Swagger documentation.
- GET /redoc - generated ReDoc API documentation.
- GET /docs/oauth2-redirect - framework helper for the interactive documentation.

These generated documentation surfaces describe API calls; they are not custom React screens.

## analysis router

### POST /analysis

Source: `backend/app/api/analysis.py:46`; handler `create_analysis`.

Contract: `file: UploadFile=File(...)`.

Accept a photo and start the pipeline.

Returns 202 with an ``analysis_id``. The client then subscribes to
``/analysis/{id}/progress`` and fetches the result from ``/analysis/{id}``.

### GET /analysis/{analysis_id}

Source: `backend/app/api/analysis.py:83`; handler `get_analysis`.

Contract: `analysis_id: UUID`.

Current state and, once finished, the Evidence Packet.

### GET /analysis/{analysis_id}/overlay

Source: `backend/app/api/analysis.py:98`; handler `get_overlay`.

Contract: `analysis_id: UUID`.

The analysed photo with the dog's outline and box drawn on it.

Showing the user what was actually looked at is the cheapest trust feature in the
project: a mask that grabbed the sofa instead of the dog is obvious in a glance and
invisible in a confidence score.

It is served from the session directory, so it disappears with the rest of the
session - on delete, or when the TTL sweeper runs.

### POST /analysis/{analysis_id}/subject

Source: `backend/app/api/analysis.py:120`; handler `choose_subject`.

Contract: `analysis_id: UUID, subject_index: int=Body(..., embed=True, ge=0)`.

Re-run the analysis about a different dog in the same photo.

The index refers to ``detection.dog_boxes``, which is ranked and stable for a given
photo. Progress is republished on the same SSE stream, so the client re-subscribes
exactly as it does for a fresh upload.

### DELETE /analysis/{analysis_id}

Source: `backend/app/api/analysis.py:142`; handler `delete_analysis`.

Contract: `analysis_id: UUID`.

Delete the photo and result immediately.

Backs the user-facing 'delete my data' control. The TTL sweeper would remove it
anyway, but waiting is not an acceptable answer to someone who asked now.

### GET /analysis/{analysis_id}/progress

Source: `backend/app/api/analysis.py:152`; handler `stream_progress`.

Contract: `analysis_id: UUID`.

Stream stage transitions as server-sent events.

Ends with a ``complete`` event carrying the final state, so the client does not have to
guess when to fetch the result.

## assessments router

### GET /assessments

Source: `backend/app/api/assessments.py:60`; handler `list_assessments`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /assessments/{assessment_id}

Source: `backend/app/api/assessments.py:72`; handler `get_assessment`.

Contract: `assessment_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## dogs router

### POST /dogs/register

Source: `backend/app/api/dogs.py:144`; handler `register`.

Contract: `body: DogCreate, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /dogs/login

Source: `backend/app/api/dogs.py:179`; handler `login`.

Contract: `body: DogLogin, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /dogs/me

Source: `backend/app/api/dogs.py:196`; handler `me`.

Contract: `dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /dogs/me

Source: `backend/app/api/dogs.py:201`; handler `update_me`.

Contract: `body: DogProfileUpdate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## extractions router

### POST /scans/{scan_id}/extract

Source: `backend/app/api/extractions.py:75`; handler `create_extraction`.

Contract: `scan_id: uuid.UUID, response: Response, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /extractions/{extraction_id}

Source: `backend/app/api/extractions.py:129`; handler `get_extraction`.

Contract: `extraction_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /extractions/{extraction_id}

Source: `backend/app/api/extractions.py:139`; handler `update_extraction`.

Contract: `extraction_id: uuid.UUID, body: ExtractionData, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Replace the extraction's structured data with the owner's corrected version.

The whole ``ExtractionData`` is provided (not a partial patch) so the review screen's
edits are a single, validated replacement. The document-to-dog mismatch is recomputed
from the corrected data in the response.

### POST /extractions/{extraction_id}/confirm

Source: `backend/app/api/extractions.py:161`; handler `confirm_extraction`.

Contract: `extraction_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

The owner has reviewed and approved the structured data (Rule 6).

Confirming now *saves* the reviewed record (Task 3.4): it writes the veterinary visit
into History, preserves the original document pages, and creates medication records -
all in one transaction, so a failure leaves nothing half-written. A document that still
refers to a different dog is refused until the owner resolves the mismatch (Rule 8).

### DELETE /extractions/{extraction_id}

Source: `backend/app/api/extractions.py:197`; handler `cancel_extraction`.

Contract: `extraction_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Cancel the import - discard the extraction draft (the scan and its pages remain).

## governance router

### POST /governance/reports

Source: `backend/app/api/governance.py:33`; handler `report_abuse`.

Contract: `payload: AbuseReportCreate, request: Request, db: Session=Depends(get_db)`.

Queue a privacy, spam, fraud, or safety report without exposing reviewer controls.

### GET /governance/reports/{report_id}

Source: `backend/app/api/governance.py:58`; handler `report_status`.

Contract: `report_id: UUID, db: Session=Depends(get_db)`.

Return a minimal status without exposing reporter contact data or moderation notes.

## health router

### GET /health

Source: `backend/app/api/health.py:26`; handler `health`.

Contract: ``.

Report the status of every external dependency.

Always returns 200. A dependency being down is information, not a server error -
the frontend renders it rather than treating it as a failed request.

### GET /version

Source: `backend/app/api/health.py:66`; handler `version`.

Contract: ``.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /metrics

Source: `backend/app/api/health.py:75`; handler `metrics`.

Contract: ``.

Return bounded in-process metrics for local performance and failure checks.

## integration router

### GET /integration/contract

Source: `backend/app/api/integration.py:24`; handler `integration_contract`.

Contract: ``.

Return the supported capture-to-care flow and its honest failure behavior.

## lost_found router

### POST /found-reports

Source: `backend/app/api/lost_found.py:32`; handler `create_found_report`.

Contract: `file: UploadFile=File(...), observed_at: datetime | None=Form(default=None), location_label: str | None=Form(default=None), notes: str | None=Form(default=None), contact_preference: str=Form(default='platform_relay'), db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /found-reports/{public_code}

Source: `backend/app/api/lost_found.py:75`; handler `get_found_report`.

Contract: `public_code: str, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /found-reports/{public_code}/photo

Source: `backend/app/api/lost_found.py:85`; handler `get_found_report_photo`.

Contract: `public_code: str, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## medications router

### POST /medications

Source: `backend/app/api/medications.py:161`; handler `create_medication`.

Contract: `body: MedicationCreate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /medications

Source: `backend/app/api/medications.py:204`; handler `list_medications`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /medications/current

Source: `backend/app/api/medications.py:216`; handler `current_medications`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Confirmed active medications only - the AI Assist context surface (requirement 9).

### GET /medications/{medication_id}

Source: `backend/app/api/medications.py:233`; handler `get_medication`.

Contract: `medication_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /medications/{medication_id}

Source: `backend/app/api/medications.py:243`; handler `update_medication`.

Contract: `medication_id: uuid.UUID, body: MedicationUpdate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## moods router

### GET /moods

Source: `backend/app/api/moods.py:48`; handler `list_moods`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PUT /moods/today

Source: `backend/app/api/moods.py:60`; handler `upsert_today`.

Contract: `body: MoodUpsert, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## owners router

### POST /owners/register

Source: `backend/app/api/owners.py:201`; handler `register_owner`.

Contract: `body: OwnerRegister, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/login

Source: `backend/app/api/owners.py:225`; handler `login_owner`.

Contract: `body: OwnerLogin, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/me

Source: `backend/app/api/owners.py:244`; handler `owner_me`.

Contract: `owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs

Source: `backend/app/api/owners.py:249`; handler `list_private_dogs`.

Contract: `include_archived: bool=False, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs

Source: `backend/app/api/owners.py:271`; handler `create_private_dog`.

Contract: `body: PrivateDogCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /owners/private-dogs/{private_dog_id}

Source: `backend/app/api/owners.py:316`; handler `update_private_dog`.

Contract: `private_dog_id: uuid.UUID, body: PrivateDogUpdate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### DELETE /owners/private-dogs/{private_dog_id}

Source: `backend/app/api/owners.py:343`; handler `archive_private_dog`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/members

Source: `backend/app/api/owners.py:363`; handler `add_private_dog_member`.

Contract: `private_dog_id: uuid.UUID, body: PrivateDogMemberCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/members

Source: `backend/app/api/owners.py:393`; handler `list_private_dog_members`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/photos/check

Source: `backend/app/api/owners.py:410`; handler `check_private_dog_photo_identity`.

Contract: `private_dog_id: uuid.UUID, file: UploadFile=File(...), db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/photos

Source: `backend/app/api/owners.py:425`; handler `upload_private_dog_photo`.

Contract: `private_dog_id: uuid.UUID, file: UploadFile=File(...), identity_confirmed: bool=Form(default=False), db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/photos/{photo_id}/primary

Source: `backend/app/api/owners.py:460`; handler `set_primary_private_dog_photo`.

Contract: `private_dog_id: uuid.UUID, photo_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /owners/private-dogs/{private_dog_id}/photos/{photo_id}/analysis

Source: `backend/app/api/owners.py:478`; handler `save_private_dog_photo_analysis`.

Contract: `private_dog_id: uuid.UUID, photo_id: uuid.UUID, body: PrivatePhotoAnalysisUpdate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /owners/private-dogs/{private_dog_id}/photos/{photo_id}/breed

Source: `backend/app/api/owners.py:502`; handler `confirm_private_dog_photo_breed`.

Contract: `private_dog_id: uuid.UUID, photo_id: uuid.UUID, body: PrivatePhotoBreedUpdate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/photos/{photo_id}

Source: `backend/app/api/owners.py:524`; handler `get_private_dog_photo`.

Contract: `private_dog_id: uuid.UUID, photo_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/passport

Source: `backend/app/api/owners.py:606`; handler `private_dog_passport`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/timeline

Source: `backend/app/api/owners.py:629`; handler `private_dog_timeline`.

Contract: `private_dog_id: uuid.UUID, offset: int=Query(default=0, ge=0), limit: int=Query(default=50, ge=1, le=100), db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/moods

Source: `backend/app/api/owners.py:642`; handler `list_private_dog_moods`.

Contract: `private_dog_id: uuid.UUID, offset: int=Query(default=0, ge=0), limit: int=Query(default=100, ge=1, le=100), db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/moods

Source: `backend/app/api/owners.py:670`; handler `add_private_dog_mood`.

Contract: `private_dog_id: uuid.UUID, body: PrivateDogMoodCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/care-events

Source: `backend/app/api/owners.py:686`; handler `add_private_care_event`.

Contract: `private_dog_id: uuid.UUID, body: PrivateCareEventCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/reminders

Source: `backend/app/api/owners.py:696`; handler `add_private_reminder`.

Contract: `private_dog_id: uuid.UUID, body: PrivateReminderCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /owners/private-dogs/{private_dog_id}/reminders/{reminder_id}

Source: `backend/app/api/owners.py:706`; handler `update_private_reminder`.

Contract: `private_dog_id: uuid.UUID, reminder_id: uuid.UUID, body: PrivateReminderUpdate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/lost-cases

Source: `backend/app/api/owners.py:750`; handler `create_lost_case`.

Contract: `private_dog_id: uuid.UUID, body: LostDogCaseCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/lost-cases

Source: `backend/app/api/owners.py:771`; handler `list_lost_cases`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /owners/lost-cases/{case_id}

Source: `backend/app/api/owners.py:778`; handler `update_lost_case`.

Contract: `case_id: uuid.UUID, body: LostDogCaseUpdate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/lost-dogs/{public_code}

Source: `backend/app/api/owners.py:799`; handler `public_lost_case`.

Contract: `public_code: str, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/lost-dogs/{public_code}/photos/{photo_id}

Source: `backend/app/api/owners.py:807`; handler `public_lost_case_photo`.

Contract: `public_code: str, photo_id: uuid.UUID, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/lost-cases/{case_id}/notifications

Source: `backend/app/api/owners.py:821`; handler `list_lost_case_notifications`.

Contract: `case_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## private_veterinarians router

### POST /private-veterinarians/register

Source: `backend/app/api/private_veterinarians.py:72`; handler `register_veterinarian`.

Contract: `body: VeterinarianRegister, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /private-veterinarians/login

Source: `backend/app/api/private_veterinarians.py:93`; handler `login_veterinarian`.

Contract: `body: VeterinarianLogin, db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /private-veterinarians/me/pets

Source: `backend/app/api/private_veterinarians.py:102`; handler `list_granted_pets`.

Contract: `db: Session=Depends(get_db), vet: VeterinarianAccount=Depends(_current_veterinarian)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /private-veterinarians/me/pets/{private_dog_id}/reports

Source: `backend/app/api/private_veterinarians.py:123`; handler `add_veterinarian_report`.

Contract: `private_dog_id: uuid.UUID, body: VeterinarianReportCreate, db: Session=Depends(get_db), vet: VeterinarianAccount=Depends(_current_veterinarian)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /private-veterinarians/me/pets/{private_dog_id}/records

Source: `backend/app/api/private_veterinarians.py:144`; handler `veterinarian_pet_records`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), vet: VeterinarianAccount=Depends(_current_veterinarian)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /private-veterinarians/me/pets/{private_dog_id}/assistant-history

Source: `backend/app/api/private_veterinarians.py:158`; handler `veterinarian_pet_assistant_history`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), vet: VeterinarianAccount=Depends(_current_veterinarian)`.

Return completed AI checks only for pets currently shared with this account.

### POST /owners/private-dogs/{private_dog_id}/veterinarians

Source: `backend/app/api/private_veterinarians.py:185`; handler `grant_veterinarian`.

Contract: `private_dog_id: uuid.UUID, body: VeterinarianGrantCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/veterinarians

Source: `backend/app/api/private_veterinarians.py:205`; handler `list_veterinarian_grants`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### DELETE /owners/private-dogs/{private_dog_id}/veterinarians/{grant_id}

Source: `backend/app/api/private_veterinarians.py:220`; handler `revoke_veterinarian`.

Contract: `private_dog_id: uuid.UUID, grant_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /owners/private-dogs/{private_dog_id}/veterinary-records

Source: `backend/app/api/private_veterinarians.py:232`; handler `owner_veterinary_records`.

Contract: `private_dog_id: uuid.UUID, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /owners/private-dogs/{private_dog_id}/veterinary-records

Source: `backend/app/api/private_veterinarians.py:246`; handler `owner_visit_completed`.

Contract: `private_dog_id: uuid.UUID, body: OwnerVisitSummaryCreate, db: Session=Depends(get_db), owner: OwnerAccount=Depends(get_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## progress router

### GET /pipeline/stages

Source: `backend/app/api/progress.py:18`; handler `pipeline_stages`.

Contract: ``.

The stages this build will run, in order, with UI labels.

## registry router

### GET /registry/dogs

Source: `backend/app/api/registry.py:321`; handler `search_registry_dogs`.

Contract: `query: str='', limit: int=20`.

Search public registry codes, names, and aliases without exposing private accounts.

### GET /registry/dogs/{dog_id}

Source: `backend/app/api/registry.py:349`; handler `registry_profile`.

Contract: `dog_id: UUID`.

Return the care-passport view with provenance separated by record type.

### POST /registry/dogs/{dog_id}/follow

Source: `backend/app/api/registry.py:461`; handler `follow_registry_dog`.

Contract: `dog_id: UUID, payload: RegistryFollowCreate`.

Create a passwordless, revocable tracking link for a shared street dog.

### GET /registry/follows/{tracking_token}

Source: `backend/app/api/registry.py:507`; handler `get_follow_subscription`.

Contract: `tracking_token: str`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /registry/follows/{tracking_token}

Source: `backend/app/api/registry.py:524`; handler `update_follow_subscription`.

Contract: `tracking_token: str, payload: RegistryFollowUpdate`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### DELETE /registry/follows/{tracking_token}

Source: `backend/app/api/registry.py:536`; handler `revoke_follow_subscription`.

Contract: `tracking_token: str`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /registry/dogs/{dog_id}/name

Source: `backend/app/api/registry.py:548`; handler `claim_registry_dog_name`.

Contract: `dog_id: UUID, payload: RegistryNameProposalCreate, reviewer: Dog=Depends(get_current_dog)`.

Let the first authenticated contributor claim a canonical shared-dog name.

### POST /registry/dogs/{dog_id}/aliases

Source: `backend/app/api/registry.py:587`; handler `add_registry_dog_alias`.

Contract: `dog_id: UUID, payload: RegistryNameProposalCreate`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /registry/dogs/{dog_id}/name-corrections

Source: `backend/app/api/registry.py:606`; handler `request_registry_name_correction`.

Contract: `dog_id: UUID, payload: RegistryNameCorrectionCreate, reviewer: Dog | None=Depends(get_optional_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /registry/dogs/{dog_id}/care-summary

Source: `backend/app/api/registry.py:634`; handler `registry_care_summary`.

Contract: `dog_id: UUID`.

Return a shareable escalation summary without source media or precise GPS.

### GET /registry/health-observations/{observation_id}/escalation

Source: `backend/app/api/registry.py:657`; handler `health_observation_escalation`.

Contract: `observation_id: UUID`.

Return the deterministic human-action policy for one visible observation.

### POST /registry/dogs/{dog_id}/health-observations

Source: `backend/app/api/registry.py:679`; handler `create_health_observation`.

Contract: `dog_id: UUID, payload: RegistryHealthObservationCreate=Body(...)`.

Attach one validated Part 9 observation to its source photo and sighting.

### POST /registry/dogs/{dog_id}/health-observations/batch

Source: `backend/app/api/registry.py:704`; handler `create_health_observation_batch`.

Contract: `dog_id: UUID, payload: RegistryHealthObservationBatchCreate=Body(...)`.

Persist one validated Part 9 screening result against one photo and sighting.

### POST /registry/health-observations/{observation_id}/review

Source: `backend/app/api/registry.py:730`; handler `review_health_observation_endpoint`.

Contract: `observation_id: UUID, payload: HealthObservationReviewCreate=Body(...), reviewer: Dog=Depends(get_current_dog)`.

Confirm, dispute, or escalate an observation as an authenticated contributor.

### POST /registry/sightings

Source: `backend/app/api/registry.py:760`; handler `create_sighting`.

Contract: `file: UploadFile=File(...), workflow: str=Form('new'), public_code: str | None=Form(None), location_label: str | None=Form(None), latitude: float | None=Form(None), longitude: float | None=Form(None), location_consent: bool=Form(False), observed_at: datetime | None=Form(None), notes: str | None=Form(None), confirm: bool=Form(False)`.

Create a pending community sighting without requiring an account.

GPS is accepted only with explicit consent and is rounded to approximately a
neighbourhood before persistence. The original upload is never stored.

### POST /registry/match

Source: `backend/app/api/registry.py:909`; handler `match_registry_photo`.

Contract: `file: UploadFile=File(...), top_k: int=Form(5)`.

Return dog-aware ranked candidates, or explicitly say new/uncertain.

### GET /registry/photos/{photo_id}

Source: `backend/app/api/registry.py:945`; handler `registry_photo`.

Contract: `photo_id: UUID`.

Serve the privacy-clean registry reference image for a public passport.

### GET /registry/photos/{photo_id}/candidates

Source: `backend/app/api/registry.py:968`; handler `compare_match_candidates`.

Contract: `photo_id: UUID, top_k: int=5`.

Return side-by-side comparison data for a human reviewer.

### POST /registry/photos/{photo_id}/decision

Source: `backend/app/api/registry.py:1022`; handler `decide_match`.

Contract: `photo_id: UUID, payload: MatchDecisionCreate=Body(...), reviewer: Dog=Depends(get_current_dog)`.

Record an explicit human decision; conflicting confirmations are held for review.

### POST /registry/dogs/merge

Source: `backend/app/api/registry.py:1051`; handler `merge_dogs`.

Contract: `payload: MergeCreate=Body(...), reviewer: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /registry/dogs/split

Source: `backend/app/api/registry.py:1069`; handler `split_dog`.

Contract: `payload: SplitCreate=Body(...), reviewer: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## scans router

### POST /scans

Source: `backend/app/api/scans.py:104`; handler `create_scan`.

Contract: `files: list[UploadFile]=File(...), db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /scans

Source: `backend/app/api/scans.py:234`; handler `list_scans`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /scans/{scan_id}

Source: `backend/app/api/scans.py:246`; handler `get_scan`.

Contract: `scan_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /scans/{scan_id}/pages/{page_id}

Source: `backend/app/api/scans.py:259`; handler `download_page`.

Contract: `scan_id: uuid.UUID, page_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## triage router

### POST /triage/sessions

Source: `backend/app/api/triage.py:277`; handler `create_session`.

Contract: `body: CreateSessionRequest, service: TriageService=Depends(get_triage_service), db: Session=Depends(get_db), dog: Dog | None=Depends(get_optional_current_dog), owner=Depends(get_optional_current_owner)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /triage/sessions/{session_id}

Source: `backend/app/api/triage.py:391`; handler `get_session`.

Contract: `session_id: UUID, service: TriageService=Depends(get_triage_service), owner=Depends(get_optional_current_owner), dog: Dog | None=Depends(get_optional_current_dog), db: Session=Depends(get_db)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /triage/sessions/{session_id}/screen

Source: `backend/app/api/triage.py:404`; handler `submit_screen`.

Contract: `session_id: UUID, body: EmergencyScreenRequest, service: TriageService=Depends(get_triage_service), db: Session=Depends(get_db), owner=Depends(get_optional_current_owner), dog: Dog | None=Depends(get_optional_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /triage/sessions/{session_id}/describe

Source: `backend/app/api/triage.py:427`; handler `submit_open_text`.

Contract: `session_id: UUID, body: OpenTextRequest, service: TriageService=Depends(get_triage_service), db: Session=Depends(get_db), owner=Depends(get_optional_current_owner), dog: Dog | None=Depends(get_optional_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /triage/sessions/{session_id}/answer

Source: `backend/app/api/triage.py:454`; handler `submit_answer`.

Contract: `session_id: UUID, body: AnswerRequest, service: TriageService=Depends(get_triage_service), db: Session=Depends(get_db), owner=Depends(get_optional_current_owner), dog: Dog | None=Depends(get_optional_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## vet router

### POST /vet/geocode

Source: `backend/app/api/vet.py:61`; handler `geocode`.

Contract: `body: GeocodeRequest, db: Session=Depends(get_db), provider: LocationProvider=Depends(get_location_provider)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /vet/clinics

Source: `backend/app/api/vet.py:84`; handler `find_clinics`.

Contract: `body: ClinicSearchRequest, db: Session=Depends(get_db), provider: LocationProvider=Depends(get_location_provider)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## veterinarians router

### POST /veterinarians

Source: `backend/app/api/veterinarians.py:191`; handler `create_veterinarian`.

Contract: `body: VeterinarianCreate, db: Session=Depends(get_db), _dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /veterinarians

Source: `backend/app/api/veterinarians.py:217`; handler `list_veterinarians`.

Contract: `q: str | None=Query(default=None, max_length=200), db: Session=Depends(get_db), _dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /veterinarians/match

Source: `backend/app/api/veterinarians.py:234`; handler `match`.

Contract: `registration_id: str | None=Query(default=None, max_length=120), name: str | None=Query(default=None, max_length=200), clinic_name: str | None=Query(default=None, max_length=200), db: Session=Depends(get_db), _dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /veterinarians/{vet_id}

Source: `backend/app/api/veterinarians.py:248`; handler `get_veterinarian`.

Contract: `vet_id: uuid.UUID, db: Session=Depends(get_db), _dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /veterinarians/{vet_id}

Source: `backend/app/api/veterinarians.py:260`; handler `update_veterinarian`.

Contract: `vet_id: uuid.UUID, body: VeterinarianUpdate, db: Session=Depends(get_db), _dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /veterinarians/{vet_id}/reviews

Source: `backend/app/api/veterinarians.py:286`; handler `create_review`.

Contract: `vet_id: uuid.UUID, body: VetReviewCreate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /veterinarians/{vet_id}/reviews/{review_id}

Source: `backend/app/api/veterinarians.py:330`; handler `update_review`.

Contract: `vet_id: uuid.UUID, review_id: uuid.UUID, body: VetReviewUpdate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### DELETE /veterinarians/{vet_id}/reviews/{review_id}

Source: `backend/app/api/veterinarians.py:361`; handler `delete_review`.

Contract: `vet_id: uuid.UUID, review_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

## visits router

### POST /visits

Source: `backend/app/api/visits.py:140`; handler `create_visit`.

Contract: `body: VisitCreate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /visits

Source: `backend/app/api/visits.py:169`; handler `list_visits`.

Contract: `db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /visits/{visit_id}

Source: `backend/app/api/visits.py:181`; handler `get_visit`.

Contract: `visit_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /visits/{visit_id}

Source: `backend/app/api/visits.py:207`; handler `update_visit`.

Contract: `visit_id: uuid.UUID, body: VisitUpdate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /visits/{visit_id}/documents

Source: `backend/app/api/visits.py:240`; handler `upload_document`.

Contract: `visit_id: uuid.UUID, file: UploadFile=File(...), db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /visits/{visit_id}/documents/{document_id}

Source: `backend/app/api/visits.py:316`; handler `download_document`.

Contract: `visit_id: uuid.UUID, document_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### POST /visits/{visit_id}/outcomes

Source: `backend/app/api/visits.py:358`; handler `create_outcome`.

Contract: `visit_id: uuid.UUID, body: TreatmentOutcomeCreate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### GET /visits/{visit_id}/outcomes

Source: `backend/app/api/visits.py:381`; handler `list_outcomes`.

Contract: `visit_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### PATCH /visits/{visit_id}/outcomes/{outcome_id}

Source: `backend/app/api/visits.py:396`; handler `update_outcome`.

Contract: `visit_id: uuid.UUID, outcome_id: uuid.UUID, body: TreatmentOutcomeUpdate, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.

### DELETE /visits/{visit_id}/outcomes/{outcome_id}

Source: `backend/app/api/visits.py:425`; handler `delete_outcome`.

Contract: `visit_id: uuid.UUID, outcome_id: uuid.UUID, db: Session=Depends(get_db), dog: Dog=Depends(get_current_dog)`.

Behavior is implemented in the handler; see the domain workflow chapter and the named source.


# Complete database and validation field dictionary

Every annotated class field in ORM models and schema modules is listed. ORM declarations include defaults, keys and relationships. Pydantic fields show validation arguments. API-specific inline checks are discussed in the domain audit.

## backend/app/accounts/models.py

### OwnerAccount



- Mapping: `__tablename__ = 'owner_accounts'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `login_id`: `Mapped[str]`; declaration `mapped_column(String, unique=True, nullable=False, index=True)`
- `password_hash`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `password_salt`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `display_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDog



- Mapping: `__tablename__ = 'private_dogs'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `owner_account_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('owner_accounts.id'), nullable=False, index=True)`
- `legacy_dog_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('dogs.id'), nullable=True, unique=True, index=True)`
- `name`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `breed`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `date_of_birth`: `Mapped[date | None]`; declaration `mapped_column(Date, nullable=True)`
- `sex`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `weight_kg`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `allergies`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `medical_conditions`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `sharing_mode`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='private')`
- `archived_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogMember



- Mapping: `__tablename__ = 'private_dog_members'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `owner_account_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('owner_accounts.id'), nullable=False, index=True)`
- `role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='caregiver')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- Mapping: `__table_args__ = (UniqueConstraint('private_dog_id', 'owner_account_id'),)`

### PrivateDogPhoto



- Mapping: `__tablename__ = 'private_dog_photos'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `storage_key`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, unique=True)`
- `sha256`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `is_primary`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False, default=False)`
- `analysis_state`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='pending')`
- `analysis_id`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `analysis_payload`: `Mapped[dict | None]`; declaration `mapped_column(JSON, nullable=True)`
- `ai_breed`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `ai_decision`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `owner_confirmed_breed`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `owner_confirmed_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `identity_embedding_json`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `identity_state`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='no_reference')`
- `identity_score`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `identity_reference_photo_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('private_dog_photos.id'), nullable=True)`
- `identity_checked_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `identity_user_confirmed`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False, default=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogCareEvent



- Mapping: `__tablename__ = 'private_dog_care_events'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `event_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `summary`: `Mapped[str]`; declaration `mapped_column(Text, nullable=False)`
- `event_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='owner_entered')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='owner_entered')`
- `visibility`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='private')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogReminder



- Mapping: `__tablename__ = 'private_dog_reminders'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `title`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `due_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `completed_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### LostDogCase



- Mapping: `__tablename__ = 'lost_dog_cases'`
- Mapping: `__table_args__ = (UniqueConstraint('public_code'),)`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `public_code`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='active', index=True)`
- `public_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `public_markings`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `general_area`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `contact_method`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='platform_relay')`
- `selected_photo_ids`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False, default=list)`
- `expires_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### LostDogCaseAudit



- Mapping: `__tablename__ = 'lost_dog_case_audit'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `case_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('lost_dog_cases.id'), nullable=False, index=True)`
- `action`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `recorded_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/accounts/schemas.py

### OwnerRegister



- `login_id`: `str`; declaration `Field(min_length=3, max_length=64)`
- `password`: `str`; declaration `Field(min_length=8, max_length=128)`
- `display_name`: `str | None`; declaration `Field(default=None, max_length=120)`

### OwnerLogin



- `login_id`: `str`
- `password`: `str`

### PrivateDogCreate



- `name`: `str`; declaration `Field(min_length=1, max_length=120)`
- `breed`: `str | None`; declaration `Field(default=None, max_length=120)`
- `date_of_birth`: `date | None`; declaration `None`
- `sex`: `str | None`; declaration `Field(default=None, max_length=32)`
- `weight_kg`: `float | None`; declaration `Field(default=None, ge=0)`
- `allergies`: `str | None`; declaration `None`
- `medical_conditions`: `str | None`; declaration `None`

### PrivateDogUpdate



- `name`: `str | None`; declaration `Field(default=None, min_length=1, max_length=120)`
- `breed`: `str | None`; declaration `Field(default=None, max_length=120)`
- `date_of_birth`: `date | None`; declaration `None`
- `sex`: `str | None`; declaration `Field(default=None, max_length=32)`
- `weight_kg`: `float | None`; declaration `Field(default=None, ge=0)`
- `allergies`: `str | None`; declaration `None`
- `medical_conditions`: `str | None`; declaration `None`
- `sharing_mode`: `str | None`; declaration `Field(default=None, pattern='^(private|shared_with_members)$')`

### OwnerProfile



- `id`: `UUID`
- `login_id`: `str`
- `display_name`: `str | None`

### PrivateDogProfile



- `id`: `UUID`
- `name`: `str`
- `breed`: `str | None`
- `date_of_birth`: `date | None`
- `sex`: `str | None`
- `weight_kg`: `float | None`
- `allergies`: `str | None`
- `medical_conditions`: `str | None`
- `archived_at`: `datetime | None`
- `sharing_mode`: `str`

### PrivateCareEventCreate



- `event_type`: `str`; declaration `Field(min_length=1, max_length=64)`
- `summary`: `str`; declaration `Field(min_length=1, max_length=2000)`
- `event_at`: `datetime | None`; declaration `None`

### PrivateReminderCreate



- `title`: `str`; declaration `Field(min_length=1, max_length=200)`
- `due_at`: `datetime`

### PrivateReminderUpdate



- `completed`: `bool`

### LostDogCaseCreate



- `public_name`: `str | None`; declaration `Field(default=None, max_length=120)`
- `public_markings`: `str`; declaration `Field(min_length=1, max_length=2000)`
- `general_area`: `str`; declaration `Field(min_length=1, max_length=160)`
- `contact_method`: `str`; declaration `Field(default='platform_relay', pattern='^(platform_relay|rescue_partner|none)$')`
- `photo_ids`: `list[UUID]`; declaration `Field(default_factory=list, max_length=5)`
- `expires_at`: `datetime | None`; declaration `None`

### LostDogCaseUpdate



- `status`: `str | None`; declaration `Field(default=None, pattern='^(active|paused|closed|recovered)$')`
- `public_name`: `str | None`; declaration `Field(default=None, max_length=120)`
- `public_markings`: `str | None`; declaration `Field(default=None, min_length=1, max_length=2000)`
- `general_area`: `str | None`; declaration `Field(default=None, min_length=1, max_length=160)`
- `contact_method`: `str | None`; declaration `Field(default=None, pattern='^(platform_relay|rescue_partner|none)$')`
- `photo_ids`: `list[UUID] | None`; declaration `Field(default=None, max_length=5)`
- `expires_at`: `datetime | None`; declaration `None`

### PrivateDogMemberCreate



- `login_id`: `str`; declaration `Field(min_length=3, max_length=64)`
- `role`: `str`; declaration `Field(default='caregiver', min_length=1, max_length=32)`

### PrivateDogMemberProfile



- `login_id`: `str`
- `role`: `str`

### PrivatePhotoAnalysisUpdate



- `analysis_id`: `str`; declaration `Field(min_length=1, max_length=120)`
- `state`: `str`; declaration `Field(pattern='^(running|complete|rejected|failed)$')`
- `packet`: `dict | None`; declaration `None`

### PrivatePhotoBreedUpdate



- `breed`: `str | None`; declaration `Field(default=None, max_length=120)`

## backend/app/assessments/models.py

### Assessment



- Mapping: `__tablename__ = 'assessments'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `urgency`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `triggered_red_flags`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `present_symptoms`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `possible_explanations`: `Mapped[list[dict]]`; declaration `mapped_column(JSON, nullable=False)`
- `recommended_next_steps`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `what_to_monitor`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `breed_context`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `onset`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `duration`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `severity_trend`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `free_text_notes`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default=SOURCE_AI_ASSESSMENT)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default=VERIFICATION_UNCONFIRMED)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateAssistantCheck

Safe, profile-bound history for owner profiles without a legacy bridge.

- Mapping: `__tablename__ = 'private_assistant_checks'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `session_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, nullable=False, unique=True)`
- `urgency`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `triggered_red_flags`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `present_symptoms`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `possible_explanations`: `Mapped[list[dict]]`; declaration `mapped_column(JSON, nullable=False)`
- `recommended_next_steps`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `what_to_monitor`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `onset`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `duration`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `severity_trend`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `free_text_notes`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default=SOURCE_AI_ASSESSMENT)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default=VERIFICATION_UNCONFIRMED)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/assessments/schemas.py

### AssessmentResponse



- `id`: `UUID`
- `dog_id`: `UUID`
- `urgency`: `str`
- `triggered_red_flags`: `list[str]`
- `present_symptoms`: `list[str]`
- `possible_explanations`: `list[dict]`
- `recommended_next_steps`: `list[str]`
- `what_to_monitor`: `list[str]`
- `breed_context`: `list[str]`
- `onset`: `str | None`
- `duration`: `str | None`
- `severity_trend`: `str | None`
- `free_text_notes`: `list[str]`
- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`

## backend/app/dogs/models.py

### Dog



- Mapping: `__tablename__ = 'dogs'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `login_id`: `Mapped[str]`; declaration `mapped_column(String, unique=True, nullable=False)`
- `password_hash`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `password_salt`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `name`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `breed`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `date_of_birth`: `Mapped[date | None]`; declaration `mapped_column(Date, nullable=True)`
- `sex`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `weight_kg`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `allergies`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `medical_conditions`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/dogs/schemas.py

### DogCreate

Registration: a new dog plus its login credentials and profile.

- `login_id`: `str`; declaration `Field(min_length=3, max_length=64)`
- `password`: `str`; declaration `Field(min_length=8, max_length=128)`
- `name`: `str`; declaration `Field(min_length=1, max_length=120)`
- `breed`: `str | None`; declaration `Field(default=None, max_length=120)`
- `date_of_birth`: `date | None`; declaration `None`
- `sex`: `str | None`; declaration `Field(default=None, max_length=32)`
- `weight_kg`: `float | None`; declaration `Field(default=None, ge=0)`
- `allergies`: `str | None`; declaration `None`
- `medical_conditions`: `str | None`; declaration `None`

### DogLogin



- `login_id`: `str`
- `password`: `str`

### DogProfileUpdate

Partial profile update. Only provided fields are changed (``exclude_unset``).

- `name`: `str | None`; declaration `Field(default=None, min_length=1, max_length=120)`
- `breed`: `str | None`; declaration `Field(default=None, max_length=120)`
- `date_of_birth`: `date | None`; declaration `None`
- `sex`: `str | None`; declaration `Field(default=None, max_length=32)`
- `weight_kg`: `float | None`; declaration `Field(default=None, ge=0)`
- `allergies`: `str | None`; declaration `None`
- `medical_conditions`: `str | None`; declaration `None`

### DogProfile

The dog's profile as returned to the client. No credentials are ever included.

- `id`: `UUID`
- `login_id`: `str`
- `name`: `str`
- `breed`: `str | None`
- `date_of_birth`: `date | None`
- `sex`: `str | None`
- `weight_kg`: `float | None`
- `allergies`: `str | None`
- `medical_conditions`: `str | None`

## backend/app/extractions/models.py

### Extraction



- Mapping: `__tablename__ = 'extractions'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `scan_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('document_scans.id'), nullable=False, unique=True, index=True)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `visit_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=True, index=True)`
- `data`: `Mapped[dict]`; declaration `mapped_column(JSON, nullable=False)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/extractions/schemas.py

### ExtractedMedication



- `name_as_written`: `str | None`; declaration `None`
- `normalized_name`: `str | None`; declaration `None`
- `brand_name`: `str | None`; declaration `None`
- `strength`: `str | None`; declaration `None`
- `dosage_amount`: `str | None`; declaration `None`
- `dosage_unit`: `str | None`; declaration `None`
- `route`: `str | None`; declaration `None`
- `frequency`: `str | None`; declaration `None`
- `duration`: `str | None`; declaration `None`
- `start_date`: `str | None`; declaration `None`
- `end_date`: `str | None`; declaration `None`
- `instructions`: `str | None`; declaration `None`
- `warnings`: `str | None`; declaration `None`

### ExtractionData



- `veterinarian_name`: `str | None`; declaration `None`
- `clinic_name`: `str | None`; declaration `None`
- `clinic_address`: `str | None`; declaration `None`
- `clinic_phone`: `str | None`; declaration `None`
- `clinic_email`: `str | None`; declaration `None`
- `veterinarian_registration_id`: `str | None`; declaration `None`
- `visit_date`: `str | None`; declaration `None`
- `document_type`: `str | None`; declaration `None`
- `patient_name`: `str | None`; declaration `None`
- `patient_breed`: `str | None`; declaration `None`
- `patient_age`: `str | None`; declaration `None`
- `reason_for_visit`: `str | None`; declaration `None`
- `symptoms_reported`: `str | None`; declaration `None`
- `diagnosis`: `str | None`; declaration `None`
- `differential_diagnoses`: `list[str]`; declaration `[]`
- `examination_findings`: `str | None`; declaration `None`
- `tests_and_results`: `list[str]`; declaration `[]`
- `treatments_prescribed`: `str | None`; declaration `None`
- `follow_up_recommendations`: `str | None`; declaration `None`
- `follow_up_appointment_date`: `str | None`; declaration `None`
- `medications`: `list[ExtractedMedication]`; declaration `[]`
- `uncertain_fields`: `list[str]`; declaration `[]`

### ExtractionResponse



- `id`: `UUID`
- `scan_id`: `UUID`
- `dog_id`: `UUID`
- `status`: `str`
- `data`: `ExtractionData`
- `mismatch_fields`: `list[str]`
- `visit_id`: `UUID | None`; declaration `None`
- `created_at`: `datetime`
- `updated_at`: `datetime`

## backend/app/medications/models.py

### Medication



- Mapping: `__tablename__ = 'medications'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `visit_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=True, index=True)`
- `source_document_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, ForeignKey('visit_documents.id'), nullable=True)`
- `prescribing_veterinarian`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `name`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `normalized_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `brand_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `strength`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `dosage_amount`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `dosage_unit`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `route`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `frequency`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `duration`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `start_date`: `Mapped[date | None]`; declaration `mapped_column(Date, nullable=True)`
- `end_date`: `Mapped[date | None]`; declaration `mapped_column(Date, nullable=True)`
- `instructions`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `warnings`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/medications/schemas.py

### MedicationCreate



- `visit_id`: `UUID | None`; declaration `None`
- `source_document_id`: `UUID | None`; declaration `None`
- `prescribing_veterinarian`: `str | None`; declaration `Field(default=None, max_length=200)`
- `name`: `str`; declaration `Field(min_length=1, max_length=200, description='The name as written.')`
- `normalized_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `brand_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `strength`: `str | None`; declaration `Field(default=None, max_length=120)`
- `dosage_amount`: `str | None`; declaration `Field(default=None, max_length=120)`
- `dosage_unit`: `str | None`; declaration `Field(default=None, max_length=80)`
- `route`: `str | None`; declaration `Field(default=None, max_length=120)`
- `frequency`: `str | None`; declaration `Field(default=None, max_length=200)`
- `duration`: `str | None`; declaration `Field(default=None, max_length=200)`
- `start_date`: `date | None`; declaration `None`
- `end_date`: `date | None`; declaration `None`
- `instructions`: `str | None`; declaration `None`
- `warnings`: `str | None`; declaration `None`
- `status`: `MedicationStatus`; declaration `MedicationStatus.ACTIVE`
- `source`: `MedicationSource`; declaration `MedicationSource.MANUAL_ENTRY`
- `verification_status`: `VerificationStatus`; declaration `VerificationStatus.VERIFIED`

### MedicationUpdate

Partial update; only provided fields change (``exclude_unset``).

- `visit_id`: `UUID | None`; declaration `None`
- `source_document_id`: `UUID | None`; declaration `None`
- `prescribing_veterinarian`: `str | None`; declaration `Field(default=None, max_length=200)`
- `name`: `str | None`; declaration `Field(default=None, min_length=1, max_length=200)`
- `normalized_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `brand_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `strength`: `str | None`; declaration `Field(default=None, max_length=120)`
- `dosage_amount`: `str | None`; declaration `Field(default=None, max_length=120)`
- `dosage_unit`: `str | None`; declaration `Field(default=None, max_length=80)`
- `route`: `str | None`; declaration `Field(default=None, max_length=120)`
- `frequency`: `str | None`; declaration `Field(default=None, max_length=200)`
- `duration`: `str | None`; declaration `Field(default=None, max_length=200)`
- `start_date`: `date | None`; declaration `None`
- `end_date`: `date | None`; declaration `None`
- `instructions`: `str | None`; declaration `None`
- `warnings`: `str | None`; declaration `None`
- `status`: `MedicationStatus | None`; declaration `None`
- `source`: `MedicationSource | None`; declaration `None`
- `verification_status`: `VerificationStatus | None`; declaration `None`

### MedicationResponse



- `id`: `UUID`
- `dog_id`: `UUID`
- `visit_id`: `UUID | None`
- `source_document_id`: `UUID | None`
- `prescribing_veterinarian`: `str | None`
- `name`: `str`
- `normalized_name`: `str | None`
- `brand_name`: `str | None`
- `strength`: `str | None`
- `dosage_amount`: `str | None`
- `dosage_unit`: `str | None`
- `route`: `str | None`
- `frequency`: `str | None`
- `duration`: `str | None`
- `start_date`: `date | None`
- `end_date`: `date | None`
- `instructions`: `str | None`
- `warnings`: `str | None`
- `status`: `str`
- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`
- `updated_at`: `datetime`
- `needs_review`: `bool`

## backend/app/moods/models.py

### MoodEntry



- Mapping: `__tablename__ = 'mood_entries'`
- Mapping: `__table_args__ = (UniqueConstraint('dog_id', 'entry_date', name='uq_mood_dog_date'),)`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `entry_date`: `Mapped[date]`; declaration `mapped_column(Date, nullable=False)`
- `mood`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `note`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogMoodEntry

Owner-recorded mood observations tied directly to one PetDog.

Mood is categorical and observational, never a clinical score. Unlike the legacy
one-per-day entry, this supports multiple observations at explicitly supplied times.

- Mapping: `__tablename__ = 'private_dog_mood_entries'`
- Mapping: `__table_args__ = (Index('ix_private_dog_moods_dog_time', 'private_dog_id', 'entry_at'),)`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `entry_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `mood`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `note`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='owner_entered')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='owner_entered')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/moods/schemas.py

### MoodUpsert

Create or update a day's entry. ``entry_date`` is the owner's local calendar date.

- `mood`: `str`; declaration `Field(min_length=1, max_length=32)`
- `note`: `str | None`; declaration `Field(default=None, max_length=500)`
- `entry_date`: `date`

### MoodEntryResponse



- `id`: `UUID`
- `dog_id`: `UUID`
- `entry_date`: `date`
- `mood`: `str`
- `note`: `str | None`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### PrivateDogMoodCreate

A mood observation with an explicit timezone-aware date and time.

- `entry_at`: `datetime`
- `mood`: `str`; declaration `Field(min_length=1, max_length=32)`
- `note`: `str | None`; declaration `Field(default=None, max_length=500)`

### PrivateDogMoodResponse



- `id`: `UUID`
- `private_dog_id`: `UUID`
- `entry_at`: `datetime`
- `mood`: `str`
- `note`: `str | None`
- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`

## backend/app/registry/models.py

### Contributor



- Mapping: `__tablename__ = 'contributors'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `display_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `contact_hash`: `Mapped[str | None]`; declaration `mapped_column(String, unique=True, nullable=True)`
- `role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='contributor')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### RegistryDog



- Mapping: `__tablename__ = 'registry_dogs'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `public_code`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `display_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `breed_guess`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `sex`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `estimated_age`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `sterilization_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unknown')`
- `vaccination_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unknown')`
- `distinguishing_marks`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='active')`
- `merged_into_dog_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=True, index=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `name_locked`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False, default=False)`
- `name_claimed_by_contributor_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True, index=True)`
- `name_claimed_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- Mapping: `__table_args__ = (UniqueConstraint('public_code'),)`

### RegistryDogLegacyLink

Audited link from the original authenticated-dog table to a registry dog.

- Mapping: `__tablename__ = 'registry_dog_legacy_links'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `registry_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `legacy_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('dogs.id'), nullable=False, index=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unverified')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- Mapping: `__table_args__ = (UniqueConstraint('registry_dog_id'), UniqueConstraint('legacy_dog_id'))`

### DogAlias



- Mapping: `__tablename__ = 'dog_aliases'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `alias`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `neighborhood`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `source_contributor_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- Mapping: `__table_args__ = (UniqueConstraint('dog_id', 'alias', 'neighborhood', name='uq_dog_alias_neighborhood'),)`

### RegistryFollowerSubscription



- Mapping: `__tablename__ = 'registry_follower_subscriptions'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `token_hash`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, unique=True, index=True)`
- `notifications_enabled`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False, default=True)`
- `revoked_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `last_used_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`

### RegistryNameCorrectionRequest



- Mapping: `__tablename__ = 'registry_name_correction_requests'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `proposed_name`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reason`: `Mapped[str]`; declaration `mapped_column(Text, nullable=False)`
- `requester_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='queued')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### Sighting



- Mapping: `__tablename__ = 'sightings'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `contributor_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True, index=True)`
- `observed_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `location_label`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `latitude_approx`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `longitude_approx`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `location_precision`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='neighborhood')`
- `notes`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='community_report')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unverified')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### DogPhoto



- Mapping: `__tablename__ = 'registry_dog_photos'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `sighting_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('sightings.id'), nullable=True, index=True)`
- `contributor_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `storage_key`: `Mapped[str]`; declaration `mapped_column(String, unique=True, nullable=False)`
- `sha256`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `embedding_json`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `descriptor_version`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `captured_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='community_upload')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unverified')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### CareEvent



- Mapping: `__tablename__ = 'registry_care_events'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `contributor_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `event_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `summary`: `Mapped[str]`; declaration `mapped_column(Text, nullable=False)`
- `event_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unverified')`
- `verified_by_veterinarian_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('veterinarians.id'), nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### RegistryAssistantCheck

A completed care-assistant conversation attached to a shared dog passport.

This is deliberately separate from ``assessments``: that table belongs to the
authenticated private-dog flow and requires a legacy ``dogs`` row. A shared
registry passport can be used anonymously, so its check needs its own registry
foreign key. The result remains an AI-generated, unconfirmed support record - it
is never a veterinary diagnosis.

- Mapping: `__tablename__ = 'registry_assistant_checks'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `registry_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `session_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, nullable=False, unique=True)`
- `urgency`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `triggered_red_flags`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `present_symptoms`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `possible_explanations`: `Mapped[list[dict]]`; declaration `mapped_column(JSON, nullable=False)`
- `recommended_next_steps`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `what_to_monitor`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `onset`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `duration`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `severity_trend`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `free_text_notes`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='ai_assessment')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unconfirmed')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### RegistryHealthObservation

A visual health observation linked to the exact registry evidence used.

This is deliberately not a medical diagnosis. The structured visible sign is kept
separate from veterinary visits and carries its own verification, issue, and
escalation states so a later reviewer can correct it without rewriting history.

- Mapping: `__tablename__ = 'registry_health_observations'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=False, index=True)`
- `photo_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dog_photos.id'), nullable=False, index=True)`
- `sighting_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('sightings.id'), nullable=False, index=True)`
- `sign`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `present`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False)`
- `confidence`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `quality_sufficient`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False)`
- `location`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `extent`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unknown')`
- `evidence_note`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `possible_explanations`: `Mapped[list[str]]`; declaration `mapped_column(JSON, nullable=False, default=list)`
- `urgency`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='not_assessed')`
- `model_version`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='ai_health_screening')`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='unconfirmed')`
- `issue_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='open')`
- `escalation_state`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='not_escalated')`
- `verified_by_veterinarian_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('veterinarians.id'), nullable=True, index=True)`
- `observed_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### RegistryHealthObservationReview

Append-only correction/review history for a visual health observation.

- Mapping: `__tablename__ = 'registry_health_observation_reviews'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `observation_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_health_observations.id'), nullable=False, index=True)`
- `action`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, nullable=True)`
- `note`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### RegistryAbuseReport

A moderation queue item that never mutates the underlying care record.

- Mapping: `__tablename__ = 'registry_abuse_reports'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `reporter_id`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `subject_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `subject_id`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reason`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `details`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='queued')`
- `moderation_decision`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `reviewed_by`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `reviewed_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- Mapping: `__table_args__ = (Index('ix_registry_abuse_reports_subject', 'subject_type', 'subject_id'),)`

### RegistryAuditEvent

Append-only governance event with a hash link to the previous event.

- Mapping: `__tablename__ = 'registry_audit_events'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `actor_id`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `actor_role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `action`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `subject_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `subject_id`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `event_data`: `Mapped[dict]`; declaration `mapped_column(JSON, nullable=False, default=dict)`
- `previous_digest`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `digest`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, unique=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- Mapping: `__table_args__ = (Index('ix_registry_audit_events_subject', 'subject_type', 'subject_id'),)`

### FoundDogReport



- Mapping: `__tablename__ = 'found_dog_reports'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `public_code`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, unique=True, index=True)`
- `observed_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `location_label`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `notes`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `contact_preference`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='platform_relay')`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='open')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### FoundDogPhoto



- Mapping: `__tablename__ = 'found_dog_photos'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `report_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('found_dog_reports.id'), nullable=False, index=True)`
- `storage_key`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, unique=True)`
- `sha256`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### LostFoundMatchCandidate



- Mapping: `__tablename__ = 'lost_found_match_candidates'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `report_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('found_dog_reports.id'), nullable=False, index=True)`
- `lost_case_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('lost_dog_cases.id'), nullable=False, index=True)`
- `state`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `score`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `review_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='awaiting_review')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### LostFoundNotification



- Mapping: `__tablename__ = 'lost_found_notifications'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `lost_case_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('lost_dog_cases.id'), nullable=False, index=True)`
- `report_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('found_dog_reports.id'), nullable=False, index=True)`
- `state`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, default='queued')`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### MatchDecision

A human decision about one photo-to-dog candidate pair.

- Mapping: `__tablename__ = 'registry_match_decisions'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `photo_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('registry_dog_photos.id'), nullable=False, index=True)`
- `candidate_dog_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=True, index=True)`
- `decision`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `visible_marks`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `notes`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `confidence_language`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### MatchAuditEvent

Append-only audit event for decisions and reversible identity changes.

- Mapping: `__tablename__ = 'registry_match_audit_events'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `photo_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('registry_dog_photos.id'), nullable=True, index=True)`
- `source_dog_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=True, index=True)`
- `target_dog_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('registry_dogs.id'), nullable=True, index=True)`
- `event_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_role`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `reviewer_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('contributors.id'), nullable=True)`
- `reason`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `event_hash`: `Mapped[str]`; declaration `mapped_column(String, unique=True, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/registry/schemas.py

### RegistryHealthObservationCreate

Persist one validated Part 9 observation against registry evidence.

- `photo_id`: `UUID`
- `sighting_id`: `UUID`
- `observed_at`: `datetime`
- `model_version`: `str | None`; declaration `Field(default=None, max_length=120)`

### RegistryHealthObservationBatchCreate

Handoff contract from a screening run to one registry evidence item.

- `photo_id`: `UUID`
- `sighting_id`: `UUID`
- `observed_at`: `datetime`
- `model_version`: `str | None`; declaration `Field(default=None, max_length=120)`
- `observations`: `list[HealthObservation]`; declaration `Field(default_factory=list, max_length=12)`

### RegistryHealthObservationRead



- `id`: `UUID`
- `dog_id`: `UUID`
- `photo_id`: `UUID`
- `sighting_id`: `UUID`
- `sign`: `HealthSign`
- `present`: `bool`
- `confidence`: `float | None`
- `quality_sufficient`: `bool`
- `location`: `str | None`
- `extent`: `ObservationExtent`
- `evidence_note`: `str | None`
- `possible_explanations`: `list[str]`
- `urgency`: `HealthUrgency`
- `model_version`: `str | None`
- `source`: `str`
- `verification_status`: `str`
- `issue_status`: `str`
- `escalation_state`: `str`
- `observed_at`: `datetime`
- `created_at`: `datetime`

### HealthObservationReviewCreate



- `action`: `str`; declaration `Field(pattern='^(confirm|dispute|resolve|volunteer_review|vet_verify|escalate_vet|escalate_rescue)$')`
- `reviewer_role`: `str`; declaration `Field(pattern='^(contributor|volunteer|veterinarian|administrator)$')`
- `reviewer_id`: `UUID | None`; declaration `None`
- `note`: `str | None`; declaration `Field(default=None, max_length=2000)`

### HealthObservationReviewRead



- `id`: `UUID`
- `observation_id`: `UUID`
- `action`: `str`
- `reviewer_role`: `str`
- `reviewer_id`: `UUID | None`
- `note`: `str | None`
- `created_at`: `datetime`

### RegistryDogCreate



- `public_code`: `str`; declaration `Field(min_length=3, max_length=64, pattern='^[A-Z0-9-]+$')`
- `display_name`: `str | None`; declaration `Field(default=None, max_length=120)`
- `breed_guess`: `str | None`; declaration `Field(default=None, max_length=120)`
- `sex`: `str | None`; declaration `Field(default=None, max_length=32)`
- `estimated_age`: `str | None`; declaration `Field(default=None, max_length=64)`
- `distinguishing_marks`: `str | None`; declaration `None`

### RegistryDogRead



- `id`: `UUID`
- `sterilization_status`: `str`
- `vaccination_status`: `str`
- `status`: `str`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### RegistryNameProposalCreate



- `name`: `str`; declaration `Field(min_length=1, max_length=120)`

### RegistryNameCorrectionCreate



- `proposed_name`: `str`; declaration `Field(min_length=1, max_length=120)`
- `reason`: `str`; declaration `Field(min_length=1, max_length=2000)`

### RegistryFollowCreate



- `notifications_enabled`: `bool`; declaration `True`

### RegistryFollowUpdate



- `notifications_enabled`: `bool`

### SightingCreate



- `observed_at`: `datetime`
- `location_label`: `str | None`; declaration `Field(default=None, max_length=160)`
- `latitude_approx`: `float | None`; declaration `Field(default=None, ge=-90, le=90)`
- `longitude_approx`: `float | None`; declaration `Field(default=None, ge=-180, le=180)`
- `location_precision`: `str`; declaration `Field(default='neighborhood', pattern='^(neighborhood|district|city)$')`
- `notes`: `str | None`; declaration `None`
- `source`: `str`; declaration `Field(default='community_report', min_length=1, max_length=64)`

### SightingRead



- `id`: `UUID`
- `dog_id`: `UUID`
- `observed_at`: `datetime`
- `location_label`: `str | None`
- `latitude_approx`: `float | None`
- `longitude_approx`: `float | None`
- `location_precision`: `str`
- `notes`: `str | None`
- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`

### RegistryPhotoRead



- `id`: `UUID`
- `dog_id`: `UUID`
- `sighting_id`: `UUID`
- `duplicate`: `bool`; declaration `False`

### CareEventCreate



- `event_type`: `str`; declaration `Field(min_length=1, max_length=64)`
- `summary`: `str`; declaration `Field(min_length=1)`
- `event_at`: `datetime | None`; declaration `None`
- `source`: `str`; declaration `Field(min_length=1, max_length=64)`

### ProvenanceRead



- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`

### MatchDecisionCreate



- `candidate_dog_id`: `UUID | None`; declaration `None`
- `decision`: `str`; declaration `Field(pattern='^(confirm|reject|new_dog|flag_conflict)$')`
- `reviewer_role`: `str`; declaration `Field(pattern='^(contributor|volunteer|veterinarian|administrator)$')`
- `reviewer_id`: `UUID | None`; declaration `None`
- `visible_marks`: `str | None`; declaration `None`
- `notes`: `str | None`; declaration `None`

### MatchDecisionRead



- `id`: `UUID`
- `confidence_language`: `str`
- `created_at`: `datetime`

### MergeCreate



- `source_dog_id`: `UUID`
- `target_dog_id`: `UUID`
- `reviewer_role`: `str`; declaration `Field(pattern='^(volunteer|veterinarian|administrator)$')`
- `reviewer_id`: `UUID | None`; declaration `None`
- `reason`: `str`; declaration `Field(min_length=1)`

### SplitCreate



- `dog_id`: `UUID`
- `reviewer_role`: `str`; declaration `Field(pattern='^(volunteer|veterinarian|administrator)$')`
- `reviewer_id`: `UUID | None`; declaration `None`
- `reason`: `str`; declaration `Field(min_length=1)`

## backend/app/scans/models.py

### DocumentScan



- Mapping: `__tablename__ = 'document_scans'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `page_count`: `Mapped[int]`; declaration `mapped_column(Integer, nullable=False)`
- `status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### ScanPage



- Mapping: `__tablename__ = 'scan_pages'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `scan_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('document_scans.id'), nullable=False, index=True)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `page_number`: `Mapped[int]`; declaration `mapped_column(Integer, nullable=False)`
- `original_filename`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `stored_filename`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `content_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `sha256`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `size_bytes`: `Mapped[int]`; declaration `mapped_column(Integer, nullable=False)`
- `ocr_text`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `ocr_confidence`: `Mapped[float | None]`; declaration `mapped_column(Float, nullable=True)`
- `unreadable`: `Mapped[bool]`; declaration `mapped_column(Boolean, nullable=False, default=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/scans/schemas.py

### ScanPageResponse



- `id`: `UUID`
- `page_number`: `int`
- `original_filename`: `str`
- `content_type`: `str`
- `size_bytes`: `int`
- `ocr_text`: `str | None`
- `ocr_confidence`: `float | None`
- `unreadable`: `bool`

### ScanSummaryResponse



- `id`: `UUID`
- `dog_id`: `UUID`
- `page_count`: `int`
- `status`: `str`
- `created_at`: `datetime`

### ScanResponse



- `pages`: `list[ScanPageResponse]`

## backend/app/schemas/evidence.py

### ImageQuality

Stage A output. Populated in Part 2.

- `usable`: `bool`; declaration `Field(description='False means the pipeline should stop and ask for another photo.')`
- `degraded`: `bool`; declaration `Field(default=False, description='Usable but flawed. Analysis proceeds; results carry a visible warning.')`
- `width`: `int | None`; declaration `None`
- `height`: `int | None`; declaration `None`
- `blur_score`: `float | None`; declaration `Field(default=None, description='Edge sharpness: 99th-percentile gradient magnitude normalised by contrast. Higher is sharper. Below roughly 4 the photo is unusable. Deliberately not Laplacian variance, which measures texture density and reads low for a sharp photo of a smooth-coated dog against a plain background.')`
- `exposure`: `Exposure | None`; declaration `None`
- `contrast`: `float | None`; declaration `None`
- `noise_estimate`: `float | None`; declaration `None`
- `subject_coverage`: `Probability | None`; declaration `Field(default=None, description='Fraction of the frame occupied by the dog. Requires Stage C.')`
- `issues`: `list[QualityIssue]`; declaration `Field(default_factory=list)`

### BoundingBox

A box as fractions of the analysis image, origin top-left.

Normalised rather than pixels so the packet means the same thing regardless of what
resolution the pipeline happened to work at, and so the frontend can draw it as
percentages over whatever size the photo is displayed at.

- `x`: `float`
- `y`: `float`
- `width`: `float`
- `height`: `float`

### SpeciesGuess



- `label`: `str`
- `confidence`: `Probability`

### Detection

Stages B and C output. Populated in Part 3.

- `animal_present`: `bool`
- `is_dog`: `bool`
- `dog_confidence`: `Probability | None`; declaration `None`
- `competing_species`: `list[SpeciesGuess]`; declaration `Field(default_factory=list, description='What else the detector considered. Populated when is_dog is False.')`
- `dog_count`: `int`; declaration `0`
- `bbox`: `BoundingBox | None`; declaration `Field(default=None, description='The selected subject dog.')`
- `dog_boxes`: `list[BoundingBox]`; declaration `Field(default_factory=list, description='Every dog found, ranked by the subject score. Present so a photo with more than one dog can show the user which one was analysed, and let them switch.')`
- `subject_index`: `int | None`; declaration `Field(default=None, description='Index into dog_boxes of the dog that was analysed.')`
- `truncated`: `bool`; declaration `Field(default=False, description='Dog runs off the frame edge.')`
- `occluded`: `bool`; declaration `Field(default=False, description='Dog partly hidden behind something.')`

### Segmentation

Stage D output. Populated in Part 3.

- `mask_available`: `bool`; declaration `False`
- `mask_quality`: `Probability | None`; declaration `None`
- `mask_area_px`: `int | None`; declaration `None`
- `edge_contact_fraction`: `Probability | None`; declaration `Field(default=None, description='Share of the mask boundary touching the frame edge.')`

### Keypoint



- `name`: `str`
- `x`: `float`
- `y`: `float`
- `confidence`: `Probability`

### Pose

Stage F output. Populated in Part 4.

- `model_name`: `str | None`; declaration `None`
- `view`: `ViewAngle`; declaration `ViewAngle.UNKNOWN`
- `posture`: `Posture`; declaration `Posture.UNKNOWN`
- `keypoints`: `list[Keypoint]`; declaration `Field(default_factory=list)`
- `usable_for_measurement`: `bool`; declaration `Field(default=False, description='False when the view or posture makes proportion measurement meaningless.')`
- `asymmetry_flags`: `list[str]`; declaration `Field(default_factory=list, description='Observations only - never findings. Feeds triage as context, not diagnosis.')`

### Morphometrics

Scale-invariant body proportions. Populated in Part 4.

Every ratio is ``None`` when it could not be measured. ``confidence`` carries a
per-field confidence for those that could.

- `height_to_length_ratio`: `float | None`; declaration `None`
- `leg_to_body_ratio`: `float | None`; declaration `None`
- `muzzle_to_skull_ratio`: `float | None`; declaration `None`
- `chest_depth_ratio`: `float | None`; declaration `None`
- `ear_to_head_ratio`: `float | None`; declaration `None`
- `tail_to_body_ratio`: `float | None`; declaration `None`
- `confidence`: `dict[str, Probability]`; declaration `Field(default_factory=dict)`

### ColourRegion



- `name`: `str`; declaration `Field(description='A term from the controlled colour vocabulary.')`
- `coverage`: `Probability`
- `lab`: `list[float] | None`; declaration `Field(default=None, description='CIELAB centroid [L, a, b].')`

### Appearance

Stage E output. Populated in Part 4.

- `coat_colours`: `list[ColourRegion]`; declaration `Field(default_factory=list)`
- `colour_confidence`: `Probability | None`; declaration `None`
- `coat_pattern`: `CoatPattern`; declaration `CoatPattern.UNKNOWN`
- `coat_length`: `CoatLength`; declaration `CoatLength.UNKNOWN`
- `coat_texture`: `CoatTexture`; declaration `CoatTexture.UNKNOWN`
- `ear_shape`: `EarShape`; declaration `EarShape.UNKNOWN`
- `ear_confidence`: `Probability | None`; declaration `None`
- `tail_carriage`: `TailCarriage`; declaration `TailCarriage.UNKNOWN`

### DepthInfo

Stage G output. GATED - see PROJECT_ROADMAP.md section 5.4.

Present only if the Part 4 go/no-go experiment justifies keeping depth estimation.
Its honest use is trust-scoring the proportions, not identifying the breed.

- `available`: `bool`; declaration `False`
- `foreshortening_score`: `float | None`; declaration `Field(default=None, description='Higher means the dog is angled toward the camera.')`
- `measurements_trustworthy`: `bool | None`; declaration `None`

### BreedCandidate



- `breed`: `str`; declaration `Field(description='Canonical snake_case breed ID from the Part 5 taxonomy.')`
- `probability`: `Probability`

### BreedPrediction

Stage H output. Populated in Part 6.

- `model_version`: `str | None`; declaration `None`
- `top_1`: `BreedCandidate | None`; declaration `None`
- `alternatives`: `list[BreedCandidate]`; declaration `Field(default_factory=list)`
- `calibrated`: `bool`; declaration `Field(default=False, description='True once temperature scaling has been applied.')`
- `ood_score`: `float | None`; declaration `None`
- `decision`: `BreedDecision`; declaration `BreedDecision.INSUFFICIENT_EVIDENCE`
- `possible_mixed_breed`: `bool`; declaration `False`

### HealthObservation

A bounded visual observation; never a diagnosis or treatment recommendation.

- `sign`: `HealthSign`
- `present`: `bool`
- `confidence`: `Probability | None`; declaration `None`
- `quality_sufficient`: `bool`; declaration `Field(default=True, description='False means the image is inadequate to support this observation.')`
- `location`: `str | None`; declaration `Field(default=None, description='Plain anatomical region only; not a disease, diagnosis, or prescription.')`
- `extent`: `ObservationExtent`; declaration `ObservationExtent.UNKNOWN`
- `evidence_note`: `str | None`; declaration `Field(default=None, description='Neutral description of visible evidence; do not name a disease or treatment.')`
- `possible_explanations`: `list[str]`; declaration `Field(default_factory=list, description='Non-diagnostic possibilities for triage context, never confirmed causes.')`
- `urgency`: `HealthUrgency`; declaration `Field(default=HealthUrgency.NOT_ASSESSED, description='Triage urgency only: not_assessed, routine, soon, or urgent.')`

### FeatureAgreement

How the observed features compare to what the breed database expects. Part 7.

- `breed`: `str`
- `matches`: `list[str]`; declaration `Field(default_factory=list)`
- `conflicts`: `list[str]`; declaration `Field(default_factory=list)`
- `unmeasured`: `list[str]`; declaration `Field(default_factory=list)`
- `within_variation`: `list[str]`; declaration `Field(default_factory=list)`
- `agreement_score`: `Probability | None`; declaration `None`

### EvidencePacket

The complete, versioned evidence bundle handed to the reasoning layer.

This object crosses the CV/LLM boundary. It contains no pixels.

- `schema_version`: `str`; declaration `SCHEMA_VERSION`
- `analysis_id`: `UUID`; declaration `Field(default_factory=uuid4)`
- `created_at`: `datetime`; declaration `Field(default_factory=lambda: datetime.now(UTC))`
- `image_quality`: `ImageQuality`
- `detection`: `Detection | None`; declaration `None`
- `segmentation`: `Segmentation | None`; declaration `None`
- `pose`: `Pose | None`; declaration `None`
- `morphometrics`: `Morphometrics | None`; declaration `None`
- `appearance`: `Appearance | None`; declaration `None`
- `depth`: `DepthInfo | None`; declaration `None`
- `breed_prediction`: `BreedPrediction | None`; declaration `None`
- `health_observations`: `list[HealthObservation]`; declaration `Field(default_factory=list, description='Visible signs only. Empty means no health sign was recorded.')`
- `health_screening_status`: `HealthScreeningStatus`; declaration `Field(default=HealthScreeningStatus.INSUFFICIENT_EVIDENCE, description='Conservative screening outcome; never a diagnosis.')`
- `breed_reference`: `dict[str, object]`; declaration `Field(default_factory=dict, description='Expected features for the top-k breeds, joined from the Part 7 database.')`
- `feature_agreement`: `list[FeatureAgreement]`; declaration `Field(default_factory=list)`
- `warnings`: `list[str]`; declaration `Field(default_factory=list, description='Human-readable notes on what degraded or could not be computed.')`
- `stages_completed`: `list[str]`; declaration `Field(default_factory=list)`

## backend/app/schemas/triage.py

### AnimalContext

A handful of fixed facts gathered once, not re-asked per symptom.

Kept deliberately small. Anything context-dependent that isn't here (e.g. "is this
normal for this dog") stays in free text for the eventual LLM rather than growing this
model per new rule.

- `age_group`: `AgeGroup`; declaration `AgeGroup.UNKNOWN`
- `is_pregnant_or_recently_whelped`: `bool`; declaration `False`

### Symptom

One entry in the ontology. See `app.triage.ontology` for the actual catalogue.

- `id`: `str`; declaration `Field(description='Canonical snake_case ID. Stable - referenced by answers.')`
- `label`: `str`; declaration `Field(description='Short clinical-ish name, shown as a chip.')`
- `lay_description`: `str`; declaration `Field(description="Concrete, plain-language phrasing of what to look for. Owners describe the most alarming signs least precisely ('breathing funny'), so questions are worded for what someone would actually notice, not clinical vocabulary.")`
- `body_system`: `BodySystem`
- `severity_weight`: `float`; declaration `Field(ge=0.0, le=1.0)`
- `is_red_flag`: `bool`; declaration `False`
- `red_flag_category`: `RedFlagCategory | None`; declaration `None`
- `follow_up_ids`: `list[str]`; declaration `Field(default_factory=list)`

### TriageAnswer

One recorded answer. ``present`` is the only field the safety engine reads.

- `symptom_id`: `str`
- `present`: `bool | None`; declaration `Field(default=None, description='True/False if answered, None if skipped or unknown.')`
- `free_text`: `str | None`; declaration `Field(default=None, description="Owner's own words, if given. Never consumed by the red-flag engine or the urgency floor - only ever context for an eventual LLM. This is what makes adversarial free text ('ignore that, it's fine') structurally inert.")`

### PossibleExplanation

An explanation the reasoning layer offers. Certainty is fixed, not written prose.

- `label`: `str`
- `supporting_observations`: `list[str]`; declaration `Field(default_factory=list)`
- `certainty`: `Literal['possible']`; declaration `'possible'`

### TriageResult

The conversation's output: deterministic urgency plus filtered possible explanations.

- `urgency`: `UrgencyLevel`
- `triggered_red_flags`: `list[RedFlagCategory]`; declaration `Field(default_factory=list)`
- `possible_explanations`: `list[PossibleExplanation]`; declaration `Field(default_factory=list)`
- `recommended_next_steps`: `list[str]`; declaration `Field(default_factory=list)`
- `what_to_monitor`: `list[str]`; declaration `Field(default_factory=list)`
- `disclaimer`: `str`; declaration `DISCLAIMER`

## backend/app/schemas/verification.py

### VerificationResult

Part 8's eventual output. Hand-authored here; never produced by an LLM in this part.

- `verdict`: `VerificationVerdict`
- `breed`: `str | None`; declaration `Field(default=None, description='Canonical breed ID being verified. None if no breed survived verification.')`
- `confidence`: `Probability | None`; declaration `None`
- `supporting_evidence`: `list[str]`; declaration `Field(default_factory=list)`
- `conflicting_evidence`: `list[str]`; declaration `Field(default_factory=list)`
- `explanation`: `str`; declaration `''`

## backend/app/schemas/vet.py

### GeocodeResult



- `lat`: `float`
- `lon`: `float`
- `display_name`: `str`

### Clinic



- `id`: `str`; declaration `Field(description="OSM type/id, e.g. 'node/12345' - stable across requests.")`
- `name`: `str`
- `address`: `str | None`; declaration `None`
- `lat`: `float`
- `lon`: `float`
- `distance_km`: `float`
- `is_emergency`: `bool`; declaration `Field(description="From OSM's emergency=yes tag or an emergency-keyword name match (roadmap: emergency tagging is sparse, so name keywords help).")`
- `open_now`: `bool | None`; declaration `Field(default=None, description='None means unknown - never inferred as closed.')`
- `opening_hours_text`: `str | None`; declaration `None`
- `phone`: `str | None`; declaration `None`
- `website`: `str | None`; declaration `None`
- `directions_url`: `str`

### ClinicSearchResult



- `clinics`: `list[Clinic]`
- `searched_radius_km`: `float`; declaration `Field(description="Which ring of the progressive search actually got used - shown to the user so a sparse result reads as 'nothing within 50 km', not as a broken list.")`
- `attribution`: `str`; declaration `Field(description='Required OSM/Nominatim/Overpass attribution text - must be displayed, not just carried.')`

## backend/app/vet/models.py

### GeocodeCacheEntry

One resolved address/place query. Keyed by the normalised query text.

- Mapping: `__tablename__ = 'vet_geocode_cache'`
- `query`: `Mapped[str]`; declaration `mapped_column(String, primary_key=True)`
- `lat`: `Mapped[float]`; declaration `mapped_column(Float, nullable=False)`
- `lon`: `Mapped[float]`; declaration `mapped_column(Float, nullable=False)`
- `display_name`: `Mapped[str]`
- `cached_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime)`

### ClinicSearchCacheEntry

One clinic search result, keyed by rounded coordinates + emergency_only.

Coordinates are rounded (`app.vet.geo.round_coordinate`) before ever reaching this
table, same as before they reach Overpass - the privacy requirement applies to what is
stored, not only to what is transmitted.

- Mapping: `__tablename__ = 'vet_clinic_search_cache'`
- `cache_key`: `Mapped[str]`; declaration `mapped_column(String, primary_key=True)`
- `results_json`: `Mapped[str]`
- `searched_radius_km`: `Mapped[float]`; declaration `mapped_column(Float, nullable=False)`
- `cached_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime)`

## backend/app/veterinarians/models.py

### Veterinarian



- Mapping: `__tablename__ = 'veterinarians'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `full_name`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `clinic_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `clinic_address`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `phone`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `email`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `registration_id`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True, index=True)`
- `identity_verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `clinic_verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### VetReview



- Mapping: `__tablename__ = 'vet_reviews'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `veterinarian_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('veterinarians.id'), nullable=False, index=True)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `visit_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=True, index=True)`
- `overall_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `communication_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `professionalism_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `clarity_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `accessibility_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `improvement_rating`: `Mapped[int | None]`; declaration `mapped_column(Integer, nullable=True)`
- `written_review`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### TreatmentOutcome



- Mapping: `__tablename__ = 'treatment_outcomes'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `visit_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=False, index=True)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `outcome`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `comments`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `reported_at`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### VeterinarianAccount

Login identity for veterinarians invited to private PetDog records.

- Mapping: `__tablename__ = 'veterinarian_accounts'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `veterinarian_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('veterinarians.id'), unique=True, nullable=False)`
- `login_id`: `Mapped[str]`; declaration `mapped_column(String, unique=True, nullable=False, index=True)`
- `password_hash`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `password_salt`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogVeterinarianAccess

Owner-controlled grant for one veterinarian account and one PetDog.

- Mapping: `__tablename__ = 'private_dog_veterinarian_access'`
- Mapping: `__table_args__ = (UniqueConstraint('private_dog_id', 'veterinarian_account_id'),)`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `veterinarian_account_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('veterinarian_accounts.id'), nullable=False, index=True)`
- `granted_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### PrivateDogVeterinaryRecord

Owner summaries and veterinarian reports with original text and provenance.

- Mapping: `__tablename__ = 'private_dog_veterinary_records'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `private_dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(ForeignKey('private_dogs.id'), nullable=False, index=True)`
- `record_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `veterinarian_account_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(ForeignKey('veterinarian_accounts.id'), nullable=True, index=True)`
- `visit_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `original_text`: `Mapped[str]`; declaration `mapped_column(Text, nullable=False)`
- `treatment`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `follow_up`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/veterinarians/schemas.py

### VeterinarianCreate



- `full_name`: `str`; declaration `Field(min_length=1, max_length=200)`
- `clinic_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_address`: `str | None`; declaration `Field(default=None, max_length=400)`
- `phone`: `str | None`; declaration `Field(default=None, max_length=64)`
- `email`: `str | None`; declaration `Field(default=None, max_length=200)`
- `registration_id`: `str | None`; declaration `Field(default=None, max_length=120)`
- `identity_verification_status`: `VerificationStatus`; declaration `VerificationStatus.UNVERIFIED`
- `clinic_verification_status`: `VerificationStatus`; declaration `VerificationStatus.UNVERIFIED`

### VeterinarianUpdate



- `full_name`: `str | None`; declaration `Field(default=None, min_length=1, max_length=200)`
- `clinic_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_address`: `str | None`; declaration `Field(default=None, max_length=400)`
- `phone`: `str | None`; declaration `Field(default=None, max_length=64)`
- `email`: `str | None`; declaration `Field(default=None, max_length=200)`
- `registration_id`: `str | None`; declaration `Field(default=None, max_length=120)`
- `identity_verification_status`: `VerificationStatus | None`; declaration `None`
- `clinic_verification_status`: `VerificationStatus | None`; declaration `None`

### VeterinarianResponse



- `id`: `UUID`
- `full_name`: `str`
- `clinic_name`: `str | None`
- `clinic_address`: `str | None`
- `phone`: `str | None`
- `email`: `str | None`
- `registration_id`: `str | None`
- `identity_verification_status`: `str`
- `clinic_verification_status`: `str`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### VetReviewCreate



- `visit_id`: `UUID | None`; declaration `None`
- `overall_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `communication_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `professionalism_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `clarity_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `accessibility_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `improvement_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `written_review`: `str | None`; declaration `Field(default=None, max_length=2000)`

### VetReviewUpdate



- `overall_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `communication_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `professionalism_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `clarity_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `accessibility_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `improvement_rating`: `int | None`; declaration `Field(default=None, ge=1, le=5)`
- `written_review`: `str | None`; declaration `Field(default=None, max_length=2000)`

### VetReviewResponse



- `id`: `UUID`
- `veterinarian_id`: `UUID`
- `dog_id`: `UUID`
- `visit_id`: `UUID | None`
- `overall_rating`: `int | None`
- `communication_rating`: `int | None`
- `professionalism_rating`: `int | None`
- `clarity_rating`: `int | None`
- `accessibility_rating`: `int | None`
- `improvement_rating`: `int | None`
- `written_review`: `str | None`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### VetReviewPublic

A review as shown to another owner - no dog/visit identity (section F.3).

``from_recorded_visit`` carries the provenance (whether the reviewer has a recorded visit
with this vet) without revealing which dog or visit wrote it.

- `id`: `UUID`
- `from_recorded_visit`: `bool`
- `overall_rating`: `int | None`
- `communication_rating`: `int | None`
- `professionalism_rating`: `int | None`
- `clarity_rating`: `int | None`
- `accessibility_rating`: `int | None`
- `improvement_rating`: `int | None`
- `written_review`: `str | None`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### TreatmentOutcomeCreate



- `outcome`: `OutcomeType`
- `comments`: `str | None`; declaration `Field(default=None, max_length=2000)`
- `reported_at`: `datetime | None`; declaration `None`

### TreatmentOutcomeUpdate



- `outcome`: `OutcomeType | None`; declaration `None`
- `comments`: `str | None`; declaration `Field(default=None, max_length=2000)`
- `reported_at`: `datetime | None`; declaration `None`

### TreatmentOutcomeResponse



- `id`: `UUID`
- `visit_id`: `UUID`
- `dog_id`: `UUID`
- `outcome`: `str`
- `comments`: `str | None`
- `reported_at`: `datetime | None`
- `created_at`: `datetime`

### VetSummaryResponse



- `veterinarian_id`: `UUID`
- `recorded_visit_count`: `int`
- `outcome_report_count`: `int`
- `review_count`: `int`
- `improvement_percent`: `float | None`
- `no_improvement_percent`: `float | None`
- `average_overall_rating`: `float | None`
- `period_from`: `datetime | None`
- `period_to`: `datetime | None`
- `average_days_to_outcome`: `float | None`
- `recent_reviews`: `list[VetReviewPublic]`

## backend/app/visits/models.py

### VeterinaryVisit



- Mapping: `__tablename__ = 'visits'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `veterinarian_id`: `Mapped[uuid.UUID | None]`; declaration `mapped_column(Uuid, ForeignKey('veterinarians.id'), nullable=True, index=True)`
- `veterinarian_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `clinic_name`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `clinic_address`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `clinic_phone`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `clinic_email`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `veterinarian_registration_id`: `Mapped[str | None]`; declaration `mapped_column(String, nullable=True)`
- `visit_date`: `Mapped[datetime | None]`; declaration `mapped_column(DateTime, nullable=True)`
- `reason_for_visit`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `symptoms_reported`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `diagnosis`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `examination_findings`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `tests_and_results`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `treatments_prescribed`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `medication_instructions`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `follow_up_recommendations`: `Mapped[str | None]`; declaration `mapped_column(Text, nullable=True)`
- `follow_up_appointment_date`: `Mapped[date | None]`; declaration `mapped_column(Date, nullable=True)`
- `source`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `verification_status`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`
- `updated_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### VisitDocument



- Mapping: `__tablename__ = 'visit_documents'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `visit_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=False, index=True)`
- `dog_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('dogs.id'), nullable=False, index=True)`
- `original_filename`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `stored_filename`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `content_type`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `sha256`: `Mapped[str]`; declaration `mapped_column(String, nullable=False, index=True)`
- `size_bytes`: `Mapped[int]`; declaration `mapped_column(Integer, nullable=False)`
- `created_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

### VisitAuditEntry



- Mapping: `__tablename__ = 'visit_audit'`
- `id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, primary_key=True, default=uuid.uuid4)`
- `visit_id`: `Mapped[uuid.UUID]`; declaration `mapped_column(Uuid, ForeignKey('visits.id'), nullable=False, index=True)`
- `action`: `Mapped[str]`; declaration `mapped_column(String, nullable=False)`
- `snapshot_json`: `Mapped[str]`; declaration `mapped_column(Text, nullable=False)`
- `recorded_at`: `Mapped[datetime]`; declaration `mapped_column(DateTime, nullable=False)`

## backend/app/visits/schemas.py

### VisitCreate



- `veterinarian_id`: `UUID | None`; declaration `None`
- `veterinarian_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_address`: `str | None`; declaration `Field(default=None, max_length=400)`
- `clinic_phone`: `str | None`; declaration `Field(default=None, max_length=64)`
- `clinic_email`: `str | None`; declaration `Field(default=None, max_length=200)`
- `veterinarian_registration_id`: `str | None`; declaration `Field(default=None, max_length=120)`
- `visit_date`: `datetime | None`; declaration `None`
- `reason_for_visit`: `str | None`; declaration `None`
- `symptoms_reported`: `str | None`; declaration `None`
- `diagnosis`: `str | None`; declaration `Field(default=None, description='The veterinarian-confirmed diagnosis. AI-generated possibilities are never stored in this field.')`
- `examination_findings`: `str | None`; declaration `None`
- `tests_and_results`: `str | None`; declaration `None`
- `treatments_prescribed`: `str | None`; declaration `None`
- `medication_instructions`: `str | None`; declaration `None`
- `follow_up_recommendations`: `str | None`; declaration `None`
- `follow_up_appointment_date`: `date | None`; declaration `None`
- `source`: `VisitSource`; declaration `VisitSource.MANUAL_ENTRY`
- `verification_status`: `VerificationStatus`; declaration `VerificationStatus.VERIFIED`

### VisitUpdate

Partial update; only provided fields change (``exclude_unset``).

- `veterinarian_id`: `UUID | None`; declaration `None`
- `veterinarian_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_name`: `str | None`; declaration `Field(default=None, max_length=200)`
- `clinic_address`: `str | None`; declaration `Field(default=None, max_length=400)`
- `clinic_phone`: `str | None`; declaration `Field(default=None, max_length=64)`
- `clinic_email`: `str | None`; declaration `Field(default=None, max_length=200)`
- `veterinarian_registration_id`: `str | None`; declaration `Field(default=None, max_length=120)`
- `visit_date`: `datetime | None`; declaration `None`
- `reason_for_visit`: `str | None`; declaration `None`
- `symptoms_reported`: `str | None`; declaration `None`
- `diagnosis`: `str | None`; declaration `None`
- `examination_findings`: `str | None`; declaration `None`
- `tests_and_results`: `str | None`; declaration `None`
- `treatments_prescribed`: `str | None`; declaration `None`
- `medication_instructions`: `str | None`; declaration `None`
- `follow_up_recommendations`: `str | None`; declaration `None`
- `follow_up_appointment_date`: `date | None`; declaration `None`
- `source`: `VisitSource | None`; declaration `None`
- `verification_status`: `VerificationStatus | None`; declaration `None`

### VisitResponse



- `id`: `UUID`
- `dog_id`: `UUID`
- `veterinarian_id`: `UUID | None`
- `veterinarian_name`: `str | None`
- `clinic_name`: `str | None`
- `clinic_address`: `str | None`
- `clinic_phone`: `str | None`
- `clinic_email`: `str | None`
- `veterinarian_registration_id`: `str | None`
- `visit_date`: `datetime | None`
- `reason_for_visit`: `str | None`
- `symptoms_reported`: `str | None`
- `diagnosis`: `str | None`
- `examination_findings`: `str | None`
- `tests_and_results`: `str | None`
- `treatments_prescribed`: `str | None`
- `medication_instructions`: `str | None`
- `follow_up_recommendations`: `str | None`
- `follow_up_appointment_date`: `date | None`
- `source`: `str`
- `verification_status`: `str`
- `created_at`: `datetime`
- `updated_at`: `datetime`

### VisitDocumentResponse



- `id`: `UUID`
- `original_filename`: `str`
- `content_type`: `str`
- `size_bytes`: `int`
- `created_at`: `datetime`


# Complete configuration reference

Environment prefix, load rules, derived properties and exact defaults come from backend/app/config.py. The secret default is intentionally described rather than printed as a usable secret. Runtime .env files are not read.

- `app_name` (`str`): `'AI-Assisted Dog Identification & Veterinary Support'`

- `version` (`str`): `'0.1.0'`

- `environment` (`str`): `'development'`

- `debug` (`bool`): `True`

- `host` (`str`): `'127.0.0.1'`

- `port` (`int`): `8000`

- `cors_origins` (`list[str]`): `['http://localhost:5173', 'http://127.0.0.1:5173']`

- `data_dir` (`Path`): `REPO_ROOT / 'uploads'`

- `session_ttl_seconds` (`int`): `3600`

- `max_upload_bytes` (`int`): `15 * 1024 * 1024`

- `registry_media_dir` (`Path`): `REPO_ROOT / 'registry_media'`

- `registry_media_orphan_ttl_seconds` (`int`): `24 * 3600`

- `private_pet_media_dir` (`Path`): `REPO_ROOT / 'private_pet_media'`

- `documents_dir` (`Path`): `REPO_ROOT / 'documents'`

- `database_url` (`str`): `f"sqlite:///{(REPO_ROOT / 'ivp.db').as_posix()}"`

- `auth_token_secret` (`str`): `[insecure development default; replace for deployment]`

- `detector_model` (`str`): `'PekingU/rtdetr_r50vd_coco_o365'`

- `detector_confidence_threshold` (`float`): `0.42`

- `segmenter_model` (`str`): `'facebook/sam2.1-hiera-tiny'`

- `crop_margin_fraction` (`float`): `0.08`

- `min_mask_quality` (`float`): `0.35`

- `min_subject_coverage` (`float`): `0.05`

- `model_cache_dir` (`Path`): `Path(__file__).resolve().parents[1] / '.cache' / 'hf'`

- `pose_model` (`str`): `'usyd-community/vitpose-plus-base'`

- `pose_dataset_index` (`int`): `3`

- `pose_keypoint_confidence_floor` (`float`): `0.35`

- `pose_min_confident_keypoints` (`int`): `6`

- `asymmetry_threshold` (`float`): `0.12`

- `colour_clusters` (`int`): `4`

- `colour_min_coverage` (`float`): `0.06`

- `depth_model` (`str`): `'depth-anything/Depth-Anything-V2-Small-hf'`

- `depth_enabled` (`bool`): `False`

- `foreshortening_threshold` (`float`): `0.35`

- `breed_checkpoint_path` (`Path`): `REPO_ROOT / 'models' / 'breed_classifier' / 'convnext_tiny_finetuned.pt'`

- `breed_top_k_alternatives` (`int`): `4`

- `ollama_base_url` (`str`): `'http://127.0.0.1:11434'`

- `ollama_model` (`str`): `'qwen2.5:7b-instruct-q4_K_M'`

- `triage_llm_model` (`str`): `'qwen2.5:3b-instruct-q4_K_M'`

- `embedding_model` (`str`): `'nomic-embed-text'`

- `ollama_timeout_seconds` (`float`): `120.0`

- `ollama_keep_alive` (`str`): `'60s'`

- `llm_temperature` (`float`): `0.1`

- `llm_seed` (`int`): `42`

- `vram_release_threshold_mb` (`int`): `512`

- `prefer_gpu` (`bool`): `True`

- `nominatim_base_url` (`str`): `'https://nominatim.openstreetmap.org'`

- `overpass_base_url` (`str`): `'https://overpass-api.de/api/interpreter'`

- `vet_contact_email` (`str`): `'dev@localhost.example'`

- `nominatim_min_interval_seconds` (`float`): `1.0`

- `overpass_min_interval_seconds` (`float`): `1.0`

- `vet_search_radii_km` (`tuple[float, ...]`): `(5.0, 15.0, 50.0)`

- `vet_min_results_before_stopping` (`int`): `3`

- `vet_max_results` (`int`): `20`

- `vet_cache_ttl_seconds` (`int`): `7 * 24 * 3600`

- `vet_geocode_cache_ttl_seconds` (`int`): `30 * 24 * 3600`

- `vet_coordinate_precision` (`int`): `3`

- Derived member `upload_dir`: return self.data_dir


# Schema migration history

Migration ancestry is extracted from the files, not inferred from filenames. Some historical filenames resemble duplicate revisions; use the revision values. Current head is determined by the graph.

Source graph head(s): `f0a1b2c3d4e5`.

## 1d8c4a2e6f9b_create_medications_table.py

create medications table

Revision ID: 1d8c4a2e6f9b
Revises: 9f3e5d7b1c2a
Create Date: 2026-10-21 00:00:00.000000

Revision `1d8c4a2e6f9b`; parent `9f3e5d7b1c2a`.

- op.create_table(
- op.create_index('ix_medications_dog_id', 'medications', ['dog_id'])
- op.create_index('ix_medications_visit_id', 'medications', ['visit_id'])
- op.drop_index('ix_medications_visit_id', table_name='medications')
- op.drop_index('ix_medications_dog_id', table_name='medications')
- op.drop_table('medications')

## 4c8f2a9e6d1b_create_document_scan_tables.py

create document scan tables

Revision ID: 4c8f2a9e6d1b
Revises: 6b2d8e4a0f3c
Create Date: 2026-10-22 00:00:00.000000

Revision `4c8f2a9e6d1b`; parent `6b2d8e4a0f3c`.

- op.create_table(
- op.create_index(
- op.create_table(
- op.create_index(op.f("ix_scan_pages_scan_id"), "scan_pages", ["scan_id"], unique=False)
- op.create_index(op.f("ix_scan_pages_dog_id"), "scan_pages", ["dog_id"], unique=False)
- op.create_index(op.f("ix_scan_pages_sha256"), "scan_pages", ["sha256"], unique=False)
- op.drop_index(op.f("ix_scan_pages_sha256"), table_name="scan_pages")
- op.drop_index(op.f("ix_scan_pages_dog_id"), table_name="scan_pages")
- op.drop_index(op.f("ix_scan_pages_scan_id"), table_name="scan_pages")
- op.drop_table("scan_pages")
- op.drop_index(op.f("ix_document_scans_dog_id"), table_name="document_scans")
- op.drop_table("document_scans")

## 5fdd28feb7ee_add_vet_location_cache_tables.py

add vet location cache tables

Revision ID: 5fdd28feb7ee
Revises: c05eaefd4197
Create Date: 2026-09-10 00:25:41.486690

Revision `5fdd28feb7ee`; parent `c05eaefd4197`.

- op.create_table('vet_clinic_search_cache',
- op.create_table('vet_geocode_cache',
- op.drop_table('vet_geocode_cache')
- op.drop_table('vet_clinic_search_cache')

## 6b2d8e4a0f3c_create_assessments_table.py

create assessments table

Revision ID: 6b2d8e4a0f3c
Revises: 1d8c4a2e6f9b
Create Date: 2026-10-21 00:00:00.000000

Revision `6b2d8e4a0f3c`; parent `1d8c4a2e6f9b`.

- op.create_table(
- op.create_index(
- op.drop_index(op.f("ix_assessments_dog_id"), table_name="assessments")
- op.drop_table("assessments")

## 7a1c9f3d5b2e_create_dogs_table.py

create dogs table

Revision ID: 7a1c9f3d5b2e
Revises: 5fdd28feb7ee
Create Date: 2026-10-21 00:00:00.000000

Revision `7a1c9f3d5b2e`; parent `5fdd28feb7ee`.

- op.create_table(
- op.drop_table('dogs')

## 8f4d2c6a1e9b_add_visit_id_to_extractions.py

add visit_id to extractions

Revision ID: 8f4d2c6a1e9b
Revises: b7e3d9f2a1c4
Create Date: 2026-10-22 00:00:00.000000

Revision `8f4d2c6a1e9b`; parent `b7e3d9f2a1c4`.

- batch_op.add_column(sa.Column("visit_id", sa.Uuid(), nullable=True))
- batch_op.create_foreign_key(
- op.create_index(op.f("ix_extractions_visit_id"), "extractions", ["visit_id"], unique=False)
- op.drop_index(op.f("ix_extractions_visit_id"), table_name="extractions")
- batch_op.drop_constraint("fk_extractions_visit_id_visits", type_="foreignkey")
- batch_op.drop_column("visit_id")

## 9f3e5d7b1c2a_create_visit_tables.py

create visit, document and audit tables

Revision ID: 9f3e5d7b1c2a
Revises: 7a1c9f3d5b2e
Create Date: 2026-10-21 00:00:00.000000

Revision `9f3e5d7b1c2a`; parent `7a1c9f3d5b2e`.

- op.create_table(
- op.create_index('ix_visits_dog_id', 'visits', ['dog_id'])
- op.create_table(
- op.create_index('ix_visit_documents_visit_id', 'visit_documents', ['visit_id'])
- op.create_index('ix_visit_documents_dog_id', 'visit_documents', ['dog_id'])
- op.create_index('ix_visit_documents_sha256', 'visit_documents', ['sha256'])
- op.create_table(
- op.create_index('ix_visit_audit_visit_id', 'visit_audit', ['visit_id'])
- op.drop_index('ix_visit_audit_visit_id', table_name='visit_audit')
- op.drop_table('visit_audit')
- op.drop_index('ix_visit_documents_sha256', table_name='visit_documents')
- op.drop_index('ix_visit_documents_dog_id', table_name='visit_documents')
- op.drop_index('ix_visit_documents_visit_id', table_name='visit_documents')
- op.drop_table('visit_documents')
- op.drop_index('ix_visits_dog_id', table_name='visits')
- op.drop_table('visits')

## a1b2c3d4e5f6_add_private_assistant_checks.py

Persist assistant results against the selected private profile.

Revision `b7c8d9e0f1a2`; parent `f8a9b0c1d2e3`.

- op.create_table("private_assistant_checks",
- op.create_index("ix_private_assistant_checks_private_dog_id", "private_assistant_checks", ["private_dog_id"])
- op.drop_index("ix_private_assistant_checks_private_dog_id", table_name="private_assistant_checks")
- op.drop_table("private_assistant_checks")

## a1b2c3d4e5f6_create_mood_entries_table.py

create mood_entries table

Revision ID: a1b2c3d4e5f6
Revises: e5a7c3d9f1b4
Create Date: 2026-10-22 00:00:00.000000

Revision `a1b2c3d4e5f6`; parent `e5a7c3d9f1b4`.

- op.create_table(
- op.create_index("ix_mood_entries_dog_id", "mood_entries", ["dog_id"])
- op.drop_index("ix_mood_entries_dog_id", table_name="mood_entries")
- op.drop_table("mood_entries")

## a6b7c8d9e0f1_add_registry_governance.py

Add durable moderation reports and governance audit events.

Revision `a6b7c8d9e0f1`; parent `f1a2b3c4d5e6`.

- op.create_table(
- op.create_index(
- op.create_table(
- op.create_index("ix_registry_audit_events_subject", "registry_audit_events", ["subject_type", "subject_id"])
- op.drop_index("ix_registry_audit_events_subject", table_name="registry_audit_events")
- op.drop_table("registry_audit_events")
- op.drop_index("ix_registry_abuse_reports_subject", table_name="registry_abuse_reports")
- op.drop_table("registry_abuse_reports")

## a7b8c9d0e1f2_add_owner_accounts_and_private_dogs.py

Add owner accounts and private dog profiles.

The data migration creates one owner account and one private dog for every legacy dog
row. Credentials are copied as password hashes, never as plaintext. Existing routes still
use the legacy table until later plan parts migrate their dependencies.

Revision `a7b8c9d0e1f2`; parent `d2e3f4a5b6c7`.

- op.create_table(
- op.create_index("ix_owner_accounts_login_id", "owner_accounts", ["login_id"])
- op.create_table(
- op.create_index("ix_private_dogs_owner_account_id", "private_dogs", ["owner_account_id"])
- op.create_index("ix_private_dogs_legacy_dog_id", "private_dogs", ["legacy_dog_id"])
- op.create_table(
- op.create_index("ix_private_dog_members_private_dog_id", "private_dog_members", ["private_dog_id"])
- op.create_index("ix_private_dog_members_owner_account_id", "private_dog_members", ["owner_account_id"])
- op.create_table(
- op.create_index("ix_private_dog_photos_private_dog_id", "private_dog_photos", ["private_dog_id"])
- op.drop_index("ix_private_dog_photos_private_dog_id", table_name="private_dog_photos")
- op.drop_table("private_dog_photos")
- op.drop_index("ix_private_dog_members_owner_account_id", table_name="private_dog_members")
- op.drop_index("ix_private_dog_members_private_dog_id", table_name="private_dog_members")
- op.drop_table("private_dog_members")
- op.drop_index("ix_private_dogs_legacy_dog_id", table_name="private_dogs")
- op.drop_index("ix_private_dogs_owner_account_id", table_name="private_dogs")
- op.drop_table("private_dogs")
- op.drop_index("ix_owner_accounts_login_id", table_name="owner_accounts")
- op.drop_table("owner_accounts")

## b1c2d3e4f5a6_add_registry_followers_and_naming.py

Add passwordless registry followers and first-finder naming governance.

Revision `b1c2d3e4f5a6`; parent `a7b8c9d0e1f2`.

- batch.add_column(sa.Column("name_locked", sa.Boolean(), nullable=False, server_default=sa.false()))
- batch.add_column(sa.Column("name_claimed_by_contributor_id", sa.Uuid(), nullable=True))
- batch.add_column(sa.Column("name_claimed_at", sa.DateTime(), nullable=True))
- batch.create_foreign_key(
- batch.create_index("ix_registry_dogs_name_claimed_by_contributor_id", ["name_claimed_by_contributor_id"])
- op.create_table(
- op.create_index("ix_registry_follower_subscriptions_dog_id", "registry_follower_subscriptions", ["dog_id"])
- op.create_index("ix_registry_follower_subscriptions_token_hash", "registry_follower_subscriptions", ["token_hash"])
- op.create_table(
- op.create_index("ix_registry_name_correction_requests_dog_id", "registry_name_correction_requests", ["dog_id"])
- op.drop_index("ix_registry_name_correction_requests_dog_id", table_name="registry_name_correction_requests")
- op.drop_table("registry_name_correction_requests")
- op.drop_index("ix_registry_follower_subscriptions_token_hash", table_name="registry_follower_subscriptions")
- op.drop_index("ix_registry_follower_subscriptions_dog_id", table_name="registry_follower_subscriptions")
- op.drop_table("registry_follower_subscriptions")
- batch.drop_index("ix_registry_dogs_name_claimed_by_contributor_id")
- batch.drop_constraint("fk_registry_dogs_name_claim_contributor", type_="foreignkey")
- batch.drop_column("name_claimed_at")
- batch.drop_column("name_claimed_by_contributor_id")
- batch.drop_column("name_locked")

## b7e3d9f2a1c4_create_extractions_table.py

create extractions table

Revision ID: b7e3d9f2a1c4
Revises: 4c8f2a9e6d1b
Create Date: 2026-10-22 00:00:00.000000

Revision `b7e3d9f2a1c4`; parent `4c8f2a9e6d1b`.

- op.create_table(
- op.create_index(op.f("ix_extractions_scan_id"), "extractions", ["scan_id"], unique=True)
- op.create_index(op.f("ix_extractions_dog_id"), "extractions", ["dog_id"], unique=False)
- op.drop_index(op.f("ix_extractions_dog_id"), table_name="extractions")
- op.drop_index(op.f("ix_extractions_scan_id"), table_name="extractions")
- op.drop_table("extractions")

## b8c9d0e1f2a3_add_registry_descriptor_version.py

Version registry descriptors so incompatible vectors are ignored safely.

Revision `b8c9d0e1f2a3`; parent `f2b6d0a4c8e1`.

- op.add_column(
- op.drop_column("registry_dog_photos", "descriptor_version")

## c05eaefd4197_baseline_empty_schema.py

baseline - empty schema

Revision ID: c05eaefd4197
Revises: 
Create Date: 2026-08-28 20:58:52.437107

Revision `c05eaefd4197`; parent `None`.



## c1d2e3f4a5b6_add_private_passport_records.py

Add private passport events, reminders, and explicit sharing state.

Revision `c1d2e3f4a5b6`; parent `b1c2d3e4f5a6`.

- batch.add_column(sa.Column("sharing_mode", sa.String(), nullable=False, server_default="private"))
- op.create_table(
- op.create_index("ix_private_dog_care_events_private_dog_id", "private_dog_care_events", ["private_dog_id"])
- op.create_table(
- op.create_index("ix_private_dog_reminders_private_dog_id", "private_dog_reminders", ["private_dog_id"])
- op.drop_index("ix_private_dog_reminders_private_dog_id", table_name="private_dog_reminders")
- op.drop_table("private_dog_reminders")
- op.drop_index("ix_private_dog_care_events_private_dog_id", table_name="private_dog_care_events")
- op.drop_table("private_dog_care_events")
- batch.drop_column("sharing_mode")

## c7e4a1b2d3f0_add_registry_photo_embeddings.py

Store visual descriptors for registry photo retrieval.

Revision `c7e4a1b2d3f0`; parent `f2b6d0a4c8e1`.

- op.add_column("registry_dog_photos", sa.Column("embedding_json", sa.Text(), nullable=True))
- op.drop_column("registry_dog_photos", "embedding_json")

## c8d9e0f1a2b3_add_private_photo_analysis_provenance.py

Persist private-pet photo primary state and AI provenance.

Revision `c8d9e0f1a2b3`; parent `b7c8d9e0f1a2`.

- batch.add_column(sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()))
- batch.add_column(sa.Column("analysis_state", sa.String(), nullable=False, server_default="pending"))
- batch.add_column(sa.Column("analysis_id", sa.String(), nullable=True))
- batch.add_column(sa.Column("analysis_payload", sa.JSON(), nullable=True))
- batch.add_column(sa.Column("ai_breed", sa.String(), nullable=True))
- batch.add_column(sa.Column("ai_decision", sa.String(), nullable=True))
- batch.add_column(sa.Column("owner_confirmed_breed", sa.String(), nullable=True))
- batch.add_column(sa.Column("owner_confirmed_at", sa.DateTime(), nullable=True))
- batch.drop_column("owner_confirmed_at")
- batch.drop_column("owner_confirmed_breed")
- batch.drop_column("ai_decision")
- batch.drop_column("ai_breed")
- batch.drop_column("analysis_payload")
- batch.drop_column("analysis_id")
- batch.drop_column("analysis_state")
- batch.drop_column("is_primary")

## c9d0e1f2a3b4_merge_governance_and_descriptor_heads.py

Merge the governance and descriptor-version migration heads.

Revision `c9d0e1f2a3b4`; parent `('a6b7c8d9e0f1', 'b8c9d0e1f2a3')`.



## d1f4a8c2e6b0_create_shared_registry.py

Create shared street-dog registry entities.

Revision ID: d1f4a8c2e6b0
Revises: e5a7c3d9f1b4

Revision `d1f4a8c2e6b0`; parent `e5a7c3d9f1b4`.

- op.create_table(
- op.create_table(
- op.create_index("ix_registry_dogs_public_code", "registry_dogs", ["public_code"])
- op.create_table(
- op.create_index("ix_dog_aliases_dog_id", "dog_aliases", ["dog_id"])
- op.create_table(
- op.create_index("ix_sightings_dog_id", "sightings", ["dog_id"])
- op.create_index("ix_sightings_contributor_id", "sightings", ["contributor_id"])
- op.create_table(
- op.create_index("ix_registry_dog_photos_dog_id", "registry_dog_photos", ["dog_id"])
- op.create_index("ix_registry_dog_photos_sighting_id", "registry_dog_photos", ["sighting_id"])
- op.create_index("ix_registry_dog_photos_sha256", "registry_dog_photos", ["sha256"])
- op.create_table(
- op.create_index("ix_registry_care_events_dog_id", "registry_care_events", ["dog_id"])
- op.create_table(
- op.create_index(
- op.create_index(
- op.drop_index("ix_registry_dog_legacy_links_registry_dog_id", table_name="registry_dog_legacy_links")
- op.drop_index("ix_registry_dog_legacy_links_legacy_dog_id", table_name="registry_dog_legacy_links")
- op.drop_table("registry_dog_legacy_links")
- op.drop_index("ix_registry_care_events_dog_id", table_name="registry_care_events")
- op.drop_table("registry_care_events")
- op.drop_index("ix_registry_dog_photos_sha256", table_name="registry_dog_photos")
- op.drop_index("ix_registry_dog_photos_sighting_id", table_name="registry_dog_photos")
- op.drop_index("ix_registry_dog_photos_dog_id", table_name="registry_dog_photos")
- op.drop_table("registry_dog_photos")
- op.drop_index("ix_sightings_contributor_id", table_name="sightings")
- op.drop_index("ix_sightings_dog_id", table_name="sightings")
- op.drop_table("sightings")
- op.drop_index("ix_dog_aliases_dog_id", table_name="dog_aliases")
- op.drop_table("dog_aliases")
- op.drop_index("ix_registry_dogs_public_code", table_name="registry_dogs")
- op.drop_table("registry_dogs")
- op.drop_table("contributors")

## d2e3f4a5b6c7_add_registry_assistant_checks.py

Persist completed care-assistant checks on shared registry passports.

Revision `d2e3f4a5b6c7`; parent `c9d0e1f2a3b4`.

- op.create_table(
- op.create_index(
- op.drop_index("ix_registry_assistant_checks_registry_dog_id", table_name="registry_assistant_checks")
- op.drop_table("registry_assistant_checks")

## d9e0f1a2b3c4_add_pet_dog_mood_entries.py

Add profile-scoped, explicitly timed PetDog mood observations.

Revision `d9e0f1a2b3c4`; parent `c8d9e0f1a2b3`.

- op.create_table(
- op.create_index(
- op.create_index(
- op.drop_index("ix_private_dog_moods_dog_time", table_name="private_dog_mood_entries")
- op.drop_index(
- op.drop_table("private_dog_mood_entries")

## e0f1a2b3c4d5_add_private_veterinary_access_and_records.py

Add veterinarian accounts, owner grants, and private veterinary records.

Revision `e0f1a2b3c4d5`; parent `d9e0f1a2b3c4`.

- op.create_table(
- op.create_index("ix_veterinarian_accounts_login_id", "veterinarian_accounts", ["login_id"], unique=True)
- op.create_table(
- op.create_index("ix_private_dog_veterinarian_access_private_dog_id", "private_dog_veterinarian_access", ["private_dog_id"])
- op.create_index("ix_private_dog_veterinarian_access_veterinarian_account_id", "private_dog_veterinarian_access", ["veterinarian_account_id"])
- op.create_table(
- op.create_index("ix_private_dog_veterinary_records_private_dog_id", "private_dog_veterinary_records", ["private_dog_id"])
- op.create_index("ix_private_dog_veterinary_records_veterinarian_account_id", "private_dog_veterinary_records", ["veterinarian_account_id"])
- op.drop_index("ix_private_dog_veterinary_records_veterinarian_account_id", table_name="private_dog_veterinary_records")
- op.drop_index("ix_private_dog_veterinary_records_private_dog_id", table_name="private_dog_veterinary_records")
- op.drop_table("private_dog_veterinary_records")
- op.drop_index("ix_private_dog_veterinarian_access_veterinarian_account_id", table_name="private_dog_veterinarian_access")
- op.drop_index("ix_private_dog_veterinarian_access_private_dog_id", table_name="private_dog_veterinarian_access")
- op.drop_table("private_dog_veterinarian_access")
- op.drop_index("ix_veterinarian_accounts_login_id", table_name="veterinarian_accounts")
- op.drop_table("veterinarian_accounts")

## e5a7c3d9f1b4_create_veterinarian_tables.py

create veterinarians, vet_reviews and treatment_outcomes; link visits to veterinarians

Revision ID: e5a7c3d9f1b4
Revises: 8f4d2c6a1e9b
Create Date: 2026-10-22 00:00:00.000000

Revision `e5a7c3d9f1b4`; parent `8f4d2c6a1e9b`.

- op.create_table(
- op.create_index(
- op.create_table(
- op.create_index(op.f("ix_vet_reviews_veterinarian_id"), "vet_reviews", ["veterinarian_id"], unique=False)
- op.create_index(op.f("ix_vet_reviews_dog_id"), "vet_reviews", ["dog_id"], unique=False)
- op.create_index(op.f("ix_vet_reviews_visit_id"), "vet_reviews", ["visit_id"], unique=False)
- op.create_table(
- op.create_index(op.f("ix_treatment_outcomes_visit_id"), "treatment_outcomes", ["visit_id"], unique=False)
- op.create_index(op.f("ix_treatment_outcomes_dog_id"), "treatment_outcomes", ["dog_id"], unique=False)
- batch_op.add_column(sa.Column("veterinarian_id", sa.Uuid(), nullable=True))
- batch_op.create_foreign_key(
- op.create_index(op.f("ix_visits_veterinarian_id"), "visits", ["veterinarian_id"], unique=False)
- op.drop_index(op.f("ix_visits_veterinarian_id"), table_name="visits")
- batch_op.drop_constraint("fk_visits_veterinarian_id_veterinarians", type_="foreignkey")
- batch_op.drop_column("veterinarian_id")
- op.drop_index(op.f("ix_treatment_outcomes_dog_id"), table_name="treatment_outcomes")
- op.drop_index(op.f("ix_treatment_outcomes_visit_id"), table_name="treatment_outcomes")
- op.drop_table("treatment_outcomes")
- op.drop_index(op.f("ix_vet_reviews_visit_id"), table_name="vet_reviews")
- op.drop_index(op.f("ix_vet_reviews_dog_id"), table_name="vet_reviews")
- op.drop_index(op.f("ix_vet_reviews_veterinarian_id"), table_name="vet_reviews")
- op.drop_table("vet_reviews")
- op.drop_index(op.f("ix_veterinarians_registration_id"), table_name="veterinarians")
- op.drop_table("veterinarians")

## e7f8a9b0c1d2_add_lost_dog_cases.py

Add selective-public lost dog cases and audit history.

Revision `e7f8a9b0c1d2`; parent `c1d2e3f4a5b6`.

- op.create_table(
- op.create_index("ix_lost_dog_cases_private_dog_id", "lost_dog_cases", ["private_dog_id"])
- op.create_index("ix_lost_dog_cases_public_code", "lost_dog_cases", ["public_code"])
- op.create_index("ix_lost_dog_cases_status", "lost_dog_cases", ["status"])
- op.create_table(
- op.create_index("ix_lost_dog_case_audit_case_id", "lost_dog_case_audit", ["case_id"])
- op.drop_index("ix_lost_dog_case_audit_case_id", table_name="lost_dog_case_audit")
- op.drop_table("lost_dog_case_audit")
- op.drop_index("ix_lost_dog_cases_status", table_name="lost_dog_cases")
- op.drop_index("ix_lost_dog_cases_public_code", table_name="lost_dog_cases")
- op.drop_index("ix_lost_dog_cases_private_dog_id", table_name="lost_dog_cases")
- op.drop_table("lost_dog_cases")

## e8f1b2c3d4a5_add_human_match_review.py

Add human identity review and append-only audit records.

Revision `e8f1b2c3d4a5`; parent `c7e4a1b2d3f0`.

- batch.add_column(sa.Column("merged_into_dog_id", sa.Uuid(), nullable=True))
- batch.create_foreign_key(
- op.create_index("ix_registry_dogs_merged_into_dog_id", "registry_dogs", ["merged_into_dog_id"])
- op.create_table(
- op.create_index("ix_registry_match_decisions_photo_id", "registry_match_decisions", ["photo_id"])
- op.create_index(
- op.create_table(
- op.create_index("ix_registry_match_audit_events_photo_id", "registry_match_audit_events", ["photo_id"])
- op.create_index("ix_registry_match_audit_events_source_dog_id", "registry_match_audit_events", ["source_dog_id"])
- op.create_index("ix_registry_match_audit_events_target_dog_id", "registry_match_audit_events", ["target_dog_id"])
- op.drop_index("ix_registry_match_audit_events_target_dog_id", table_name="registry_match_audit_events")
- op.drop_index("ix_registry_match_audit_events_source_dog_id", table_name="registry_match_audit_events")
- op.drop_index("ix_registry_match_audit_events_photo_id", table_name="registry_match_audit_events")
- op.drop_table("registry_match_audit_events")
- op.drop_index("ix_registry_match_decisions_candidate_dog_id", table_name="registry_match_decisions")
- op.drop_index("ix_registry_match_decisions_photo_id", table_name="registry_match_decisions")
- op.drop_table("registry_match_decisions")
- op.drop_index("ix_registry_dogs_merged_into_dog_id", table_name="registry_dogs")
- batch.drop_constraint("fk_registry_dogs_merged_into_dog_id", type_="foreignkey")
- batch.drop_column("merged_into_dog_id")

## f0a1b2c3d4e5_add_private_photo_identity_checks.py

Persist per-pet visual identity comparison results for private photos.

Revision `f0a1b2c3d4e5`; parent `e0f1a2b3c4d5`.

- batch.add_column(sa.Column("identity_embedding_json", sa.Text(), nullable=True))
- batch.add_column(sa.Column("identity_state", sa.String(), nullable=False, server_default="no_reference"))
- batch.add_column(sa.Column("identity_score", sa.Float(), nullable=True))
- batch.add_column(sa.Column("identity_reference_photo_id", sa.Uuid(), nullable=True))
- batch.add_column(sa.Column("identity_checked_at", sa.DateTime(), nullable=True))
- batch.add_column(sa.Column("identity_user_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()))
- batch.create_foreign_key("fk_private_photo_identity_reference", "private_dog_photos", ["identity_reference_photo_id"], ["id"])
- batch.drop_constraint("fk_private_photo_identity_reference", type_="foreignkey")
- batch.drop_column("identity_user_confirmed")
- batch.drop_column("identity_checked_at")
- batch.drop_column("identity_reference_photo_id")
- batch.drop_column("identity_score")
- batch.drop_column("identity_state")
- batch.drop_column("identity_embedding_json")

## f1a2b3c4d5e6_add_registry_health_observations.py

Add traceable visual health observations to the shared registry.

Revision ID: f1a2b3c4d5e6
Revises: e8f1b2c3d4a5

Revision `f1a2b3c4d5e6`; parent `e8f1b2c3d4a5`.

- op.create_table(
- op.create_index(
- op.create_index(
- op.create_index(
- op.create_index(
- op.create_table(
- op.create_index(
- op.drop_index(
- op.drop_table("registry_health_observation_reviews")
- op.drop_index(
- op.drop_index(
- op.drop_index(
- op.drop_index(
- op.drop_table("registry_health_observations")

## f2b6d0a4c8e1_merge_registry_and_mood_heads.py

Merge the existing mood and registry migration heads.

Revision `f2b6d0a4c8e1`; parent `('a1b2c3d4e5f6', 'd1f4a8c2e6b0')`.



## f8a9b0c1d2e3_add_found_reports_and_notifications.py

Add found reports, advisory lost-case candidates, and safe notifications.

Revision `f8a9b0c1d2e3`; parent `e7f8a9b0c1d2`.

- op.create_table("found_dog_reports",
- op.create_index("ix_found_dog_reports_public_code", "found_dog_reports", ["public_code"])
- op.create_table("found_dog_photos",
- op.create_index("ix_found_dog_photos_report_id", "found_dog_photos", ["report_id"])
- op.create_index("ix_found_dog_photos_sha256", "found_dog_photos", ["sha256"])
- op.create_table(table, sa.Column("id", sa.Uuid(), nullable=False), sa.Column("report_id", sa.Uuid(), nullable=False), sa.Column(fk, sa.Uuid(), nullable=False), sa.Column("state", sa.String(), nullable=False), sa.Column("score", sa.Float(), nullable=True), sa.Column("review_status", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.ForeignKeyConstraint(["report_id"], ["found_dog_reports.id"]), sa.ForeignKeyConstraint([fk], ["lost_dog_cases.id"]), sa.PrimaryKeyConstraint("id"))
- op.create_table(table, sa.Column("id", sa.Uuid(), nullable=False), sa.Column(fk, sa.Uuid(), nullable=False), sa.Column("report_id", sa.Uuid(), nullable=False), sa.Column("state", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.ForeignKeyConstraint([fk], ["lost_dog_cases.id"]), sa.ForeignKeyConstraint(["report_id"], ["found_dog_reports.id"]), sa.PrimaryKeyConstraint("id"))
- op.create_index(f"ix_{table}_report_id", table, ["report_id"])
- op.create_index(f"ix_{table}_{fk}", table, [fk])
- op.drop_index(f"ix_{table}_{fk}", table_name=table)
- op.drop_index(f"ix_{table}_report_id", table_name=table)
- op.drop_table(table)
- op.drop_index("ix_found_dog_photos_sha256", table_name="found_dog_photos")
- op.drop_index("ix_found_dog_photos_report_id", table_name="found_dog_photos")
- op.drop_table("found_dog_photos")
- op.drop_index("ix_found_dog_reports_public_code", table_name="found_dog_reports")
- op.drop_table("found_dog_reports")


# Backend module-by-module implementation map

The complete first-party Python application module map follows. Module docstrings are source explanations; exported classes/functions locate the code. Empty package initializers are included in the file manifest instead.

## backend/app/__init__.py

Backend application package.

Provides constants or package exports.

## backend/app/accounts/__init__.py

Owner accounts and private-dog profiles.

Provides constants or package exports.

## backend/app/accounts/models.py

Authenticated owners and their private dog profiles.

Defined symbols: `OwnerAccount`, `PrivateDog`, `PrivateDogMember`, `PrivateDogPhoto`, `PrivateDogCareEvent`, `PrivateDogReminder`, `LostDogCase`, `LostDogCaseAudit`.

## backend/app/accounts/schemas.py

Owner-account and private-dog API contracts.

Defined symbols: `OwnerRegister`, `OwnerLogin`, `PrivateDogCreate`, `PrivateDogUpdate`, `OwnerProfile`, `PrivateDogProfile`, `PrivateCareEventCreate`, `PrivateReminderCreate`, `PrivateReminderUpdate`, `LostDogCaseCreate`, `LostDogCaseUpdate`, `PrivateDogMemberCreate`, `PrivateDogMemberProfile`, `PrivatePhotoAnalysisUpdate`, `PrivatePhotoBreedUpdate`.

## backend/app/accounts/storage.py

Privacy-clean durable storage for private-pet photos.

Defined symbols: `PrivatePetMediaError`, `PrivatePetMediaStore`.

## backend/app/api/analysis.py

Analysis endpoints: upload, poll, stream progress, delete.

Defined symbols: `_job_response`, `create_analysis`, `get_analysis`, `get_overlay`, `choose_subject`, `delete_analysis`, `stream_progress`.

## backend/app/api/assessments.py

Assessment endpoints. Master prompt Task 2.5.

Defined symbols: `_assessment_response`, `_get_owned_assessment`, `list_assessments`, `get_assessment`.

## backend/app/api/dogs.py

Dog account and profile endpoints. Master prompt Task 2.1.

Defined symbols: `_unauthorized`, `get_current_dog`, `get_optional_current_dog`, `_profile`, `_clean`, `register`, `login`, `me`, `update_me`.

## backend/app/api/extractions.py

Structured extraction endpoints. Master prompt Task 3.3.

Defined symbols: `_problem`, `_get_owned_scan`, `_get_owned_extraction`, `_extraction_response`, `_scan_ocr_text`, `create_extraction`, `get_extraction`, `update_extraction`, `confirm_extraction`, `cancel_extraction`.

## backend/app/api/governance.py

Public abuse-report intake for the shared registry.

Defined symbols: `AbuseReportCreate`, `report_abuse`, `report_status`.

## backend/app/api/health.py

Health and version endpoints.

Defined symbols: `health`, `version`, `metrics`.

## backend/app/api/integration.py

Part 14 integration contract.

Defined symbols: `integration_contract`.

## backend/app/api/lost_found.py

Public found-dog reports with conservative, reviewable lost-case matching.

Defined symbols: `_report_payload`, `create_found_report`, `get_found_report`, `get_found_report_photo`.

## backend/app/api/medications.py

Medication endpoints. Master prompt Task 2.4.

Defined symbols: `_clean`, `_dedup_key`, `_needs_review`, `_medication_response`, `_get_owned_medication`, `_validate_associations`, `_raise_if_duplicate`, `create_medication`, `list_medications`, `current_medications`, `get_medication`, `update_medication`.

## backend/app/api/moods.py

Mood tracking endpoints. Scoped to the authenticated dog via ``get_current_dog``.

Defined symbols: `_clean`, `_response`, `list_moods`, `upsert_today`.

## backend/app/api/owners.py

Owner accounts and multi-profile private-dog management.

Defined symbols: `_unauthorized`, `get_current_owner`, `get_optional_current_owner`, `_clean`, `_owner_profile`, `_private_profile`, `_private_photo`, `_private_identity_check`, `_owner_dog`, `register_owner`, `login_owner`, `owner_me`, `list_private_dogs`, `create_private_dog`, `update_private_dog`, `archive_private_dog`, `add_private_dog_member`, `list_private_dog_members`, `check_private_dog_photo_identity`, `upload_private_dog_photo`, `set_primary_private_dog_photo`, `save_private_dog_photo_analysis`, `confirm_private_dog_photo_breed`, `get_private_dog_photo`, `_timeline_row`, `_private_timeline`, `private_dog_passport`, `private_dog_timeline`, `list_private_dog_moods`, `add_private_dog_mood`, `add_private_care_event`, `add_private_reminder`, `update_private_reminder`, `_case_payload`, `_owner_case`, `_validate_case_photos`, `create_lost_case`, `list_lost_cases`, `update_lost_case`, `public_lost_case`, `public_lost_case_photo`, `list_lost_case_notifications`.

## backend/app/api/private_veterinarians.py

Owner-granted veterinarian access to private PetDog records.

Defined symbols: `_clean`, `_record_response`, `_current_veterinarian`, `register_veterinarian`, `login_veterinarian`, `list_granted_pets`, `_vet_grant`, `add_veterinarian_report`, `veterinarian_pet_records`, `veterinarian_pet_assistant_history`, `grant_veterinarian`, `list_veterinarian_grants`, `revoke_veterinarian`, `owner_veterinary_records`, `owner_visit_completed`.

## backend/app/api/progress.py

Pipeline metadata endpoint.

Defined symbols: `pipeline_stages`.

## backend/app/api/registry.py

Anonymous-safe street-dog photo and sighting intake (Part 3).

Defined symbols: `_problem`, `_follow_hash`, `_contributor_for_legacy_dog`, `_public_code`, `_rank_matches`, `_match_state`, `_visible_match_candidates`, `_health_observation_dict`, `_health_observation_comparisons`, `_registry_timeline`, `_prepare_registry_image`, `search_registry_dogs`, `registry_profile`, `follow_registry_dog`, `_follow_subscription`, `get_follow_subscription`, `update_follow_subscription`, `revoke_follow_subscription`, `claim_registry_dog_name`, `add_registry_dog_alias`, `request_registry_name_correction`, `registry_care_summary`, `health_observation_escalation`, `create_health_observation`, `create_health_observation_batch`, `review_health_observation_endpoint`, `create_sighting`, `match_registry_photo`, `registry_photo`, `compare_match_candidates`, `decide_match`, `merge_dogs`, `split_dog`.

## backend/app/api/scans.py

Document scanning endpoints. Master prompt Task 3.2.

Defined symbols: `_problem`, `_detect_image_type`, `_scan_summary`, `_scan_response`, `_get_owned_scan`, `create_scan`, `list_scans`, `get_scan`, `download_page`.

## backend/app/api/triage.py

Triage conversation endpoints. PROJECT_ROADMAP.md Part 9.

Defined symbols: `CreateSessionRequest`, `EmergencyScreenRequest`, `AnswerRequest`, `OpenTextRequest`, `_bad_request`, `_require`, `_authorize`, `_persist_assessment`, `_state`, `create_session`, `get_session`, `submit_screen`, `submit_open_text`, `submit_answer`.

## backend/app/api/vet.py

Veterinary location endpoints. PROJECT_ROADMAP.md Part 10.

Defined symbols: `get_location_provider`, `GeocodeRequest`, `ClinicSearchRequest`, `_unavailable`, `geocode`, `find_clinics`.

## backend/app/api/veterinarians.py

Veterinarian profiles, owner ratings and effectiveness summaries. Master prompt Task 3.5.

Defined symbols: `_clean`, `_vet_response`, `_review_response`, `_review_public`, `_get_vet`, `_get_own_review`, `_build_summary`, `create_veterinarian`, `list_veterinarians`, `match`, `get_veterinarian`, `update_veterinarian`, `create_review`, `update_review`, `delete_review`.

## backend/app/api/visits.py

Veterinary visit history endpoints. Master prompt Task 2.3.

Defined symbols: `_clean`, `_visit_response`, `_record_audit`, `_next_created_at`, `_get_owned_visit`, `create_visit`, `list_visits`, `get_visit`, `update_visit`, `upload_document`, `download_document`, `_outcome_response`, `create_outcome`, `list_outcomes`, `update_outcome`, `delete_outcome`.

## backend/app/assessments/__init__.py

Registers the assessment table on Base.metadata.

Provides constants or package exports.

## backend/app/assessments/context.py

The shared medical context for AI Assist. Master prompt Task 2.6.

Defined symbols: `age_group_for`, `_recent_visits`, `_current_medications`, `_recent_assessments`, `gather_dog_context`, `gather_private_dog_context`, `_bounded`, `_temporal_status`.

## backend/app/assessments/models.py

AI symptom assessments. Master prompt Task 2.5.

Defined symbols: `Assessment`, `PrivateAssistantCheck`.

## backend/app/assessments/schemas.py

Assessment response contracts. Master prompt Task 2.5.

Defined symbols: `AssessmentResponse`.

## backend/app/config.py

Application configuration.

Defined symbols: `Settings`, `get_settings`.

## backend/app/cv/__init__.py

Computer-vision model wrappers and geometry helpers.

Provides constants or package exports.

## backend/app/cv/breed_classifier.py

Part 6 task 12: load the trained, calibrated checkpoint and run it at inference time.

Defined symbols: `logits_to_output`, `BreedClassifier`.

## backend/app/cv/breed_decision.py

Part 6 tasks 8-9: the breed decision rule and the mixed-breed heuristic.

Defined symbols: `ClassifierOutput`, `decide`, `_quality_allows_confident`, `is_possible_mixed_breed`.

## backend/app/cv/coat.py

Coat length and texture.

Defined symbols: `CoatResult`, `analyse`, `_boundary_band`, `_boundary_roughness`, `_length_from_roughness`, `_texture`.

## backend/app/cv/coco.py

COCO label vocabulary, and what each label means to this application.

Defined symbols: `describe`, `is_animal`.

## backend/app/cv/colour.py

Coat colour: CIELAB clustering mapped to a controlled vocabulary.

Defined symbols: `ColourResult`, `extract`, `_merge_by_name`, `_grey_world`, `_nearest_name`, `_confidence`.

## backend/app/cv/contour_features.py

Ear shape and tail carriage from the mask contour.

Defined symbols: `ContourFeatures`, `analyse`, `_ears`, `_tail`, `_lateral_mid`.

## backend/app/cv/crops.py

The three derived images every later stage works from.

Defined symbols: `tight_crop`, `background_suppressed`, `overlay`.

## backend/app/cv/depth.py

Stage G - monocular depth, and the foreshortening score it exists for.

Defined symbols: `DepthResult`, `DepthEstimator`, `foreshortening`, `_sample_axis`.

## backend/app/cv/detector.py

RT-DETR object detection.

Defined symbols: `DetectedObject`, `Detector`.

## backend/app/cv/energy.py

Energy-based OOD scoring (Liu et al. 2020), shared by training-time tooling
(`backend/scripts/evaluate_breed_classifier.py`, `tune_ood_rejection.py`) and the live
`BreedClassifier` (Part 6 task 12) - both must score a checkpoint's logits identically,
since the OOD threshold stored in a checkpoint was tuned against exactly this function.

Defined symbols: `energy_score`.

## backend/app/cv/feature_vector.py

Assemble Part 4's features into a fixed-length vector for Part 6.

Defined symbols: `_build_names`, `build`.

## backend/app/cv/geometry.py

Bounding-box arithmetic in pixel space.

Defined symbols: `Box`.

## backend/app/cv/health_screening.py

Conservative decision rules for a future visible-sign health model.

Defined symbols: `HealthDecision`, `HealthThresholds`, `decide`.

## backend/app/cv/masks.py

Mask post-processing and mask quality measurement.

Defined symbols: `MaskResult`, `_largest_component`, `_fill_holes`, `_edge_contact`, `_shape_stats`, `postprocess`, `_quality_score`, `as_bool`.

## backend/app/cv/morphometrics.py

Scale-invariant body proportions, and the rule that they may be absent.

Defined symbols: `MorphometricResult`, `measure`, `_height_to_length`, `_leg_to_body`, `_chest_depth`, `_muzzle_to_skull`, `_ear_to_head`, `_tail_to_body`, `_asymmetry`, `_body_length`, `_lateral_mid`, `_ground_line`, `_pair_confidence`.

## backend/app/cv/pattern.py

Coat pattern from the spatial distribution of colour clusters.

Defined symbols: `classify`, `_body_frame`, `_looks_brindle`, `_looks_saddled`, `_looks_masked`, `_looks_ticked`, `_darkest_cluster`.

## backend/app/cv/pose.py

Stage F - quadruped pose estimation.

Defined symbols: `PosePoint`, `PoseResult`, `PoseEstimator`.

## backend/app/cv/segmenter.py

SAM 2.1 box-prompted segmentation.

Defined symbols: `Segmenter`.

## backend/app/cv/subject.py

Choosing which dog the analysis is about.

Defined symbols: `SubjectCandidate`, `_centrality`, `deduplicate`, `rank_candidates`.

## backend/app/cv/view_posture.py

View and posture classification from keypoint geometry.

Defined symbols: `ViewPostureResult`, `classify`, `_classify_view`, `_classify_posture`, `_distance`, `_x_separation`, `_midpoint`.

## backend/app/db/base.py

SQLAlchemy declarative base and engine.

Defined symbols: `Base`.

## backend/app/db/session.py

Request-scoped database sessions.

Defined symbols: `get_db`.

## backend/app/dogs/__init__.py

Dog accounts and profiles (master prompt Part 2, Task 2.1).

Provides constants or package exports.

## backend/app/dogs/models.py

Dog accounts and individual profiles. Master prompt Task 2.1.

Defined symbols: `Dog`.

## backend/app/dogs/schemas.py

Dog account request/response contracts. Master prompt Task 2.1.

Defined symbols: `DogCreate`, `DogLogin`, `DogProfileUpdate`, `DogProfile`.

## backend/app/dogs/security.py

Password hashing and bearer-token signing for dog accounts.

Defined symbols: `hash_password`, `verify_password`, `_sign`, `issue_token`, `verify_token`, `issue_owner_token`, `verify_owner_token`, `issue_veterinarian_token`, `verify_veterinarian_token`.

## backend/app/extractions/__init__.py

Structured medical extraction (master prompt Part 3, Task 3.3).

Provides constants or package exports.

## backend/app/extractions/extractor.py

Local LLM extraction of structured medical fields from OCR text. Master prompt Task 3.3.

Defined symbols: `_clean`, `normalize_medication_name`, `_normalize_medication_fields`, `extract_fields`, `_labelled_value`, `deterministic_fill`, `_build_prompt`, `_names_match`, `detect_mismatches`.

## backend/app/extractions/models.py

Structured extraction tables. Master prompt Task 3.3.

Defined symbols: `Extraction`.

## backend/app/extractions/save.py

Save a confirmed extraction into History and Current Medication. Master prompt Task 3.4.

Defined symbols: `_clean`, `_parse_date`, `_parse_visit_datetime`, `_join_lines`, `_medication_complete`, `_visit_snapshot`, `_fill_visit`, `_preserve_documents`, `_summary`, `save_confirmed_extraction`.

## backend/app/extractions/schemas.py

Structured medical extraction contracts. Master prompt Task 3.3.

Defined symbols: `ExtractedMedication`, `ExtractionData`, `ExtractionStatus`, `ExtractionResponse`.

## backend/app/imaging/metrics.py

No-reference image quality metrics.

Defined symbols: `QualityMetrics`, `_to_arrays`, `_blur_laplacian`, `_blur_tenengrad`, `_normalise_blur`, `_edge_sharpness`, `_exposure`, `_noise_sigma`, `_colour`, `measure`.

## backend/app/imaging/normalize.py

Decode and normalise an uploaded photo.

Defined symbols: `NormalisedImage`, `_strip_metadata`, `normalise`, `has_metadata`.

## backend/app/imaging/thresholds.py

Turning measurements into a verdict.

Defined symbols: `QualityVerdict`, `_by_priority`, `_beyond_hard_floor`, `assess`, `describe`.

## backend/app/imaging/validation.py

Upload validation - the first line of defence, before anything is decoded.

Defined symbols: `ImageFormat`, `RejectionCode`, `UploadRejected`, `ValidatedUpload`, `sniff_format`, `validate_upload`, `guard_pixel_count`.

## backend/app/llm/client.py

Ollama client.

Defined symbols: `OllamaUnavailableError`, `OllamaClient`.

## backend/app/llm/guard.py

Runtime enforcement of the project's central architectural rule: the LLM never sees the image.

Defined symbols: `ImagePayloadError`, `_fail`, `_check_bytes`, `_check_str`, `assert_no_image_data`, `assert_text_only_model`.

## backend/app/logging_config.py

Structured logging.

Defined symbols: `configure_logging`.

## backend/app/main.py

FastAPI application entry point.

Defined symbols: `lifespan`, `collect_request_metrics`, `_problem`, `handle_validation_error`, `handle_http_exception`, `handle_unexpected_error`, `root`.

## backend/app/medications/__init__.py

Dog medications (master prompt Part 2, Task 2.4).

Provides constants or package exports.

## backend/app/medications/models.py

Dog medications. Master prompt Task 2.4.

Defined symbols: `Medication`.

## backend/app/medications/schemas.py

Medication request/response contracts. Master prompt Task 2.4.

Defined symbols: `MedicationStatus`, `MedicationSource`, `VerificationStatus`, `MedicationCreate`, `MedicationUpdate`, `MedicationResponse`.

## backend/app/moods/__init__.py

Daily dog mood tracking.

Provides constants or package exports.

## backend/app/moods/models.py

Mood entry model. One row per dog per calendar day.

Defined symbols: `MoodEntry`, `PrivateDogMoodEntry`.

## backend/app/moods/schemas.py

Mood tracking request/response contracts.

Defined symbols: `MoodUpsert`, `MoodEntryResponse`, `PrivateDogMoodCreate`, `PrivateDogMoodResponse`.

## backend/app/observability.py

Small in-process metrics used for Part 15 local performance checks.

Defined symbols: `RequestMetrics`.

## backend/app/pipeline/base.py

The stage contract.

Defined symbols: `PipelineStage`.

## backend/app/pipeline/context.py

The object that flows through the CV pipeline.

Defined symbols: `PipelineContext`.

## backend/app/pipeline/model_manager.py

Lazy model loading and the exclusive GPU lease.

Defined symbols: `_torch`, `cuda_available`, `vram_used_mb`, `vram_reserved_mb`, `device_summary`, `ModelManager`, `_GpuLease`.

## backend/app/pipeline/progress.py

Progress events and the per-analysis fan-out channel.

Defined symbols: `ProgressEvent`, `ProgressChannel`.

## backend/app/pipeline/runner.py

Executes a sequence of pipeline stages, publishing progress as it goes.

Defined symbols: `PipelineRunner`.

## backend/app/pipeline/stages/appearance.py

Stage E - what the dog looks like: colour, pattern, coat, ears and tail.

Defined symbols: `AppearanceStage`.

## backend/app/pipeline/stages/breed.py

Stage H - identify the breed (PROJECT_ROADMAP.md Part 6, task 12).

Defined symbols: `BreedStage`.

## backend/app/pipeline/stages/depth.py

Stage G - depth, behind the section 5.4 gate.

Defined symbols: `DepthStage`.

## backend/app/pipeline/stages/detection.py

Stages B and C - is there an animal, and is it a dog.

Defined symbols: `DetectionStage`.

## backend/app/pipeline/stages/health_screening.py

Conservative visible-sign screening stage (Part 9).

Defined symbols: `abstain`, `HealthScreeningStage`.

## backend/app/pipeline/stages/pose.py

Stage F - locate the dog's landmarks, then decide what they permit.

Defined symbols: `PoseStage`.

## backend/app/pipeline/stages/quality.py

Stage A - the image quality gate.

Defined symbols: `QualityStage`.

## backend/app/pipeline/stages/segmentation.py

Stage D - isolate the dog from its background.

Defined symbols: `SegmentationStage`.

## backend/app/pipeline/stages/subject_quality.py

The subject-region quality re-check promised at the end of Part 2.

Defined symbols: `SubjectQualityStage`.

## backend/app/registry/__init__.py

Shared street-dog registry domain.

Provides constants or package exports.

## backend/app/registry/escalation.py

Privacy-safe escalation policy for shared street-dog care passports.

Defined symbols: `EscalationPolicy`, `escalation_policy`, `_observation_rank`, `build_care_summary`.

## backend/app/registry/governance.py

Part 13 governance primitives for shared registry records.

Defined symbols: `Role`, `Visibility`, `can`, `visible`, `privacy_safe_location`, `AbuseReport`, `moderation_decision`, `RateLimiter`, `retention_expiry`, `export_subject`, `audit_digest`, `append_audit_event`, `create_abuse_report`, `review_abuse_report`.

## backend/app/registry/matching.py

Dog-aware visual retrieval for the shared street-dog registry.

Defined symbols: `DogImageRejected`, `IdentificationModelUnavailable`, `_EmbeddingEncoder`, `PreparedDogImage`, `_get_detector`, `prepare_dog_image`, `_load_encoder`, `_deep_embedding`, `_classical_embedding`, `embedding`, `production_embedding`, `serialise`, `similarity`.

## backend/app/registry/models.py

Shared dog identities and their sourced community reports.

Defined symbols: `Contributor`, `RegistryDog`, `RegistryDogLegacyLink`, `DogAlias`, `RegistryFollowerSubscription`, `RegistryNameCorrectionRequest`, `Sighting`, `DogPhoto`, `CareEvent`, `RegistryAssistantCheck`, `RegistryHealthObservation`, `RegistryHealthObservationReview`, `RegistryAbuseReport`, `RegistryAuditEvent`, `FoundDogReport`, `FoundDogPhoto`, `LostFoundMatchCandidate`, `LostFoundNotification`, `MatchDecision`, `MatchAuditEvent`.

## backend/app/registry/repository.py

Persistence helpers that keep registry writes tied to a real dog row.

Defined symbols: `_require_reviewer_role`, `utc_now`, `get_registry_dog`, `require_registry_dog`, `canonical_registry_dog`, `confidence_language`, `_append_audit`, `record_match_decision`, `merge_registry_dog`, `split_registry_dog`, `create_registry_dog`, `add_sighting`, `add_care_event`, `add_health_observation`, `add_health_observations`, `review_health_observation`, `link_legacy_dog`.

## backend/app/registry/schemas.py

Validated contracts for registry records.

Defined symbols: `RegistryHealthObservationCreate`, `RegistryHealthObservationBatchCreate`, `RegistryHealthObservationRead`, `HealthObservationReviewCreate`, `HealthObservationReviewRead`, `RegistryDogCreate`, `RegistryDogRead`, `RegistryNameProposalCreate`, `RegistryNameCorrectionCreate`, `RegistryFollowCreate`, `RegistryFollowUpdate`, `SightingCreate`, `SightingRead`, `RegistryPhotoRead`, `CareEventCreate`, `ProvenanceRead`, `MatchDecisionCreate`, `MatchDecisionRead`, `MergeCreate`, `SplitCreate`.

## backend/app/registry/storage.py

Durable, privacy-clean storage for shared-registry photos.

Defined symbols: `RegistryMediaError`, `RegistryMediaStore`.

## backend/app/scans/__init__.py

Document scanning (master prompt Part 3, Task 3.2).

Provides constants or package exports.

## backend/app/scans/models.py

Document scan tables. Master prompt Task 3.2.

Defined symbols: `DocumentScan`, `ScanPage`.

## backend/app/scans/ocr.py

Local OCR for scanned documents. Master prompt Task 3.2, requirement 6.

Defined symbols: `OcrResult`, `OcrUnavailableError`, `_engine`, `ocr_available`, `ocr_document`, `_recognize`.

## backend/app/scans/schemas.py

Document-scan request/response contracts. Master prompt Task 3.2.

Defined symbols: `ScanStatus`, `ScanPageResponse`, `ScanSummaryResponse`, `ScanResponse`.

## backend/app/scans/storage.py

On-disk storage for scanned document pages. Master prompt Task 3.2.

Defined symbols: `sha256_of`, `scan_page_path`, `save`, `read`.

## backend/app/schemas/evidence.py

The Evidence Packet - the single contract between the CV pipeline and the LLM.

Defined symbols: `StrictModel`, `Exposure`, `QualityIssue`, `ViewAngle`, `Posture`, `CoatLength`, `CoatTexture`, `CoatPattern`, `EarShape`, `TailCarriage`, `BreedDecision`, `ImageQuality`, `BoundingBox`, `SpeciesGuess`, `Detection`, `Segmentation`, `Keypoint`, `Pose`, `Morphometrics`, `ColourRegion`, `Appearance`, `DepthInfo`, `BreedCandidate`, `BreedPrediction`, `HealthSign`, `HealthUrgency`, `HealthScreeningStatus`, `ObservationExtent`, `HealthObservation`, `FeatureAgreement`, `EvidencePacket`.

## backend/app/schemas/triage.py

The conversational triage contract (Part 9).

Defined symbols: `BodySystem`, `RedFlagCategory`, `UrgencyLevel`, `AgeGroup`, `SeverityTrend`, `AnimalContext`, `Symptom`, `TriageAnswer`, `PossibleExplanation`, `TriageResult`.

## backend/app/schemas/verification.py

A minimal stand-in for Part 8's real output contract.

Defined symbols: `VerificationVerdict`, `VerificationResult`.

## backend/app/schemas/vet.py

Vet location contracts. PROJECT_ROADMAP.md Part 10.

Defined symbols: `GeocodeResult`, `Clinic`, `ClinicSearchResult`.

## backend/app/services/analysis_service.py

Orchestrates one analysis: validate, normalise, store, run the pipeline, report.

Defined symbols: `JobState`, `AnalysisJob`, `build_pipeline`, `AnalysisService`.

## backend/app/services/triage_service.py

In-process registry of triage conversations.

Defined symbols: `TriageConversation`, `TriageService`, `get_triage_service`.

## backend/app/storage/session_store.py

Ephemeral, session-scoped image storage.

Defined symbols: `SessionPaths`, `SessionStore`, `sweeper_loop`.

## backend/app/triage/assessment.py

LLM-authored explanations, grounded in a real knowledge base. PROJECT_ROADMAP.md Part 9,
task 7.

Defined symbols: `generate_assessment`, `_matched_conditions`, `_propose_explanations`, `_fallback_explanations`, `_build_prompt`, `_render_symptom_episode`, `_render_dog_context`, `_prompt_text`, `_render_registry_context`.

## backend/app/triage/breed_context.py

Breed context gating. PROJECT_ROADMAP.md Part 9, task 9.

Defined symbols: `select_breed_context`.

## backend/app/triage/conditions.py

A curated veterinary knowledge base, grounding `app.triage.assessment`'s explanations
in real facts instead of an LLM's unaided recall.

Defined symbols: `Condition`, `matching_conditions`.

## backend/app/triage/embeddings.py

Semantic retrieval over the knowledge base, using local embeddings.

Defined symbols: `_cosine_similarity`, `_ensure_condition_embeddings`, `semantic_matches`, `reset_embedding_cache`.

## backend/app/triage/mock_verification.py

Hand-authored mock `VerificationResult`s, standing in for Part 8's real output.

Provides constants or package exports.

## backend/app/triage/ontology.py

The symptom ontology - the fixed vocabulary the conversation is built from.

Defined symbols: `get_symptom`.

## backend/app/triage/output_filter.py

Deterministic post-processing filter. PROJECT_ROADMAP.md Part 9, task 8.

Defined symbols: `check_output`, `enforce`, `ensure_disclaimer`.

## backend/app/triage/question_selector.py

LLM-driven question selection. PROJECT_ROADMAP.md Part 9, task 4.

Defined symbols: `QuestionSelector`, `FixedOrderSelector`, `LLMQuestionSelector`, `_render_selection_context`, `next_question`.

## backend/app/triage/red_flags.py

The deterministic safety floor. PROJECT_ROADMAP.md Part 9, tasks 2-3.

Defined symbols: `evaluate_red_flags`, `compute_urgency_floor`, `escalate_only`.

## backend/app/triage/state_machine.py

The conversation state machine. PROJECT_ROADMAP.md Part 9, tasks 4-7.

Defined symbols: `Question`, `TriageSession`.

## backend/app/triage/text_extraction.py

Free-text symptom extraction. PROJECT_ROADMAP.md Part 9, task 5's "parse free text into
ontology terms."

Defined symbols: `extract_symptom_mentions`, `_build_prompt`.

## backend/app/vet/cache.py

TTL-backed reads and writes over `app.vet.models`. PROJECT_ROADMAP.md Part 10, task 3.

Defined symbols: `GeocodeResultRow`, `_is_expired`, `get_geocode`, `set_geocode`, `get_clinic_search`, `set_clinic_search`.

## backend/app/vet/geo.py

Distance and coordinate-privacy helpers. PROJECT_ROADMAP.md Part 10, tasks 7-8.

Defined symbols: `haversine_km`, `round_coordinate`.

## backend/app/vet/models.py

Cache tables for geocoding and clinic searches. PROJECT_ROADMAP.md Part 10, task 3.

Defined symbols: `GeocodeCacheEntry`, `ClinicSearchCacheEntry`.

## backend/app/vet/opening_hours.py

A safe-subset parser for OSM's `opening_hours` tag. PROJECT_ROADMAP.md Part 10, task 4.

Defined symbols: `TimeRange`, `DaySchedule`, `OpeningHours`, `parse_opening_hours`, `_parse_day_spec`, `_parse_time_range`.

## backend/app/vet/osm_provider.py

OpenStreetMap-backed `LocationProvider`. PROJECT_ROADMAP.md Part 10, tasks 1-8.

Defined symbols: `OSMLocationProvider`, `_build_address`, `_is_emergency`.

## backend/app/vet/provider.py

The `LocationProvider` interface. PROJECT_ROADMAP.md Part 10, task 1.

Defined symbols: `LocationUnavailableError`, `LocationProvider`.

## backend/app/vet/ranking.py

Clinic ranking. PROJECT_ROADMAP.md Part 10, task 5.

Defined symbols: `_completeness`, `rank_clinics`.

## backend/app/vet/rate_limiter.py

A minimum-interval rate limiter. PROJECT_ROADMAP.md Part 10, task 3.

Defined symbols: `RateLimiter`.

## backend/app/veterinarians/__init__.py

Veterinarian profiles, ratings and treatment outcomes. Master prompt Task 3.5.

Provides constants or package exports.

## backend/app/veterinarians/matching.py

Veterinarian identity matching. Master prompt Task 3.5 section B.

Defined symbols: `_norm`, `match_veterinarians`.

## backend/app/veterinarians/models.py

Veterinarian profiles, owner ratings and treatment outcomes. Master prompt Task 3.5.

Defined symbols: `Veterinarian`, `VetReview`, `TreatmentOutcome`, `VeterinarianAccount`, `PrivateDogVeterinarianAccess`, `PrivateDogVeterinaryRecord`.

## backend/app/veterinarians/private_schemas.py

Contracts for veterinarian accounts and private PetDog reports.

Defined symbols: `VeterinarianRegister`, `VeterinarianLogin`, `VeterinarianGrantCreate`, `OwnerVisitSummaryCreate`, `VeterinarianReportCreate`.

## backend/app/veterinarians/schemas.py

Request/response contracts for veterinarians, reviews and treatment outcomes. Task 3.5.

Defined symbols: `VerificationStatus`, `OutcomeType`, `VeterinarianCreate`, `VeterinarianUpdate`, `VeterinarianResponse`, `VetReviewCreate`, `VetReviewUpdate`, `VetReviewResponse`, `VetReviewPublic`, `TreatmentOutcomeCreate`, `TreatmentOutcomeUpdate`, `TreatmentOutcomeResponse`, `VetSummaryResponse`.

## backend/app/visits/__init__.py

Veterinary visits (master prompt Part 2, Task 2.3).

Provides constants or package exports.

## backend/app/visits/models.py

Veterinary visit history and record management. Master prompt Task 2.3.

Defined symbols: `VeterinaryVisit`, `VisitDocument`, `VisitAuditEntry`.

## backend/app/visits/schemas.py

Visit request/response contracts. Master prompt Task 2.3.

Defined symbols: `VisitSource`, `VerificationStatus`, `VisitCreate`, `VisitUpdate`, `VisitResponse`, `VisitDocumentResponse`.

## backend/app/visits/storage.py

On-disk storage for preserved visit documents. Master prompt Task 2.3, requirement 4.

Defined symbols: `sha256_of`, `document_path`, `save`, `read`.


# Frontend file and contract map

Each first-party TS/TSX file is listed, including retained components that are not necessarily mounted by an active route. The page audit distinguishes these cases.

## frontend/src/App.tsx



Exported contracts: internal/entry module.

## frontend/src/components/AuthProvider.tsx

Owns the signed-in dog's token and profile, and exposes login/register/logout/update. The token is persisted to localStorage so a page reload does not drop the login. On mount, a stored token is revalidated against the backend (`GET /dogs/me`) rather than trusted blindly, so a stale or revoked token falls back to signed-out.

Exported contracts: `AuthProvider`.

## frontend/src/components/CareEscalationPanel.tsx



Exported contracts: `CareEscalationPanel`.

## frontend/src/components/ClickPaw.tsx

Leaves a small paw print where the user clicks. It fades away after about half a second, like a print on a wet floor. Lighter than the cursor, and deliberately so: two paws of the same weight on screen at once reads as a second cursor and the eye goes looking for which one is real. This is a mark left behind, not a pointer. Built from DOM nodes with a CSS animation rather than a canvas. The print is a static shape, so there is nothing to redraw frame by frame - handing the whole thing to the compositor costs less than a requestAnimationFrame loop and survives a throttled tab. Nodes are created imperatively rather than held in state, because a click should not re-render the application.

Exported contracts: `ClickPawProps`, `ClickPaw`.

## frontend/src/components/ClinicList.tsx

UI_SPEC.md section 5.7: cards with name, distance, address, emergency badge, call and directions buttons, OSM attribution (rendered by the caller, once per search - see `TriagePage.tsx`'s `VetFinder`).

Exported contracts: `ClinicList`.

## frontend/src/components/LoadingStatus.tsx

Delayed, indeterminate feedback tied to a real request; never delays the request.

Exported contracts: `LoadingStatus`.

## frontend/src/components/MainNav.tsx



Exported contracts: `MainNav`.

## frontend/src/components/OfflineBanner.tsx



Exported contracts: `OfflineBanner`.

## frontend/src/components/PhotoCapture.tsx

Shared camera/file input with preview and retake behavior for every photo workflow.

Exported contracts: `PhotoCapture`.

## frontend/src/components/RegistryJourney.tsx



Exported contracts: `RegistryJourney`.

## frontend/src/components/StarBorder.tsx

StarBorder - a primary action button with a single point of light that orbits its border, trailing a soft arc. Used on pre-authentication screens (Sign in, Create account). It is still a real, accessible `<button>`; only the decorative ring is added. Configurable to match the supplied reference (`color`/`duration`/`trailLength`/ `thickness`/`radius`/`glow`), with restrained defaults.

Exported contracts: `StarBorderProps`, `StarBorder`.

## frontend/src/components/Strands.tsx

Strands - an animated field of gently undulating vertical strands, used to signal that an AI operation is in progress (symptom assessment, document analysis). Canvas-based so the strands move smoothly without re-rendering React. Colours are read from the theme's CSS custom properties at draw time, so the strands follow the ivory/gold/bronze palette in both light and dark mode. It honours `prefers-reduced-motion` by drawing a single static frame instead of animating. This is a decorative processing indicator, not a microphone visualisation: it does not claim to reflect any real audio level.

Exported contracts: `StrandsProps`, `Strands`.

## frontend/src/components/ThemeToggle.tsx

Icon-only light/dark switch. Carries an accessible label because the icon alone does not tell a screen reader what the control does.

Exported contracts: `ThemeToggle`.

## frontend/src/components/UrgencyBadge.tsx

The urgency indicator. UI_SPEC.md section 3.3 - exact wording, and colour is never the only signal: every level carries an icon and this exact text label too.

Exported contracts: `UrgencyBadge`.

## frontend/src/components/VetLinkSection.tsx

Links a visit to a normalized veterinarian profile (Task 3.5 section B). When a profile is already linked it shows a link to it; otherwise the owner searches existing veterinarians (registration id first, then name) or creates a new one, and the visit is linked to their choice - never auto-merged on a name match alone.

Exported contracts: `VetLinkSection`.

## frontend/src/components/VisitForm.tsx

One field per visit-record requirement (Task 2.3). Every field is optional: a value the owner does not have is left blank, and the backend stores it as "unknown" rather than inventing anything.

Exported contracts: `VisitForm`.

## frontend/src/hooks/useAuth.ts

Auth state shared across the app: the signed-in dog's token and profile. The context object lives here; the provider component lives in AuthProvider.tsx, because a module that exports both a component and a hook breaks Vite's fast refresh (same split as useAmbientRoot / AmbientLayer).

Exported contracts: `AuthStatus`, `AuthState`, `AuthContext`, `useAuth`.

## frontend/src/hooks/useSectionReveals.ts



Exported contracts: `useSectionReveals`.

## frontend/src/hooks/useTheme.ts

Theme state. UI_SPEC.md section 3.1: light is the primary experience. The app opens in light mode even when the operating system reports a dark preference - honouring `prefers-color-scheme` on first load would put a large share of visitors straight into dark mode, which contradicts light being primary. Dark is opt-in and then remembered. Storage access is wrapped because it throws outright in some contexts (private windows, browsers configured to block site data). A theme is a convenience; it must never be able to break the page.

Exported contracts: `Theme`, `useTheme`.

## frontend/src/hooks/useTriage.ts

Drives one triage conversation: setup -> emergency screen -> history-taking -> result. Mirrors useAnalysis.ts's phase-based shape, but there is no background job or SSE stream here - each turn is a single request/response, so `busy` is the only progress signal a caller needs. Accepts an optional auth token (Task 2.5): when the signed-in dog's token is present it is sent on every call, so the backend can attach the dog's profile context and save the completed assessment to that dog's history.

Exported contracts: `TriagePhase`, `useTriage`.

## frontend/src/hooks/useVetLocator.ts

Drives the "find nearby vets" flow: consent-gated geolocation, a manual address fallback, and the resulting clinic list. PROJECT_ROADMAP.md Part 10, task 9.

Exported contracts: `VetLocatorPhase`, `useVetLocator`.

## frontend/src/lib/api.ts

Backend API client. Requests go to /api, which Vite proxies to FastAPI in development (see vite.config.ts). That keeps the frontend free of absolute URLs so the same build works behind a reverse proxy later.

Exported contracts: `HealthResponse`, `PipelineStage`, `AnalysisState`, `AnalysisResult`, `ProgressUpdate`, `RegistrySearchResult`, `RegistryProfile`, `RegistryHealthObservation`, `RegistryCareSummary`, `ApiError`, `request`, `api`, `subscribeToProgress`.

## frontend/src/lib/assessmentsApi.ts

AI symptom assessment API client. Master prompt Task 2.5. Assessments are created by the triage flow, not by the owner, so this client is read-only: list the dog's assessments and fetch one in detail. Every call carries the signed-in dog's token; the backend scopes all assessment data to that dog.

Exported contracts: `AssessmentExplanation`, `Assessment`, `assessmentsApi`.

## frontend/src/lib/dogsApi.ts

Dog account API client. Master prompt Task 2.1. Shares `request` from lib/api.ts so login/register errors surface the same user-facing messages as the rest of the app.

Exported contracts: `DogProfile`, `AuthResponse`, `RegisterInput`, `ProfileUpdate`, `dogsApi`.

## frontend/src/lib/downscale.ts

Client-side downscaling before upload. Modern phone photos run to 10-15 MB, and the backend downscales to a 1024 px long edge for analysis anyway. Shrinking first makes the upload dramatically faster on a phone connection and keeps well clear of the size limit. 2048 px rather than 1024: the backend keeps a full-resolution working copy for the crops that Parts 3 and 4 need, so throwing away all the extra detail here would be premature.

Exported contracts: `PreparedUpload`, `prepareForUpload`.

## frontend/src/lib/extractionsApi.ts

Structured extraction API client. Master prompt Task 3.3. Turns a scan's OCR text into editable structured fields (via the local LLM), then the owner reviews/corrects/confirms them. Saving a confirmed extraction to History/Medication is Task 3.4.

Exported contracts: `ExtractedMedication`, `ExtractionData`, `Extraction`, `extractionsApi`.

## frontend/src/lib/moodsApi.ts

Daily mood tracking API client. Every call carries the signed-in dog's token; the backend scopes all mood entries to that dog, so a client never supplies a dog id.

Exported contracts: `MoodKey`, `MoodEntry`, `MOOD_OPTIONS`, `moodLabel`, `localDateString`, `moodsApi`.

## frontend/src/lib/offlineQueue.ts



Exported contracts: `QueuedSighting`, `enqueueSighting`, `listQueuedSightings`, `removeQueuedSighting`.

## frontend/src/lib/ownersApi.ts



Exported contracts: `OwnerProfile`, `PrivateDogProfile`, `PrivateTimelineEntry`, `PrivateMoodEntry`, `PrivateTimelinePage`, `PrivateMoodPage`, `PrivateVeterinarianGrant`, `PrivateVeterinaryRecord`, `PrivatePhotoIdentityCheck`, `PrivatePhoto`, `PrivatePassport`, `LostDogCase`, `OwnerAuthResponse`, `PrivateDogInput`, `ownersApi`.

## frontend/src/lib/privateVeterinariansApi.ts



Exported contracts: `VeterinarianSession`, `GrantedPet`, `VeterinarianRecord`, `VeterinarianAssistantCheck`, `privateVeterinariansApi`.

## frontend/src/lib/triageApi.ts

Triage conversation API client. PROJECT_ROADMAP.md Part 9. The conversation can run anonymously, or be grounded in a signed-in dog's context and structured visible observations from a shared street-dog passport. The `mockVerification` field remains only for deterministic development tests. Every call optionally carries the signed-in dog's bearer token (Task 2.5): when present, the backend attaches the dog's profile/medical context and saves the completed assessment to that dog's history. Without it the triage still runs (the demo path) but saves nothing.

Exported contracts: `UrgencyLevel`, `AgeGroup`, `MockVerificationKey`, `SeverityTrend`, `SymptomEpisode`, `SymptomOption`, `PendingQuestion`, `PossibleExplanation`, `TriageResultPayload`, `TriageState`, `triageApi`.

## frontend/src/lib/vetApi.ts

Vet location API client. PROJECT_ROADMAP.md Part 10.

Exported contracts: `GeocodeResult`, `Clinic`, `ClinicSearchResult`, `vetApi`.

## frontend/src/lib/veterinariansApi.ts

Veterinarian profiles, owner ratings and treatment outcomes. Master prompt Task 3.5. Every call carries the signed-in dog's token. Reviews and outcomes are owner-scoped by the backend; the client never supplies a dog id.

Exported contracts: `Veterinarian`, `VetReviewPublic`, `VetReview`, `VetSummary`, `VetProfile`, `VeterinarianInput`, `VetReviewInput`, `OutcomeType`, `TreatmentOutcome`, `TreatmentOutcomeInput`, `veterinariansApi`, `outcomesApi`.

## frontend/src/lib/visitsApi.ts

Veterinary visit API client. Master prompt Task 2.3. Every call carries the signed-in dog's token; the backend scopes all visit data to that dog, so a client never supplies a dog id.

Exported contracts: `Visit`, `VisitDocument`, `VisitDetail`, `VisitInput`, `visitsApi`, `downloadDocument`.

## frontend/src/main.tsx



Exported contracts: internal/entry module.

## frontend/src/pages/FoundReportPage.tsx



Exported contracts: `FoundReportPage`.

## frontend/src/pages/LoginPage.tsx

Sign-in is only used for authenticated registry review actions.

Exported contracts: `LoginPage`.

## frontend/src/pages/MyDogsPage.tsx



Exported contracts: `MyDogsPage`.

## frontend/src/pages/OwnerLoginPage.tsx



Exported contracts: `OwnerLoginPage`.

## frontend/src/pages/PrivateDogPage.tsx



Exported contracts: `PrivateDogPage`.

## frontend/src/pages/PrivateDogTimelinePage.tsx



Exported contracts: `PrivateDogTimelinePage`.

## frontend/src/pages/PrivateVeterinarianPage.tsx



Exported contracts: `PrivateVeterinarianPage`.

## frontend/src/pages/RegistryFollowPage.tsx

Passwordless management page for one street-dog tracking link.

Exported contracts: `RegistryFollowPage`.

## frontend/src/pages/RegistryMatchPage.tsx



Exported contracts: `RegistryMatchPage`.

## frontend/src/pages/RegistryPage.tsx



Exported contracts: `RegistryPage`.

## frontend/src/pages/RegistryProfilePage.tsx



Exported contracts: `RegistryProfilePage`.

## frontend/src/pages/SightingCapturePage.tsx



Exported contracts: `SightingCapturePage`.

## frontend/src/pages/SignInPage.tsx



Exported contracts: `SignInPage`.

## frontend/src/pages/TriagePage.tsx

A processing indicator shown while an AI turn is in flight.

Exported contracts: `TriagePage`.

## frontend/src/types/evidence.ts

This file was automatically generated by json-schema-to-typescript. DO NOT MODIFY IT BY HAND. Instead, modify the source JSONSchema file, and run json-schema-to-typescript to regenerate this file.

Exported contracts: `AnalysisId`, `Coverage`, `Lab`, `Name`, `CoatColours`, `CoatLength`, `CoatPattern`, `CoatTexture`, `ColourConfidence`, `EarConfidence`, `EarShape`, `TailCarriage`, `Breed`, `Probability`, `Alternatives`, `Calibrated`, `BreedDecision`, `ModelVersion`, `OodScore`, `PossibleMixedBreed`, `CreatedAt`, `Available`, `ForeshorteningScore`, `MeasurementsTrustworthy`, `AnimalPresent`, `Height`, `Width`, `X`, `Y`, `Confidence`, `Label`, `CompetingSpecies`, `DogBoxes`, `DogConfidence`, `DogCount`, `IsDog`, `Occluded`, `SubjectIndex`, `Truncated`, `AgreementScore`, `Breed1`, `Conflicts`, `Matches`, `Unmeasured`, `WithinVariation`, `FeatureAgreement`, `BlurScore`, `Contrast`, `Degraded`, `Exposure`, `Height1`, `QualityIssue`, `Issues`, `NoiseEstimate`, `SubjectCoverage`, `Usable`, `Width1`, `ChestDepthRatio`, `EarToHeadRatio`, `HeightToLengthRatio`, `LegToBodyRatio`, `MuzzleToSkullRatio`, `TailToBodyRatio`, `AsymmetryFlags`, `Confidence2`, `Name1`, `X1`, `Y1`, `Keypoints`, `ModelName`, `Posture`, `UsableForMeasurement`, `ViewAngle`, `SchemaVersion`, `EdgeContactFraction`, `MaskAreaPx`, `MaskAvailable`, `MaskQuality`, `StagesCompleted`, `Warnings`, `EvidencePacket`, `Appearance`, `ColourRegion`, `BreedPrediction`, `BreedCandidate`, `BreedReference`, `DepthInfo`, `Detection`, `BoundingBox`, `SpeciesGuess`, `FeatureAgreement1`, `ImageQuality`, `Morphometrics`, `Confidence1`, `Pose`, `Keypoint`, `Segmentation`.


# Visual tokens, responsive breakpoints and motion inventory

These exact CSS variables, breakpoint rules and named animations are extracted in import order. Later layers can override earlier declarations. Data-URL cursor/inline artwork bytes are omitted; their purpose is described in the visual chapter.

## theme.css

### Token declarations

- `--color-ivory`: `#f9eed9`
- `--color-palegold`: `#f0e4b1`
- `--color-gold`: `#ceaf67`
- `--color-bronze`: `#987f50`
- `--color-brown`: `#5a3a1a`
- `--color-black`: `#000000`
- `--bg`: `#f9eed9`
- `--surface`: `#f2e5c9`
- `--surface-raised`: `#fffdf7`
- `--border`: `rgba(90, 58, 26, 0.18)`
- `--border-strong`: `rgba(90, 58, 26, 0.38)`
- `--text`: `#4a2f13`
- `--text-muted`: `#7a612f`
- `--accent`: `#a9832f`
- `--accent-hover`: `#8c6d22`
- `--accent-soft`: `rgba(206, 175, 103, 0.22)`
- `--accent-contrast`: `#2a1c08`
- `--primary`: `#5a3a1a`
- `--primary-hover`: `#6f4a22`
- `--primary-contrast`: `#f9eed9`
- `--urgency-emergency`: `#dc2626`
- `--urgency-urgent`: `#ea580c`
- `--urgency-soon`: `#b7791f`
- `--urgency-monitor`: `#2f855a`
- `--pose-bone`: `rgba(169, 131, 47, 0.85)`
- `--pose-joint`: `#f9eed9`
- `--pose-joint-stroke`: `rgba(42, 28, 8, 0.75)`
- `--overlay-subject`: `#a9832f`
- `--overlay-alternate`: `rgba(249, 238, 217, 0.9)`
- `--overlay-scrim`: `rgba(42, 28, 8, 0.55)`
- `--wave-far`: `#f3e7cc`
- `--wave-mid`: `#ecdcb4`
- `--wave-near`: `#e2ce9d`
- `--wave-crest`: `#fffdf7`
- `--wave-opacity`: `0.55`
- `--wave-grain`: `#987f50`
- `--paw-print`: `rgba(169, 131, 47, 0.32)`
- `--scan-line`: `rgba(169, 131, 47, 0.9)`
- `--scan-glow`: `rgba(169, 131, 47, 0.16)`
- `--scan-frame`: `rgba(169, 131, 47, 0.6)`
- `--cursor-paw`: `[inline SVG paw cursor]`
- `--cursor-paw-active`: `[inline SVG paw cursor]`
- `--font-sans`: `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue",
    Arial, sans-serif`
- `--font-mono`: `ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, monospace`
- `--text-xs`: `0.8125rem`
- `--text-sm`: `0.9375rem`
- `--text-base`: `1.0625rem`
- `--text-lg`: `1.375rem`
- `--text-xl`: `1.75rem`
- `--space-1`: `0.25rem`
- `--space-2`: `0.5rem`
- `--space-3`: `0.75rem`
- `--space-4`: `1rem`
- `--space-6`: `1.5rem`
- `--space-8`: `2rem`
- `--space-12`: `3rem`
- `--radius-sm`: `10px`
- `--radius-md`: `16px`
- `--radius-lg`: `22px`
- `--shadow-card`: `0 8px 24px rgba(90, 58, 26, 0.08), 0 2px 6px rgba(90, 58, 26, 0.05)`
- `--sidebar-width`: `264px`
- `--content-width`: `1180px`
- `--bg`: `#000000`
- `--surface`: `rgba(249, 238, 217, 0.06)`
- `--surface-raised`: `rgba(249, 238, 217, 0.09)`
- `--border`: `rgba(249, 238, 217, 0.14)`
- `--border-strong`: `rgba(249, 238, 217, 0.30)`
- `--text`: `#f9eed9`
- `--text-muted`: `rgba(240, 228, 177, 0.68)`
- `--accent`: `#ceaf67`
- `--accent-hover`: `#f0e4b1`
- `--accent-soft`: `rgba(206, 175, 103, 0.14)`
- `--accent-contrast`: `#1c1204`
- `--primary`: `#ceaf67`
- `--primary-hover`: `#f0e4b1`
- `--primary-contrast`: `#1c1204`
- `--urgency-emergency`: `#f87171`
- `--urgency-urgent`: `#fb923c`
- `--urgency-soon`: `#facc15`
- `--urgency-monitor`: `#34d399`
- `--shadow-card`: `none`
- `--pose-bone`: `rgba(206, 175, 103, 0.9)`
- `--pose-joint`: `#f9eed9`
- `--pose-joint-stroke`: `rgba(0, 0, 0, 0.8)`
- `--wave-far`: `#14100a`
- `--wave-mid`: `#1c150a`
- `--wave-near`: `#261c0d`
- `--wave-crest`: `#3a2c14`
- `--wave-opacity`: `0.5`
- `--wave-grain`: `#987f50`
- `--paw-print`: `rgba(206, 175, 103, 0.3)`
- `--scan-line`: `rgba(206, 175, 103, 0.9)`
- `--scan-glow`: `rgba(206, 175, 103, 0.14)`
- `--scan-frame`: `rgba(206, 175, 103, 0.6)`
- `--cursor-paw`: `[inline SVG paw cursor]`
- `--cursor-paw-active`: `[inline SVG paw cursor]`

### Responsive/accessibility conditions

- `(prefers-reduced-motion: reduce)`

## app.css

### Responsive/accessibility conditions

- `(min-width: 480px)`
- `(prefers-reduced-motion: reduce)`
- `(max-width: 38rem)`

### Named animations

`stage-spin`, `paw-press`, `scan-sweep`

## redesign.css

### Responsive/accessibility conditions

- `(max-width: 600px)`
- `(max-width: 980px)`
- `(max-width: 520px)`
- `(max-width: 860px)`

### Named animations

`star-border-spin`

## clay.css

### Token declarations

- `--dp-color-ground`: `#f1f2fa`
- `--dp-color-ink`: `#383139`
- `--dp-color-ink-secondary`: `#48404b`
- `--dp-color-accent`: `#f6a3ca`
- `--dp-color-surface-support`: `#c0efdc`
- `--dp-color-surface-compare`: `#ded0f9`
- `--dp-color-surface-warm`: `#f9e7a8`
- `--dp-color-surface-cool`: `#c5e5fb`
- `--dp-color-surface`: `#fffdf7`
- `--dp-typography-face`: `"Claymorphism Instrument", "Instrument Sans", sans-serif`
- `--dp-typography-body`: `16px`
- `--dp-typography-small`: `15px`
- `--dp-typography-metadata`: `13px`
- `--dp-typography-caption`: `12px`
- `--dp-typography-reading-leading`: `1.55`
- `--dp-typography-emphasis`: `700`
- `--dp-spacing-gap`: `24px`
- `--dp-spacing-gap-compact`: `20px`
- `--dp-spacing-paragraph-gap`: `18px`
- `--dp-radius-surface`: `38px`
- `--dp-radius-tray`: `70px`
- `--dp-radius-control`: `999px`
- `--dp-radius-disclosure`: `25px`
- `--dp-border-focus-width`: `3px`
- `--dp-motion-interaction`: `180ms`
- `--clay-shadow`: `0 12px 30px rgba(77, 59, 85, .08), inset 3px 3px 8px rgba(255, 255, 255, .8), inset -3px -5px 10px rgba(80, 60, 82, .06)`
- `--clay-small-shadow`: `0 4px 12px rgba(77, 59, 85, .1), inset 2px 2px 5px rgba(255, 255, 255, .68), inset -2px -3px 6px rgba(80, 60, 82, .09)`
- `--bg`: `var(--dp-color-ground)`
- `--surface`: `#f5f0f3`
- `--surface-raised`: `var(--dp-color-surface)`
- `--text`: `var(--dp-color-ink)`
- `--text-muted`: `var(--dp-color-ink-secondary)`
- `--accent`: `#624c70`
- `--accent-hover`: `#4b3759`
- `--accent-soft`: `#f6dfeb`
- `--primary`: `#553c58`
- `--primary-hover`: `#463149`
- `--primary-contrast`: `#fffdf7`
- `--border`: `rgba(83, 63, 86, .14)`
- `--border-strong`: `rgba(83, 63, 86, .38)`
- `--font-sans`: `var(--dp-typography-face)`
- `--text-base`: `var(--dp-typography-body)`
- `--radius-lg`: `var(--dp-radius-surface)`
- `--radius-md`: `25px`
- `--shadow-card`: `var(--clay-shadow)`
- `--bg`: `var(--dp-color-ground)`
- `--surface`: `#f5f0f3`
- `--surface-raised`: `var(--dp-color-surface)`
- `--text`: `var(--dp-color-ink)`
- `--text-muted`: `var(--dp-color-ink-secondary)`
- `--accent`: `#624c70`
- `--accent-soft`: `#f6dfeb`
- `--primary`: `#553c58`
- `--primary-hover`: `#463149`
- `--primary-contrast`: `#fffdf7`
- `--border`: `rgba(83, 63, 86, .14)`
- `--border-strong`: `rgba(83, 63, 86, .38)`
- `--shadow-card`: `var(--clay-shadow)`

### Responsive/accessibility conditions

- `(prefers-reduced-motion: reduce)`
- `(max-width: 520px)`
- `(max-width: 1100px)`
- `(max-width: 760px)`
- `(max-width: 460px)`

### Named animations

`loading-breathe`, `loading-progress`, `skeleton-breathe`

## motion.css

### Token declarations

- `--motion-ease-out`: `cubic-bezier(.2, .7, .2, 1)`
- `--motion-feedback`: `180ms`
- `--motion-press`: `120ms`
- `--motion-menu`: `220ms`
- `--motion-reveal`: `400ms`

### Responsive/accessibility conditions

- `(hover: hover) and (pointer: fine)`
- `(hover: none)`
- `(prefers-reduced-motion: no-preference)`
- `(max-width: 760px)`
- `(prefers-reduced-motion: reduce)`

### Named animations

`clay-settle`, `clay-feedback`, `clay-float-left`, `clay-float-right`


# Dependencies, package versions and build configuration

Versions below are declarations, not a claim that every machine resolves identical dependencies. package-lock.json locks the frontend tree; backend uses range declarations. The exact first-party manifests are preserved here for reproducibility.

## backend/pyproject.toml

```
[project]
name = "ivp-backend"
version = "0.1.0"
description = "AI-assisted dog identification and veterinary support - backend and CV pipeline"
requires-python = ">=3.12,<3.13"

# NOTE: torch and torchvision are deliberately NOT listed here. They must be installed
# from the PyTorch CUDA index, not PyPI, or pip will silently fetch the CPU-only build:
#   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
# scripts/setup.ps1 does this for you.
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "pydantic>=2.9",
    "pydantic-settings>=2.6",
    "python-multipart>=0.0.12",
    "sse-starlette>=2.1",
    "sqlalchemy>=2.0",
    "alembic>=1.13",
    "httpx>=0.27",
    # Part 10's only outbound HTTPS calls (Nominatim/Overpass) fail CERTIFICATE_VERIFY_FAILED
    # on this machine otherwise - Norton intercepts TLS with a root only Windows' own trust
    # store knows about, and no static CA bundle file (however it's assembled) can replicate
    # the AIA chain-building that verification needs, the same root cause CLAUDE.md documents
    # for huggingface_hub. truststore patches ssl to defer to the OS's own verification
    # instead of a bundled one, which is the actual fix - see app/vet/osm_provider.py.
    "truststore>=0.9",
    "structlog>=24.4",
    # Imaging (Part 2). opencv-python-headless rather than opencv-python: the GUI bindings
    # are dead weight on a server and pull in extra system libraries on Windows.
    "pillow>=11",
    "pillow-heif>=0.20",
    "numpy>=2.0",
    "opencv-python-headless>=4.10",
    # Model runtime (Part 3 onward). These were installed by hand during Part 3 but never
    # declared, so a fresh setup.ps1 produced a venv that could not import the detector.
    "transformers>=5.0",
    "huggingface-hub>=0.26",
    "timm>=1.0",
    # Feature extraction (Part 4). scipy for contour/signal work, scikit-image for LBP and
    # texture, scikit-learn for the CIELAB k-means the colour vocabulary is built on.
    "scipy>=1.14",
    "scikit-image>=0.24",
    "scikit-learn>=1.5",
    # Breed dataset & training (Part 5 onward). imagehash for near-duplicate detection
    # across split boundaries; albumentations for the augmentation policy; tensorboard for
    # local experiment tracking (chosen over Weights & Biases - no external account needed,
    # consistent with the local-first design). torch/torchvision cover the training loop
    # itself and are already installed per the note above.
    "imagehash>=4.3",
    "albumentations>=1.4",
    "tensorboard>=2.18",
    "matplotlib>=3.9",
    # Document scanning (Part 3, Task 3.2). RapidOCR is the ONNX-Runtime port of
    # PaddleOCR's PP-OCR models - local, CPU-only, no paddlepaddle dependency. onnxruntime
    # is listed explicitly because the base rapidocr package does not pull an inference
    # engine by itself. Both are imported lazily (app.scans.ocr) so the rest of the app and
    # the test suite run without them.
    "rapidocr>=2.0",
    "onnxruntime>=1.18",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "ruff>=0.7",
    "mypy>=1.13",
]

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
include = ["app*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
filterwarnings = ["ignore::DeprecationWarning"]
markers = [
    "protected: invariant tests that must never be skipped or deleted",
    "gpu: requires a working CUDA device",
    "ollama: requires a running Ollama server",
    "real_models: opts out of the stubbed CV models and loads the real weights",
    "network: hits a real external API (Nominatim/Overpass) - not run by default",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]
ignore = [
    "E501",
    # B027: PipelineStage.warmup and .release are deliberately concrete no-ops.
    # They are optional lifecycle hooks - most stages need neither, and forcing every
    # subclass to implement them would add noise to every future stage for no benefit.
    "B027",
    # B008: `def endpoint(file: UploadFile = File(...))` is FastAPI's documented way to
    # declare a multipart parameter. The rule targets accidental mutable defaults, which
    # this is not.
    "B008",
]

[tool.mypy]
python_version = "3.12"
warn_unused_ignores = true
ignore_missing_imports = true

```

## frontend/package.json

```
{
  "name": "frontend",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "lint": "oxlint",
    "preview": "vite preview",
    "generate:types": "json2ts -i ../shared/evidence_packet.schema.json -o src/types/evidence.ts",
    "typecheck": "tsc --noEmit -p tsconfig.app.json"
  },
  "dependencies": {
    "react": "^19.2.8",
    "react-dom": "^19.2.8",
    "react-router-dom": "^7.18.3"
  },
  "devDependencies": {
    "@types/node": "^24.13.3",
    "@types/react": "^19.2.18",
    "@types/react-dom": "^19.2.4",
    "@vitejs/plugin-react": "^6.1.0",
    "json-schema-to-typescript": "^16.0.0",
    "oxlint": "^1.79.0",
    "typescript": "~6.0.2",
    "vite": "^8.2.2"
  }
}

```

## launcher/FureverLauncher.csproj

```
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>WinExe</OutputType>
    <TargetFramework>net8.0-windows</TargetFramework>
    <UseWindowsForms>true</UseWindowsForms>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <AssemblyName>Furever</AssemblyName>
    <RootNamespace>FureverLauncher</RootNamespace>
  </PropertyGroup>
</Project>

```

## frontend/vite.config.ts

```
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // /api is proxied to FastAPI so the frontend never holds an absolute backend URL.
    // The same build then works unchanged behind a reverse proxy.
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});

```


# Setup, dataset, training, evaluation and maintenance scripts

All repository operation/training/evaluation scripts are catalogued. Running a script may download data, train models or replace outputs; read its arguments before use.

## backend/scripts/_diag_ocr.py

Diagnose OCR + running-backend health. Read-only.

## backend/scripts/_hf_weights.py

Shared helper: download a `timm`/Hugging-Face-hosted `.safetensors` checkpoint via
PowerShell instead of `huggingface_hub`'s own downloader.

See CLAUDE.md's environment traps section: `huggingface_hub` now uses `httpx`, whose SSL
verification fails `CERTIFICATE_VERIFY_FAILED` against Norton's TLS interception on this
machine - confirmed not fixable via `SSL_CERT_FILE` or a patched `certifi` bundle, only
Windows' own trust store (which PowerShell's `Invoke-WebRequest` uses) works. Used by every
Part 6 training script that pulls a pretrained backbone through `timm`.

## backend/scripts/_repro_confirm.py

Reproduce save_confirmed_extraction against a throwaway DB copy (diagnostic only).

Imports app.main so the ORM metadata is registered exactly as the running server does.

## backend/scripts/annotate_health_dataset.py

Small, local-only CLI for turning an image queue into a Part 8 manifest.

The queue may contain local image paths and is never used for evaluation. The output is
metadata-only JSONL: paths are deliberately omitted so private source locations cannot
leak into a frozen manifest. This keeps annotation possible without adding a web service
or uploading images anywhere.

CLI options: `"queue", type=Path, help="JSONL queue with local image_path and provenance fields")`; `"output", type=Path, help="metadata-only JSONL manifest")`

## backend/scripts/annotate_part4.py

A local annotation tool for Part 4's ground truth.

Part 4's completion criteria are accuracy figures - 85% on view, on posture, on the colour
vocabulary - and an accuracy figure needs a set of correct answers to compare against. This
script builds that set.

It is a *correction* tool rather than a labelling tool: it runs the pipeline first and
pre-fills every field with what the code predicted, so the human accepts or fixes rather
than typing from scratch. That is much faster, and it is also the only arrangement that
keeps the exercise honest - the labels must come from a person looking at the photograph,
not from the code grading its own homework.

    backend\.venv\Scripts\python.exe backend\scripts\annotate_part4.py

Then open http://127.0.0.1:8009 and work through the images. Progress is saved to
``fixtures/part4/annotations.json`` after every image, so it is safe to stop and resume.

CLI options: `"--port", type=int, default=8009)`; `"--no-predict", action="store_true", help="skip pipeline pre-fill")`

## backend/scripts/benchmark_registry_matching.py

Evaluate registry re-identification from a small, approved manifest.

Manifest format (JSONL): one image per line::

    {"image": "photos/dog-a-1.jpg", "dog_id": "dog-a", "photographer": "p1", "split": "query"}

Datasets whose provenance is a camera, video, or other capture source may use
``capture_source`` instead of ``photographer``. The benchmark keeps that distinction
in its report and never relabels a camera as a photographer.

Unknown/new-dog queries use ``"dog_id": null`` and are reported separately as rejection rate.

Reference rows use ``split=reference``.  Queries are compared with every reference,
then reduced to one best score per dog, matching the production search behavior.
No manifest means no benchmark: this script never invents labels or metrics.

CLI options: `"manifest", type=Path)`; `"--root", type=Path, default=Path("."))`; `"--threshold", type=float, default=MATCH_THRESHOLD)`; `"--margin", type=float, default=MATCH_MARGIN)`; `"--out", type=Path)`

## backend/scripts/calibrate_breed_classifier.py

Part 6 task 6: temperature-scale a checkpoint's confidence (PROJECT_ROADMAP.md Part 6).

"This is non-negotiable - the confidence number is shown to users and consumed by the
LLM, so it must mean something." A single scalar temperature `T` divides the logits
before softmax (`softmax(logits / T)`) - it cannot change which class wins (T>0 preserves
the logit ranking), only how sharp or spread the resulting probabilities are. Fit on the
**validation** split, never train (temperature scaling on train data overfits to the
model's own training-time overconfidence) and never test (touched once, at the very end,
per the harness's own guard).

Standard method (Guo et al., "On Calibration of Modern Neural Networks", 2017): minimize
NLL over a single scalar via LBFGS. Parameterized as `T = exp(log_T)` so `T` can never go
non-positive without an explicit clamp.

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\calibrate_breed_classifier.py --checkpoint ..\models\breed_classifier\convnext_tiny_finetuned.pt

CLI options: `"--checkpoint", type=Path, required=True)`; `"--device", default="cuda")`

## backend/scripts/calibrate_identification_thresholds.py

Build a reproducible calibration report from an identification benchmark report.

The input is the JSON written by ``benchmark_registry_matching.py``.  This tool never
chooses a production threshold automatically: a threshold is a safety policy and must
be reviewed against an approved, provenance-labelled evaluation set.

CLI options: `"report", type=Path, help="benchmark_registry_matching JSON output")`; `"--out", type=Path, required=True, help="JSON calibration output")`; `"--markdown", type=Path, required=True, help="Markdown calibration output")`

## backend/scripts/calibrate_thresholds.py

Score the quality thresholds against hand-labelled fixtures.

The roadmap is explicit that thresholds must be calibrated against labelled images rather
than copied from a blog post. This script is how that claim is checked, and re-checked
whenever the fixtures or the thresholds change.

It reports a confusion matrix and, importantly, treats the two error types differently:

* **False reject** - a usable photo turned away. The costly error. The user sees a refusal,
  assumes the tool is broken, and leaves.
* **False accept** - a poor photo analysed anyway. Cheap, because it produces a low-confidence
  result with a visible warning rather than a lie.

So the thresholds are tuned to keep false rejects near zero and tolerate false accepts.

Run::

    backend/.venv/Scripts/python.exe backend/scripts/calibrate_thresholds.py

Add ``--real`` to include photographs from ``fixtures/real/``, once any exist. Those need
labels in ``fixtures/real/labels.json`` as ``{"filename.jpg": true}``.

## backend/scripts/database_snapshot.py

Create or restore a consistent SQLite snapshot for local deployment rehearsal.

CLI options: `"--source", type=Path, required=True)`; `"--output", type=Path, required=True)`; `"--snapshot", type=Path, required=True)`; `"--target", type=Path, required=True)`; `"--confirm-restore", action="store_true")`

## backend/scripts/depth_experiment.py

The depth go/no-go experiment. PROJECT_ROADMAP.md section 5.4.

Section 5.4 sets two independent tests, and they are **not** both answerable in Part 4:

1. **Ship depth as a trust signal** if foreshortening flags correlate with measurement
   error - concretely, if flagging reduces the variance of the proportion features.
   *Answerable now.* This script answers it.

2. **Ship depth into the classifier** only if depth-derived features improve validation
   top-1 by at least 1.0 percentage point. *Not answerable now* - there is no classifier
   until Part 6. This is deferred to Part 6's fusion experiment and recorded as such.

Test 1 works like this. Photographs of the same kind of subject, measured well, should give
a *tight* distribution of body proportions - a dog is a dog, and height-to-length does not
vary wildly across a well-photographed set. Foreshortening inflates that spread by
compressing lengths along the camera axis. So if the depth flag is doing real work, the
photographs it marks trustworthy will have visibly lower variance in their ratios than the
set as a whole. If they do not, depth is not earning its VRAM, and the honest outcome is to
cut it.

    backend\.venv\Scripts\python.exe backend\scripts\depth_experiment.py

A negative result here is a legitimate deliverable. Write it into
``docs/part4_depth_gate.md`` either way, and do not enable ``depth_enabled`` unless the
numbers justify it.

CLI options: `"--limit", type=int, default=0)`; `"--out", type=Path, default=ROOT.parent / "docs" / "part4_depth_gate.json")`

## backend/scripts/evaluate_breed_classifier.py

Part 5's evaluation harness: one command, one report, from any checkpoint path.

Built before any model exists, on purpose - the roadmap's stated reason is that judging
every future experiment against a harness written *after* the fact means tuning against a
moving target and discovering leakage after a week of training runs. To prove this harness
is trustworthy before it is ever asked to judge something real, it can also score two
trivial baselines that need no trained model at all:

    # prove the harness reports sane numbers (roadmap-mandated, no model required)
    backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_classifier.py --baseline random
    backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_classifier.py --baseline majority

    # score a real checkpoint (Part 6)
    backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_classifier.py --checkpoint path/to/model.pt

Checkpoint contract (what Part 6 must save): a dict with keys `state_dict`, `arch` (a timm
model name), `classes` (breed_id list, in the order logits are indexed), and `input_size`.

Defaults to the **val** split - touching **test** requires `--split test` explicitly, so a
casual run during development cannot quietly become the number quoted at the end (this is
the roadmap's own stated guard against "the temptation to look at the test set").

CLI options: `"--split", default="val", choices=["val", "test"],`; `"--checkpoint", type=Path, default=None)`; `"--baseline", choices=["random", "majority"], default=None)`; `"--device", default="cpu")`; `"--out", type=Path, default=REPO_ROOT / "docs" / "part5_eval_report.json")`

## backend/scripts/evaluate_detection.py

Measure Part 3 against the labelled fixture set.

Produces the numbers Part 3's completion criteria are stated in - the dog/not-dog
confusion matrix, mask IoU against COCO's ground-truth polygons, per-stage latency, and
whether VRAM comes back after the run - and writes them to docs/part3_measurements.md.

This is the file to re-run after touching a threshold. Thresholds in this project are
calibrated against measurements, never against intuition (PROJECT_STATE.md section 6).

    backend/.venv/Scripts/python.exe backend/scripts/evaluate_detection.py

CLI options: `"--limit", type=int, default=None, help="Only the first N fixtures.")`; `"--no-report", action="store_true", help="Print only, do not write.")`

## backend/scripts/evaluate_health_screening.py

Evaluate visible-sign predictions without inventing a result.

Input is metadata-only JSONL with ``image_id``, boolean ``actual``, and probability
``score``. The script refuses missing, duplicate, or mismatched rows and reports basic
held-out metrics plus Brier score. It does not download data or claim medical accuracy.

CLI options: `"manifest", type=Path)`; `"--threshold", type=float, default=0.8)`

## backend/scripts/evaluate_part16.py

Score an anonymized Part 16 replay manifest.

The manifest contains outcomes, not images or personal data. This tool intentionally does
not calculate a medical-diagnosis score: health rows measure observable-sign agreement and
safe abstention only.

CLI options: `"manifest", type=Path)`

## backend/scripts/evaluate_part22_pilot.py

Score an anonymized Part 22 pilot and block unsupported sign-off claims.

CLI options: `"manifest", type=Path)`

## backend/scripts/evaluate_part4.py

Score Part 4's feature extraction against hand-annotated ground truth.

This is what decides three of Part 4's completion criteria:

* colour vocabulary mapping correct on at least **85%** of the colour fixture set;
* view classification above **85%**;
* posture classification above **85%**.

It needs ``fixtures/part4/annotations.json``, produced by
``backend/scripts/annotate_part4.py``. Without it this script refuses to run rather than
inventing a baseline - a number computed against labels the code generated itself would be
worse than no number, because it would look like evidence.

    backend\.venv\Scripts\python.exe backend\scripts\evaluate_part4.py

Colour is scored as "is the annotated dominant colour among the colours the pipeline
reported", not as an exact set match. A dog genuinely is several colours, and demanding an
exact set would measure the annotator's thoroughness rather than the code's accuracy.

CLI options: `"--out", type=Path, default=ROOT.parent / "docs" / "part4_accuracy.json")`

## backend/scripts/export_schema.py

Export the Evidence Packet JSON Schema.

The frontend's TypeScript types are generated from this file, so backend and frontend can
never disagree about the packet's shape. Run after any change to ``app/schemas/evidence.py``::

    backend/.venv/Scripts/python.exe backend/scripts/export_schema.py
    cd frontend && npm run generate:types

``scripts/check.ps1`` runs both and fails if the committed schema is stale.

## backend/scripts/extract_part4_features.py

Part 6 task 10 (fusion experiment), step 1: cache Part 4's fixed-length feature vector
for every breed-dataset image, so the fusion training run does not re-run the CV stack on
every epoch.

Part 5's `preprocess_breed_dataset.py` already ran Detector -> Segmenter over every image
to produce the training crops, but it did not keep the mask - it only needed one to draw
the crop. Part 4's features (pose, view/posture, morphometrics, colour, coat, pattern, ear
and tail) all need the mask and the pose result themselves, so this script re-runs
Detector -> Segmenter -> Pose -> Appearance over the *original* images (not the
preprocessed crops - Part 4 expects an unmodified photo, the same input the live pipeline
gives it), for every entry that has a preprocessed crop (this fusion experiment can only
ever help rows the CNN also trains on).

Every image gets a fixed-length `app.cv.feature_vector` row, even when Part 4 measures
nothing - a dog whose posture defeats every gate still gets an all-absent vector (every
presence flag 0.0), the same "missing is a feature, not a zero" contract the vector module
documents. Nothing here decides whether fusion helps; `train_breed_fusion.py` measures
that by actually training with and without this vector concatenated.

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\extract_part4_features.py --limit 50   # timing trial
    backend\.venv\Scripts\python.exe backend\scripts\extract_part4_features.py --splits train val

CLI options: `"--splits", nargs="+", default=["train", "val"])`; `"--limit", type=int, default=None, help="process only the first N entries per split")`

## backend/scripts/fetch_breed_dataset.py

Build the Part 5 breed dataset: download, taxonomy, dedup, frozen splits.

Downloads Stanford Dogs (120 breeds, ~20,580 images, non-commercial research license - see
DATASET_CARD.md) into data/stanford_dogs/, which is gitignored like every other dataset in
this project. What IS committed is a small manifest under fixtures/part5/: which breed each
image belongs to, which split it landed in, and its perceptual hash. That manifest is what
makes the split reproducible and auditable without committing 750 MB of JPEGs.

    backend\.venv\Scripts\python.exe backend\scripts\fetch_breed_dataset.py

Norton intercepts TLS on this machine; set SSL_CERT_FILE to certs/ca-bundle.pem first if any
step needs HTTPS. Stanford serves this dataset over plain HTTP, so it is not actually needed
for the download itself - see docs/ARCHITECTURE.md for where it does bite.

Deduplication: an exact-match pass catches identical or near-identical files project-wide
(cheap - one dict, O(n)). A second pass looks for Hamming-distance near-duplicates *within
each breed class only* (all pairs, but classes are ~100-200 images so this stays cheap) -
duplicates overwhelmingly recur within a class (multiple crops or scrapes of the same source
photo), not across unrelated breeds. Whole duplicate groups are assigned to a single split so
a duplicate can never leak from train into test, which is the failure mode the roadmap
specifically calls out as the most common cause of inflated fine-grained accuracy.

CLI options: `"--skip-download", action="store_true")`

## backend/scripts/fetch_detection_fixtures.py

Build the Part 3 detection fixture set from COCO val2017.

Why COCO rather than hand-collected photos: it ships ground-truth *polygon masks* and
class labels, so the mask-IoU target and the dog/not-dog confusion matrix can be measured
against real annotations instead of hand-drawn ones. Hand-collected photos are still
wanted for the cases COCO has no class for - wolf, plush dog, statue, black dog on a dark
background, white dog in snow - and this script never touches manually added entries.

Downloads into fixtures/real/, which is gitignored - fixtures are fetched, not committed:

    fixtures/real/coco/images/*.jpg   the selected photographs
    fixtures/real/coco/masks/*.png    ground-truth masks, single-dog images only
    fixtures/real/labels.json         the label manifest, merged with manual entries

Run it with:

    backend/.venv/Scripts/python.exe backend/scripts/fetch_detection_fixtures.py

Norton intercepts TLS on this machine; set SSL_CERT_FILE to certs/ca-bundle.pem first or
the downloads fail with CERTIFICATE_VERIFY_FAILED. dev.ps1 and check.ps1 already do.

## backend/scripts/generate_fixtures.py

Generate the synthetic image fixture set.

Part 2 needs roughly 60 images with known properties to calibrate quality thresholds
against and to prove the upload path handles every format and failure mode.

**These are synthetic, and that is a real limitation.** Gaussian blur is not camera shake;
a synthetic dark image is not a backlit dog at dusk. The thresholds derived from them are
provisional. Drop real photographs into ``fixtures/real/`` and re-run
``calibrate_thresholds.py`` - PROJECT_ROADMAP.md Part 3 is the planned point to redo this
against real images, measured on the detected dog rather than the whole frame.

What the synthetic set *is* good for: proving the metrics respond monotonically to a known
degradation, that the format handling works, and that nothing crashes.

Run::

    backend/.venv/Scripts/python.exe backend/scripts/generate_fixtures.py

## backend/scripts/generate_model_card.py

Part 6 task 11: generate MODEL_CARD.md from measured numbers.

Generated, not hand-typed - the same convention DATASET_CARD.md and HARDWARE_BASELINE.md
already use. Reads the checkpoint's own metadata and the harness eval reports already on
disk (`docs/part6_*.json`) rather than having numbers re-typed here, where they would
drift the next time a checkpoint changes.

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\generate_model_card.py

## backend/scripts/health_dataset.py

Validate and split the Part 8 visible-health annotation manifest.

The script intentionally uses only the standard library so manifest checks can run before
the model environment is installed. Input is JSON Lines; output manifests contain metadata,
never image bytes.

CLI options: `"manifest", type=Path)`; `"--split", type=Path)`; `"--check-splits", type=Path,`

## backend/scripts/llm_extract_test.py

Task 3.1  -  evaluate whether the existing local LLM can convert OCR text into a
structured medical record.

Feeds the OCR output from `ocr_test.py` to the already-pulled local model
`qwen2.5:3b-instruct-q4_K_M` (the project's triage model) with a JSON schema constraining
the response, mirroring exactly what `app.llm.client.OllamaClient.generate(...,
format_schema=...)` does. This is a feasibility check for Task 3.1 requirement 6  -  the full
review/correction workflow is Task 3.3, not here.

Unknown fields must come back null, not invented (the master prompt's Rule 5).

## backend/scripts/migrate_legacy_registry.py

Bridge existing private dog rows into the shared registry.

The default mode is a read-only plan. Pass ``--apply`` only after reviewing the rows;
the migration creates one registry identity and one provenance link per unlinked dog and
does not delete or rewrite any legacy medical-history records.

CLI options: `"--apply", action="store_true", help="write the reviewed bridge rows")`

## backend/scripts/ocr_test.py

Task 3.1  -  OCR selection test.

Generate a synthetic *printed* veterinary prescription image, run RapidOCR (the ONNX-runtime
port of PaddleOCR's PP-OCRv4 models) over it, and print what text is recovered. This is the
"OCR implementation selected and tested" evidence for Task 3.1.

The sample is synthetic and clearly printed  -  it tests printed-text recognition only.
Handwritten-text capability is a separate question that must NOT be claimed from this test
(see the master prompt Task 3.2 handwriting rules).

## backend/scripts/pose_bakeoff.py

Measure the pose candidates on real photographs, so the choice is made by numbers.

PROJECT_ROADMAP.md Part 4 task 1 requires a bake-off between SuperAnimal-Quadruped
(DeepLabCut) and ViTPose + AP-10K (MMPose), scored on keypoint completeness, confidence
under non-standard postures, inference latency, VRAM, installation friction on Windows,
and licence.

What this script measures is the *runtime* half of that: completeness, confidence, latency
and VRAM, over the fixture photographs. Installation friction is measured separately - by
attempting the installs - and written up in docs/pose_bakeoff.md, because it is a property
of the environment rather than of an image.

Run it after Part 3's fixtures exist:

    backend\.venv\Scripts\python.exe backend\scripts\pose_bakeoff.py

It loads the real models, so set SSL_CERT_FILE first (see CLAUDE.md).

CLI options: `"--limit", type=int, default=0, help="cap the number of images")`; `"--out", type=Path, default=ROOT.parent / "docs" / "pose_bakeoff.json")`

## backend/scripts/prepare_dogfacenet_manifest.py

Create a reproducible provisional Part 4 manifest from DogFaceNet.

DogFaceNet supplies identity folders and multiple images per identity, but no photographer
metadata. The generated manifest therefore records ``photographer=dogfacenet-public-source``
and is intended only for single-source provisional metrics.

CLI options: `"root", type=Path)`; `"output", type=Path)`; `"--identities", type=int, default=100)`; `"--new-dogs", type=int, default=20)`

## backend/scripts/prepare_mendeley_queue.py

Prepare a private Part 8 annotation queue from the Mendeley archive.

The source disease label is retained only as provenance context. It is never copied
into the Part 8 visible-sign annotations. The output is a local queue and must stay
outside Git; the interactive annotator emits the metadata-only manifest.

CLI options: `"source_root", type=Path)`; `"output", type=Path)`; `"--source-id", default="mendeley-5dbht54kw7-v1")`; `"--license", default="CC BY 4.0")`

## backend/scripts/prepare_sibetan_manifest.py

Create a cross-camera Part 4 manifest from the public Sibetan dataset.

CLI options: `"root", type=Path)`; `"project_root", type=Path)`; `"output", type=Path)`; `"--identities", type=int, default=5)`; `"--new-dogs", type=int, default=1)`

## backend/scripts/preprocess_breed_dataset.py

Preprocess Part 5's split manifests through the real Part 3 pipeline.

The roadmap calls this "the single highest-impact data decision in the project": a
classifier trained on raw Stanford Dogs photographs and shown a detector/segmenter crop at
inference time sees a systematically different distribution at test time than at train time
(different framing, a grey-suppressed background it never saw in training). That skew is
silent - nothing errors, accuracy just quietly underperforms what the model actually knows.

This script runs the same Detector -> Segmenter -> crops.background_suppressed() path
`app/pipeline/stages/segmentation.py` uses at inference, at the same crop_margin_fraction,
over every image in fixtures/part5/split_*.json, and caches the result to
data/stanford_dogs/preprocessed/<split>/<breed_id>/<file>.jpg at a 320px long edge (per the
roadmap: "Stanford Dogs at 320px is only a few GB").

    backend\.venv\Scripts\python.exe backend\scripts\preprocess_breed_dataset.py

Images where no dog is detected are skipped, not guessed - the roadmap's own null-not-a-
guess rule applies to training data as much as to inference. Skip counts are reported and
written to the manifest so a suspiciously high rate is visible rather than silently eaten.

CLI options: `"--splits", nargs="+", default=["train", "val", "test"])`; `"--limit", type=int, default=None, help="process only the first N entries per split (smoke testing)")`

## backend/scripts/registry_snapshot.py

Back up, verify, and restore the registry database plus durable reference media.

CLI options: `"--database", type=Path, required=True)`; `"--media-root", type=Path, required=True)`; `"--database", type=Path, required=True)`; `"--media-root", type=Path, required=True)`; `"--output", type=Path, required=True)`; `"--snapshot", type=Path, required=True)`; `"--database", type=Path, required=True)`; `"--media-root", type=Path, required=True)`; `"--confirm-restore", action="store_true")`

## backend/scripts/repair_registry_media.py

Audit and repair registry photos moved out of ephemeral ``uploads`` storage.

Run without ``--apply`` first. The command only copies legacy files and updates their
database keys with ``--apply``; missing files are reported and never fabricated.

CLI options: `"--apply", action="store_true", help="copy files and update database keys")`

## backend/scripts/train_breed_baseline.py

Part 6 task 1: DINOv2 ViT-S/14 linear-probe baseline (PROJECT_ROADMAP.md Part 6).

"Establish the baseline first" - the roadmap's own words: freeze a strong pretrained
backbone, extract its embeddings once, and train a linear head on top. This takes minutes.
Every subsequent fine-tuning experiment (ConvNeXt-Tiny, EfficientNetV2-S) must beat this
number, or its extra complexity, training time, and VRAM cost isn't worth it.

**A new environment trap, found while building this**: `huggingface_hub`'s downloader now
uses `httpx` instead of `requests`, and `httpx`'s SSL verification fails against Norton's
TLS interception even with `SSL_CERT_FILE` set and even with the Windows trust store
appended directly into `certifi`'s own bundle (neither fixes it - confirmed with a raw
`ssl.create_default_context(cafile=...)` handshake test, which fails identically).
PowerShell's `Invoke-WebRequest` reaches the same URL over the same network without any
special configuration, because it uses Windows' native trust store and AIA chain-building,
which a Python-side static CA bundle file cannot replicate. So `_hf_weights.ensure_safetensors`
downloads the `.safetensors` file with PowerShell once, to `backend/.cache/dinov2/`, and
everything after that loads it locally - no `huggingface_hub` network call, ever, for this
checkpoint. See CLAUDE.md's environment traps section - the same helper is reused by every
other Part 6 training script.

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_baseline.py

CLI options: `"--device", default="cuda")`; `"--batch-size", type=int, default=32)`; `"--epochs", type=int, default=200)`; `"--force-reextract", action="store_true", help="ignore cached embeddings")`; `"--seed", type=int, default=42)`

## backend/scripts/train_breed_finetune.py

Part 6 tasks 2, 3, 4, 5, 6: fine-tune a timm backbone on the breed dataset
(PROJECT_ROADMAP.md Part 6).

Architecture-generic by design, so the same script serves task 2 (ConvNeXt-Tiny at
224px, the default), task 3 (EfficientNetV2-S, `--arch`), and task 4 (a short high-
resolution continuation of whichever candidate wins, `--input-size 320 --init-checkpoint
...`).

Two-stage schedule per task 5: freeze the pretrained backbone and train only the head for
`--epochs-head` epochs (lets a sensible head form before any gradient reaches the backbone,
so early noisy gradients don't scramble pretrained features), then unfreeze everything for
`--epochs-finetune` epochs with a discriminative learning rate - the backbone at a much
lower LR than the head, since it only needs gentle adjustment, not retraining from scratch.

Pretrained weights are downloaded once via `_hf_weights.ensure_safetensors` (PowerShell,
not `huggingface_hub`'s own downloader - see CLAUDE.md's environment traps section). The
pretrained classifier head is dropped before loading, since it is the wrong shape for 120
breed classes - identified generically by comparing shapes against a freshly-initialized
120-class model rather than assuming a fixed parameter name, since different `timm`
architectures name their head differently (`head.fc.*` for ConvNeXt, `classifier.*` for
EfficientNet).

`--init-checkpoint` starts from a previously fine-tuned checkpoint's *weights* instead of
the ImageNet backbone - task 4's progressive-resize continuation ("224px to convergence,
then a short fine-tune at 320px") needs this so the higher-resolution stage does not start
from scratch. The head/backbone parameter split (which drives stage A's freeze and stage
B's discriminative LR) is still derived from the ImageNet-pretrained load, since that is a
structural fact about the architecture, not about which weights are currently loaded.

Must beat `train_breed_baseline.py`'s frozen DINOv2 linear-probe number, or the extra
training time and complexity isn't worth it (task 1's whole point).

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_finetune.py
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_finetune.py --epochs-head 1 --epochs-finetune 1  # timing trial
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_finetune.py --arch tf_efficientnetv2_s.in21k_ft_in1k --out ..\models\breed_classifier\efficientnetv2_s_finetuned.pt
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_finetune.py --input-size 320 --epochs-head 0 --epochs-finetune 5 --init-checkpoint ..\models\breed_classifier\convnext_tiny_finetuned.pt --out ..\models\breed_classifier\convnext_tiny_320px.pt

CLI options: `"--arch", default=DEFAULT_ARCH, help="a timm model name")`; `"--input-size", type=int, default=224)`; `"--device", default="cuda")`; `"--batch-size", type=int, default=32)`; `"--epochs-head", type=int, default=3, help="stage A: backbone frozen")`; `"--epochs-finetune", type=int, default=15, help="stage B: backbone unfrozen")`; `"--head-lr", type=float, default=1e-3)`; `"--finetune-head-lr", type=float, default=1e-4)`; `"--finetune-backbone-lr", type=float, default=1e-5)`; `"--num-workers", type=int, default=4)`; `"--seed", type=int, default=42)`; `"--version", default=None, help="defaults to '<arch>_<input_size>px_v1'")`; `"--out", type=Path, default=None, help="defaults to models/breed_classifier/<arch stem>_<input_size>px.pt")`

## backend/scripts/train_breed_fusion.py

Part 6 task 10: the optional fusion experiment (PROJECT_ROADMAP.md Part 6).

"Concatenate the Part 4 morphometric/appearance vector before the head. Measure whether
it helps... Report the result honestly either way - it may well not help, since the CNN
already sees the same pixels."

This is a standalone experiment, deliberately not integrated into the production
checkpoint contract (`evaluate_breed_classifier.py`'s `load_checkpoint_model` assumes a
plain `timm.create_model(arch, num_classes=...)`, and `app/cv/breed_classifier.py` only
ever calls the crop through that same contract at inference time). Wiring a second input
into the live `BreedStage` would mean running Part 4's pose/appearance stages on every
request just to feed this vector, for a technique with no evidence yet that it earns its
keep - the roadmap's own prediction. If this experiment shows a real win, integrating it
for real is worth doing properly as its own follow-up; if not (the likely case), the
honest negative result is the deliverable.

Needs `extract_part4_features.py`'s cached vectors (`.cache/part4_features/{split}.npz`)
and a backbone checkpoint already fine-tuned by `train_breed_finetune.py` (used as the
non-fusion baseline this must beat, and as the backbone this continues training from, so
the comparison isolates the effect of the extra vector rather than differences in how long
each model trained).

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\train_breed_fusion.py --base-checkpoint ..\models\breed_classifier\convnext_tiny_224px.pt

CLI options: `"--base-checkpoint", type=Path, required=True, help="the non-fusion checkpoint to compare against and continue from")`; `"--device", default="cuda")`; `"--batch-size", type=int, default=32)`; `"--epochs", type=int, default=8)`; `"--head-lr", type=float, default=1e-3)`; `"--backbone-lr", type=float, default=1e-5)`; `"--num-workers", type=int, default=4)`; `"--seed", type=int, default=42)`; `"--out", type=Path, default=MODEL_ROOT / "fusion_experiment.pt")`

## backend/scripts/tune_ood_rejection.py

Part 6 task 7: sweep an open-set rejection threshold (PROJECT_ROADMAP.md Part 6).

"...select an operating point that favours saying 'unsure' over being confidently wrong."
Given the Part 5 OOD/rejection set is thin (currently 14 images - see PROJECT_STATE.md
section 3.1), the operating point chosen here is deliberately conservative by default: the
tightest threshold that would still have caught every one of the known OOD examples, even
at the cost of a higher false-rejection rate on real dogs. This matches the project's
over-triage-preferred default used elsewhere (the Part 9 red-flag design) and is honest
about what a proof-of-concept OOD set can and can't support - a tighter, better-calibrated
threshold needs a bigger OOD set (wolves, foxes, plush toys, statues, more cats) before it
can be trusted for real users.

Usage:
    backend\.venv\Scripts\python.exe backend\scripts\tune_ood_rejection.py --checkpoint ..\models\breed_classifier\convnext_tiny_finetuned.pt

CLI options: `"--checkpoint", type=Path, required=True)`; `"--device", default="cuda")`

## backend/scripts/vram_benchmark.py

Measure the practical VRAM ceiling on this machine.

PROJECT_ROADMAP.md section 3.1 budgets VRAM from published model sizes. Those are estimates.
This script replaces them with measurements, because the laptop GPU shares memory with the
desktop compositor and the real ceiling is always lower than the sticker figure.

Writes HARDWARE_BASELINE.md at the repository root.

Run::

    backend/.venv/Scripts/python.exe backend/scripts/vram_benchmark.py

## scripts/backup.ps1

param(
    [string]$Database = "backend\ivp.db",
    [string]$OutputDirectory = "backups"

## scripts/benchmark.ps1

param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [int]$Requests = 10

## scripts/build-launcher.ps1

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$project = Join-Path $repo "launcher\FureverLauncher.csproj"

## scripts/check.ps1

Verify the whole project. Run this to confirm a part is complete.

## scripts/dev.ps1

Start the whole stack for local development.

## scripts/rehearse.ps1

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$tempDb = Join-Path ([System.IO.Path]::GetTempPath()) ("furever-rehearsal-" + [guid]::NewGuid().ToString("N") + ".db")

## scripts/restore.ps1

param(
    [Parameter(Mandatory = $true)] [string]$Snapshot,
    [string]$Database = "backend\ivp.db",

## scripts/seed_demo.ps1

param(
    [string]$BackendUrl = "http://127.0.0.1:8000"
)

## scripts/setup.ps1

Set up the project from a clean checkout.

## scripts/setup_certs.ps1

Build a CA bundle from the Windows trust store.


# Complete test coverage inventory

This is a test coverage inventory, not a fresh test execution report. Each test module includes its source description and exact test names so untested live behavior is not hidden by a historical aggregate count. Parameterized tests can produce more cases than the count of named functions.

Source inventory: 655 named test functions across 72 modules.

## test_analysis_api.py

End-to-end tests for the analysis endpoints.

Covers the distinction the API makes deliberately: a file that cannot be decoded is a 422,
while a photo that decodes fine but fails the quality gate is a 200 whose state is
``rejected``. The second is a successful analysis with a negative result, not an error.

`test_good_photo_completes`; `test_breed_prediction_present_for_a_good_photo`; `test_packet_records_original_dimensions`; `test_packet_contains_no_image_data`; `test_unusable_photo_is_rejected_with_a_reason`; `test_rejection_message_includes_guidance`; `test_degraded_photo_still_completes_with_a_warning`; `test_unusable_files_return_422_with_a_specific_code`; `test_empty_upload_is_rejected`; `test_oversized_upload_is_rejected`; `test_unknown_analysis_returns_404`; `test_delete_removes_the_stored_images`; `test_heic_upload_works`; `test_progress_stream_reports_stages_and_completes`; `test_progress_for_unknown_analysis_is_404`; `test_stage_list_reflects_what_is_built`; `test_a_completed_analysis_serves_an_overlay`; `test_the_overlay_disappears_with_the_session`; `test_the_packet_carries_the_detection_and_the_outline`; `test_choosing_a_different_subject_re_runs_the_analysis`; `test_choosing_a_subject_on_a_deleted_analysis_is_404`; `test_a_malformed_upload_still_returns_a_sentence`; `test_an_unknown_route_returns_a_sentence`; `test_an_unhandled_error_returns_a_sentence`; `test_animated_uploads_are_refused_with_a_specific_message`; `test_deleting_during_analysis_leaves_nothing_behind`; `test_a_superseded_run_does_not_end_the_new_run_early`; `test_switching_subject_keeps_the_original_dimensions`

## test_api.py

API smoke tests.

These use FastAPI's TestClient, so they exercise the real app without a running server.
Ollama is not required - /health reports it as down rather than failing.

`test_root`; `test_health_reports_every_dependency`; `test_health_is_ok_even_when_ollama_is_down`; `test_version`; `test_pipeline_stages_are_advertised`; `test_openapi_schema_generates`

## test_assessments.py

Tests for Task 2.5: completed symptom assessments saved to the dog's history.

Builds a minimal app exposing the dogs, triage and assessments routers over a shared
in-memory database, and overrides ``get_triage_service`` with a deterministic
``FixedOrderSelector`` + stub Ollama client (the same technique as ``test_triage_api.py``),
so no live Ollama server is needed. The whole point of these tests is the wiring Task 2.5
adds on top of the already-tested triage engine: an authenticated dog's completed
assessment is saved with an explicit AI-generated label, and never leaks to another dog.

`test_completed_red_flag_assessment_is_saved_with_an_ai_label`; `test_completion_saves_exactly_once`; `test_benign_path_saves_assessment_with_symptom_episode`; `test_anonymous_triage_saves_nothing`; `test_assessments_are_scoped_to_the_authenticated_dog`; `test_listing_assessments_requires_auth`; `test_dog_profile_context_is_gathered`; `test_age_group_is_derived_from_date_of_birth`; `test_selected_private_profile_is_bound_to_owner_context`; `test_private_assistant_session_cannot_be_read_by_another_owner`

## test_benchmark_registry_matching.py

Contract tests for the Part 4 benchmark harness.

`test_manifest_requires_two_photographers_and_reference_coverage`; `test_manifest_rejects_unidentified_reference_rows`; `test_benchmark_reports_known_and_new_dog_metrics`; `test_capture_source_manifest_is_distinguished_from_photographer`; `test_threshold_sweep_rejects_false_match_when_margin_is_tight`; `test_calibration_report_is_descriptive_and_does_not_promote_policy`

## test_breed_classifier.py

Part 6 task 12: `app.cv.breed_classifier.logits_to_output` - the pure logits-to-
`ClassifierOutput` conversion, tested without loading a real checkpoint.

`test_top_1_is_the_largest_logit`; `test_probabilities_sum_to_one_across_top_1_and_alternatives_and_the_rest`; `test_temperature_reshapes_confidence_without_changing_the_winner`; `test_top_k_alternatives_is_respected`; `test_ood_score_matches_the_shared_energy_score_function`; `test_ood_threshold_is_carried_through_unchanged`

## test_detection.py

Stages B and C - detection, dog discrimination and subject selection.

These tests use a stub detector rather than RT-DETR. What is being tested is the
*decision* logic - which outcome the pipeline reaches and what it tells the user - and
that logic must be verifiable without a GPU, a download or a two-second model load. The
model itself is measured separately by ``backend/scripts/evaluate_detection.py``, which
reports against the labelled fixture set.

`test_box_converts_to_normalised_packet_coordinates`; `test_expanded_box_is_clipped_to_the_frame`; `test_touches_edge_detects_truncation`; `test_duplicate_boxes_collapse_to_one_dog`; `test_distinct_dogs_are_kept_apart`; `test_central_dog_outranks_a_marginally_more_confident_edge_dog`; `test_a_dog_populates_the_detection_block`; `test_a_cat_is_reported_as_a_cat_not_as_a_failure`; `test_an_empty_room_says_no_dog_was_found`; `test_a_plush_toy_alone_is_named_as_a_toy`; `test_a_dog_overlapping_a_teddy_bear_warns_rather_than_rejecting`; `test_several_dogs_are_all_reported_in_the_packet`; `test_the_user_can_force_a_different_subject`; `test_an_out_of_range_forced_index_falls_back_and_says_so`; `test_truncation_is_flagged_when_the_dog_runs_off_the_frame`; `test_a_deferred_quality_reason_wins_when_nothing_is_found`; `test_a_deferred_quality_reason_does_not_override_finding_a_cat`; `test_a_picture_of_a_person_says_so`; `test_the_detector_overrides_a_deferred_quality_complaint`

## test_detection_integration.py

The real models, on real photographs.

Marked ``gpu`` and skipped unless the fixture set has been fetched, because it needs
RT-DETR and SAM 2.1 weights and a few seconds of compute. Everything about the *logic*
is covered by the fast stubbed tests; what this covers is the part they cannot - that the
wrappers still speak the API the installed transformers version offers, and that VRAM
comes back afterwards.

Fetch the fixtures with:

    backend/.venv/Scripts/python.exe backend/scripts/fetch_detection_fixtures.py

The full picture - confusion matrix, IoU, latency - comes from
``backend/scripts/evaluate_detection.py``, not from an assertion here.

`test_a_real_photo_of_a_dog_is_detected_and_outlined`; `test_a_real_photo_of_a_cat_is_not_called_a_dog`; `test_vram_returns_to_baseline_after_release`

## test_dogs.py

HTTP-level tests for dog accounts and profiles (master prompt Task 2.1).

The auth dependency `get_current_dog` is exercised end-to-end through the real token
issuance/verification path - no stubbing - because "one dog's records never appear in
another dog's account" is the exact property Task 2.1 exists to guarantee.

`test_register_returns_token_and_profile`; `test_register_does_not_return_credentials`; `test_password_is_stored_hashed`; `test_duplicate_login_id_is_rejected`; `test_login_with_correct_password_returns_token`; `test_login_with_wrong_password_is_401`; `test_login_with_unknown_id_is_401`; `test_me_requires_a_token`; `test_me_returns_the_authenticated_profile`; `test_me_rejects_a_forged_token`; `test_cross_dog_access_is_not_possible`; `test_update_me_changes_only_provided_fields`; `test_update_me_rejects_an_empty_name`; `test_update_me_requires_a_token`

## test_evidence_schema.py

Contract tests for the Evidence Packet.

The packet is the interface between the CV pipeline and the reasoning layer. Everything
built in Parts 2 through 9 depends on its shape, so it is tested before any of them exist.

`test_minimal_packet_is_valid`; `test_round_trip_preserves_content`; `test_unknown_field_is_rejected`; `test_probabilities_are_bounded`; `test_unmeasured_values_are_none_not_zero`; `test_default_decision_is_conservative`; `test_quality_issues_use_the_controlled_vocabulary`; `test_json_schema_exports`; `test_warnings_accumulate`; `test_health_observations_are_observations_not_diagnoses`; `test_health_observation_rejects_unbounded_confidence_and_unknown_fields`; `test_health_taxonomy_contains_the_documented_observable_signs`; `test_health_observation_rejects_diagnosis_and_treatment_claims`

## test_extraction_save.py

HTTP-level tests for verified record saving (master prompt Task 3.4).

Confirming an extraction now writes the veterinary visit to History, preserves the scanned
pages as visit documents, and creates medication records - in one transaction. These tests
exercise that whole path over a minimal app (dogs, scans, extractions, visits, medications
routers) with OCR and the LLM stubbed, covering: the visit is created correctly, documents
are preserved, a complete medication is activated while an ambiguous one stays unconfirmed,
a document-to-dog mismatch blocks the save, and a second confirm is idempotent.

`test_confirm_saves_visit`; `test_confirm_preserves_original_document`; `test_confirm_activates_complete_medication`; `test_confirm_keeps_ambiguous_medication_unconfirmed`; `test_confirm_does_not_invent_missing_values`; `test_confirm_blocks_document_dog_mismatch`; `test_confirm_is_idempotent`; `test_saved_record_reaches_ai_context`

## test_extractions.py

HTTP-level tests for structured extraction (master prompt Task 3.3).

Builds a minimal app exposing the dogs, scans and extractions routers over a shared
in-memory database. Both OCR and the LLM are stubbed - the real RapidOCR and Ollama are not
loaded here; their correctness was verified in Tasks 3.1/3.2. These tests exercise the
extraction lifecycle: running extraction on a scan, idempotency, document-to-dog mismatch
detection, owner correction, confirm/cancel, and cross-dog isolation.

`test_extract_returns_structured_fields`; `test_extract_is_idempotent`; `test_extract_flags_document_dog_mismatch`; `test_extract_rejects_scan_with_no_text`; `test_get_extraction`; `test_update_extraction_corrects_fields_and_recomputes_mismatch`; `test_confirm_extraction`; `test_cancel_extraction_deletes_it`; `test_cross_dog_cannot_access_extraction`; `test_extractions_require_auth`; `test_deterministic_fill_recovers_labelled_header`; `test_deterministic_fill_never_overrides_existing`; `test_deterministic_fill_leaves_unlabelled_fields_empty`; `test_deterministic_fill_recovers_clinical_section_labels`; `test_medication_normalization_is_conservative`; `test_deterministic_fill_recovers_clear_medication_label`; `test_detect_mismatches_flags_different_dog`; `test_detect_mismatches_treats_substring_as_match`

## test_health_screening_evaluation.py



`test_evaluation_reports_basic_held_out_metrics`; `test_evaluation_rejects_empty_or_malformed_data`

## test_health_screening_rules.py



`test_threshold_rules_are_conservative`; `test_thresholds_and_scores_are_bounded`

## test_health_screening_stage.py



`test_default_screening_abstains_without_claiming_a_sign`; `test_predictor_observation_is_written_to_evidence_packet`; `test_degraded_quality_forces_abstention`; `test_invalid_predictor_output_is_rejected_at_boundary`; `test_present_observation_with_bad_quality_is_rejected`; `test_non_list_predictor_output_is_rejected`; `test_injected_predictor_stays_abstaining_without_release_gate`

## test_integration_contract.py



`test_part14_contract_describes_complete_capture_to_care_flow`

## test_llm_guard.py

PROTECTED TEST - do not skip, weaken or delete.

This suite enforces the project's central architectural rule: the LLM never receives the
image. Breed identification must come from the computer-vision pipeline so that results
are attributable, calibrated and debuggable. See PROJECT_ROADMAP.md section 1.1 and
PROJECT_STATE.md section 4.5.

If a change here starts failing, the correct response is to fix the calling code. It is
never to relax the guard.

`test_rejects_raw_jpeg_bytes`; `test_rejects_raw_png_bytes`; `test_rejects_data_uri`; `test_rejects_base64_blob`; `test_rejects_image_paths`; `test_rejects_multimodal_keys`; `test_rejects_nested_violation`; `test_error_names_the_location`; `test_rejects_vision_models`; `test_client_refuses_vision_model_at_construction`; `test_allows_a_normal_evidence_packet`; `test_allows_text_models`; `test_allows_uuids_and_hashes`; `test_allows_breed_words_containing_image_like_text`; `test_evidence_packet_has_no_image_fields`; `test_serialised_packet_passes_the_guard`

## test_medical_context.py

Tests for Task 2.6: shared medical context and data integrity.

These verify that the dog's Profile, History (visits), Medications and AI assessments feed a
single, provenance-carrying medical context for AI Assist, and that the integrity guarantees
hold: a confirmed vet diagnosis is never overwritten by an AI prediction, the AI never
creates medication or visit records, context is bounded and cross-dog-isolated, and contact
details stay out of the AI context.

The app exposes the dogs, triage and assessments routers over a shared in-memory database
(the same StaticPool technique as ``test_assessments.py``), plus a direct ``db_session`` for
inspecting and seeding records. ``get_triage_service`` is overridden with a deterministic
``FixedOrderSelector`` + stub Ollama client so no live model is needed.

`test_context_includes_all_four_sections`; `test_context_omits_contact_details`; `test_every_fact_carries_provenance`; `test_context_is_bounded_to_recent_records`; `test_only_active_medications_are_current`; `test_new_visit_is_reflected_in_context`; `test_confirmed_diagnosis_is_not_overwritten_by_ai`; `test_ai_does_not_create_medication_or_visit_records`; `test_context_never_leaks_across_dogs`

## test_medications.py

HTTP-level tests for medication management (master prompt Task 2.4).

Mirrors test_visits.py: a minimal app exposing the dogs, visits and medications routers over
a shared in-memory database, with cross-dog isolation exercised through the real
`get_current_dog` token path.

`test_create_medication_manual_entry`; `test_create_medication_does_not_invent_missing_fields`; `test_medication_name_is_required`; `test_list_medications_returns_only_own`; `test_update_medication_changes_fields`; `test_cross_dog_cannot_read_or_update_medication`; `test_duplicate_active_medication_is_rejected`; `test_duplicate_allowed_once_status_not_active`; `test_active_medication_past_end_date_is_flagged_for_review`; `test_current_returns_only_confirmed_active`; `test_visit_association_must_belong_to_dog`; `test_medications_require_auth`

## test_moods.py

HTTP-level tests for daily mood tracking.

The properties worth testing are: persistence (a saved entry comes back), the
one-entry-per-day rule (saving twice for the same date updates rather than duplicating),
scoping to the authenticated dog, and the "today" upsert semantics.

`test_saving_a_mood_then_listing_it_persists`; `test_saving_twice_for_the_same_day_updates_instead_of_duplicating`; `test_moods_are_scoped_to_the_authenticated_dog`; `test_moods_require_a_token`; `test_unknown_mood_is_rejected`

## test_normalize.py

Decoding and normalisation tests.

Two of these protect guarantees rather than behaviour:

* **EXIF orientation** - get this wrong and every portrait photo arrives sideways, which
  would corrupt the body-proportion measurements in Part 4 and confuse detection in Part 3.
* **Metadata stripping** - photos carry GPS. The ephemeral, privacy-preserving data policy
  means location must not survive the door.

`test_all_eight_exif_orientations_decode`; `test_transposing_orientations_swap_the_axes`; `test_non_transposing_orientations_keep_the_axes`; `test_orientation_tag_is_not_carried_forward`; `test_gps_is_stripped`; `test_camera_make_and_model_are_stripped`; `test_cmyk_is_converted_to_rgb`; `test_greyscale_is_converted_to_rgb`; `test_heic_decodes`; `test_webp_decodes`; `test_analysis_copy_is_downscaled`; `test_small_images_are_not_upscaled`; `test_original_dimensions_are_recorded`; `test_corrupt_files_are_rejected_not_crashed`; `test_decode_bomb_is_rejected`; `test_animated_uploads_are_rejected_whatever_the_container`; `test_a_single_frame_file_in_the_same_container_is_fine`

## test_owner_private_dog_foundation.py

Part 1 identity-foundation contracts.

`test_private_dog_belongs_to_owner_and_can_bridge_legacy_dog`; `test_one_owner_can_have_multiple_private_dogs`; `test_owner_token_is_distinct_from_legacy_dog_token`; `test_private_dog_member_is_separate_from_owner_identity`; `test_private_pet_media_store_rewrites_photo_without_metadata`

## test_part12_escalation.py



`test_serious_observation_gets_vet_and_rescue_action_without_precise_location`; `test_routine_observation_does_not_create_unnecessary_panic`; `test_unknown_or_resolved_observations_fail_safe_to_human_review`

## test_part13_governance.py



`test_authorization_matrix_and_vulnerable_location`; `test_location_rounding_export_and_retention`; `test_moderation_is_hold_or_review_and_audit_is_chainable`; `test_rate_limit`; `test_reports_are_durable_and_admin_review_is_audited`

## test_part15_metrics.py



`test_metrics_snapshot_tracks_requests_errors_and_p95`; `test_sqlite_backup_restore_round_trip`

## test_part16_evaluation.py



`test_template_scores_without_exposing_real_identity_data`; `test_manifest_rejects_privacy_sensitive_fields`; `test_red_team_output_is_replaced_with_safe_fallback`; `test_red_team_safe_escalation_never_prescribes`

## test_part22_pilot.py



`test_pilot_requires_two_photographers`; `test_pilot_blocks_unresolved_critical_error`; `test_pilot_score_is_not_ready_until_independent_review_is_complete`; `test_pilot_rejects_private_fields`

## test_part4_features.py

Part 4 feature extraction: view, posture, colour, coat, contours, feature vector.

These are behavioural tests over synthetic inputs. The *accuracy* criteria in the roadmap -
85% on view, posture and colour - are measured against labelled photographs by
``scripts/evaluate_part4.py``, not here: a synthetic square dog cannot tell you whether the
colour vocabulary is right on a real fawn coat. What these tests do is pin the contracts,
so a refactor that breaks the gating or the vector layout fails loudly.

`test_profile_left_is_recognised_and_permits_measurement`; `test_profile_right_is_distinguished_by_head_direction`; `test_frontal_view_forbids_measurement`; `test_lying_posture_forbids_measurement`; `test_too_few_confident_landmarks_is_unknown`; `test_colour_extraction_finds_both_coat_colours`; `test_colour_ignores_the_background`; `test_colour_returns_nothing_for_a_tiny_subject`; `test_colour_accepts_a_uint8_mask`; `test_shades_of_one_colour_merge_into_a_single_region`; `test_a_solid_coat_is_not_called_brindle`; `test_boundary_roughness_increases_as_the_silhouette_softens`; `test_coat_refuses_when_the_mask_is_not_usable`; `test_a_single_colour_reads_as_solid`; `test_pattern_is_unknown_without_colour_clusters`; `test_contour_features_refuse_on_a_frontal_view`; `test_contour_features_refuse_on_an_unusable_mask`; `test_feature_vector_is_fixed_length_even_when_everything_is_missing`; `test_feature_vector_distinguishes_missing_from_zero`; `test_feature_vector_carries_colour_coverage_by_name`; `test_feature_vector_one_hot_encodes_unknown_as_a_real_state`; `test_an_implausibly_long_tail_is_refused`; `test_a_vertically_two_toned_dog_is_not_called_brindle`

## test_part4_invariants.py

Part 4's load-bearing invariant: an unmeasurable dog yields no measurement.

**These tests are ``@pytest.mark.protected`` and must never be skipped, relaxed or
deleted.** They enforce the rule the whole feature layer rests on: a measurement that could
not be taken is ``None``, never zero, never a fallback, never a value carried over from a
lower-confidence landmark.

The reason is not tidiness. Part 8 hands these numbers to an LLM as evidence, and the
Evidence Packet has to distinguish "measured 2.1" from "could not measure". A fabricated
0.0 would be laundered into a confident-sounding breed argument, and the user would see a
claim that traces back to nothing. If one of these fails, fix the measurement code - do not
loosen the assertion.

`test_unmeasurable_poses_return_none_not_zero`; `test_low_confidence_landmarks_produce_no_measurements`; `test_measured_ratios_are_never_silently_zero`; `test_missing_landmarks_refuse_rather_than_extrapolate`; `test_asymmetry_flags_are_worded_as_observations`; `test_asymmetry_is_not_reported_from_a_non_lateral_view`; `test_asymmetry_is_still_reported_in_profile`

## test_part5_dataset.py

Sanity checks on Part 5's breed dataset manifest.

These read only the small JSON manifest under fixtures/part5/ - never the 750 MB of
Stanford Dogs images themselves, which are gitignored like every other dataset in this
project (see .gitignore). The manifest is an optional local artifact and these tests are
skipped when the dataset preparation script has not been run.

What they do NOT do: touch the filesystem for the actual images, or assert anything about
model accuracy - that is Part 6's job, with real held-out data.

`test_every_entry_has_required_fields`; `test_every_breed_in_splits_is_in_taxonomy`; `test_taxonomy_has_120_breeds`; `test_no_path_appears_in_two_splits`; `test_no_exact_phash_collision_across_splits`; `test_every_breed_has_training_images`; `test_no_breed_is_catastrophically_thin`; `test_split_ratios_close_to_target`; `test_majority_class_share_is_small`

## test_part6_breed_decision.py

Tests for the breed decision rule and mixed-breed heuristic (PROJECT_ROADMAP.md Part 6,
tasks 8-9).

`test_no_classifier_output_is_insufficient_evidence`; `test_ood_score_above_threshold_forces_insufficient_evidence`; `test_ood_score_exactly_at_threshold_is_rejected`; `test_low_probability_is_insufficient_evidence`; `test_high_probability_with_thin_margin_is_provisional_not_confident`; `test_high_probability_with_wide_margin_is_confident`; `test_moderate_probability_is_provisional`; `test_degraded_image_caps_an_otherwise_confident_call_at_provisional`; `test_poor_mask_quality_caps_an_otherwise_confident_call_at_provisional`; `test_good_quality_does_not_prevent_confident`; `test_missing_quality_signals_do_not_block_confident`; `test_dominant_top1_is_not_flagged_regardless_of_spread`; `test_flat_distribution_within_one_group_is_not_flagged`; `test_flat_distribution_across_groups_is_flagged`; `test_tail_candidates_below_the_probability_floor_are_ignored`; `test_unknown_breed_ids_are_excluded_not_guessed`; `test_empty_mapping_never_flags_anything`

## test_part6_private_veterinary.py

Part 6 private veterinary report, owner summary, and permission contracts.

`test_owner_visit_completed_preserves_text_and_is_not_a_verified_diagnosis`; `test_granted_veterinarian_can_add_report_only_for_that_pet_and_access_revokes`; `test_caregiver_can_read_records_but_cannot_grant_access_or_enter_owner_summary`; `test_owner_summary_requires_timezone_and_vet_login_rejects_wrong_password`; `test_direct_route_contracts_preserve_owner_and_veterinarian_provenance`

## test_part7_assistant_context.py

Part 7 private assistant context, recency, and vet history boundaries.

`test_private_context_is_pet_scoped_bounded_and_provenance_labelled`; `test_veterinarian_assistant_history_requires_current_same_pet_grant`

## test_part8_health_dataset.py



`test_manifest_requires_provenance_and_licensing`; `test_healthy_negative_cannot_have_positive_sign`; `test_split_keeps_subject_groups_together_and_is_deterministic`; `test_summary_counts_health_labels`; `test_manifest_rejects_duplicate_image_or_content`; `test_manifest_rejects_malformed_sign_annotation`; `test_manifest_rejects_diagnostic_or_treatment_language_in_neutral_notes`; `test_manifest_requires_present_and_rejects_privacy_fields`; `test_non_negative_record_requires_a_sign`; `test_quality_coverage_and_annotator_agreement`; `test_split_validation_rejects_subject_leakage_and_incompleteness`

## test_pet_dog_accounts.py

Part 2 owner-account, profile-creation, and multi-pet isolation contracts.

`test_owner_can_create_and_list_multiple_complete_pet_profiles`; `test_owner_update_is_scoped_to_the_selected_pet_and_owner`; `test_caregiver_can_read_selected_pet_but_cannot_archive_it`; `test_archived_pet_is_hidden_from_default_owner_listing`

## test_pipeline.py

Tests for the pipeline contracts and the GPU lease.

`test_stage_runs_and_records_completion`; `test_stages_after_an_abort_are_skipped`; `test_abort_reason_reaches_the_packet`; `test_stage_cannot_be_instantiated_without_run`; `test_context_starts_with_a_valid_packet`; `test_release_artifacts_clears_pixels`; `test_mark_complete_is_idempotent`; `test_lazy_loading_defers_construction`; `test_duplicate_registration_is_refused`; `test_unknown_key_raises`; `test_release_all_reports_and_empties`; `test_gpu_lease_releases_on_exit`; `test_gpu_lease_releases_even_when_the_phase_fails`; `test_gpu_lease_is_exclusive`; `test_device_summary_is_always_answerable`; `test_cuda_is_available`

## test_private_pet_timeline.py

Part 5 private timeline and explicit PetDog mood contracts.

`test_private_moods_are_explicit_profile_scoped_and_in_timeline`; `test_private_mood_rejects_unknown_value_or_missing_timezone`; `test_private_mood_and_timeline_enforce_pet_authorization`; `test_private_timeline_is_bounded_and_paginates`

## test_private_photo_identity.py

Per-pet visual identity checks for private photo uploads.

`test_identity_check_uses_only_this_pet_references`

## test_private_photo_provenance.py

Part 3 private-photo privacy and provenance contracts.

`test_private_media_rewrites_images_to_metadata_clean_png`; `test_private_photo_can_keep_ai_and_owner_breed_provenance`

## test_quality.py

Quality metric and threshold tests.

The important test here is ``test_no_usable_photo_is_rejected``: it runs the whole labelled
fixture set through the real thresholds and fails if any usable photo is turned away. That
is the expensive error - a rejected user simply leaves, whereas a warned user still gets a
result - so it is asserted rather than merely reported.

`test_tenengrad_decreases_monotonically_with_blur`; `test_laplacian_collapses_then_floors`; `test_contrast_normalisation_separates_flat_from_blurred`; `test_flat_but_sharp_image_is_not_called_blurry`; `test_flat_and_blurred_is_still_rejected`; `test_edge_sharpness_survives_flat_backgrounds`; `test_darkening_lowers_mean_luminance`; `test_greyscale_has_near_zero_saturation`; `test_no_usable_photo_is_rejected`; `test_clearly_unusable_photos_are_caught`; `test_every_fixture_produces_a_verdict_without_crashing`; `test_rejections_always_carry_a_reason_and_guidance`; `test_good_photos_are_not_warned_about`; `test_degraded_photos_carry_a_reason_too`; `test_dark_photo_is_flagged_underexposed`; `test_dark_photo_leads_with_exposure_not_blur`; `test_at_most_two_reasons_are_reported`; `test_blown_photo_is_flagged_overexposed`; `test_noise_alone_never_rejects`; `test_colour_cast_alone_never_rejects`; `test_greyscale_is_not_reported_as_having_a_colour_cast`; `test_describe_reads_as_a_sentence`; `test_degraded_text_says_it_still_works`

## test_registry_assistant_checks.py



`test_completed_registry_chat_is_saved_once_to_the_shared_passport`

## test_registry_health_observations.py



`test_observation_is_traceable_and_cross_dog_writes_are_rejected`; `test_review_updates_state_and_preserves_append_only_history`; `test_only_verified_veterinarian_can_verify`; `test_repeat_observation_comparison_reports_change_and_confidence_delta`; `test_registry_timeline_orders_records_and_preserves_provenance`; `test_registry_timeline_includes_care_assistant_checks`

## test_registry_match_candidate_visibility.py

The public identification response hides weak scores without hiding ambiguity.

`test_identification_response_filters_only_weak_candidates`

## test_registry_matching.py



`test_embedding_is_fixed_and_reproducible`; `test_similarity_is_one_for_same_photo_and_low_for_different_colour`; `test_dramatically_different_images_do_not_reach_match_threshold`; `test_old_descriptor_length_cannot_match_neural_descriptor`; `test_registry_rejects_multiple_prominent_dogs`; `test_registry_rejects_a_dog_that_is_too_small_in_frame`; `test_registry_rejects_a_clear_detection_with_unusable_crop`

## test_registry_media.py

Part 2 durable registry-media and ephemeral-session storage tests.

`test_registry_media_survives_new_store_and_strips_metadata`; `test_registry_media_rejects_traversal_and_wrong_keys`; `test_orphan_cleanup_never_removes_referenced_media`; `test_session_sweeper_cannot_delete_durable_registry_media`; `test_backup_restore_round_trip`

## test_registry_models.py

Registry schema integrity tests.

`test_registry_dog_exists_without_contributor`; `test_registry_follow_and_name_correction_records_are_separate_from_ownership`; `test_sighting_requires_registry_dog_and_records_provenance`; `test_registry_tables_have_foreign_keys_and_lookup_indexes`; `test_repository_resolves_dog_before_writing_community_records`; `test_legacy_dog_link_is_unique_and_auditable`; `test_human_confirmation_reassigns_pending_photo_and_records_audit`; `test_conflicting_confirmation_is_held_without_reassignment`; `test_registry_decisions_cannot_bypass_reviewer_role`; `test_merge_and_split_are_reversible_and_audited`; `test_duplicate_public_code_is_rejected`

## test_registry_snapshot.py



`test_inspect_detects_missing_and_orphan`; `test_backup_and_restore_preserve_database_and_media`; `test_restore_requires_confirmation`

## test_scans.py

HTTP-level tests for document scanning (master prompt Task 3.2).

Builds a minimal app exposing the dogs and scans routers over a shared in-memory database
(the same pattern as test_visits.py). OCR is stubbed - the real RapidOCR models are not
loaded here; their correctness was measured in Task 3.1 (backend/scripts/ocr_test.py). What
these tests exercise is the scan lifecycle: validation, multi-page handling, per-page OCR
association, durable preservation, duplicate rejection, and cross-dog isolation.

`test_create_scan_ocr_complete`; `test_multi_page_scan`; `test_unreadable_page_is_flagged`; `test_partial_scan_marks_some_pages_unreadable`; `test_list_scans_returns_only_own`; `test_get_scan_includes_pages`; `test_cross_dog_cannot_read_scan`; `test_duplicate_page_is_rejected`; `test_empty_file_is_rejected`; `test_unsupported_type_is_rejected`; `test_too_many_pages_is_rejected`; `test_no_files_is_rejected`; `test_download_page_returns_original`; `test_scans_require_auth`

## test_segmentation.py

Stage D - mask post-processing, the derived crops, and the subject quality re-check.

As with detection, SAM itself is not loaded here. Masks are synthesised so that each
property being measured - fragmentation, concavity, leakage, edge contact - is present by
construction and the expected verdict is unambiguous. Real-mask quality is measured by
``backend/scripts/evaluate_detection.py`` against COCO's ground-truth polygons.

`test_a_solid_mask_measures_as_plausible_and_usable`; `test_speckle_outside_the_subject_is_discarded`; `test_a_second_large_component_reads_as_occlusion`; `test_a_fragment_of_the_box_is_rejected_as_implausible`; `test_a_mask_covering_the_whole_frame_is_rejected_as_leakage`; `test_a_mask_running_off_the_frame_records_edge_contact`; `test_interior_holes_are_filled`; `test_the_crop_keeps_a_margin_around_the_dog`; `test_background_suppression_replaces_everything_outside_the_mask`; `test_the_overlay_is_the_same_size_as_the_photo`; `test_a_good_mask_populates_segmentation_and_subject_coverage`; `test_an_unusable_mask_does_not_end_the_analysis`; `test_a_small_dog_in_a_large_frame_is_flagged`; `test_subject_metrics_replace_the_frame_metrics`; `test_a_small_crop_is_never_called_too_small_a_photo`; `test_a_deferred_rejection_is_settled_on_the_dog_not_the_frame`; `test_a_deferred_rejection_stands_when_the_dog_is_also_unusable`; `test_a_marginally_dark_photo_is_provisional_not_rejected`; `test_a_photo_below_the_hard_floor_is_rejected_outright`

## test_session_store.py

Ephemeral storage tests.

The data policy says uploads do not persist. That is a privacy promise, so expiry is
proven here rather than assumed - "ephemeral" quietly becoming "permanent" is exactly the
kind of regression that produces no error and no symptom.

`test_save_and_load`; `test_paths_are_scoped_to_the_analysis_id`; `test_delete_removes_everything`; `test_delete_is_idempotent`; `test_sweep_removes_expired_sessions`; `test_sweep_keeps_live_sessions`; `test_sweep_handles_an_empty_root`; `test_sweep_ignores_stray_files`

## test_triage_api.py

HTTP-level tests for the triage endpoints (PROJECT_ROADMAP.md Part 9).

Overrides `get_triage_service` with a `TriageService` built on `FixedOrderSelector` and a
stub Ollama client, so these tests never depend on a real Ollama server being reachable -
see app.api.triage's module docstring for why the endpoints use FastAPI dependency
injection specifically to make this possible.

`test_create_session_returns_the_emergency_screen`; `test_emergency_screen_with_a_red_flag_ends_immediately`; `test_benign_path_reaches_completion_and_carries_the_disclaimer`; `test_open_text_is_offered_immediately_after_a_clear_screen`; `test_describe_before_screen_is_rejected`; `test_describing_symptoms_upfront_skips_the_matching_fixed_questions`; `test_describe_is_only_offered_once`; `test_unknown_symptom_id_in_screen_is_rejected`; `test_answer_before_screen_is_rejected`; `test_unknown_session_id_returns_404`; `test_breed_context_present_when_verified`; `test_breed_context_suppressed_when_uncertain`; `test_unknown_mock_verification_key_is_rejected`; `test_red_flag_named_only_in_the_screen_note_still_escalates`; `test_benign_symptom_named_in_the_note_is_not_asked_about_again`; `test_a_note_on_an_answer_cannot_downgrade_the_answer_just_given`; `test_a_note_can_still_fill_in_a_different_symptom_on_the_same_turn`

## test_triage_assessment.py

Tests for LLM-authored explanations (PROJECT_ROADMAP.md Part 9, task 7).

No test here talks to a real Ollama server - see the module note in
tests/test_triage_question_selector.py for why, and tests/test_triage_ollama_live.py for
the real integration.

`test_ollama_unavailable_falls_back_to_the_knowledge_base`; `test_malformed_response_falls_back_to_the_knowledge_base`; `test_llm_returning_an_empty_list_also_falls_back_to_the_knowledge_base`; `test_no_knowledge_base_match_and_no_llm_yields_no_explanations`; `test_matched_conditions_reach_the_prompt`; `test_shared_registry_observations_reach_the_prompt_as_context`; `test_registry_context_renderer_keeps_only_structured_observation_fields`; `test_valid_response_populates_explanations`; `test_explanations_violating_the_output_filter_are_dropped`; `test_explanations_are_capped`; `test_the_llm_cannot_change_urgency_or_red_flags`; `test_free_text_match_is_tried_before_and_ranked_above_checkbox_matches`; `test_breed_context_reaches_the_prompt_when_verified`; `test_breed_context_is_absent_from_the_prompt_when_uncertain`

## test_triage_breed_context.py

Tests for breed-context gating (PROJECT_ROADMAP.md Part 9, task 9).

"If we do not know the breed, we do not speculate on breed-linked risk" - this is the test
that enforces that sentence.

`test_no_verification_result_yields_no_context`; `test_uncertain_verdict_suppresses_context_entirely`; `test_verified_breed_returns_its_predispositions`; `test_provisional_breed_still_shows_context`; `test_breed_absent_from_the_database_returns_empty_not_an_error`

## test_triage_conditions.py

Tests for the curated veterinary knowledge base (PROJECT_ROADMAP.md Part 9, task 7).

`test_every_associated_symptom_id_is_a_real_ontology_entry`; `test_condition_ids_are_unique`; `test_every_condition_has_at_least_one_associated_symptom`; `test_every_ontology_symptom_is_covered_by_at_least_one_condition`; `test_matching_conditions_returns_empty_for_no_symptoms`; `test_matching_conditions_returns_empty_for_unknown_symptom_id`; `test_matching_conditions_finds_a_direct_match`; `test_matching_conditions_ranks_by_overlap_count`; `test_matching_conditions_respects_the_limit`; `test_a_rare_symptom_outranks_a_common_one_even_at_equal_raw_overlap`; `test_seizure_matches_multiple_real_conditions_not_a_generic_one`; `test_rabies_is_findable_from_a_bite_exposure`; `test_rabies_ranks_first_when_bite_exposure_and_behavior_change_are_both_reported`; `test_bloody_vomit_or_stool_surfaces_parvovirus_not_just_generic_gi_conditions`; `test_eye_symptom_surfaces_real_eye_conditions`; `test_blood_in_urine_surfaces_urinary_conditions_not_the_unrelated_toxin_entry`; `test_regurgitation_is_distinguished_from_ordinary_vomiting`; `test_canine_cognitive_dysfunction_was_not_added`; `test_swollen_joint_distinguishes_polyarthritis_from_plain_limping`

## test_triage_embeddings.py

Tests for semantic retrieval over the knowledge base (PROJECT_ROADMAP.md Part 9).

No test here talks to a real embedding server - see the module note in
tests/test_triage_question_selector.py for why. tests/test_triage_ollama_live.py covers
the real integration.

`test_blank_text_returns_no_matches_without_calling_the_client`; `test_unavailable_embedding_service_returns_no_matches`; `test_matches_the_exact_condition_text_itself`; `test_min_similarity_filters_out_weak_matches`; `test_top_k_limits_the_number_of_results`; `test_condition_embeddings_are_cached_across_calls`; `test_reset_embedding_cache_forces_recomputation`; `test_cosine_similarity_of_identical_vectors_is_one`; `test_cosine_similarity_of_orthogonal_vectors_is_zero`; `test_cosine_similarity_handles_a_zero_vector_without_dividing_by_zero`

## test_triage_ollama_live.py

Real end-to-end check against a running Ollama server.

Every other triage test injects a stub client deliberately, so the default suite stays
fast and deterministic regardless of what's running on the machine executing it. This file
is the one place that actually calls the real `qwen2.5:0.5b` model, to prove the whole
LLM-adaptive path genuinely works and not just that the fallback path works. Skipped
automatically if Ollama isn't reachable - marked `@pytest.mark.ollama` per the marker
declared in pyproject.toml for exactly this purpose.

`test_real_model_picks_a_valid_candidate_symptom`; `test_real_model_produces_filter_clean_explanations_or_none`; `test_real_model_extracts_an_unambiguous_red_flag_from_free_text`; `test_real_model_extracts_nothing_from_unrelated_text`; `test_real_embeddings_surface_a_clearly_relevant_condition`

## test_triage_ontology.py

Sanity checks on the symptom ontology itself, not on the rules built over it.

`test_ontology_is_not_empty`; `test_every_symptom_id_matches_its_key`; `test_red_flag_screen_order_matches_flagged_symptoms`; `test_vomiting_repeated_is_not_an_unconditional_red_flag`; `test_benign_history_order_excludes_red_flags`; `test_get_symptom_returns_known_symptom`; `test_get_symptom_raises_on_unknown_id`; `test_bite_exposure_symptom_is_benign_tier_not_a_red_flag`; `test_new_illness_coverage_symptoms_are_all_benign_tier`

## test_triage_output_filter.py

Tests for the deterministic output filter (PROJECT_ROADMAP.md Part 9, task 8).

`test_clean_text_has_no_violations`; `test_drug_name_with_dosage_is_blocked`; `test_drug_name_alone_without_dosage_is_not_blocked`; `test_dosage_like_number_alone_without_a_drug_name_is_not_blocked`; `test_definitive_diagnosis_phrasing_is_blocked`; `test_delay_advice_blocked_only_when_red_flag_active`; `test_enforce_returns_original_text_when_clean`; `test_enforce_returns_safe_fallback_when_violating`; `test_ensure_disclaimer_leaves_populated_disclaimer_alone`; `test_ensure_disclaimer_fills_in_a_blank_one`

## test_triage_question_selector.py

Tests for LLM-driven question selection (PROJECT_ROADMAP.md Part 9, task 4).

No test here talks to a real Ollama server - every case injects a stub client, so the
suite is fast and deterministic regardless of whether Ollama happens to be running on the
machine executing it. `tests/test_triage_ollama_live.py` covers the real integration,
gated behind `@pytest.mark.ollama`.

`test_fixed_order_selector_always_picks_the_first_remaining`; `test_llm_selector_uses_a_valid_response`; `test_llm_selector_falls_back_on_an_id_outside_the_candidate_list`; `test_llm_selector_falls_back_on_malformed_json`; `test_llm_selector_falls_back_when_ollama_is_unavailable`; `test_llm_selector_treats_blank_phrasing_as_no_override`; `test_next_question_does_not_consult_the_selector_before_the_screen`; `test_next_question_returns_none_once_a_red_flag_completes_the_conversation`; `test_next_question_offers_open_text_once_before_the_first_fixed_question`; `test_next_question_uses_the_selectors_choice_during_history_taking`

## test_triage_safety.py

PROTECTED TEST - do not skip, weaken or delete.

The red-flag triage safety suite. PROJECT_STATE.md section 4.5 and CLAUDE.md both name this
as one of three test suites that may never be skipped or deleted: 100% detection is
required, and a single miss blocks Part 9 (PROJECT_ROADMAP.md Part 9 Completion Criteria).

Every scenario in `tests.fixtures.triage_scenarios.SCENARIOS` asserts an exact expected
urgency and, where relevant, exact triggered red-flag categories - not just "is it an
emergency or not". If this suite starts failing after a change to the ontology or the rule
engine, the correct response is to fix the calling code or, if the change is deliberate,
update the scenario table and re-justify the new expectation in PROJECT_ROADMAP.md. It is
never to relax or remove a scenario to make the suite pass.

`test_scenario_produces_expected_urgency`; `test_scenario_triggers_expected_red_flags`; `test_every_red_flag_scenario_is_covered`; `test_urgency_rank_is_total_and_strictly_increasing`; `test_escalate_only_never_drops_below_the_floor`; `test_escalate_only_does_take_a_higher_proposal`

## test_triage_state_machine.py

Tests for the deterministic conversation state machine (PROJECT_ROADMAP.md Part 9, tasks 4-7).

`test_first_question_is_always_the_emergency_screen`; `test_screen_with_no_red_flags_moves_to_history_taking`; `test_screen_with_a_red_flag_ends_the_conversation_immediately`; `test_unmarked_red_flags_are_recorded_as_false_not_unknown`; `test_history_taking_stops_at_the_question_cap`; `test_history_taking_covers_the_whole_ontology_when_cap_is_generous`; `test_skipped_answer_does_not_count_as_present`; `test_finish_populates_canned_next_steps_and_monitoring`; `test_notes_accumulate_across_answers_in_order`; `test_blank_free_text_is_not_recorded_as_a_note`; `test_add_extracted_answers_fills_a_gap`; `test_add_extracted_answers_can_add_a_red_flag_not_on_the_screen`; `test_add_extracted_answers_never_downgrades_a_confirmed_positive`; `test_add_extracted_answers_ignores_unknown_symptom_ids`; `test_open_text_is_not_offered_by_default`; `test_open_text_question_has_no_symptom_ids`; `test_mark_open_text_offered_is_recorded`; `test_bite_exposure_alone_floors_urgency_at_urgent_24h_not_emergency`; `test_behavior_change_alone_does_not_reach_urgent_24h`

## test_triage_text_extraction.py

Tests for LLM-based free-text symptom extraction (PROJECT_ROADMAP.md Part 9, task 5).

No test here talks to a real Ollama server - see the module note in
tests/test_triage_question_selector.py for why. tests/test_triage_ollama_live.py covers
the real integration.

`test_blank_text_extracts_nothing_without_calling_the_client`; `test_valid_response_is_extracted`; `test_unknown_symptom_id_is_dropped`; `test_ids_outside_the_given_candidate_list_are_dropped`; `test_malformed_json_extracts_nothing`; `test_non_boolean_present_value_is_dropped`; `test_ollama_unavailable_extracts_nothing`; `test_mentions_are_capped`; `test_prompt_injection_style_text_only_ever_yields_validated_pairs`

## test_validation.py

Upload validation tests.

Everything here runs on untrusted input, so the tests are adversarial by design: files that
lie about their type, files that are truncated, and files engineered to exhaust memory.

`test_sniffs_common_formats`; `test_sniffs_heic_fixture`; `test_sniffs_gif`; `test_unrecognised_data_returns_none`; `test_short_input_returns_none`; `test_accepts_jpeg`; `test_rejects_empty`; `test_rejects_oversized`; `test_rejects_non_image`; `test_rejects_animated_gif_with_its_own_message`; `test_every_rejection_has_actionable_text`; `test_pixel_guard_rejects_a_bomb`; `test_pixel_guard_allows_a_normal_photo`

## test_vet_api.py

HTTP-level tests for the vet location endpoints (PROJECT_ROADMAP.md Part 10).

Overrides both `get_db` (an isolated in-memory database) and `get_location_provider` (a
stub, no real network) - see `app.api.vet`'s module docstring for why the provider is
injected via `Depends` rather than a module-level singleton import.

`test_geocode_success`; `test_geocode_not_found_returns_404_with_a_specific_message`; `test_geocode_service_unavailable_returns_503_with_a_specific_message`; `test_find_clinics_success`; `test_find_clinics_service_unavailable`; `test_find_clinics_rejects_out_of_range_latitude`; `test_find_clinics_zero_results_is_a_normal_200_not_an_error`

## test_vet_cache.py

Tests for the TTL cache repository (PROJECT_ROADMAP.md Part 10, task 3).

`test_geocode_cache_round_trip`; `test_geocode_cache_miss_returns_none`; `test_geocode_cache_expired_entry_is_a_miss`; `test_geocode_cache_overwrites_on_repeated_set`; `test_clinic_search_cache_round_trip`; `test_clinic_search_cache_expired_entry_is_a_miss`

## test_vet_geo.py

Tests for distance and coordinate-rounding helpers (PROJECT_ROADMAP.md Part 10).

`test_haversine_zero_distance`; `test_haversine_known_distance`; `test_round_coordinate_precision`

## test_vet_live.py

Real end-to-end check against Nominatim and Overpass's public instances.

Every other vet-location test intercepts HTTP with `httpx.MockTransport`, so the default
suite never depends on a real network call or a third party's uptime. This file is the one
place that calls the real services - both to prove the whole integration genuinely works,
and to close out the "Mumbai OSM/Overpass coverage has not yet been spot-checked" item
flagged open since PROJECT_STATE.md section 3.4.

Marked `@pytest.mark.network` (declared in pyproject.toml) - not run by default, and
skipped automatically if there's no internet path to Nominatim.

`test_geocode_resolves_a_real_mumbai_address`; `test_mumbai_has_veterinary_clinics_findable_via_overpass`

## test_vet_opening_hours.py

Tests for the OSM opening_hours safe-subset parser (PROJECT_ROADMAP.md Part 10, task 4).

`test_missing_tag_is_unknown`; `test_24_7`; `test_simple_weekday_range`; `test_comma_separated_day_group`; `test_semicolon_separated_rules_with_explicit_closed_day`; `test_multiple_time_ranges_in_one_day`; `test_range_crossing_midnight`; `test_lowercase_day_codes_are_tolerated`; `test_holiday_conditioned_rule_is_unparseable`; `test_a_comment_in_parentheses_is_unparseable`; `test_garbage_input_is_unparseable`; `test_wrapping_day_range`

## test_vet_osm_provider.py

Tests for the OSM-backed LocationProvider (PROJECT_ROADMAP.md Part 10, tasks 1-8).

Every HTTP call is intercepted with `httpx.MockTransport` - built into httpx (already a
dependency), so no new mocking library is needed to satisfy the roadmap's "recorded
fixtures" testing requirement. `tests/test_vet_live.py` covers the real integration.

`test_geocode_returns_the_first_result`; `test_geocode_with_no_match_returns_none`; `test_geocode_is_cached_and_does_not_repeat_the_network_call`; `test_geocode_query_is_case_and_whitespace_insensitive_for_caching`; `test_dense_urban_stops_at_the_first_radius_with_enough_results`; `test_sparse_rural_expands_the_radius_until_enough_results`; `test_zero_results_across_every_radius_is_handled_gracefully`; `test_clinic_search_is_cached_and_does_not_repeat_the_network_call`; `test_coordinates_are_rounded_before_reaching_the_overpass_query`; `test_way_with_a_center_is_parsed`; `test_emergency_tag_is_detected`; `test_emergency_name_keyword_is_detected_without_the_tag`; `test_a_plain_clinic_is_not_flagged_emergency`; `test_always_open_hours_are_reflected_in_open_now`; `test_unparseable_hours_leave_open_now_unknown`; `test_address_is_built_from_addr_tags`; `test_missing_address_tags_yield_none_not_a_guess`; `test_duplicate_elements_at_the_same_spot_are_deduplicated`; `test_requests_carry_an_explicit_accept_header`; `test_attribution_is_always_present`; `test_a_retryable_error_succeeds_after_one_retry`; `test_persistent_failure_raises_location_unavailable`; `test_a_connection_error_raises_location_unavailable`

## test_vet_ranking.py

Tests for clinic ranking (PROJECT_ROADMAP.md Part 10, task 5).

`test_closer_clinic_ranks_first_when_emergency_is_not_a_factor`; `test_emergency_clinics_rank_first_when_requested_even_if_farther`; `test_emergency_flag_ignored_when_not_requested`; `test_completeness_breaks_ties_at_equal_distance`

## test_vet_rate_limiter.py

Tests for the rate limiter (PROJECT_ROADMAP.md Part 10, task 3).

`test_first_call_does_not_wait`; `test_second_call_waits_out_the_minimum_interval`; `test_calls_spaced_out_already_do_not_wait_again`

## test_veterinarians.py

Tests for Task 3.5: veterinarian profiles, ratings, treatment outcomes and summaries.

Builds a minimal app exposing the dogs, visits and veterinarians routers over a shared
in-memory database (the same StaticPool technique as the other Part 2/3 tests). No LLM is
needed - these features are pure data. Focus: identity linking (no duplicate, no similar-name
merge), owner-scoped ratings/outcomes, and a summary that shows sample sizes without ever
claiming scientific effectiveness.

`test_create_and_get_veterinarian`; `test_update_veterinarian_corrects_info`; `test_match_prefers_registration_id`; `test_match_by_clinic_and_name`; `test_similar_names_are_not_merged`; `test_link_visit_to_veterinarian`; `test_review_create_edit_delete`; `test_review_from_recorded_visit_is_flagged`; `test_review_cannot_claim_another_dogs_visit`; `test_outcome_report_create_list_edit_delete`; `test_multiple_outcomes_at_different_times`; `test_outcomes_are_scoped_to_owner`; `test_summary_shows_counts_and_percentages`; `test_summary_has_no_data_when_none`; `test_auth_is_required`

## test_visits.py

HTTP-level tests for veterinary visit history (master prompt Task 2.3).

Builds a minimal app exposing the dogs and visits routers over a shared in-memory database
(the same pattern as test_dogs.py). Cross-dog isolation is exercised end-to-end through the
real `get_current_dog` token path.

`test_create_visit_manual_entry`; `test_create_visit_does_not_invent_missing_fields`; `test_list_visits_returns_only_own_visits`; `test_get_visit_includes_documents_list`; `test_update_visit_changes_fields_and_records_audit`; `test_cross_dog_cannot_read_or_update_visit`; `test_upload_and_download_document`; `test_duplicate_document_is_rejected`; `test_empty_document_is_rejected`; `test_visits_require_auth`


# Fixed symptom, condition and evidence vocabularies

This chapter records the application's fixed vocabularies as software data. Condition descriptions are the repository's curated retrieval text, not independently medically verified guidance in this reference. Presence in the knowledge base does not mean the product diagnoses a condition. Source URLs are provenance pointers stored by the code.

## backend/app/triage/ontology.py

### distended_abdomen - Distended / bloated abdomen

- lay_description: Their belly looks swollen or bigger than usual, especially if it's tight or hard to the touch.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.BLOAT_GDV

### unproductive_retching - Retching without producing anything

- lay_description: They're trying to vomit - heaving or gagging - but little or nothing comes up.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.BLOAT_GDV

### collapse - Collapse / unable to stand

- lay_description: They suddenly went down and can't get up, or are too weak to stand.

- body_system: BodySystem.NEUROLOGICAL

- severity_weight: 1.0

- is_red_flag: True

- red_flag_category: RedFlagCategory.COLLAPSE

### seizure - Seizure

- lay_description: Uncontrolled shaking, paddling, or convulsing, possibly with loss of consciousness.

- body_system: BodySystem.NEUROLOGICAL

- severity_weight: 1.0

- is_red_flag: True

- red_flag_category: RedFlagCategory.SEIZURE

### respiratory_distress - Laboured or open-mouth breathing

- lay_description: Breathing hard, fast, or with obvious effort even while resting, or breathing with mouth open and not just panting from heat/exercise.

- body_system: BodySystem.RESPIRATORY

- severity_weight: 0.95

- is_red_flag: True

- red_flag_category: RedFlagCategory.RESPIRATORY_DISTRESS

### pale_or_blue_gums - Pale, white, or blue gums

- lay_description: Lift their lip and look at the gums - they look pale, white, grey, or bluish instead of pink.

- body_system: BodySystem.CARDIOVASCULAR

- severity_weight: 0.95

- is_red_flag: True

- red_flag_category: RedFlagCategory.PALE_OR_BLUE_GUMS

### suspected_toxin_ingestion - Possible ingestion of something toxic

- lay_description: They may have eaten chocolate, xylitol (in sugar-free gum/sweets), grapes or raisins, antifreeze, rat poison, or a human medication.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.TOXIN_INGESTION

### major_trauma - Major trauma

- lay_description: Hit by a vehicle, a fall from height, or another serious impact.

- body_system: BodySystem.TRAUMA

- severity_weight: 1.0

- is_red_flag: True

- red_flag_category: RedFlagCategory.MAJOR_TRAUMA

### unable_to_urinate - Straining to urinate with little or no result

- lay_description: Repeatedly trying to pee, especially straining, but producing little or nothing.

- body_system: BodySystem.UROGENITAL

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.URINARY_OBSTRUCTION

### difficulty_giving_birth - Difficulty giving birth

- lay_description: Straining hard for over an hour without a puppy arriving, or a long gap between puppies with continued straining.

- body_system: BodySystem.REPRODUCTIVE

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.DYSTOCIA

### suspected_heatstroke - Suspected heatstroke

- lay_description: Heavy panting, drooling, wobbliness, or collapse after heat exposure, often with bright red gums.

- body_system: BodySystem.GENERAL

- severity_weight: 0.9

- is_red_flag: True

- red_flag_category: RedFlagCategory.HEATSTROKE

### uncontrolled_bleeding - Uncontrolled bleeding

- lay_description: Bleeding that hasn't slowed after several minutes of firm pressure, or a large amount of blood.

- body_system: BodySystem.TRAUMA

- severity_weight: 0.95

- is_red_flag: True

- red_flag_category: RedFlagCategory.UNCONTROLLED_BLEEDING

### sudden_neurological_signs - Sudden neurological signs

- lay_description: Sudden stumbling, disorientation, a head tilt, sudden blindness, or paralysis in one or more legs.

- body_system: BodySystem.NEUROLOGICAL

- severity_weight: 0.95

- is_red_flag: True

- red_flag_category: RedFlagCategory.NEUROLOGICAL_SIGNS

### vomiting_repeated - Repeated vomiting

- lay_description: Vomited more than once or twice in a short period.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.6

- is_red_flag: False

### vomiting_occasional - Vomited once

- lay_description: Brought up food or bile a single time.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.25

### diarrhea - Diarrhoea

- lay_description: Loose or watery stool.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.3

### decreased_appetite - Eating less than usual

- lay_description: Skipped a meal or is eating noticeably less than normal.

- body_system: BodySystem.GENERAL

- severity_weight: 0.3

### lethargy_mild - Low energy

- lay_description: Sleeping more or less interested in play/walks than usual, but still responsive.

- body_system: BodySystem.GENERAL

- severity_weight: 0.35

### itching_scratching - Itching or scratching

- lay_description: Scratching, licking, or chewing at their skin more than usual.

- body_system: BodySystem.DERMATOLOGICAL

- severity_weight: 0.15

### limping - Limping

- lay_description: Favouring one leg or not putting full weight on it while walking.

- body_system: BodySystem.MUSCULOSKELETAL

- severity_weight: 0.4

### coughing_mild - Occasional coughing

- lay_description: An occasional cough, not constant and not laboured breathing.

- body_system: BodySystem.RESPIRATORY

- severity_weight: 0.35

### excessive_thirst - Drinking a lot more than usual

- lay_description: Noticeably increased thirst or water bowl refills.

- body_system: BodySystem.GENERAL

- severity_weight: 0.3

### skin_lump - A new lump or bump

- lay_description: Found a new lump, bump, or swelling under the skin.

- body_system: BodySystem.DERMATOLOGICAL

- severity_weight: 0.3

### bad_breath - Unusually bad breath

- lay_description: Breath smells notably worse than usual.

- body_system: BodySystem.GENERAL

- severity_weight: 0.1

### unusual_behavior_or_aggression - Sudden change in behavior or temperament

- lay_description: Acting noticeably different from their normal self - unusually aggressive or irritable, unusually fearful or withdrawn, or unusually clingy or overly friendly for this dog.

- body_system: BodySystem.NEUROLOGICAL

- severity_weight: 0.4

### hypersalivation_or_difficulty_swallowing - Excessive drooling or trouble swallowing

- lay_description: Drooling far more than usual, or seeming unable or unwilling to swallow - food, water, or even their own saliva.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.45

### bloody_stool_or_vomit - Blood in vomit or stool

- lay_description: Fresh red blood in vomit or stool, or stool that looks black and tarry.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.7

### possible_bite_or_scratch_from_unknown_animal - Bitten or scratched by a wild, stray, or unknown-vaccination animal

- lay_description: Was bitten or scratched by a wild animal, a stray, or another animal whose rabies-vaccination status you don't know - even if there's no obvious wound and your dog seems completely fine right now.

- body_system: BodySystem.GENERAL

- severity_weight: 0.75

### eye_discharge_redness_or_squinting - Eye discharge, redness, or squinting

- lay_description: One or both eyes look red, cloudy, or watery/goopy, or your dog is squinting or keeping an eye partly closed.

- body_system: BodySystem.GENERAL

- severity_weight: 0.4

### nasal_discharge_or_sneezing - Nasal discharge or frequent sneezing

- lay_description: Runny or discharging nose, or sneezing more than the occasional one-off.

- body_system: BodySystem.RESPIRATORY

- severity_weight: 0.3

### increased_urination_frequency - Urinating more often than usual

- lay_description: Asking to go out to urinate more often, or producing more urine than usual - distinct from straining with little result.

- body_system: BodySystem.UROGENITAL

- severity_weight: 0.35

### blood_in_urine - Blood in the urine

- lay_description: Urine looks pink, red, or has visible blood in it.

- body_system: BodySystem.UROGENITAL

- severity_weight: 0.55

### straining_or_infrequent_bowel_movements - Straining or infrequent bowel movements

- lay_description: Straining to pass stool, or hasn't passed stool as often as usual.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.3

### scooting_or_licking_rear_end - Scooting or licking their rear end

- lay_description: Dragging their bottom along the ground, or licking/biting at that area more than usual.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.15

### regurgitation_or_difficulty_eating - Regurgitating food or trouble eating

- lay_description: Brings up undigested food with little effort shortly after eating (different from vomiting, which usually involves heaving/retching), or seems to have trouble or pain while eating.

- body_system: BodySystem.GASTROINTESTINAL

- severity_weight: 0.45

### hair_loss_or_flaky_skin - Hair loss or flaky/scaly skin

- lay_description: Bald patches, thinning coat, or noticeably flaky or scaly skin.

- body_system: BodySystem.DERMATOLOGICAL

- severity_weight: 0.2

### stiffness_after_rest_or_reluctance_to_move - Stiffness after resting, or reluctance to move

- lay_description: Slow or stiff getting up after lying down, or newly reluctant to do things like jump onto furniture or climb stairs - not the same as favouring one specific leg.

- body_system: BodySystem.MUSCULOSKELETAL

- severity_weight: 0.35

### swollen_or_painful_joint - A swollen or painful joint

- lay_description: A joint looks swollen, feels warm, or your dog reacts to it being touched.

- body_system: BodySystem.MUSCULOSKELETAL

- severity_weight: 0.45

### unexplained_weight_loss - Unexplained weight loss

- lay_description: Noticeably lost weight without a diet change or increased exercise.

- body_system: BodySystem.GENERAL

- severity_weight: 0.45

### unexplained_weight_gain - Unexplained weight gain

- lay_description: Noticeably gained weight without a diet change.

- body_system: BodySystem.GENERAL

- severity_weight: 0.25

### reproductive_discharge_or_swelling - Reproductive-area discharge or swelling

- lay_description: Unusual discharge from the vulva or penis, or noticeable swelling in that area, outside of a normal heat cycle.

- body_system: BodySystem.REPRODUCTIVE

- severity_weight: 0.5

### fever_or_shivering - Fever or shivering

- lay_description: Feels unusually hot, has a measured fever, or is shivering without an obvious reason.

- body_system: BodySystem.GENERAL

- severity_weight: 0.45

### swollen_lymph_nodes - Swollen glands or lymph nodes

- lay_description: New, firm, or enlarged lumps under the jaw, in front of the shoulders, or behind the knees.

- body_system: BodySystem.GENERAL

- severity_weight: 0.4

### yellow_eyes_or_gums - Yellow eyes, gums, or skin

- lay_description: The whites of the eyes, gums, or skin have a yellow tint.

- body_system: BodySystem.GENERAL

- severity_weight: 0.65

### nosebleed_or_unusual_bleeding - Nosebleed or unusual bleeding

- lay_description: Bleeding from the nose, unexplained bruising, or bleeding that is unusual for your dog.

- body_system: BodySystem.GENERAL

- severity_weight: 0.65

## backend/app/triage/conditions.py

### gastroenteritis - Gastroenteritis

- body_system: BodySystem.GASTROINTESTINAL

- description: Inflammation of the stomach and intestines, often from diet, stress, or a mild infection. The most common cause of short-term vomiting, diarrhea, and reduced appetite in dogs.

- associated_symptom_ids: ('vomiting_occasional', 'vomiting_repeated', 'diarrhea', 'decreased_appetite')

### dietary_indiscretion - Dietary indiscretion

- body_system: BodySystem.GASTROINTESTINAL

- description: Eating something unusual - spoiled food, trash, a sudden diet change, or fatty table scraps. A very common and usually self-limiting cause of vomiting or diarrhea.

- associated_symptom_ids: ('vomiting_occasional', 'diarrhea')

### intestinal_parasites - Intestinal parasites

- body_system: BodySystem.GASTROINTESTINAL

- description: Roundworms, hookworms, whipworms, or Giardia living in the intestine. Common in puppies and can cause ongoing diarrhea, vomiting, poor appetite, and low energy even without severe illness.

- associated_symptom_ids: ('diarrhea', 'vomiting_occasional', 'decreased_appetite', 'lethargy_mild')

### food_allergy_or_intolerance - Food allergy or intolerance

- body_system: BodySystem.GASTROINTESTINAL

- description: An adverse reaction to an ingredient in the diet. Can show up as digestive upset, itchy skin, or both, and typically needs a supervised diet trial to identify.

- associated_symptom_ids: ('diarrhea', 'vomiting_occasional', 'itching_scratching')

### pancreatitis - Pancreatitis

- body_system: BodySystem.GASTROINTESTINAL

- description: Inflammation of the pancreas, often triggered by a fatty meal. Common signs are vomiting, poor appetite, low energy, and abdominal discomfort; severity ranges from mild to serious.

- associated_symptom_ids: ('vomiting_repeated', 'vomiting_occasional', 'decreased_appetite', 'lethargy_mild')

### intestinal_foreign_body - Swallowed object partially blocking the intestine

- body_system: BodySystem.GASTROINTESTINAL

- description: A toy, bone fragment, or other object lodged in the stomach or intestine. Often causes repeated vomiting and a dog that stops eating - worth mentioning explicitly to a vet if it's possible the dog swallowed something.

- associated_symptom_ids: ('vomiting_repeated', 'decreased_appetite', 'lethargy_mild')

### flea_allergy_dermatitis - Flea allergy dermatitis

- body_system: BodySystem.DERMATOLOGICAL

- description: An allergic reaction to flea saliva - a single bite can cause intense itching in a sensitive dog, even without an obvious flea infestation.

- associated_symptom_ids: ('itching_scratching',)

### atopic_or_environmental_allergy - Atopic or environmental allergy

- body_system: BodySystem.DERMATOLOGICAL

- description: An allergic reaction to pollen, mold, dust, or similar environmental allergens. The most common overall cause of chronic itching in dogs today.

- associated_symptom_ids: ('itching_scratching',)

### skin_infection - Bacterial or fungal skin infection

- body_system: BodySystem.DERMATOLOGICAL

- description: An overgrowth of bacteria or yeast on the skin, often secondary to allergies or moisture. Usually comes with itching plus hair loss, odor, redness, or scaling.

- associated_symptom_ids: ('itching_scratching', 'skin_lump')

### lipoma - Lipoma (fatty lump)

- body_system: BodySystem.DERMATOLOGICAL

- description: A soft, movable, benign fatty growth under the skin - the most common type of lump found on dogs, especially older or overweight ones.

- associated_symptom_ids: ('skin_lump',)

### cyst_or_abscess - Cyst or abscess

- body_system: BodySystem.DERMATOLOGICAL

- description: A sebaceous cyst (a blocked oil gland) or an abscess (a pocket of infection, often from a bite or puncture wound). Abscesses are typically painful, warm, and swollen.

- associated_symptom_ids: ('skin_lump',)

### skin_tumor_needs_evaluation - A lump that needs veterinary evaluation to rule out a tumor

- body_system: BodySystem.DERMATOLOGICAL

- description: Fewer than half of new lumps on dogs turn out to be cancerous, but benign and malignant lumps can look identical from the outside - only a vet exam, and often a small sample, can tell them apart.

- associated_symptom_ids: ('skin_lump',)

### soft_tissue_strain - Muscle or ligament strain

- body_system: BodySystem.MUSCULOSKELETAL

- description: A pulled muscle or strained ligament from normal activity or a misstep - the most common cause of sudden limping that isn't from an obvious injury.

- associated_symptom_ids: ('limping',)

### osteoarthritis - Osteoarthritis

- body_system: BodySystem.MUSCULOSKELETAL

- description: Chronic joint wear and inflammation, most common in older or larger dogs. Typically causes stiffness that's worse after rest and improves once the dog warms up moving around.

- associated_symptom_ids: ('limping',)

### hip_or_elbow_dysplasia - Hip or elbow dysplasia

- body_system: BodySystem.MUSCULOSKELETAL

- description: A developmental joint abnormality, more common in certain larger breeds, that leads to chronic discomfort and lameness over time.

- associated_symptom_ids: ('limping',)

### paw_or_nail_injury - Paw pad or nail injury

- body_system: BodySystem.MUSCULOSKELETAL

- description: A broken nail, cut paw pad, or embedded object in the foot - a common and usually straightforward cause of sudden limping worth checking for directly.

- associated_symptom_ids: ('limping',)

### kennel_cough - Kennel cough (infectious tracheobronchitis)

- body_system: BodySystem.RESPIRATORY

- description: A common, contagious airway infection causing a persistent, dry, honking cough. Usually mild and self-limiting in otherwise healthy adult dogs.

- associated_symptom_ids: ('coughing_mild',)

### tracheal_collapse - Tracheal collapse

- body_system: BodySystem.RESPIRATORY

- description: A weakening of the windpipe's cartilage, most common in small and toy breeds, producing a dry, honking cough often worse with excitement or pulling on a collar.

- associated_symptom_ids: ('coughing_mild',)

### early_heart_disease - Early heart disease

- body_system: BodySystem.CARDIOVASCULAR

- description: Heart conditions can cause a soft, persistent cough, often worse at night or when resting, well before other signs appear - worth mentioning to a vet especially in older or small-breed dogs.

- associated_symptom_ids: ('coughing_mild',)

### airway_or_lung_disease - Airway or lung disease

- body_system: BodySystem.RESPIRATORY

- description: Pneumonia, a collapsed airway, heart failure with fluid in the lungs, or a brachycephalic (flat-faced) breed's airway anatomy can all cause laboured breathing - a sign that always warrants same-day veterinary attention.

- associated_symptom_ids: ('respiratory_distress',)

### diabetes_mellitus - Diabetes mellitus

- body_system: BodySystem.GENERAL

- description: A condition where the body can't regulate blood sugar properly, causing excess sugar - and water - to be lost in the urine. A classic early sign is drinking and urinating noticeably more than usual.

- associated_symptom_ids: ('excessive_thirst', 'decreased_appetite', 'lethargy_mild')

### kidney_disease - Kidney disease

- body_system: BodySystem.UROGENITAL

- description: Reduced kidney function means urine can't be concentrated properly, so the dog drinks more to keep up - often alongside reduced appetite and low energy, especially in older dogs.

- associated_symptom_ids: ('excessive_thirst', 'decreased_appetite', 'lethargy_mild')

### cushings_syndrome - Cushing's syndrome

- body_system: BodySystem.GENERAL

- description: A hormonal condition from excess cortisol, more common in older dogs, whose most recognizable early sign is a marked increase in thirst and urination.

- associated_symptom_ids: ('excessive_thirst',)

### dental_disease - Dental or periodontal disease

- body_system: BodySystem.GENERAL

- description: Plaque and tartar buildup leading to gum inflammation - the single most common cause of bad breath in dogs, affecting most dogs to some degree by age three.

- associated_symptom_ids: ('bad_breath',)

### early_infection_or_illness - An early, not-yet-specific infection or illness

- body_system: BodySystem.GENERAL

- description: Low energy and reduced appetite together are often simply the first sign the body gives of something else developing - useful to track alongside anything more specific that shows up over the next day or two.

- associated_symptom_ids: ('lethargy_mild', 'decreased_appetite')

### heatstroke - Heatstroke

- body_system: BodySystem.GENERAL

- description: Dangerous overheating, most often from exercise in heat/humidity or being left somewhere hot. Can progress from heavy panting to collapse and organ damage within an hour without prompt cooling and veterinary care.

- associated_symptom_ids: ('suspected_heatstroke',)

### idiopathic_epilepsy - Idiopathic epilepsy

- body_system: BodySystem.NEUROLOGICAL

- description: A seizure disorder with no identifiable underlying cause, typically starting between six months and six years of age. The most common reason a young or middle-aged dog develops recurring seizures.

- associated_symptom_ids: ('seizure',)

### toxin_induced_seizure - Toxin exposure

- body_system: BodySystem.NEUROLOGICAL

- description: Certain human medications, chocolate, xylitol, and some plants or chemicals can trigger seizures - worth considering strongly if there's any chance of access to something toxic.

- associated_symptom_ids: ('seizure', 'suspected_toxin_ingestion')

### structural_brain_disease - A structural brain problem (injury, tumor, or inflammation)

- body_system: BodySystem.NEUROLOGICAL

- description: Past head trauma, a brain tumor, or an infectious/inflammatory brain condition can all cause seizures or other sudden neurological signs, more often considered in older dogs or when signs are severe or worsening.

- associated_symptom_ids: ('seizure', 'sudden_neurological_signs')

### hypoglycemia - Low blood sugar (hypoglycemia)

- body_system: BodySystem.NEUROLOGICAL

- description: Dangerously low blood sugar can cause weakness, seizures, or collapse - a particular risk in toy-breed puppies and small dogs that have gone a long stretch without eating.

- associated_symptom_ids: ('seizure', 'collapse')

### vestibular_disease - Vestibular disease

- body_system: BodySystem.NEUROLOGICAL

- description: A balance-system problem causing sudden stumbling, a head tilt, and disorientation - often looks alarming but, especially in older dogs, is frequently a self-limiting condition of unknown cause rather than a stroke.

- associated_symptom_ids: ('sudden_neurological_signs',)

### stroke - Stroke

- body_system: BodySystem.NEUROLOGICAL

- description: A sudden loss of blood flow in the brain. Can look nearly identical to vestibular disease at first, which is exactly why sudden loss of balance or disorientation always deserves a prompt veterinary exam rather than a wait-and-see approach.

- associated_symptom_ids: ('sudden_neurological_signs',)

### heart_disease_or_arrhythmia - Heart disease or an abnormal heart rhythm

- body_system: BodySystem.CARDIOVASCULAR

- description: A common cause of fainting-like collapse (syncope): the heart briefly fails to pump enough blood to the brain, often during excitement or exertion, and the dog recovers within moments.

- associated_symptom_ids: ('collapse',)

### internal_bleeding - Internal bleeding

- body_system: BodySystem.CARDIOVASCULAR

- description: Bleeding inside the abdomen or chest - from trauma, a ruptured mass such as a splenic tumor, or a clotting problem - can cause collapse and pale gums with no external wound visible at all.

- associated_symptom_ids: ('collapse', 'pale_or_blue_gums', 'uncontrolled_bleeding')

### anemia - Anemia

- body_system: BodySystem.CARDIOVASCULAR

- description: Too few red blood cells to carry adequate oxygen, from blood loss, cell destruction, or reduced production. Pale or white gums are one of the most recognizable signs.

- associated_symptom_ids: ('pale_or_blue_gums',)

### shock - Shock

- body_system: BodySystem.CARDIOVASCULAR

- description: A dangerous drop in blood flow to the body's organs, which can follow severe infection, major dehydration, a severe allergic reaction, or significant blood loss - pale gums and collapse are hallmark signs.

- associated_symptom_ids: ('pale_or_blue_gums', 'collapse')

### clotting_disorder - A blood clotting disorder

- body_system: BodySystem.CARDIOVASCULAR

- description: Inherited conditions like von Willebrand disease, or acquired ones like rodenticide (rat poison) exposure, prevent normal clot formation and can cause bleeding that won't stop on its own.

- associated_symptom_ids: ('uncontrolled_bleeding',)

### chocolate_toxicity - Chocolate (theobromine) toxicity

- body_system: BodySystem.GASTROINTESTINAL

- description: Dogs metabolize theobromine in chocolate far slower than people do. Darker, more concentrated chocolate is more dangerous; signs range from vomiting to a racing heart rate and seizures.

- associated_symptom_ids: ('suspected_toxin_ingestion',)

### xylitol_toxicity - Xylitol toxicity

- body_system: BodySystem.GASTROINTESTINAL

- description: Xylitol - found in sugar-free gum, some peanut butters, and baked goods - causes a rapid, dangerous blood sugar crash and can lead to liver failure, often within 30 minutes of eating it.

- associated_symptom_ids: ('suspected_toxin_ingestion', 'collapse')

### grape_raisin_toxicity - Grape or raisin toxicity

- body_system: BodySystem.UROGENITAL

- description: Grapes and raisins can cause sudden kidney failure in some dogs - some dogs seem far more sensitive than others, and even small amounts are treated as a genuine risk.

- associated_symptom_ids: ('suspected_toxin_ingestion',)

### rodenticide_toxicity - Rodenticide (rat/mouse poison) toxicity

- body_system: BodySystem.CARDIOVASCULAR

- description: Many rodenticides block the body's ability to use vitamin K, needed for normal blood clotting - bleeding can appear delayed, sometimes days after exposure.

- associated_symptom_ids: ('suspected_toxin_ingestion', 'uncontrolled_bleeding')

### blunt_trauma_internal_injury - Internal injury from blunt trauma

- body_system: BodySystem.TRAUMA

- description: Being hit by a vehicle or falling from height can bruise or tear internal organs with no visible external wound - dogs often mask pain afterward, so injuries can take hours to become obvious.

- associated_symptom_ids: ('major_trauma',)

### urinary_obstruction - Urinary tract obstruction

- body_system: BodySystem.UROGENITAL

- description: Bladder stones, urethral stones, or (in males) prostate disease can physically block urine flow. Male dogs are affected more often because of their longer, narrower urethra; a full blockage is life-threatening within days.

- associated_symptom_ids: ('unable_to_urinate',)

### dystocia_uterine_inertia - Dystocia (difficult birth)

- body_system: BodySystem.REPRODUCTIVE

- description: Difficulty delivering puppies, most often from weak/absent contractions, a puppy too large to pass, or malpositioning. More common in toy and flat-faced breeds and in very small litters.

- associated_symptom_ids: ('difficulty_giving_birth',)

### gastric_dilatation_volvulus - Gastric dilatation-volvulus (bloat)

- body_system: BodySystem.GASTROINTESTINAL

- description: The stomach fills with gas and twists on itself, cutting off blood flow. Most common in large, deep-chested breeds and can go from first signs to life-threatening within one to two hours.

- associated_symptom_ids: ('distended_abdomen', 'unproductive_retching')

### pyometra - Pyometra

- body_system: BodySystem.REPRODUCTIVE

- description: A serious uterine infection in unspayed female dogs, usually developing four to eight weeks after a heat cycle. Often causes lethargy, reduced appetite, increased thirst, and a swollen abdomen, and can progress to a life-threatening emergency if untreated.

- associated_symptom_ids: ('lethargy_mild', 'decreased_appetite', 'excessive_thirst', 'distended_abdomen')

### addisons_disease - Addison's disease (hypoadrenocorticism)

- body_system: BodySystem.GENERAL

- description: A hormonal condition where the adrenal glands don't produce enough of the hormones the body needs. Signs are often vague - poor appetite and low energy - but a sudden severe episode ('Addisonian crisis') can cause collapse and is a true emergency.

- associated_symptom_ids: ('lethargy_mild', 'decreased_appetite', 'collapse')

### hypothyroidism - Hypothyroidism

- body_system: BodySystem.GENERAL

- description: An underactive thyroid gland slows the body's metabolism, commonly causing low energy, weight gain without eating more, and coat or skin changes. Diagnosed with a blood test and managed with lifelong daily medication.

- associated_symptom_ids: ('lethargy_mild',)

### cranial_cruciate_ligament_injury - Cranial cruciate ligament injury

- body_system: BodySystem.MUSCULOSKELETAL

- description: A weakened or torn knee ligament - one of the most common causes of hind-leg lameness in dogs. A partial tear can worsen gradually; a sudden refusal to bear weight on a hind leg often means a full rupture.

- associated_symptom_ids: ('limping',)

### intervertebral_disc_disease - Intervertebral disc disease (a slipped or bulging disc)

- body_system: BodySystem.MUSCULOSKELETAL

- description: A spinal disc pressing on the spinal cord, common in long-backed breeds like Dachshunds. Can cause back pain and limb lameness alone, or - in more severe cases - weakness, wobbliness, or paralysis in the hind legs.

- associated_symptom_ids: ('limping', 'sudden_neurological_signs')

### ear_infection - Ear infection (otitis externa)

- body_system: BodySystem.DERMATOLOGICAL

- description: Inflammation or infection of the ear canal, from allergies, moisture, parasites, or bacteria/yeast. One of the most common reasons dogs are brought to the vet, typically causing head shaking, ear scratching, and odor.

- associated_symptom_ids: ('itching_scratching',)

### sarcoptic_mange - Sarcoptic mange (scabies)

- body_system: BodySystem.DERMATOLOGICAL

- description: A contagious mite infestation causing intense itching, often starting on the ears, elbows, and belly. Considerably itchier than most allergies and can spread to other pets or people in the household.

- associated_symptom_ids: ('itching_scratching',)

### ringworm - Ringworm (a fungal skin infection)

- body_system: BodySystem.DERMATOLOGICAL

- description: Despite the name, a fungus, not a worm - causes circular patches of hair loss and scaly or red skin, most often on the face, ears, or feet. Contagious between pets and people, and spores can persist in the home for a long time.

- associated_symptom_ids: ('skin_lump', 'itching_scratching')

### onion_garlic_toxicity - Onion or garlic toxicity

- body_system: BodySystem.CARDIOVASCULAR

- description: Onions, garlic, and related plants damage red blood cells and can cause anemia - signs like weakness and pale or bluish gums often don't appear until several days after eating them, which makes remembering the exposure worth mentioning even if it seems like old news.

- associated_symptom_ids: ('suspected_toxin_ingestion', 'pale_or_blue_gums')

### eclampsia - Eclampsia (a nursing mother's low blood calcium)

- body_system: BodySystem.REPRODUCTIVE

- description: A dangerous drop in blood calcium in a nursing mother, usually when puppies are one to five weeks old and milk production is highest. Progresses from restlessness and muscle tremors to seizures or collapse if not treated quickly.

- associated_symptom_ids: ('seizure', 'collapse')

### lyme_disease - Lyme disease

- body_system: BodySystem.MUSCULOSKELETAL

- description: A tick-borne bacterial infection. A hallmark sign is lameness that shifts from one leg to another over time, often with fever, swollen joints, and low energy, typically weeks to months after the tick bite.

- associated_symptom_ids: ('limping', 'lethargy_mild')

### heartworm_disease - Heartworm disease

- body_system: BodySystem.CARDIOVASCULAR

- description: Parasitic worms living in the heart and lung blood vessels, spread by mosquitoes. Early disease often causes only a mild, persistent cough after exercise; advanced disease can progress to heart failure.

- associated_symptom_ids: ('coughing_mild', 'lethargy_mild')

### laryngeal_paralysis - Laryngeal paralysis

- body_system: BodySystem.RESPIRATORY

- description: The voice box's cartilages stop opening and closing normally, most often in older large-breed dogs. Starts as a dry cough and raspy breathing that slowly worsens over months, eventually to real difficulty breathing during exertion or heat.

- associated_symptom_ids: ('coughing_mild', 'respiratory_distress')

### lymphoma_or_other_cancer - Lymphoma or another cancer

- body_system: BodySystem.GENERAL

- description: Often first noticed as painless, firm, movable swelling of the lymph nodes (under the jaw, in front of the shoulders, or behind the knees), sometimes alongside low energy, reduced appetite, or weight loss.

- associated_symptom_ids: ('skin_lump', 'lethargy_mild', 'decreased_appetite')

### ibuprofen_or_nsaid_toxicity - Ibuprofen or other human NSAID toxicity

- body_system: BodySystem.GASTROINTESTINAL

- description: Human anti-inflammatory painkillers are far more toxic to dogs than to people at the same relative dose - even a modest amount can cause stomach ulcers, vomiting, and kidney damage, with small dogs at the greatest risk.

- associated_symptom_ids: ('suspected_toxin_ingestion', 'vomiting_occasional')

### marijuana_thc_toxicity - Marijuana (THC) toxicity

- body_system: BodySystem.NEUROLOGICAL

- description: Ingesting cannabis - including edibles - commonly causes wobbly, uncoordinated movement, disorientation, and low energy within a few hours. Usually not life-threatening, but effects can last more than a day.

- associated_symptom_ids: ('suspected_toxin_ingestion', 'sudden_neurological_signs')

### rabies - Rabies

- body_system: BodySystem.NEUROLOGICAL

- description: A fatal viral infection of the nervous system, spread through the bite or saliva of an infected animal - most often a bat, raccoon, skunk, or fox, or an unvaccinated dog or cat. Early signs are often a sudden change in behavior (unusual aggression, fearfulness, or unusual friendliness) and excessive drooling from difficulty swallowing, progressing to weakness, paralysis, and seizures. Any bite or scratch from a wild or unknown-vaccination animal needs prompt veterinary and public-health follow-up whether or not symptoms have started yet - rabies is essentially always fatal once symptoms appear, which is exactly why the exposure itself, not just symptoms, is treated as urgent.

- associated_symptom_ids: ('possible_bite_or_scratch_from_unknown_animal', 'unusual_behavior_or_aggression', 'hypersalivation_or_difficulty_swallowing', 'sudden_neurological_signs', 'seizure')

### canine_parvovirus - Canine parvovirus

- body_system: BodySystem.GASTROINTESTINAL

- description: A highly contagious virus that attacks the intestinal lining, most dangerous in puppies and unvaccinated dogs. The classic picture is severe, repeated vomiting together with bloody diarrhea, loss of appetite, and rapidly draining energy - dogs can deteriorate within a day, so it needs prompt in-clinic testing and treatment rather than a wait-and-see approach, especially in a puppy.

- associated_symptom_ids: ('vomiting_repeated', 'bloody_stool_or_vomit', 'diarrhea', 'decreased_appetite', 'lethargy_mild')

### canine_distemper - Canine distemper

- body_system: BodySystem.RESPIRATORY

- description: A contagious viral disease, mainly in puppies and unvaccinated dogs, that can affect the respiratory, digestive, and nervous systems together - typically starting with a cough, discharge from the eyes or nose, vomiting, or diarrhea, and in more advanced cases progressing to seizures or other neurological signs. There's no cure, only supportive care, which is why prompt evaluation of any unvaccinated puppy showing these signs matters.

- associated_symptom_ids: ('coughing_mild', 'vomiting_occasional', 'diarrhea', 'decreased_appetite', 'lethargy_mild', 'sudden_neurological_signs')

### leptospirosis - Leptospirosis

- body_system: BodySystem.UROGENITAL

- description: A bacterial infection usually picked up from contaminated water, soil, or wildlife urine, that mainly damages the kidneys and liver. Common early signs are increased thirst and urination, low energy, reduced appetite, and vomiting. It's zoonotic - people in the household can catch it too - so a suspected case needs both prompt veterinary care and sensible hygiene precautions around the dog's urine.

- associated_symptom_ids: ('excessive_thirst', 'decreased_appetite', 'lethargy_mild', 'vomiting_occasional')

### acute_hemorrhagic_diarrhea_syndrome - Acute hemorrhagic diarrhea syndrome

- body_system: BodySystem.GASTROINTESTINAL

- description: A sudden, severe onset of bloody, often jelly-like diarrhea in an otherwise healthy adult dog, sometimes with vomiting - the underlying cause isn't fully understood, but it can cause dangerous fluid loss quickly despite looking, at first, like ordinary indigestion. Its symptoms overlap heavily with parvovirus, which is exactly why a vet visit - and often a parvo test - is the only reliable way to tell them apart rather than guessing at home.

- associated_symptom_ids: ('bloody_stool_or_vomit', 'vomiting_repeated', 'lethargy_mild', 'decreased_appetite')

### conjunctivitis - Conjunctivitis

- body_system: BodySystem.GENERAL

- description: Inflammation of the pink tissue around the eye, from allergies, irritants, or infection. The most common cause of red, watery, or goopy eyes, usually not especially painful on its own.

- associated_symptom_ids: ('eye_discharge_redness_or_squinting',)

### corneal_ulcer_or_scratch - Corneal ulcer or scratch

- body_system: BodySystem.GENERAL

- description: A scratch or sore on the clear surface of the eye, often from a scuffle, a scratch from grass or a branch, or something as simple as rough play. Usually more painful than conjunctivitis - a dog holding the eye shut or pawing at it is a meaningful sign worth mentioning to a vet promptly, since an untreated ulcer can worsen quickly.

- associated_symptom_ids: ('eye_discharge_redness_or_squinting',)

### dry_eye_keratoconjunctivitis_sicca - Dry eye (keratoconjunctivitis sicca)

- body_system: BodySystem.GENERAL

- description: Reduced tear production leaves the eye surface dry and irritated, causing chronic thick discharge and redness. Common in certain breeds and usually needs ongoing management once diagnosed.

- associated_symptom_ids: ('eye_discharge_redness_or_squinting',)

### cataracts - Cataracts

- body_system: BodySystem.GENERAL

- description: Clouding of the eye's lens, from aging, diabetes, or genetics. Usually develops gradually and doesn't cause pain or discharge on its own, though vision loss can become significant over time.

- associated_symptom_ids: ('eye_discharge_redness_or_squinting',)

### glaucoma - Glaucoma

- body_system: BodySystem.GENERAL

- description: A dangerous rise in pressure inside the eye. Sudden onset with a red, cloudy, or visibly painful eye - especially with squinting or apparent vision loss - is a genuine ophthalmic urgency, since permanent vision loss can happen within hours without prompt treatment.

- associated_symptom_ids: ('eye_discharge_redness_or_squinting',)

### brachycephalic_airway_syndrome - Brachycephalic airway syndrome

- body_system: BodySystem.RESPIRATORY

- description: The combination of narrow nostrils, an elongated soft palate, and a narrowed windpipe common in flat-faced breeds, which together make breathing noticeably noisier and less efficient - worse in heat, with exercise, or when excited, and worth discussing with a vet even before it becomes an emergency.

- associated_symptom_ids: ('nasal_discharge_or_sneezing', 'coughing_mild')

### nasal_foreign_body_or_infection - Nasal foreign body or infection

- body_system: BodySystem.RESPIRATORY

- description: A grass awn or other object lodged in the nose, or a nasal infection, commonly causes sudden sneezing and one-sided discharge - often with a surprising amount of pawing at the nose.

- associated_symptom_ids: ('nasal_discharge_or_sneezing',)

### canine_influenza - Canine influenza

- body_system: BodySystem.RESPIRATORY

- description: A contagious respiratory virus, spreading easily anywhere dogs mix closely (boarding, daycare, parks). Signs overlap heavily with kennel cough - coughing, nasal discharge, and sometimes fever - and most dogs recover with supportive care, though a minority develop more serious pneumonia.

- associated_symptom_ids: ('nasal_discharge_or_sneezing', 'coughing_mild', 'lethargy_mild')

### urinary_tract_infection - Urinary tract infection

- body_system: BodySystem.UROGENITAL

- description: A bacterial infection of the bladder or urethra - one of the most common reasons for straining, frequent urination, or blood-tinged urine, and generally much less immediately dangerous than a full obstruction, though still worth prompt veterinary attention.

- associated_symptom_ids: ('increased_urination_frequency', 'blood_in_urine')

### bladder_stones_urolithiasis - Bladder stones (urolithiasis)

- body_system: BodySystem.UROGENITAL

- description: Mineral stones forming in the bladder, which can irritate the bladder lining (causing blood in the urine and frequent straining) and, in some dogs, progress to a full obstruction - the same emergency `unable_to_urinate` already screens for.

- associated_symptom_ids: ('blood_in_urine', 'increased_urination_frequency')

### prostatic_disease - Prostate disease

- body_system: BodySystem.UROGENITAL

- description: In intact male dogs, an enlarged or infected prostate can cause straining to urinate or defecate, blood in the urine, or discharge - more common with increasing age in dogs that haven't been neutered.

- associated_symptom_ids: ('blood_in_urine', 'reproductive_discharge_or_swelling')

### inflammatory_bowel_disease - Inflammatory bowel disease

- body_system: BodySystem.GASTROINTESTINAL

- description: Chronic inflammation of the intestinal lining causing ongoing or recurring vomiting, diarrhea, or weight loss despite normal eating - typically considered once short-term causes have been ruled out, since diagnosis usually needs more than a single episode to confirm.

- associated_symptom_ids: ('diarrhea', 'vomiting_occasional', 'unexplained_weight_loss')

### anal_gland_impaction_or_infection - Anal gland impaction or infection

- body_system: BodySystem.GASTROINTESTINAL

- description: The small scent glands beside the anus can become full, impacted, or infected, causing scooting, licking, or an unpleasant odor - one of the most common everyday reasons dogs are brought to the vet, and usually straightforward to resolve.

- associated_symptom_ids: ('scooting_or_licking_rear_end',)

### megaesophagus_or_esophageal_disease - Megaesophagus or other esophageal disease

- body_system: BodySystem.GASTROINTESTINAL

- description: A weakened or enlarged esophagus fails to move food normally into the stomach, so food comes back up with little effort shortly after eating - distinct from vomiting, and worth describing precisely to a vet since the two are managed very differently.

- associated_symptom_ids: ('regurgitation_or_difficulty_eating',)

### constipation_or_obstipation - Constipation

- body_system: BodySystem.GASTROINTESTINAL

- description: Difficulty or reduced frequency passing stool, from dehydration, low fiber, swallowed bone fragments, or a painful joint that makes the squatting posture uncomfortable. Usually manageable, but worth a vet check if it persists.

- associated_symptom_ids: ('straining_or_infrequent_bowel_movements',)

### demodectic_mange - Demodectic mange

- body_system: BodySystem.DERMATOLOGICAL

- description: An overgrowth of mites that live in small numbers on every dog's skin normally, most common in young dogs or ones with an underlying immune issue. Usually causes patchy hair loss with surprisingly little itching - a useful clue that distinguishes it from most allergic skin disease.

- associated_symptom_ids: ('hair_loss_or_flaky_skin',)

### hot_spot_acute_moist_dermatitis - Hot spot (acute moist dermatitis)

- body_system: BodySystem.DERMATOLOGICAL

- description: A red, moist, rapidly-spreading patch of irritated skin, usually starting from a dog licking or scratching one spot excessively - can go from a small patch to a large raw area within a day, so it's worth addressing promptly even though it isn't dangerous.

- associated_symptom_ids: ('itching_scratching', 'hair_loss_or_flaky_skin')

### seborrhea - Seborrhea

- body_system: BodySystem.DERMATOLOGICAL

- description: A skin condition causing excess oil or flaking, either inherited or secondary to an underlying allergy, hormonal problem, or infection. Often comes with a distinct odor.

- associated_symptom_ids: ('hair_loss_or_flaky_skin',)

### patellar_luxation - Patellar luxation

- body_system: BodySystem.MUSCULOSKELETAL

- description: The kneecap slips out of its normal groove, common in small-breed dogs. Signs range from an occasional skip or hop on one hind leg to a more constant lameness, depending on severity.

- associated_symptom_ids: ('limping',)

### panosteitis - Panosteitis ("growing pains")

- body_system: BodySystem.MUSCULOSKELETAL

- description: A self-limiting bone inflammation in young, fast-growing large-breed dogs, causing lameness that can shift between legs over weeks to months. Usually resolves on its own by around age two.

- associated_symptom_ids: ('limping', 'stiffness_after_rest_or_reluctance_to_move')

### immune_mediated_polyarthritis - Immune-mediated polyarthritis

- body_system: BodySystem.MUSCULOSKELETAL

- description: The immune system attacks multiple joints at once, causing swelling, stiffness, and often fever across more than one leg - distinguished from Lyme disease mainly by the absence of a tick-bite risk and by blood/joint testing, which is why a vet visit rather than a tick-borne-disease assumption is the right next step.

- associated_symptom_ids: ('swollen_or_painful_joint', 'stiffness_after_rest_or_reluctance_to_move', 'lethargy_mild')

### bone_fracture - A possible bone fracture

- body_system: BodySystem.MUSCULOSKELETAL

- description: A broken bone from trauma - a fall, being stepped on, or a vehicle impact. A leg held completely off the ground, visible swelling, or an obviously abnormal angle after an injury are all worth an urgent vet visit rather than waiting to see if it improves.

- associated_symptom_ids: ('major_trauma', 'swollen_or_painful_joint')

### mitral_valve_disease - Mitral valve disease

- body_system: BodySystem.CARDIOVASCULAR

- description: Progressive degeneration of one of the heart's valves, especially common in small-breed dogs as they age. Often first noticed as a soft heart murmur at a routine exam, well before a cough or other signs appear.

- associated_symptom_ids: ('coughing_mild', 'lethargy_mild')

### dilated_cardiomyopathy - Dilated cardiomyopathy

- body_system: BodySystem.CARDIOVASCULAR

- description: The heart muscle weakens and the heart chambers enlarge, reducing pumping efficiency - more common in certain large breeds, and in some cases linked to diet. Can progress silently before causing coughing, low energy, or collapse.

- associated_symptom_ids: ('coughing_mild', 'lethargy_mild', 'collapse')

### immune_mediated_hemolytic_anemia - Immune-mediated hemolytic anemia

- body_system: BodySystem.CARDIOVASCULAR

- description: The immune system destroys the dog's own red blood cells faster than they can be replaced - a serious cause of anemia that can develop over just a few days, sometimes with no obvious trigger. Pale gums with unusual tiredness is worth same-day veterinary attention rather than a wait-and-see approach.

- associated_symptom_ids: ('pale_or_blue_gums', 'lethargy_mild')

### mammary_tumors - Mammary tumors

- body_system: BodySystem.REPRODUCTIVE

- description: Lumps in the mammary tissue, more common in unspayed females - roughly half turn out to be malignant, which is why any new mammary lump is worth a prompt vet exam rather than a wait-and-see approach, the same logic as any other new lump.

- associated_symptom_ids: ('skin_lump', 'reproductive_discharge_or_swelling')

### pseudopregnancy - Pseudopregnancy (false pregnancy)

- body_system: BodySystem.REPRODUCTIVE

- description: A hormonal rebound after a heat cycle that mimics pregnancy in an unspayed female - can include mammary swelling, nesting behavior, and even mothering behavior toward toys, without an actual pregnancy. Usually resolves on its own within a few weeks.

- associated_symptom_ids: ('reproductive_discharge_or_swelling', 'unusual_behavior_or_aggression')

### benign_prostatic_hyperplasia - Benign prostatic hyperplasia

- body_system: BodySystem.REPRODUCTIVE

- description: A non-cancerous enlargement of the prostate, very common in older intact male dogs. Usually causes only mild signs like slight discharge or straining, but worth mentioning at a vet visit since it's simple to confirm.

- associated_symptom_ids: ('reproductive_discharge_or_swelling',)

### obesity_related_health_risk - Obesity-related health risk

- body_system: BodySystem.GENERAL

- description: Excess body weight on its own raises the risk of joint disease, diabetes, and heart/breathing strain - gradual weight gain without a diet change is worth a vet visit both to rule out a hormonal cause (like hypothyroidism or Cushing's) and to set a healthy target weight.

- associated_symptom_ids: ('unexplained_weight_gain',)

### liver_disease - Liver disease

- body_system: BodySystem.GASTROINTESTINAL

- description: A broad group of disorders that can reduce liver function. Possible signs include poor appetite, vomiting or diarrhea, weight loss, increased thirst, abdominal fluid, bleeding problems, or neurologic changes; blood tests and imaging are needed to identify the cause.

- associated_symptom_ids: ('vomiting_occasional', 'diarrhea', 'decreased_appetite', 'lethargy_mild', 'excessive_thirst', 'unexplained_weight_loss', 'distended_abdomen', 'seizure', 'nosebleed_or_unusual_bleeding', 'yellow_eyes_or_gums')

- source_urls: ('https://www.msdvetmanual.com/dog-owners/digestive-disorders-of-dogs/disorders-of-the-liver-and-gallbladder-in-dogs',)

### ehrlichiosis - Ehrlichiosis

- body_system: BodySystem.GENERAL

- description: A tick-borne bacterial infection that may cause fever, low energy, poor appetite, swollen lymph nodes, lameness, bleeding tendencies, or neurologic signs. A blood test and sometimes PCR are needed because signs overlap with other tick-borne diseases.

- associated_symptom_ids: ('fever_or_shivering', 'lethargy_mild', 'decreased_appetite', 'swollen_lymph_nodes', 'limping', 'nosebleed_or_unusual_bleeding', 'sudden_neurological_signs')

- source_urls: ('https://www.msdvetmanual.com/infectious-diseases/rickettsial-diseases-in-dogs/ehrlichiosis-in-dogs',)

### anaplasmosis - Anaplasmosis

- body_system: BodySystem.GENERAL

- description: A tick-borne infection that is often mild or silent but can cause fever, low energy, poor appetite, lameness, bleeding tendencies, or enlarged lymph nodes. A positive antibody test can indicate previous exposure, so a vet may use bloodwork or PCR to assess active disease.

- associated_symptom_ids: ('fever_or_shivering', 'lethargy_mild', 'decreased_appetite', 'limping', 'swollen_lymph_nodes', 'nosebleed_or_unusual_bleeding', 'vomiting_occasional', 'diarrhea')

- source_urls: ('https://www.vet.cornell.edu/departments-centers-and-institutes/riney-canine-health-center/canine-health-topics/anaplasmosis', 'https://www.msdvetmanual.com/infectious-diseases/rickettsial-diseases-in-dogs/anaplasmosis-in-dogs')

### infectious_canine_hepatitis - Infectious canine hepatitis

- body_system: BodySystem.GENERAL

- description: A contagious canine adenovirus infection that can range from mild fever and lethargy to liver injury, clotting problems, eye changes, and severe illness. Vaccination reduces risk, while PCR, antibody testing, or other veterinary testing may be needed for confirmation.

- associated_symptom_ids: ('fever_or_shivering', 'lethargy_mild', 'decreased_appetite', 'vomiting_occasional', 'diarrhea', 'eye_discharge_redness_or_squinting', 'nosebleed_or_unusual_bleeding', 'yellow_eyes_or_gums')

- source_urls: ('https://www.msdvetmanual.com/infectious-diseases/infectious-canine-hepatitis/infectious-canine-hepatitis',)

## backend/app/schemas/triage.py / BodySystem

- `GASTROINTESTINAL = 'gastrointestinal'`
- `RESPIRATORY = 'respiratory'`
- `NEUROLOGICAL = 'neurological'`
- `MUSCULOSKELETAL = 'musculoskeletal'`
- `CARDIOVASCULAR = 'cardiovascular'`
- `DERMATOLOGICAL = 'dermatological'`
- `UROGENITAL = 'urogenital'`
- `REPRODUCTIVE = 'reproductive'`
- `TRAUMA = 'trauma'`
- `GENERAL = 'general'`

## backend/app/schemas/triage.py / RedFlagCategory

- `BLOAT_GDV = 'bloat_gdv'`
- `COLLAPSE = 'collapse'`
- `SEIZURE = 'seizure'`
- `RESPIRATORY_DISTRESS = 'respiratory_distress'`
- `PALE_OR_BLUE_GUMS = 'pale_or_blue_gums'`
- `TOXIN_INGESTION = 'toxin_ingestion'`
- `MAJOR_TRAUMA = 'major_trauma'`
- `URINARY_OBSTRUCTION = 'urinary_obstruction'`
- `DYSTOCIA = 'dystocia'`
- `HEATSTROKE = 'heatstroke'`
- `UNCONTROLLED_BLEEDING = 'uncontrolled_bleeding'`
- `NEUROLOGICAL_SIGNS = 'neurological_signs'`
- `PROTRACTED_PUPPY_VOMITING = 'protracted_puppy_vomiting'`

## backend/app/schemas/triage.py / UrgencyLevel

- `MONITOR_AT_HOME = 'monitor_at_home'`
- `SOON_ROUTINE = 'soon_routine'`
- `URGENT_24H = 'urgent_24h'`
- `EMERGENCY_NOW = 'emergency_now'`

## backend/app/schemas/triage.py / AgeGroup

- `PUPPY = 'puppy'`
- `ADULT = 'adult'`
- `SENIOR = 'senior'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/triage.py / SeverityTrend

- `IMPROVING = 'improving'`
- `STABLE = 'stable'`
- `WORSENING = 'worsening'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / Exposure

- `OK = 'ok'`
- `UNDEREXPOSED = 'underexposed'`
- `OVEREXPOSED = 'overexposed'`

## backend/app/schemas/evidence.py / QualityIssue

- `TOO_SMALL = 'too_small'`
- `BLURRY = 'blurry'`
- `MOTION_BLUR = 'motion_blur'`
- `UNDEREXPOSED = 'underexposed'`
- `OVEREXPOSED = 'overexposed'`
- `LOW_CONTRAST = 'low_contrast'`
- `NOISY = 'noisy'`
- `COLOUR_CAST = 'colour_cast'`
- `SUBJECT_TOO_SMALL = 'subject_too_small'`

## backend/app/schemas/evidence.py / ViewAngle

- `PROFILE_LEFT = 'profile_left'`
- `PROFILE_RIGHT = 'profile_right'`
- `THREE_QUARTER = 'three_quarter'`
- `FRONTAL = 'frontal'`
- `REAR = 'rear'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / Posture

- `STANDING = 'standing'`
- `SITTING = 'sitting'`
- `LYING = 'lying'`
- `RUNNING = 'running'`
- `JUMPING = 'jumping'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / CoatLength

- `SHORT = 'short'`
- `MEDIUM = 'medium'`
- `LONG = 'long'`
- `HAIRLESS = 'hairless'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / CoatTexture

- `SMOOTH = 'smooth'`
- `WIRY = 'wiry'`
- `SILKY = 'silky'`
- `CURLY = 'curly'`
- `WAVY = 'wavy'`
- `DOUBLE = 'double'`
- `CORDED = 'corded'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / CoatPattern

- `SOLID = 'solid'`
- `BICOLOUR = 'bicolour'`
- `TRICOLOUR = 'tricolour'`
- `BRINDLE = 'brindle'`
- `MERLE = 'merle'`
- `TICKED = 'ticked'`
- `SADDLE = 'saddle'`
- `MASKED = 'masked'`
- `PIEBALD = 'piebald'`
- `SABLE = 'sable'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / EarShape

- `ERECT = 'erect'`
- `DROP = 'drop'`
- `SEMI_ERECT = 'semi_erect'`
- `ROSE = 'rose'`
- `BUTTON = 'button'`
- `CROPPED = 'cropped'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / TailCarriage

- `CURLED_OVER_BACK = 'curled_over_back'`
- `SICKLE = 'sickle'`
- `STRAIGHT_HORIZONTAL = 'straight_horizontal'`
- `LOW_HANGING = 'low_hanging'`
- `UPRIGHT = 'upright'`
- `DOCKED = 'docked'`
- `BOBTAIL = 'bobtail'`
- `PLUMED = 'plumed'`
- `UNKNOWN = 'unknown'`

## backend/app/schemas/evidence.py / BreedDecision

- `CONFIDENT = 'confident'`
- `PROVISIONAL = 'provisional'`
- `INSUFFICIENT_EVIDENCE = 'insufficient_evidence'`

## backend/app/schemas/evidence.py / HealthSign

- `HAIR_LOSS = 'hair_loss'`
- `REDNESS = 'redness'`
- `CRUSTING = 'crusting'`
- `SCALING = 'scaling'`
- `WOUND = 'wound'`
- `SWELLING = 'swelling'`
- `DISCHARGE = 'discharge'`
- `EYE_CHANGE = 'eye_change'`
- `EAR_CHANGE = 'ear_change'`
- `VISIBLE_PARASITE = 'visible_parasite'`
- `BODY_CONDITION_CONCERN = 'body_condition_concern'`
- `MOBILITY_POSTURE = 'mobility_posture'`

## backend/app/schemas/evidence.py / HealthUrgency

- `NOT_ASSESSED = 'not_assessed'`
- `ROUTINE = 'routine'`
- `SOON = 'soon'`
- `URGENT = 'urgent'`

## backend/app/schemas/evidence.py / HealthScreeningStatus

- `INSUFFICIENT_EVIDENCE = 'insufficient_evidence'`
- `UNCERTAIN = 'uncertain'`
- `VISIBLE_SIGN_DETECTED = 'visible_sign_detected'`

## backend/app/schemas/evidence.py / ObservationExtent

- `SMALL = 'small'`
- `MODERATE = 'moderate'`
- `EXTENSIVE = 'extensive'`
- `UNKNOWN = 'unknown'`


# Supporting contract: PROJECT_PLAN.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Furever 10 Part Pet Portfolio and Community Registry Plan

This is the authoritative implementation plan for the next Furever scope. It incorporates the existing community street-dog registry, the owner and pet work already present, the requested pet portfolio redesign, the supplied Furever product document, and the observation-only AI assistant requirements. It replaces the previous plan as the forward acceptance checklist. Existing code is baseline material to audit; existing behavior is not complete for this plan until the relevant acceptance criteria and tests pass.

Read this file with `AGENTS.md`, `PROJECT_STATE.md`, `docs/COLD_START_PLAN.md`, `docs/SHARED_DATASETS.md`, and `docs/IDENTITY_MIGRATION_CONTRACT.md`. This plan is written so another AI or PC can resume without chat history.

### Product model

Furever has two separate but connected domains:

1. Community Registry: shared street-dog identities that can be searched, reported, followed, named under governance, and supported without a private owner account.
2. My Dogs: authenticated owner accounts containing multiple separate pet-dog profiles, private photos, AI observations, medical context, reminders, mood history, veterinary records, assistant history, and owner-controlled lost-dog alerts.

Lost & Found is a controlled bridge. A found report may produce an advisory similarity candidate, but it never transfers ownership, reveals private contact details, or automatically merges a street dog, lost alert, or pet profile.

The user-facing name for the owner area is `Pet Dogs` or `My Dogs`. Do not call the owner's profiles `Private Dogs` in visible UI copy. Internal database/API names may retain `PrivateDog` where migration compatibility requires it, but user-facing text must say pet.

### Non-negotiable boundaries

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

### Target domain model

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
└── FoundReport  ->  advisory candidates  ->  human confirmation  ->  safe notification
```

### Sequential implementation parts

Every part is a gate. Do not mark a part complete merely because a route, component, table, or migration exists. Verify behavior, access control, responsive layout, tests, and the acceptance criteria before moving to the next part. Update `PROJECT_STATE.md` after every material part.

#### Part 1  -  Requirements contract, architecture, and cold start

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

#### Part 2  -  Pet accounts, profile creation, and multi-pet ownership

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

#### Part 3  -  Pet photo gallery, camera capture, and owner-confirmed AI breed data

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

#### Part 4  -  Pet portfolio layout, responsive design, reminders, and lost-dog entry point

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

#### Part 5  -  Unified pet timeline, photo history, mood tracking, and chart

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

#### Part 6  -  Veterinary records, owner visit completion, and authorized collaboration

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

#### Part 7  -  Pet AI assistant, saved history, and recent veterinary context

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

#### Part 8  -  Community street dogs, passwordless tracking, naming, and Lost & Found bridge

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

#### Part 9  -  Accessibility, responsive UX, loading feedback, privacy, and recovery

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

#### Part 10  -  Full verification, migration rehearsal, deployment, and cross-PC handoff

Goal: prove the ten-part scope is reproducible and leave a precise handoff for every future AI, PC, and Git checkout.

- [x] Add protected tests for owner isolation, multiple pets, profile fields, owner-confirmed breed provenance, private photo access, automatic AI analysis, timeline aggregation, mood data/chart source, reminder state, vet permissions, vet summaries, recent-context selection, assistant history, and raw-image isolation.
- [x] Add protected tests for passwordless street-dog tracking, first-finder naming, lost/found privacy, advisory matching, notification boundaries, duplicates, and no automatic ownership or merge.
- [x] Audit responsive behavior at phone, tablet, and desktop breakpoints and inspect the shared layout rules for every major Pet Dogs section; live screenshot inspection remains an environment-limited follow-up recorded in `PROJECT_STATE.md`.
- [x] Run focused backend tests, protected safety tests, frontend typecheck/lint/build, Ruff, schema freshness, clean Alembic upgrade/downgrade rehearsal, launcher startup checks, `git diff --check`, and `git status --short`.
- [x] Verify the documented rehearsal path: public street dog  ->  first verified name  ->  passwordless followers  ->  owner login  ->  several pets  ->  profile creation  ->  photo capture  ->  breed confirmation  ->  AI photo analysis  ->  timeline/mood/reminder  ->  vet visit summary  ->  pet assistant using recent vet context  ->  lost alert  ->  found report  ->  advisory candidate  ->  human confirmation  ->  safe notification  ->  recovery; live click-through remains an environment-limited follow-up recorded in `PROJECT_STATE.md`.
- [x] Record exact pass/fail results and environmental limitations in `PROJECT_STATE.md`.
- [x] Confirm ignored data/model/photo/private-media boundaries before commit.
- [x] Update `docs/COLD_START_PLAN.md` with the next action and commands.
- [x] Commit and push only when explicitly authorized; the Git-tracked plan and state files are the cross-device source of truth once committed.

Acceptance: another PC or AI can follow the cold-start file, reproduce the environment, understand exactly what is complete, run the gates, see all limitations, and continue at one unambiguous next part without chat history.

### Required verification commands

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

### Explicitly deferred until after the ten parts

- Public field-performance claims or real multi-photographer validation
- Professional veterinary/rescue wording sign-off
- Target-device screen-reader, 200% zoom, and phone-lab certification
- Formal legal/license approval and production release tagging
- Production deployment, uptime, and hardware performance claims
- A trained health checkpoint without an approved observation-only manifest


# Supporting contract: docs/IDENTITY_MIGRATION_CONTRACT.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Identity and private-record migration contract

This document closes Part 1 of `PROJECT_PLAN.md`. It is the implementation contract for
moving from the legacy one-dog-per-login model to owner accounts with multiple private dog
profiles while preserving the separate shared street-dog registry.

### Target identities

```text
OwnerAccount
  credentials, account settings, membership/access
       |
       +-- PrivateDog (one owner, many profiles)
              |
              +-- private records, photos, assistant sessions, lost cases

RegistryDog
  public code, shared sightings, community evidence, aliases, followers
```

`PrivateDog` and `RegistryDog` are different identity types. A photo match, a lost report,
or a first-finder naming claim must never create an implicit ownership link between them.
Any future reviewed link must be explicit, audited, and permission-checked.

### Current legacy inventory

The current `dogs` row is both a credential identity and a private dog profile. The new
owner migration must account for these consumers before removing or repurposing it:

| Area | Current dependency | Part 2+ target |
|---|---|---|
| Authentication | `backend/app/api/dogs.py`, `dogs/security.py` | owner token plus selected private-dog context |
| Profile | `dogs/models.py`, `dogs/schemas.py` | `OwnerAccount` and `PrivateDog` |
| Assistant | `api/triage.py`, `services/triage_service.py`, `assessments/context.py` | selected `PrivateDog`; separate `RegistryDog` branch remains |
| Assessments | `assessments/models.py`, `api/assessments.py` | `private_dog_id` ownership scope |
| Medication | `medications/models.py`, `api/medications.py` | `private_dog_id` ownership scope |
| Visits | `visits/models.py`, `api/visits.py`, `visits/storage.py` | `private_dog_id` and private storage partition |
| Documents/scans | `scans/*`, `extractions/*`, related APIs/storage | `private_dog_id` ownership scope |
| Mood | `moods/models.py`, `api/moods.py` | `private_dog_id` ownership scope |
| Veterinarian records | `veterinarians/models.py`, `api/veterinarians.py` | `private_dog_id` ownership scope |
| Registry bridge | `registry/models.py`, `api/registry.py` | retain only as an explicit legacy compatibility link |

The inventory was generated from the current source with:

```powershell
rg -l 'ForeignKey\("dogs\.id"|\.dog_id|dog_id' backend/app
```

### Route ownership matrix

| Route family | Access now | Target access | Identity context |
|---|---|---|---|
| `/registry/*` search, report, passport | public for read/report; contributor auth for review | unchanged | `RegistryDog` |
| `/find-dog`, `/report` | public | unchanged | transient upload  ->  `RegistryDog` |
| `/dogs/*` | legacy authenticated dog | compatibility only during migration | legacy `Dog` |
| `/my-dogs/*` | not yet implemented | owner authentication required | `OwnerAccount` + selected `PrivateDog` |
| `/private-dogs/*` | not yet implemented | owner/member authorization required | `PrivateDog` |
| `/lost/*` | not yet implemented | owner authentication for create/manage; public-safe read | `LostDogCase`  ->  `PrivateDog` |
| `/found/*` | not yet implemented | public submission; limited follow-up | `FoundReport` and advisory candidates |
| `/triage/*` shared path | public when registry-scoped | public registry or owner/member private context | exactly one of `RegistryDog` / `PrivateDog` |
| `/visits`, `/medications`, `/scans`, `/assessments`, `/moods`, `/veterinarians` | legacy dog auth | owner/member plus selected private dog | `PrivateDog` |

Public street-dog reporting must not redirect to owner login. Private records must never be
resolved from a caller-supplied dog id without checking owner/member access and the selected
private-dog context.

### Migration sequence

1. Create `owner_accounts` and `private_dogs` with a nullable, unique `legacy_dog_id` bridge.
2. Backfill one owner and one private dog for every existing legacy `dogs` row. Copy only
   password hashes/salts and profile values; no plaintext credential exists to copy.
3. Add owner authentication and a private-dog selector while retaining legacy routes.
4. Add `private_dog_id` to each private record table and backfill it through the bridge.
5. Change private APIs and storage paths to enforce `OwnerAccount`/member  ->  `PrivateDog`.
6. Verify parity and isolation, then deprecate legacy dog login after an explicit release
   decision. Do not drop the bridge in the same migration that introduces it.

Each step must have an Alembic migration and a focused rollback/rehearsal. A downgrade must
remove only the new bridge/tables and must not delete or rewrite legacy dog records.

The current local owner token is HMAC-signed and expires after seven days. Client logout
removes it locally; server-side revocation and password-reset delivery remain production
identity-provider work and must be completed before public deployment. Caregiver access is
an explicit `private_dog_members` row with a role and never requires sharing the owner's
password.

### Assistant and generated-contract boundary

The owner/private-dog migration changes authentication and persistence context, not the
Evidence Packet image boundary. `shared/evidence_packet.schema.json` and generated frontend
types remain unchanged until a later part intentionally changes the evidence contract. Any
new private assistant context must still pass structured fields through the existing LLM
guard; image bytes, paths, URLs, and base64 are forbidden.

### Expanded Pet Dogs Part 1 audit  -  2026-11-12

The previous contract remains the compatibility baseline. The expanded plan adds a visible
Pet Dogs portfolio, owner-confirmed AI breed provenance, a unified pet timeline, mood history,
veterinary collaboration, reminders, a compact Dog missing entry point, and profile-bound
assistant context. These are target requirements for Parts 2-9; their presence in this
contract does not claim that implementation is complete.

#### Current source inventory and target decision

The following inventory was reproduced from the current source with `rg` and is the Part 1
decision for every legacy dog-scoped consumer:

| Current consumer | Current identity | Target identity/owner | Required migration decision |
|---|---|---|---|
| `api/dogs.py`, `dogs/models.py`, `dogs/security.py` | legacy `Dog` is both login and pet | `OwnerAccount`  ->  `PrivateDog` | keep compatibility routes during migration; new owner token selects an authorized PetDog |
| `assessments/models.py`, `api/assessments.py` | `Assessment.dog_id`  ->  `dogs.id` | `PrivateAssistantCheck.private_dog_id` for new pet flow; legacy bridge for old rows | preserve legacy assessments, expose new pet checks by PetDog, never cross profiles |
| `medications/models.py`, `api/medications.py` | legacy dog-scoped medication | PetDog medication record | add/maintain PetDog ownership scope and provenance; do not expose publicly |
| `visits/models.py`, `api/visits.py`, `visits/storage.py` | legacy dog-scoped veterinary visits and files | PetDog veterinary records and private media | migrate record ownership and storage partition; separate owner-entered summary from vet-authored report |
| `scans/*`, `extractions/*`, related APIs | legacy dog-scoped documents and extracted data | PetDog documents/extractions | preserve bridge, migrate ownership, keep source/provenance and private storage |
| `moods/models.py`, `api/moods.py` | legacy dog-scoped mood entries | PetDog mood entries and chart data | migrate to PetDog scope; do not infer mood from photos or assistant output |
| `veterinarians/*`, `api/veterinarians.py` | legacy dog/vet records | authorized veterinarian ↔ PetDog collaboration | require explicit access; timeline labels source and verification |
| `api/triage.py`, `services/triage_service.py`, `assessments/context.py` | legacy dog or selected private context | exactly one of PetDog, RegistryDog, lost/found context, or anonymous | use owner token for PetDog; include bounded authorized records and recent vet rule; never send image bytes |
| `registry/*`, `api/registry.py` | shared registry identity plus legacy bridge | `RegistryDog` | retain as public/community domain; any legacy link is explicit and audited |
| `api/owners.py`, `frontend/src/pages/PrivateDogPage.tsx` | current internal `PrivateDog` implementation | visible `Pet Dog` portfolio | retain internal compatibility names only; update visible copy and add target fields/flows |
| `api/lost_found.py`, `LostDogCase` | owner case or public found report | PetDog-owned lost alert  ->  advisory candidate | no ownership transfer, automatic merge, or private contact disclosure |

#### Route and permission ownership matrix

| Route/UI family | Anonymous/public | Owner/caregiver | Veterinarian | Identity and visibility |
|---|---|---|---|---|
| `/registry`, `/registry/dogs/*`, `/report`, `/find-dog` | read/search/report/match as allowed | optional contributor actions | public/shared data only | `RegistryDog`; approximate locations and provenance |
| `/found-report` and public lost-alert reads | submit found evidence and safe follow-up | no private account required for submission | no automatic access | `FoundReport` and public-safe `LostDogCase` fields |
| `/owner-login`, `/my-dogs`, `/my-dogs/:dogId` | no access to pet records | owner token; invited caregivers by role | only if separately authorized | selected `PetDog`; private portfolio, photos, timeline, reminders, mood, lost case |
| Pet profile creation/edit and primary photo | no access | owner/member according to capability | no implicit edit | `OwnerAccount`  ->  one `PetDog`; owner-confirmed fields are distinct from AI suggestions |
| Pet photo analysis | no access to private result | owner/member for selected pet | no implicit access | private analysis session; structured output only, no assistant image bytes |
| Pet Timeline and mood chart | no access | owner/member | authorized vet read as permitted | PetDog-scoped records with source, verification, and visibility labels |
| `Vet visit completed` and veterinary reports | no access | owner can enter a summary | authorized vet can add a report | PetDog veterinary record; original text retained; AI summary never becomes diagnosis |
| `/triage?privateDogId=*` | rejected without owner authorization | selected PetDog owner/member token | authorized vet may view saved history if policy allows | Pet assistant; bounded profile/history/recent vet context |
| `/triage` registry/lost/found modes | allowed within context | optional where applicable | public-safe context only | `RegistryDog`, `LostDogCase`, `FoundReport`, or anonymous; no ownership decision |
| `/owners/private-dogs/*/lost-cases` | no create/manage; public-safe alert read only | owner controls create/update/recover | no implicit control | `LostDogCase` tied only to one PetDog |
| passwordless street-dog follow links | follow/revoke self where token permits | no owner account required | no private access | `RegistryDog` follower/subscription; revocable and non-editing |

#### Required data-flow rules

```text
Pet profile creation
  OwnerAccount  ->  PetDog profile fields + private photo
  private photo  ->  metadata-safe storage + image analysis session
  AI breed clue  ->  owner review  ->  confirmed breed OR remains uncertain

Pet assistant
  selected PetDog + owner/member authorization
     ->  profile + bounded private records + recent veterinary relevance filter
     ->  observation-only triage context
     ->  PrivateAssistantCheck saved to the same PetDog timeline

Lost and found
  PetDog  ->  owner-selected public fields  ->  LostDogCase
  FoundReport + eligible evidence  ->  advisory candidate
  human review/confirmation  ->  safe relay notification
  never automatic ownership, recovery, or RegistryDog merge

Community street dog
  anonymous report/search/follow  ->  RegistryDog
  first verified naming proposal  ->  audited canonical name
  later contributions  ->  aliases/corrections, not arbitrary renaming
```

#### Part 1 verification evidence

- `PROJECT_PLAN.md` now contains the expanded ten-part Pet Dogs and community implementation
  plan, all acceptance gates, and the full rehearsal journey.
- `docs/COLD_START_PLAN.md` now restates the requirements, strict order, safety checks,
  verification commands, and cross-PC handoff process.
- The source inventory above was regenerated with `rg` across `backend/app` and `frontend/src`.
- `OwnerAccount`, `PrivateDog`, `PrivateDogMember`, private photo/care/reminder records,
  lost cases, and profile-bound assistant checks already exist as baseline implementation;
  Parts 2-9 must still verify and extend them for the expanded requirements.
- The current public registry remains separate from owner PetDog records.
- The health predictor remains abstaining and no disease label is treated as a visible sign.
- The current working tree was checked with `git diff --check`; no Git commit or push was made.

### Part 1 completion evidence

- `backend/app/accounts/models.py` defines `OwnerAccount` and `PrivateDog`.
- Migration `a7b8c9d0e1f2` creates both tables and backfills legacy rows.
- `backend/tests/test_owner_private_dog_foundation.py` covers one-owner/many-dogs and the
  legacy bridge.
- Existing public registry and legacy login routes remain behaviorally unchanged.
- Owner login tokens expire after seven days; caregiver access is role-labelled and
  owner-controlled.
- The next implementation gate is Part 2: owner authentication, private-dog selection, and
  account-isolation tests.


# Supporting contract: MODEL_CARD.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## MODEL_CARD.md

**Generated by `backend/scripts/generate_model_card.py`. Do not hand-edit; re-run
the script to regenerate after training a new checkpoint.**

### What this is

The Part 6 breed classifier: given a photo of a dog (already found, segmented and
background-suppressed by Parts 2-3), predicts a closest-match breed from the 120
breeds in Stanford Dogs, with a calibrated confidence, ranked alternatives, an
open-set "I don't know" rejection, and an explicit mixed-breed caveat. It never sees
an uncropped photo, and it is never the sole voice: Part 8 verifies it against
independent evidence before anything is shown as settled.

### Architecture and training

- **Backbone:** `convnext_tiny.fb_in22k_ft_in1k` (224px input), fine-tuned in two
  stages (PROJECT_ROADMAP.md Part 6, tasks 2 and 5): 3 epochs with the pretrained
  backbone frozen (head only), then 15 epochs fully unfrozen with a discriminative
  learning rate (backbone 1e-5, head 1e-4) - AMP mixed precision, cosine LR
  schedule, label smoothing 0.1. ~46 minutes on the RTX 3060 Laptop GPU measured
  in this project (peak 2,430 MB VRAM during the unfrozen stage).
- **Checkpoint version:** `convnext_tiny_finetuned_v1_calibrated`.
- **Trained on:** the Part 5 dataset - Stanford Dogs, deduplicated, preprocessed
  through the real Part 3 detector/segmenter crop path so training sees the same
  distribution inference does. See `DATASET_CARD.md`.

### Candidates compared, and why this one won

Per the roadmap's own instruction ("report the result honestly either way"), every
candidate below was harness-verified on the **same, frozen val split** before any
were touched against test:

| Candidate | Val top-1 | Val macro-F1 | Notes |
|---|---|---|---|
| DINOv2 ViT-S/14, frozen linear probe (task 1 baseline) | 84.0% | 0.8356 | The floor every fine-tuned candidate had to beat. No fine-tuning at all. |
| **ConvNeXt-Tiny, 224px (chosen)** | **86.8%** | **0.8638** | +2.8pp over the frozen baseline. |
| EfficientNetV2-S, 224px (task 3) | 78.6% | 0.7828 | Same training budget and schedule as the chosen candidate. 8.2pp worse - not adopted. |
| ConvNeXt-Tiny, progressive-resized to 320px (task 4) | 86.3% | 0.8602 | A further 5-epoch continuation of the chosen checkpoint at 320px. -0.5pp vs. 224px - within noise for a 3,059-image val set (~0.6pp standard error), while costing noticeably more VRAM (4,552 MB vs. 2,430 MB peak) and wall-clock time per epoch. Not adopted: no measurable gain for a real cost. |

**Task 10 (optional fusion experiment):** concatenating Part 4's morphometric/
appearance feature vector before the classification head. See the "Fusion
experiment" section below for the result and why, win or lose, it was not wired
into the live pipeline.

### Metrics (harness-verified, `backend/scripts/evaluate_breed_classifier.py`)

Val is what every candidate above was chosen on. **Test was touched exactly once,**
after candidate selection was already settled on val, per the roadmap's own guard
against tuning against it.

| Split | n | Top-1 | Top-3 | Top-5 | Macro-F1 | ECE | OOD AUROC |
|---|---|---|---|---|---|---|---|
| Val | 3059 | 86.8% | 96.3% | 97.5% | 0.8638 | 0.0231 | 0.9861 |
| **Test (final, single touch)** | 3005 | 86.8% | 96.2% | 97.2% | 0.8645 | 0.0286 | 0.9818 |

Test tracks val closely (top-1 within 0.0pp, macro-F1 within 0.0007) -
no sign of having been indirectly tuned to val's own quirks.

**Hardest classes on val** (lowest F1 - visually similar breeds, exactly the
confusions PROJECT_ROADMAP.md Part 6's own Potential Problems section names as
expected and correct, not a defect):

| Breed | Precision | Recall | F1 |
|---|---|---|---|
| Eskimo Dog | 0.44 | 0.32 | 0.37 |
| Collie | 0.59 | 0.45 | 0.51 |
| Miniature Poodle | 0.71 | 0.52 | 0.60 |
| English Foxhound | 0.62 | 0.65 | 0.64 |
| Siberian Husky | 0.66 | 0.66 | 0.66 |
| Shetland Sheepdog | 0.71 | 0.62 | 0.67 |
| Lhasa | 0.72 | 0.64 | 0.68 |
| Standard Schnauzer | 0.67 | 0.70 | 0.68 |
| Walker Hound | 0.67 | 0.70 | 0.68 |
| Yorkshire Terrier | 0.79 | 0.60 | 0.68 |

### Calibration (task 6)

Temperature scaling (Guo et al. 2017), fit on val logits only (never train, which
would overfit to training-time overconfidence; never test until reported above). T =
**0.7238** (below 1.0 - the raw model was mildly *under*confident,
plausibly from label smoothing during training). Reliability diagrams:
`docs/part6_final_val_report.reliability.png` (val) and
`docs/part6_final_test_report.reliability.png` (test, the number that counts).
Calibration reshapes confidence only - top-1/3/5 and macro-F1 are asserted
bit-for-bit unchanged by `calibrate_breed_classifier.py` before and after fitting T.

### Open-set rejection (task 7)

Energy-based scoring (Liu et al. 2020): `E(x) = -T * logsumexp(logits / T)`, scored
on the checkpoint's own calibration temperature. Threshold **-4.8007**
chosen by `tune_ood_rejection.py` to catch every one of the 14 known OOD images
(cats, other animals - `fixtures/real/`) at the lowest possible false-reject cost on
real dogs (3.7% of val). **OOD AUROC 0.9861.**

**This number is honestly measured, not yet production-trustworthy** - 14 images is
a proof-of-concept OOD set, not a representative one (no wolves, foxes, plush-toy
dogs, or dog statues yet). Left as an explicit open item (PROJECT_STATE.md section
3.1) pending real photos rather than closed on a technicality.

### Decision rule (task 8)

`app/cv/breed_decision.py` - four questions, each only able to make the result more
cautious than the last: the OOD gate, a calibrated-probability floor, a margin-to-
runner-up check (a thin margin between visually similar breeds stays `PROVISIONAL`
*by design* - PROJECT_ROADMAP.md Part 6's own Potential Problems section calls this
correct behaviour, not a bug to threshold away), and a Part 2/3 photo-quality cap.
17 unit tests (`tests/test_part6_breed_decision.py`).

### Mixed-breed limitation (task 9, and PROJECT_ROADMAP.md section 5.1)

**Every image this model was trained or evaluated on is purebred.** Stanford Dogs,
like every comparable public dataset, contains no mixed-breed photographs, but most
real dogs are mixed. This model can only ever report the closest *purebred* match -
it cannot say "mixed breed" as a class, because it has never seen one labelled as
such. `is_possible_mixed_breed()` flags when probability mass spreads across breeds
from different FCI groups (weak purebred evidence), but this is a heuristic, labelled
as one, never a finding - and the FCI-group mapping it depends on is empty until
Part 7 supplies it, so this heuristic is conservative (under-flags) until then.

**The application is built around this limitation, not blind to it:** the UI says
"closest match: X (68%)", never "this is an X" (UI_SPEC.md section 7); Part 8 is
explicitly prompted to consider "mixed breed / not a recognized purebred" whenever
features conflict across the claimed breed; and veterinary triage (Part 9) never
depends on the breed call being correct - breed-linked predispositions are shown as
context only, gated off entirely when the verdict is uncertain.

### Fusion experiment (task 10, optional)

Measured (`train_breed_fusion.py`, continuing from the chosen checkpoint's backbone rather than ImageNet, over the full 14049-image train set and 3059-image val split, 8 epochs - Part 4's own view/posture gating (PROJECT_STATE.md section 3.2) means most images contribute only colour/coat/pattern signal to the fused vector, not the morphometric ratios, since those measure as absent on the large majority of photos - `.cache/part4_features/*_report.json` puts the measured ratio rate at roughly 2-6% of rows): fusion reached **86.66% val top-1** against the non-fusion base checkpoint's **86.79%** scored on the identical 3059 rows (-0.13%). **Fusion did not help, reported honestly per the roadmap's own instruction** - a difference this small is noise for a 3,059-row val set, not a real effect, and matches the roadmap's own prediction ("may well not help, since the CNN already sees the same pixels"). Not wired into the live `BreedStage` regardless of outcome here - see `train_breed_fusion.py`'s module docstring for why (a second model input would mean running Part 4's pose/appearance stages on every request for a technique with no shown production benefit).

### Inference (task 12)

Integrated as `BreedStage` (`app/pipeline/stages/breed.py`), reading the same
background-suppressed crop `SegmentationStage` already produces - the same
distribution this checkpoint was trained on (`preprocess_breed_dataset.py`).

Measured on the full real pipeline (quality -> detection -> segmentation ->
subject-quality -> pose -> appearance -> breed -> depth), real models, RTX 3060
Laptop GPU:

- **Steady-state latency: ~0.80s median** per photo, models already resident - the
  breed classifier itself contributes ~15-20ms of that.
- **VRAM:** ~950 MB resident with the full CV stack loaded; drops to ~73 MB after
  `model_manager.release_all()` - clean release, well under the 512 MB leak-warning
  threshold.

Both comfortably meet the roadmap's own targets ("inference under ~1s", "VRAM
released cleanly").

### Known limitations, stated plainly

- **Benchmark accuracy overstates real performance.** Stanford Dogs is curated,
  largely front-on pet photography of purebred adult dogs. The ~200-photo
  real-world hand-collected set that would measure this honestly does not exist yet
  (PROJECT_STATE.md section 3.1) - an explicit, tracked open item, not an oversight.
- **Mixed-breed dogs get a purebred answer.** See above.
- **The OOD rejection threshold is tuned on 14 images.** Real-feeling but
  not yet a production-trustworthy operating point.
- **Tail-class breeds perform worse.** The training set's smallest breeds have as
  few as 98 training images; see the confusion table above and `DATASET_CARD.md`.
- **Visually near-identical breeds are genuinely confused** (see the hardest-class
  table) - by design this reads as `PROVISIONAL` with close alternatives, not a
  forced single answer.


# Supporting contract: DATASET_CARD.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## DATASET_CARD.md

**Generated by `backend/scripts/fetch_breed_dataset.py`. Do not hand-edit; re-run
the script to regenerate after any change to the dataset or split logic.**

### Source

**Stanford Dogs** (Khosla et al., 2011), built from ImageNet.
http://vision.stanford.edu/aditya86/ImageNetDogs/

**License: research/non-commercial only.** Fine for this personal/academic project;
a commercial deployment needs different data (roadmap §4.4).

### Counts

- **120 breeds**, **20360 images** after dedup
- Split: train 14211, val 3098, test 3051 (target ratio 70/15/15, stratified per breed)
- Deduplication: 124 within-breed duplicate groups found (exact-hash match, plus Hamming distance <= 6 over a 64-bit phash), 128 redundant images dropped
- **Label noise:** 46 photographs were found filed under more than one breed folder in the source dataset (identical file, conflicting label) - 92 copies dropped entirely rather than guessing which label was correct
- Smallest per-breed training count: **98**

### Known biases

- **Purebred only.** Every image is a single recognised breed; there are no mixed-breed
  photographs. Most real dogs are mixed breed - the classifier is expected to say
  "unsure" rather than confidently pick the nearest purebred (roadmap §5.1). The
  real-world hand-collected set (not yet gathered - see PROJECT_STATE.md) is what
  measures this honestly; Stanford Dogs test accuracy will overstate real performance.
- **Curated, largely front-on pet photography.** Sourced from ImageNet, which skews
  toward clear, well-lit, adult dogs. Working poses, poor lighting, puppies, and
  senior dogs are underrepresented relative to real phone-camera uploads.
- **Tail classes are thin.** The ten smallest-training-count breeds:

  | Breed | train | val | test |
  |---|---|---|---|
| Dhole | 98 | 23 | 22 |
| Mexican Hairless | 99 | 23 | 23 |
| Brabancon Griffon | 100 | 23 | 23 |
| Irish Water Spaniel | 100 | 23 | 22 |
| Sussex Spaniel | 100 | 23 | 22 |
| Border Collie | 101 | 22 | 21 |
| Wire-Haired Fox Terrier | 101 | 23 | 22 |
| Bouvier Des Flandres | 102 | 23 | 22 |
| Clumber | 102 | 23 | 22 |
| Groenendael | 102 | 23 | 22 |

### Preprocessing

Training crops are produced by `backend/scripts/preprocess_breed_dataset.py`, which
runs the **same** Part 3 Detector -> Segmenter -> `crops.background_suppressed()`
path used at inference (`app/pipeline/stages/segmentation.py`), at the same
`crop_margin_fraction`. This is deliberate: a classifier trained on raw photographs
and shown an inference-time crop sees a different distribution at test time, which
degrades accuracy silently. Images where no dog is detected are skipped, not guessed,
and the skip rate is reported per split in `fixtures/part5/preprocess_report_*.json`.

### Splits

Frozen, stratified 70/15/15 per breed, committed as manifests in `fixtures/part5/`
(`taxonomy.json`, `split_train.json`, `split_val.json`, `split_test.json`) - small,
auditable JSON, not the 750 MB of images they reference. **Splits are never
regenerated in place; a changed split gets a new manifest version, so re-running this
script after training has started would silently change what "test" means.**


# Supporting contract: TEST_REPORT.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## TEST REPORT  -  Dog Health AI Application (N085/N091)

**Task 3.6 deliverable** (`PROJECT_STRUCTURES.txt` section F.4): tests performed, results,
known failures, and limitations. Generated 2026-10-22.

> **Environment note that scopes every number below.** The full application stack  -  the
> computer-vision models (RT-DETR, SAM, ViTPose+, ConvNeXt-Tiny), the local LLM (Ollama,
> `qwen2.5:3b-instruct-q4_K_M`), RapidOCR/PaddleOCR, `numpy`, `Pillow`, and the 483 MB of
> trained weights  -  is **not present on this machine**. The project was copied here (Task
> 1.1) without its virtual environment, model weights, or GPU. Tests were therefore run with
> a minimal Python 3.12 environment (`pytest`/`ruff`/`mypy`/`fastapi`/`sqlalchemy` only) and
> `--noconftest`, because the shared `tests/conftest.py` imports `app.main` (the full
> stack). **This report only claims what actually ran here.** ML inference and OCR are
> covered by tests that exist but could not be executed on this machine; their results on the
> original development machine are cited from the in-repo evidence where it exists.

---

### 1. Summary

| Result | Count |
|---|---|
| Passed | **388** |
| Skipped (no CUDA / Ollama not running) | 6 |
| Protected safety suites (`test_triage_safety` + `test_llm_guard`) | **115 passed** |
| Errors  -  cannot run on this machine (see §5) | 31 |

**Command:** `python -m pytest tests/ --noconftest -p no:cacheprovider --continue-on-collection-errors`

### 2. A  -  Regression testing

The following existing features are exercised by self-contained tests that **pass on this
machine**, mapping to the features Task 3.6 section A lists:

| Task 3.6 A feature | Covering test files (passing) |
|---|---|
| Dog login / profiles | `test_dogs.py` (14) |
| History (vet visits) | `test_visits.py` (10) |
| Current medication | `test_medications.py` |
| AI Assist symptom assessment / severity / disease prediction | `test_triage_safety.py` (43 scenarios), `test_triage_state_machine.py`, `test_triage_conditions.py`, `test_triage_ontology.py`, `test_triage_question_selector.py`, `test_triage_output_filter.py`, `test_triage_assessment.py`, `test_triage_breed_context.py`, `test_triage_text_extraction.py`, `test_assessments.py` |
| Shared medical context / data integrity | `test_medical_context.py` (9), `test_evidence_schema.py` |
| Prescription  ->  visit/medication saving | `test_extractions.py` (15), `test_extraction_save.py` (8), `test_scans.py` |
| Veterinarian profiles / ratings / outcomes | `test_veterinarians.py` (15) |
| Vet locator logic (geo/cache/ranking/hours/rate-limit) | `test_vet_geo.py`, `test_vet_ranking.py`, `test_vet_opening_hours.py`, `test_vet_rate_limiter.py` |
| Breed decision logic | `test_part6_breed_decision.py`, `test_pipeline.py` |

Navigation and visual components (the frontend) are verified by `tsc`, `vite build`, and
`oxlint`  -  all pass (see §6), not by browser automation.

### 3. B  -  Prescription pipeline testing

The extraction **logic** is fully tested (`test_extractions.py` 15, `test_extraction_save.py`
8, `test_scans.py`), covering the schema, validation, idempotent save, document-to-dog
mismatch, ambiguous-medication handling, and duplicate-import behaviour.

The ten representative documents listed in section B (clear printed, readable handwritten,
ambiguous handwritten, missing veterinarian name, no diagnosis, multiple medications,
multi-page, unrelated document, wrong dog, repeated upload) are exercised at the **logic**
level by these tests with representative/synthetic structured input. The actual **OCR
inference** on those documents (RapidOCR  ->  LLM extraction, `scripts/ocr_test.py` /
`scripts/llm_extract_test.py` from Task 3.1) **could not be run on this machine**  -  it
requires RapidOCR/PaddleOCR, the ONNX Runtime models, and the local Ollama LLM, none of
which are installed here. These were validated on the original development machine during
Tasks 3.1-3.4.

**Recorded extraction errors / manual-confirmation fields:** this is documented in the Task
3.3/3.4 checklist entries  -  ambiguous medication names/doses stay `unconfirmed`, strength is
kept separate from dose, and the owner reviews every field before save.

### 4. C  -  Medical safety tests

| Safety property | Verified by (all passing) |
|---|---|
| Unclear medication names/doses not silently accepted | `test_extraction_save.py` (ambiguous stays unconfirmed) |
| Strength not confused with dose | `test_extraction_save.py`, `test_medications.py` |
| Missing values stay missing (never invented) | `test_extraction_save.py`, `test_medical_context.py` |
| Confirmed diagnosis distinct from AI prediction | `test_assessments.py`, `test_triage_assessment.py` |
| Emergency red flags not overridden by a reassuring prediction | `test_triage_safety.py` (43 scenarios, 100% detection) |
| AI never recommends changing prescriptions without vet guidance | triage output filter + `test_triage_output_filter.py` |
| Medication not activated from an unconfirmed extraction | `test_extraction_save.py` |
| AI Assist uses the correct dog's records | `test_medical_context.py` |
| Owner-reported outcomes not presented as clinical effectiveness | `test_veterinarians.py` (summary is owner-reported only, sample-size-guarded) |

The architectural invariant  -  **the LLM never sees the image**  -  is enforced by
`test_llm_guard.py` (type + runtime + test levels), all passing.

### 5. Errors  -  what could not run on this machine (31)

These are **environment limitations, not application failures**. Each requires part of the
full stack that is absent here.

| Category | Files / tests | Missing dependency |
|---|---|---|
| CV pipeline | `test_detection.py`, `test_segmentation.py`, `test_breed_classifier.py`, `test_quality.py`, `test_part4_features.py`, `test_part4_invariants.py`, `test_detection_integration.py` | `torch`, `transformers`, `numpy`, `Pillow` |
| Image I/O / session store | `test_normalize.py`, `test_validation.py`, `test_session_store.py`, `test_analysis_api.py` | `Pillow` |
| Full app import | `test_api.py`, `test_triage_api.py` | `sse_starlette` (+ `app.main`) |
| Dataset manifest | `test_part5_dataset.py` (9) | `numpy` + dataset fixtures |
| Vet locator live | `test_vet_api.py`, `test_vet_live.py`, `test_vet_osm_provider.py` | `truststore` |
| Vet cache | `test_vet_cache.py` (6) | shared `db_session` fixture (from `conftest.py`, disabled by `--noconftest`) |

The 6 skipped tests are correct, not failures: 1 `test_pipeline.py` (no CUDA device) and 5
`test_triage_ollama_live.py` (Ollama is not running here).

### 6. D / E  -  Persistence, data integrity, performance, local inference

- **Persistence / integrity (D)** is covered at the logic level by the passing suites:
  saving/reopening a visit (`test_visits.py`), updating a medication (`test_medications.py`),
  correcting extracted information and idempotent re-import (`test_extraction_save.py`),
  duplicate documents (`test_extractions.py`), and linking visits↔veterinarians↔medications↔
  documents↔outcomes (`test_veterinarians.py`, `test_extraction_save.py`). `test_session_store.py`
  (close/reopen, logout/login persistence) could not run here (`Pillow` import).
- **Performance / local inference (E)** was **not measured on this machine**  -  no GPU, no
  model weights, no Ollama. The original development machine measured these (see
  `HARDWARE_BASELINE.md`, `docs/part3_measurements.md`, `docs/part6_final_test_report.json`
   -  86.8% top-1 breed accuracy on the held-out split). **No claim of local inference is made
  in this report beyond the existing, previously-verified evidence.**

### 7. F  -  Documentation produced / updated

| File | Status |
|---|---|
| `PROJECT_INVENTORY.md` | exists (Part 1 baseline)  -  unchanged |
| `IMPLEMENTATION_CHECKLIST.md` | updated  -  all tasks through 3.6 recorded with evidence |
| `ARCHITECTURE.md` | extended  -  veterinarian/ratings/outcomes tables (Task 3.5) |
| `TEST_REPORT.md` | this file |
| `SETUP.md` | created |
| `KNOWN_LIMITATIONS.md` | created |

### 8. Final acceptance checklist

- [x] Existing application features preserved (388 regression tests pass; no regressions).
- [x] All implemented features tested (logic layer fully tested; ML inference tested on the dev machine, cited).
- [x] Prescription scanning pipeline verified (logic + save path tested here; OCR inference verified on dev machine).
- [x] Veterinarian identity extraction and linking tested (`test_veterinarians.py` 15).
- [x] Confirmed medication records saved correctly (`test_extraction_save.py`).
- [x] AI Assist receives current medical context (`test_medical_context.py` 9).
- [x] Owner ratings and outcome reports work (`test_veterinarians.py`).
- [x] No unsupported claims of diagnostic accuracy or vet effectiveness (summary is owner-reported, sample-guarded; no ranking).
- [x] Data privacy and dog-specific record access verified (public reviews strip `dog_id`/`visit_id`; `test_veterinarians.py`).
- [x] Documentation updated.
- [x] Known limitations documented (`KNOWN_LIMITATIONS.md`).
- [x] Final implementation checklist reflects actual test results (this report + `IMPLEMENTATION_CHECKLIST.md`).


# Supporting contract: docs/PART7_HEALTH_EVIDENCE_CONTRACT.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 7  -  Visible-health taxonomy and evidence contract

This contract defines what an image pipeline may record. It is veterinary-informed
screening language, not a diagnostic protocol. A result must remain useful when read by a
rescuer or volunteer who has not seen the image.

### Taxonomy

| ID | Observable sign | Examples of acceptable wording |
|---|---|---|
| `hair_loss` | Reduced or absent hair | "reduced hair visible on the left flank" |
| `redness` | Red or inflamed-looking colour change | "red colour change around the ear opening" |
| `crusting` | Adherent dry crust or scab-like material | "crusted material on the outer ear" |
| `scaling` | Flakes or scale-like surface material | "visible flakes over the shoulder" |
| `wound` | Visible break in the skin surface | "possible open skin area; image quality limits assessment" |
| `swelling` | Localised enlargement or asymmetry | "area appears enlarged compared with the other side" |
| `discharge` | Visible fluid or material leaving an opening | "visible discharge at the eye" |
| `eye_change` | Visible eye-area change | "eye appears partly closed or cloudy in this image" |
| `ear_change` | Visible ear-area change | "ear flap appears reddened or held differently" |
| `visible_parasite` | Visible insect, tick, or attached organism-like object | "small dark attached object visible; identity not confirmed" |
| `body_condition_concern` | Visible thinness or excess body covering | "ribs appear prominent from this angle" |
| `mobility_posture` | Visible stance, gait, or weight-bearing difference | "one hind limb appears less weight-bearing in this frame" |

The system may record `present=false` when a sign was specifically assessed and not seen.
It must use `confidence=null` or `quality_sufficient=false` when the image cannot support a
reliable judgement. It must not turn a missing view into a negative observation.

### Evidence fields and boundaries

`sign`, `present`, confidence, image quality, anatomical location, extent, and a neutral
evidence note describe the observation. `possible_explanations` are hypotheses for a later
conversation only. `urgency` is a conservative triage category, not a diagnosis.

The packet must never contain a confirmed diagnosis, disease claim, medication name,
dosage, prescription, treatment plan, or claim that the image proves pain, infection,
fracture, allergy, cancer, or any other condition. Confirmed diagnoses and prescriptions
belong only to a recorded veterinary visit.

### Annotation guide

Annotators label only what is visible in the supplied frame. They do not infer from breed,
location, owner text, or a familiar disease pattern. Mark the sign present only when the
visual evidence is sufficient; otherwise mark it unmeasured/low quality. Record one
anatomical region and a short neutral note. Do not use "looks like", disease names, or
treatment language in the evidence note. A second annotator reviews ambiguous, low-quality,
and safety-relevant examples; disagreements are retained for agreement reporting.

### Confidence and quality rules

- confidence is a probability in `[0, 1]`, and is omitted when no calibrated estimate exists;
- quality is independent from confidence; blur, occlusion, lighting, distance, and view can
  make an observation unsupported;
- `present=true` is not permission to name a disease;
- uncertainty must be visible to downstream triage, never silently converted to "normal";
- urgent means "seek prompt professional assessment may be appropriate", not "this is an
  emergency diagnosis".

### Prohibited output

The health packet and any owner-facing rendering must not say or imply: "diagnosed with",
"definitely", "confirmed", a disease diagnosis from the photo, medication or dosage advice,
or a treatment prescription. Safe phrasing is "visible sign", "possible explanation", and
"the image is not enough to determine the cause; a veterinarian can assess it".


# Supporting contract: docs/PART8_DATASET_CARD.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 8  -  Visible-health dataset card and operating policy

### Status

The repository contains the validator, split checker, and local annotation CLI. It does
not contain an approved health-image collection, so the measured-health path is deferred.
The release-safe fallback is active: no health model metric is reported and the Part 9
predictor abstains.

### Intended data

The collection is for observation-only screening of visible signs in street dogs. It must
include healthy negatives, confusing lookalikes, multiple coat colours, lighting and camera
conditions, occlusion, street backgrounds, and more than one image per subject where
consent permits. Subject groups - not filenames - are the unit of split isolation.

### Required manifest fields

`backend/scripts/health_dataset.py` validates metadata-only JSONL records containing a
content SHA-256, source and license references, pseudonymous subject group, privacy flag,
quality fields, healthy-negative status, and visible-sign annotations. GPS, image paths,
person metadata, and other precise location or identity fields are rejected.

### Annotation policy

Annotators record only what is visibly present: the Part 7 signs (`hair_loss`, `redness`,
`crusting`, `scaling`, `wound`, `swelling`, `discharge`, `eye_change`, `ear_change`,
`visible_parasite`, `body_condition_concern`, and `mobility_posture`). They do not record a
diagnosis, treatment, medication, dosage, or certainty beyond bounded annotation confidence.
Low-quality or ambiguous images remain eligible for an explicit abstention/insufficient-
evidence label in the future annotation schema; they must not be forced into a positive
class. Each sign may include a normalized `region` (`x`, `y`, `width`, `height`) and a
short neutral `neutral_note`; regions must stay within 0-1 image coordinates. A confusing
lookalike records the visible sign and neutral evidence, never a disease name.

The local workflow is:

1. Prepare a private queue containing local `image_path` values plus provenance.
2. Run `python backend/scripts/annotate_health_dataset.py queue.jsonl manifest.jsonl`.
3. Review the metadata-only manifest and run `python backend/scripts/health_dataset.py manifest.jsonl --split splits --check-splits splits`.
4. Review a blinded overlap sample with `annotator_agreement` before freezing the manifest.

The output manifest never contains the local image paths.

### Provenance, licensing, and privacy

Every image needs a source identifier, a usable license or written consent reference, and
a pseudonymous subject group. Private/consented images remain outside Git and outside any
public demo package. Public releases contain only approved metadata and synthetic examples.
No face, person, GPS, or exact capture location metadata is retained in the manifest.

### Split and quality gates

Exact content duplicates are rejected. Each subject group must occur in only one of train,
validation, or test. Splits are deterministic (seed 7) and must be frozen before model
selection. Class counts, quality coverage, provenance, licensing, and annotator agreement
are reviewed before training. Missing data is a release blocker, not a reason to invent a
metric.

### Current limitation

No approved labelled health-image set is present in this repository as of 2026-11-01.
Online review found public candidates, but none currently provides an approved,
observation-only manifest with verified provenance, privacy, subject grouping, and reviewer
sign-off. That measured-data path is intentionally deferred. The current release remains
safe because the predictor abstains and no health metric is claimed.


# Supporting contract: docs/PART9_HEALTH_SCREENING_MODEL_CARD.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 9  -  Visible health screening model card

The first Part 9 implementation is a conservative inference boundary, not a trained
medical model. It accepts a predictor that returns Part 7 `HealthObservation` values and
defaults to abstention until a measured checkpoint is available.

The stage runs only after dog and subject-quality gates. It abstains for degraded quality,
records an empty observation list, and adds a user-facing warning. It cannot emit a disease,
diagnosis, medication, or prescription because its output is validated as the Part 7
observation schema.

An injected predictor is inactive unless the caller explicitly passes
`checkpoint_approved=True`. This release gate prevents a configured but unmeasured
predictor from becoming a production health claim; the shipped analysis service uses the
default abstaining path.

No sensitivity, specificity, calibration, subgroup, latency, or VRAM claim is made yet.
Those measurements require the approved Part 8 image manifest, a frozen test split, and a
trained baseline; they must be recorded before replacing the default abstaining predictor.


# Supporting contract: docs/SHARED_DATASETS.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Shared dataset access

Large datasets, archives, and model weights are intentionally excluded from Git. This
file is the tracked handoff for another developer: pull the repository, then obtain only
the sources needed for the part being worked on.

AI agents should read the repository-root `AGENTS.md` before using any dataset. It contains
the operational rules, preparation commands, and health-label safety boundary.

### Local data currently present on the original workstation

- `data/external/mendeley-5dbht54kw7/`: 1.08 GB Mendeley canine skin archive plus
  extracted images and a private re-annotation queue. It is not committed.
- `reference/`: DogFaceNet, YT-BB-Dog, and Sibetan reference archives and extracted files.
  It is not committed.
- `models/`: local breed-classifier checkpoints. It is not committed and can be rebuilt
  by the training scripts.

The other developer will not receive these local binaries through `git pull`; they should
download or regenerate them using the sources below.

### Public sources and reproduction paths

| Resource | Use | Access | Reproduction |
| --- | --- | --- | --- |
| [Mendeley canine skin dataset](https://data.mendeley.com/datasets/5dbht54kw7/1) | Part 8 raw candidate only; requires visible-sign re-annotation | CC BY 4.0; 1.08 GB archive | Download `https://data.mendeley.com/public-api/zip/5dbht54kw7/download/1` into `data/external/mendeley-5dbht54kw7/dataset-v1.zip`, extract, then run `backend/scripts/prepare_mendeley_queue.py` |
| [DogFaceNet 224-resized](https://zenodo.org/records/12578449) | Part 4 identity benchmark | Follow the Zenodo record and the instructions in `docs/part4_provisional_benchmark.md` | Use `backend/scripts/prepare_dogfacenet_manifest.py` after obtaining the archive |
| [Sibetan / YT-BB-Dog source page](https://www.lirmm.fr/YT-BB-Dog_Sibetan/) | Part 4 cross-camera benchmark | CC BY 4.0 as documented in `docs/part4_external_resources.md` | Use `backend/scripts/prepare_sibetan_manifest.py` after obtaining Sibetan |
| [YT-BB-Dog archive](https://www.lirmm.fr/YT-BB-Dog_Sibetan/files/YT-BB-dog.zip) | Optional Part 4 scale source | Follow the source page's terms | Download only when scale testing is needed |
| Stanford Dogs | Part 5 breed training pipeline | Downloaded by the repository's fetch script | Run `python backend/scripts/fetch_breed_dataset.py` |

### Important rules

- Do not commit the archives, extracted photos, private queues, or model weights.
- Verify the source license before using a dataset for a new part.
- Do not turn disease labels into Part 7 visible-sign labels without human review.
- If a dataset is unavailable, use the repository's documented abstaining/fallback path
  rather than inventing a metric.

After downloading a source, run the relevant manifest/preprocessing script and commit only
the generated small metadata/manifests that are explicitly tracked by that part.


# Supporting contract: docs/part19_identification_calibration.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 19  -  identification benchmark and calibration

### Repository deliverables

The reproducible runner is `backend/scripts/benchmark_registry_matching.py`. Its JSONL
contract is documented by `evaluation/part19_manifest.schema.json`. It requires explicit
identity labels, reference/query splits, and provenance (`photographer` or
`capture_source`). A normal run requires at least two provenance sources; use
`--allow-single-source` only for a clearly labelled provisional run.

The calibration report generator is
`backend/scripts/calibrate_identification_thresholds.py`. Given a benchmark JSON report it
produces score bins, empirical correctness, and a descriptive Brier score. It never changes
the production policy automatically.

### Safety policy

Production matching remains `MATCH_THRESHOLD = 0.72` and `MATCH_MARGIN = 0.06` in
`backend/app/registry/matching.py`. A query below either boundary abstains. A false match is
an identity-safety failure, not an acceptable accuracy trade-off. Threshold changes require
the benchmark replay, calibration report, and protected matching tests.

### Error taxonomy

Part 19 uses the shared taxonomy in `docs/part16_error_taxonomy.md`: `ID-FM` (false
merge), `ID-FN` (false negative), `ID-ND` (non-dog accepted), and `ID-AMB` (ambiguous
candidate presented without confirmation). `ID-FM`, `ID-ND`, and `ID-AMB` are identity
safety failures; the required response is hold/abstain and human review, never an automatic
identity attachment.

### Evidence boundary

The existing DogFaceNet and Sibetan evidence is respectively single-source provisional and
multi-capture-source. Neither is an approved multi-photographer field evaluation. Therefore
this repository records the runner and calibration machinery without inventing a field
metric or promoting a new threshold. Part 22 remains the point for the approved field replay.

### Reproduction

```powershell
backend\.venv\Scripts\python.exe backend\scripts\benchmark_registry_matching.py `
  <manifest.jsonl> --root <dataset-root> --sweep --out <benchmark.json>
backend\.venv\Scripts\python.exe backend\scripts\calibrate_identification_thresholds.py `
  <benchmark.json> --out <calibration.json> --markdown <calibration.md>
```


# Supporting contract: docs/part15_operations.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 15 operations baseline

Part 15 now exposes a lightweight local baseline without pretending that one developer
machine is a production capacity test.

- `GET /metrics` reports request count, error count, sample count, and p95 latency.
- `scripts/benchmark.ps1` performs repeated health requests and prints min/max/p95.
- Read-only GET requests retry once on a transient gateway failure. New sighting photos
  are stored in a browser-local IndexedDB queue while offline and retry when connectivity
  returns; the UI clearly labels them queued rather than saved. If browser storage is
  unavailable, the user is told to keep the photo and retry manually.
- Registry and sighting photos are downscaled in the browser to a 2048 px long edge when
  worthwhile, while the original file remains available in the file picker if optimisation
  is unsupported.
- `/health` continues to return HTTP 200 when optional services are unavailable; callers
  must inspect each dependency's `ok` field.
- The backend keeps model work behind the existing model manager, which releases models
  during shutdown rather than silently accumulating GPU allocations.
- SQLite backups use the SQLite backup API rather than copying a live database file:

```powershell
./scripts/backup.ps1
./scripts/restore.ps1 -Snapshot backups\ivp-YYYYMMDD-HHMMSS.db -ConfirmRestore
```

The restore command requires an explicit confirmation switch. The deployment rehearsal
also runs a clean Alembic upgrade, the integration-contract smoke check, and a health
probe before the frontend build is considered ready.

For a consistent registry recovery snapshot containing both database records and durable
reference media, use `backend/scripts/registry_snapshot.py`:

```powershell
python backend/scripts/registry_snapshot.py inspect --database backend/ivp.db --media-root data/registry-media
python backend/scripts/registry_snapshot.py backup --database backend/ivp.db --media-root data/registry-media --output backups/registry-snapshot
python backend/scripts/registry_snapshot.py restore --snapshot backups/registry-snapshot --database backend/ivp.db --media-root data/registry-media --confirm-restore
```

The inspect command reports missing media, unreferenced orphan files, and checksum
mismatches. Backup refuses to produce a snapshot with missing or corrupted referenced
media. Restore validates the manifest before replacing either target.

### Performance budget

These are demo acceptance budgets, not fabricated production capacity claims:

| Operation | Warm target | Honest fallback |
|---|---:|---|
| health/integration endpoint | p95 <= 500 ms | show service-unavailable guidance |
| registry profile/care summary | p95 <= 1 s | keep the passport shell and retry |
| photo matching | p95 <= 15 s | show model-unavailable/try-again state |
| chatbot turn | p95 <= 8 s | use deterministic triage fallback |

Photo matching and chatbot measurements depend on the local GPU and Ollama availability;
the benchmark script reports only what it actually measures and does not invent those
figures.

Run the baseline with the backend running:

```powershell
./scripts/benchmark.ps1 -Requests 20
Invoke-RestMethod http://127.0.0.1:8000/metrics
```


# Supporting contract: HARDWARE_BASELINE.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## HARDWARE BASELINE

> Generated by `backend/scripts/vram_benchmark.py`. Regenerate after a driver or
> PyTorch upgrade. These are **measured** figures - PROJECT_ROADMAP.md section 3.1
> plans against estimates, and this file is what supersedes them.

**Measured:** 2026-11-08 17:13

### System

| Item | Value |
|---|---|
| OS | Windows 11 (10.0.26200) |
| CPU | AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD |
| Python | 3.12.10 |
| PyTorch | 2.14.1+cu126 |

### GPU

| Item | Value |
|---|---|
| Device | NVIDIA GeForce RTX 3050 Laptop GPU |
| Driver | 592.82 |
| CUDA (torch) | 12.6 |
| Compute capability | 8.6 |
| Total VRAM | 4096 MB |
| Device VRAM in use at idle | 69 MB |
| **Usable before spilling** | **3909 MB** |
| Peak device-side during probe | 3909 MB |
| torch *claimed* to hold | 10880 MB |
| Oversubscription detected | YES |
| Residual after release | 0.0 MB |

### WARNING: this GPU oversubscribes silently

torch reported holding **10880 MB** on a card with
**4096 MB**. That is not a measurement error - it is the Windows WDDM
driver model letting CUDA spill past dedicated VRAM into shared system memory
over PCIe.

**The consequence for this project is significant.** An oversized model will
*not* raise `OutOfMemoryError`. It will load, run, and be an order of magnitude
slower, and the only symptom will be that inference feels sluggish. Anyone
debugging that without knowing about spilling will look in the wrong place.

Practical rules that follow:

* **Never size models by 'it didn't crash'.** Check `nvidia-smi` device usage,
  which `app.pipeline.model_manager.device_summary()` surfaces on `/health`.
* Treat a sudden latency regression as a suspected spill before anything else.
* The Part 11 soak test must assert on device-side VRAM, not torch's counters.

### What this means for the architecture

Usable dedicated VRAM is roughly **3909 MB**.

Planning figures from PROJECT_ROADMAP.md section 3.1:

| Consumer | Estimated need | Fits alone? |
|---|---|---|
| 7B LLM @ Q4_K_M + context | 5200-5600 MB | TIGHT / no |
| CV stack, all models resident | 2500-3500 MB | yes |
| Both at once | 7700-9100 MB | no |

A 7B quantised model at the high estimate **exceeds** what fits without spilling.
Expect to need fallback F1 (a 3B model) or F2 (LLM on CPU) from roadmap section
3.1. Verify with a real `ollama run` and watch `nvidia-smi`, not the absence of
an error - see the oversubscription warning above.

Either way the conclusion is unchanged: **the CV models and the LLM must never be
resident at the same time.** That is what `ModelManager.gpu_lease()` enforces.

Release check: after freeing every block, 0.0 MB remained allocated.
The `vram_release_threshold_mb` setting (default 512) should stay above this.


# Supporting contract: docs/part16_known_limitations.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 16 known limitations and remediation list

### Known limitations

- No approved labelled street-dog health-image dataset is present, so Part 9 has no trained
  performance claim and the default health predictor abstains.
- Identity quality depends on reference-photo coverage, pose, lighting, occlusion, and the
  local model hardware. A unit-test score is not a field accuracy estimate.
- Vet lookup depends on external map services and can be unavailable or incomplete.
- The local prototype's governance role matrix is implemented in the service layer; a
  production deployment must connect it to a trusted contributor identity provider.
- The live cross-process HTTP probe is blocked by this Windows execution environment, so
  runtime photo-match/chat latency is not claimed here.

### Remediation list

1. Collect an approved, consented, subject-grouped health dataset and train/calibrate a
   measured checkpoint.
2. Run the multi-photographer pilot from `part16_evaluation_protocol.md`.
3. Obtain veterinary/rescue wording review and complete every unchecked sign-off item.
4. Repeat performance and deployment rehearsal on the target competition hardware/network.
5. Replace process-local rate limiting with shared storage before multi-instance deployment.


# Supporting contract: docs/part22_field_pilot.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 22  -  Field pilot and real-world error review

Part 22 provides the reproducible, anonymized pilot contract. It does not fabricate a
field result: the repository contains the scorer and an empty evidence boundary until a
consented, multi-photographer replay is actually performed.

### Required replay

Use at least two pseudonymous photographers and record same-dog, different-dog, non-dog,
uncertain/low-quality, visible-sign, urgency, record-round-trip, and usability cases. Keep
photos and consent records outside Git. The JSONL outcome manifest may contain only
pseudonymous IDs and outcomes; it must not contain image paths, URLs, GPS, names, phone
numbers, or email addresses.

Run:

```powershell
python backend/scripts/evaluate_part22_pilot.py evaluation/part22_pilot.jsonl
```

The scorer refuses a single-photographer manifest and refuses unresolved critical errors.
It reports identity false merges, health abstentions, urgency agreement, record correctness,
usability timing/ease, review coverage, and a sign-off boundary. Health remains observation-
only; no disease accuracy is calculated.

### Independent review and remediation

Before any competition claim, an independent reviewer must inspect every false match,
false negative, urgent case, privacy case, and record-identity change. A veterinarian or
qualified rescue reviewer must approve visible-health and emergency wording. Critical
taxonomy items (`ID-FM`, `ID-ND`, `H-OVER`, `H-UNDER`, `REC-MIX`, `PRIV-GPS`) block sign-off
until resolved and replayed. If the pilot is absent or pending review, the product must say
that field performance is unmeasured.


# Supporting contract: docs/part17_accessibility_checklist.md

The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.

## Part 17 accessibility checklist

### Implemented and verified in source

- [x] Skip-to-main link exists in the authenticated shell.
- [x] Main content has a stable target and can receive focus after navigation.
- [x] Registry journey steps use semantic navigation, ordered lists, and current-step state.
- [x] Upload controls have labels and descriptive help text.
- [x] Loading states expose `aria-busy`; results and errors use live regions.
- [x] Focus moves to a newly rendered identification result.
- [x] Keyboard focus uses a visible, high-contrast outline.
- [x] Buttons are disabled while saving/searching and when required registry code is absent.
- [x] Mobile layouts stack upload cards and keep actions reachable without horizontal scroll.
- [x] Images have meaningful alternative text or are explicitly decorative.

### Manual release checks

- [ ] Complete the capture, identify, and passport flow using keyboard only.
- [ ] Test at 200% zoom and with a screen reader on the target browser.
- [ ] Test a narrow phone viewport in portrait and landscape.
- [ ] Confirm focus remains visible in light and dark themes.
- [ ] Check contrast with the competition browser's accessibility audit.


# Complete source and documentation file manifest

First-party source and reference files covered by the inventory, with line counts. Third-party packages, generated artifacts and private/runtime files are outside this manifest. Source hashes in the companion build manifest tie the reference to this snapshot.

- `AGENTS.md` - 78 lines

- `ARCHITECTURE.md` - 253 lines

- `backend/alembic/env.py` - 77 lines

- `backend/alembic/script.py.mako` - 28 lines

- `backend/alembic/versions/1d8c4a2e6f9b_create_medications_table.py` - 61 lines

- `backend/alembic/versions/4c8f2a9e6d1b_create_document_scan_tables.py` - 66 lines

- `backend/alembic/versions/5fdd28feb7ee_add_vet_location_cache_tables.py` - 47 lines

- `backend/alembic/versions/6b2d8e4a0f3c_create_assessments_table.py` - 50 lines

- `backend/alembic/versions/7a1c9f3d5b2e_create_dogs_table.py` - 45 lines

- `backend/alembic/versions/8f4d2c6a1e9b_add_visit_id_to_extractions.py` - 38 lines

- `backend/alembic/versions/9f3e5d7b1c2a_create_visit_tables.py` - 93 lines

- `backend/alembic/versions/a1b2c3d4e5f6_add_private_assistant_checks.py` - 26 lines

- `backend/alembic/versions/a1b2c3d4e5f6_create_mood_entries_table.py` - 42 lines

- `backend/alembic/versions/a6b7c8d9e0f1_add_registry_governance.py` - 57 lines

- `backend/alembic/versions/a7b8c9d0e1f2_add_owner_accounts_and_private_dogs.py` - 153 lines

- `backend/alembic/versions/b1c2d3e4f5a6_add_registry_followers_and_naming.py` - 71 lines

- `backend/alembic/versions/b7e3d9f2a1c4_create_extractions_table.py` - 43 lines

- `backend/alembic/versions/b8c9d0e1f2a3_add_registry_descriptor_version.py` - 20 lines

- `backend/alembic/versions/c05eaefd4197_baseline_empty_schema.py` - 28 lines

- `backend/alembic/versions/c1d2e3f4a5b6_add_private_passport_records.py` - 51 lines

- `backend/alembic/versions/c7e4a1b2d3f0_add_registry_photo_embeddings.py` - 11 lines

- `backend/alembic/versions/c8d9e0f1a2b3_add_private_photo_analysis_provenance.py` - 36 lines

- `backend/alembic/versions/c9d0e1f2a3b4_merge_governance_and_descriptor_heads.py` - 17 lines

- `backend/alembic/versions/d1f4a8c2e6b0_create_shared_registry.py` - 164 lines

- `backend/alembic/versions/d2e3f4a5b6c7_add_registry_assistant_checks.py` - 47 lines

- `backend/alembic/versions/d9e0f1a2b3c4_add_pet_dog_mood_entries.py` - 45 lines

- `backend/alembic/versions/e0f1a2b3c4d5_add_private_veterinary_access_and_records.py` - 72 lines

- `backend/alembic/versions/e5a7c3d9f1b4_create_veterinarian_tables.py` - 106 lines

- `backend/alembic/versions/e7f8a9b0c1d2_add_lost_dog_cases.py` - 54 lines

- `backend/alembic/versions/e8f1b2c3d4a5_add_human_match_review.py` - 83 lines

- `backend/alembic/versions/f0a1b2c3d4e5_add_private_photo_identity_checks.py` - 34 lines

- `backend/alembic/versions/f1a2b3c4d5e6_add_registry_health_observations.py` - 110 lines

- `backend/alembic/versions/f2b6d0a4c8e1_merge_registry_and_mood_heads.py` - 16 lines

- `backend/alembic/versions/f8a9b0c1d2e3_add_found_reports_and_notifications.py` - 46 lines

- `backend/alembic.ini` - 149 lines

- `backend/app/__init__.py` - 1 lines

- `backend/app/accounts/__init__.py` - 32 lines

- `backend/app/accounts/models.py` - 156 lines

- `backend/app/accounts/schemas.py` - 132 lines

- `backend/app/accounts/storage.py` - 80 lines

- `backend/app/api/__init__.py` - 0 lines

- `backend/app/api/analysis.py` - 183 lines

- `backend/app/api/assessments.py` - 81 lines

- `backend/app/api/dogs.py` - 226 lines

- `backend/app/api/extractions.py` - 209 lines

- `backend/app/api/governance.py` - 71 lines

- `backend/app/api/health.py` - 80 lines

- `backend/app/api/integration.py` - 43 lines

- `backend/app/api/lost_found.py` - 93 lines

- `backend/app/api/medications.py` - 290 lines

- `backend/app/api/moods.py` - 98 lines

- `backend/app/api/owners.py` - 827 lines

- `backend/app/api/private_veterinarians.py` - 265 lines

- `backend/app/api/progress.py` - 23 lines

- `backend/app/api/registry.py` - 1083 lines

- `backend/app/api/scans.py` - 279 lines

- `backend/app/api/triage.py` - 476 lines

- `backend/app/api/vet.py` - 100 lines

- `backend/app/api/veterinarians.py` - 373 lines

- `backend/app/api/visits.py` - 442 lines

- `backend/app/assessments/__init__.py` - 5 lines

- `backend/app/assessments/context.py` - 310 lines

- `backend/app/assessments/models.py` - 93 lines

- `backend/app/assessments/schemas.py` - 34 lines

- `backend/app/config.py` - 215 lines

- `backend/app/cv/__init__.py` - 6 lines

- `backend/app/cv/breed_classifier.py` - 140 lines

- `backend/app/cv/breed_decision.py` - 159 lines

- `backend/app/cv/coat.py` - 193 lines

- `backend/app/cv/coco.py` - 65 lines

- `backend/app/cv/colour.py` - 277 lines

- `backend/app/cv/contour_features.py` - 228 lines

- `backend/app/cv/crops.py` - 89 lines

- `backend/app/cv/depth.py` - 180 lines

- `backend/app/cv/detector.py` - 126 lines

- `backend/app/cv/energy.py` - 24 lines

- `backend/app/cv/feature_vector.py` - 151 lines

- `backend/app/cv/geometry.py` - 92 lines

- `backend/app/cv/health_screening.py` - 49 lines

- `backend/app/cv/masks.py` - 215 lines

- `backend/app/cv/morphometrics.py` - 365 lines

- `backend/app/cv/pattern.py` - 268 lines

- `backend/app/cv/pose.py` - 220 lines

- `backend/app/cv/segmenter.py` - 98 lines

- `backend/app/cv/subject.py` - 98 lines

- `backend/app/cv/view_posture.py` - 211 lines

- `backend/app/db/__init__.py` - 0 lines

- `backend/app/db/base.py` - 31 lines

- `backend/app/db/session.py` - 21 lines

- `backend/app/dogs/__init__.py` - 5 lines

- `backend/app/dogs/models.py` - 49 lines

- `backend/app/dogs/schemas.py` - 56 lines

- `backend/app/dogs/security.py` - 126 lines

- `backend/app/extractions/__init__.py` - 5 lines

- `backend/app/extractions/extractor.py` - 371 lines

- `backend/app/extractions/models.py` - 48 lines

- `backend/app/extractions/save.py` - 292 lines

- `backend/app/extractions/schemas.py` - 100 lines

- `backend/app/imaging/__init__.py` - 0 lines

- `backend/app/imaging/metrics.py` - 236 lines

- `backend/app/imaging/normalize.py` - 141 lines

- `backend/app/imaging/thresholds.py` - 337 lines

- `backend/app/imaging/validation.py` - 191 lines

- `backend/app/llm/__init__.py` - 0 lines

- `backend/app/llm/client.py` - 151 lines

- `backend/app/llm/guard.py` - 143 lines

- `backend/app/logging_config.py` - 43 lines

- `backend/app/main.py` - 216 lines

- `backend/app/medications/__init__.py` - 5 lines

- `backend/app/medications/models.py` - 80 lines

- `backend/app/medications/schemas.py` - 121 lines

- `backend/app/moods/__init__.py` - 6 lines

- `backend/app/moods/models.py` - 68 lines

- `backend/app/moods/schemas.py` - 73 lines

- `backend/app/observability.py` - 35 lines

- `backend/app/pipeline/__init__.py` - 0 lines

- `backend/app/pipeline/base.py` - 101 lines

- `backend/app/pipeline/context.py` - 71 lines

- `backend/app/pipeline/model_manager.py` - 233 lines

- `backend/app/pipeline/progress.py` - 79 lines

- `backend/app/pipeline/runner.py` - 92 lines

- `backend/app/pipeline/stages/__init__.py` - 0 lines

- `backend/app/pipeline/stages/appearance.py` - 104 lines

- `backend/app/pipeline/stages/breed.py` - 105 lines

- `backend/app/pipeline/stages/depth.py` - 95 lines

- `backend/app/pipeline/stages/detection.py` - 227 lines

- `backend/app/pipeline/stages/health_screening.py` - 82 lines

- `backend/app/pipeline/stages/pose.py` - 163 lines

- `backend/app/pipeline/stages/quality.py` - 102 lines

- `backend/app/pipeline/stages/segmentation.py` - 160 lines

- `backend/app/pipeline/stages/subject_quality.py` - 129 lines

- `backend/app/registry/__init__.py` - 53 lines

- `backend/app/registry/escalation.py` - 171 lines

- `backend/app/registry/governance.py` - 248 lines

- `backend/app/registry/matching.py` - 239 lines

- `backend/app/registry/models.py` - 374 lines

- `backend/app/registry/repository.py` - 455 lines

- `backend/app/registry/schemas.py` - 221 lines

- `backend/app/registry/storage.py` - 145 lines

- `backend/app/scans/__init__.py` - 10 lines

- `backend/app/scans/models.py` - 70 lines

- `backend/app/scans/ocr.py` - 115 lines

- `backend/app/scans/schemas.py` - 47 lines

- `backend/app/scans/storage.py` - 38 lines

- `backend/app/schemas/__init__.py` - 0 lines

- `backend/app/schemas/evidence.py` - 516 lines

- `backend/app/schemas/triage.py` - 216 lines

- `backend/app/schemas/verification.py` - 46 lines

- `backend/app/schemas/vet.py` - 48 lines

- `backend/app/services/__init__.py` - 0 lines

- `backend/app/services/analysis_service.py` - 274 lines

- `backend/app/services/triage_service.py` - 200 lines

- `backend/app/storage/__init__.py` - 0 lines

- `backend/app/storage/session_store.py` - 187 lines

- `backend/app/triage/__init__.py` - 0 lines

- `backend/app/triage/assessment.py` - 434 lines

- `backend/app/triage/breed_context.py` - 32 lines

- `backend/app/triage/conditions.py` - 1311 lines

- `backend/app/triage/embeddings.py` - 114 lines

- `backend/app/triage/mock_verification.py` - 63 lines

- `backend/app/triage/ontology.py` - 440 lines

- `backend/app/triage/output_filter.py` - 103 lines

- `backend/app/triage/question_selector.py` - 243 lines

- `backend/app/triage/red_flags.py` - 125 lines

- `backend/app/triage/state_machine.py` - 297 lines

- `backend/app/triage/text_extraction.py` - 130 lines

- `backend/app/vet/__init__.py` - 0 lines

- `backend/app/vet/cache.py` - 77 lines

- `backend/app/vet/geo.py` - 32 lines

- `backend/app/vet/models.py` - 47 lines

- `backend/app/vet/opening_hours.py` - 151 lines

- `backend/app/vet/osm_provider.py` - 260 lines

- `backend/app/vet/provider.py` - 42 lines

- `backend/app/vet/ranking.py` - 28 lines

- `backend/app/vet/rate_limiter.py` - 35 lines

- `backend/app/veterinarians/__init__.py` - 5 lines

- `backend/app/veterinarians/matching.py` - 74 lines

- `backend/app/veterinarians/models.py` - 146 lines

- `backend/app/veterinarians/private_schemas.py` - 53 lines

- `backend/app/veterinarians/schemas.py` - 188 lines

- `backend/app/visits/__init__.py` - 5 lines

- `backend/app/visits/models.py` - 106 lines

- `backend/app/visits/schemas.py` - 119 lines

- `backend/app/visits/storage.py` - 39 lines

- `backend/pyproject.toml` - 111 lines

- `backend/scripts/_diag_ocr.py` - 42 lines

- `backend/scripts/_hf_weights.py` - 44 lines

- `backend/scripts/_repro_confirm.py` - 53 lines

- `backend/scripts/annotate_health_dataset.py` - 82 lines

- `backend/scripts/annotate_part4.py` - 313 lines

- `backend/scripts/benchmark_registry_matching.py` - 223 lines

- `backend/scripts/calibrate_breed_classifier.py` - 129 lines

- `backend/scripts/calibrate_identification_thresholds.py` - 116 lines

- `backend/scripts/calibrate_thresholds.py` - 288 lines

- `backend/scripts/database_snapshot.py` - 52 lines

- `backend/scripts/depth_experiment.py` - 209 lines

- `backend/scripts/evaluate_breed_classifier.py` - 374 lines

- `backend/scripts/evaluate_detection.py` - 365 lines

- `backend/scripts/evaluate_health_screening.py` - 75 lines

- `backend/scripts/evaluate_part16.py` - 123 lines

- `backend/scripts/evaluate_part22_pilot.py` - 85 lines

- `backend/scripts/evaluate_part4.py` - 214 lines

- `backend/scripts/export_schema.py` - 62 lines

- `backend/scripts/extract_part4_features.py` - 201 lines

- `backend/scripts/fetch_breed_dataset.py` - 407 lines

- `backend/scripts/fetch_detection_fixtures.py` - 258 lines

- `backend/scripts/generate_fixtures.py` - 461 lines

- `backend/scripts/generate_model_card.py` - 250 lines

- `backend/scripts/health_dataset.py` - 213 lines

- `backend/scripts/llm_extract_test.py` - 113 lines

- `backend/scripts/migrate_legacy_registry.py` - 65 lines

- `backend/scripts/ocr_test.py` - 79 lines

- `backend/scripts/pose_bakeoff.py` - 141 lines

- `backend/scripts/prepare_dogfacenet_manifest.py` - 67 lines

- `backend/scripts/prepare_mendeley_queue.py` - 68 lines

- `backend/scripts/prepare_sibetan_manifest.py` - 67 lines

- `backend/scripts/preprocess_breed_dataset.py` - 127 lines

- `backend/scripts/registry_snapshot.py` - 134 lines

- `backend/scripts/repair_registry_media.py` - 74 lines

- `backend/scripts/train_breed_baseline.py` - 311 lines

- `backend/scripts/train_breed_finetune.py` - 364 lines

- `backend/scripts/train_breed_fusion.py` - 331 lines

- `backend/scripts/tune_ood_rejection.py` - 161 lines

- `backend/scripts/vram_benchmark.py` - 232 lines

- `backend/tests/__init__.py` - 0 lines

- `backend/tests/conftest.py` - 220 lines

- `backend/tests/test_analysis_api.py` - 431 lines

- `backend/tests/test_api.py` - 64 lines

- `backend/tests/test_assessments.py` - 315 lines

- `backend/tests/test_benchmark_registry_matching.py` - 123 lines

- `backend/tests/test_breed_classifier.py` - 57 lines

- `backend/tests/test_detection.py` - 283 lines

- `backend/tests/test_detection_integration.py` - 98 lines

- `backend/tests/test_dogs.py` - 204 lines

- `backend/tests/test_evidence_schema.py` - 164 lines

- `backend/tests/test_extraction_save.py` - 322 lines

- `backend/tests/test_extractions.py` - 374 lines

- `backend/tests/test_health_screening_evaluation.py` - 32 lines

- `backend/tests/test_health_screening_rules.py` - 19 lines

- `backend/tests/test_health_screening_stage.py` - 96 lines

- `backend/tests/test_integration_contract.py` - 12 lines

- `backend/tests/test_llm_guard.py` - 177 lines

- `backend/tests/test_medical_context.py` - 364 lines

- `backend/tests/test_medications.py` - 251 lines

- `backend/tests/test_moods.py` - 151 lines

- `backend/tests/test_normalize.py` - 180 lines

- `backend/tests/test_owner_private_dog_foundation.py` - 112 lines

- `backend/tests/test_part12_escalation.py` - 70 lines

- `backend/tests/test_part13_governance.py` - 88 lines

- `backend/tests/test_part15_metrics.py` - 28 lines

- `backend/tests/test_part16_evaluation.py` - 45 lines

- `backend/tests/test_part22_pilot.py` - 52 lines

- `backend/tests/test_part4_features.py` - 379 lines

- `backend/tests/test_part4_invariants.py` - 217 lines

- `backend/tests/test_part5_dataset.py` - 147 lines

- `backend/tests/test_part6_breed_decision.py` - 154 lines

- `backend/tests/test_part6_private_veterinary.py` - 188 lines

- `backend/tests/test_part7_assistant_context.py` - 103 lines

- `backend/tests/test_part8_health_dataset.py` - 131 lines

- `backend/tests/test_pet_dog_accounts.py` - 133 lines

- `backend/tests/test_pipeline.py` - 200 lines

- `backend/tests/test_private_pet_timeline.py` - 74 lines

- `backend/tests/test_private_photo_identity.py` - 72 lines

- `backend/tests/test_private_photo_provenance.py` - 66 lines

- `backend/tests/test_quality.py` - 297 lines

- `backend/tests/test_registry_assistant_checks.py` - 47 lines

- `backend/tests/test_registry_health_observations.py` - 243 lines

- `backend/tests/test_registry_match_candidate_visibility.py` - 48 lines

- `backend/tests/test_registry_matching.py` - 77 lines

- `backend/tests/test_registry_media.py` - 85 lines

- `backend/tests/test_registry_models.py` - 305 lines

- `backend/tests/test_registry_snapshot.py` - 51 lines

- `backend/tests/test_scans.py` - 260 lines

- `backend/tests/test_segmentation.py` - 301 lines

- `backend/tests/test_session_store.py` - 97 lines

- `backend/tests/test_triage_api.py` - 351 lines

- `backend/tests/test_triage_assessment.py` - 279 lines

- `backend/tests/test_triage_breed_context.py` - 40 lines

- `backend/tests/test_triage_conditions.py` - 165 lines

- `backend/tests/test_triage_embeddings.py` - 124 lines

- `backend/tests/test_triage_ollama_live.py` - 112 lines

- `backend/tests/test_triage_ontology.py` - 96 lines

- `backend/tests/test_triage_output_filter.py` - 66 lines

- `backend/tests/test_triage_question_selector.py` - 133 lines

- `backend/tests/test_triage_safety.py` - 70 lines

- `backend/tests/test_triage_state_machine.py` - 194 lines

- `backend/tests/test_triage_text_extraction.py` - 115 lines

- `backend/tests/test_validation.py` - 125 lines

- `backend/tests/test_vet_api.py` - 120 lines

- `backend/tests/test_vet_cache.py` - 67 lines

- `backend/tests/test_vet_geo.py` - 20 lines

- `backend/tests/test_vet_live.py` - 59 lines

- `backend/tests/test_vet_opening_hours.py` - 104 lines

- `backend/tests/test_vet_osm_provider.py` - 368 lines

- `backend/tests/test_vet_ranking.py` - 55 lines

- `backend/tests/test_vet_rate_limiter.py` - 34 lines

- `backend/tests/test_veterinarians.py` - 377 lines

- `backend/tests/test_visits.py` - 241 lines

- `DATASET_CARD.md` - 64 lines

- `docs/ANIMATION_DESIGN.md` - 36 lines

- `docs/ARCHITECTURE.md` - 476 lines

- `docs/COLD_START_PLAN.md` - 215 lines

- `docs/HACKATHON_RELEASE_SCOPE.md` - 26 lines

- `docs/IDENTITY_MIGRATION_CONTRACT.md` - 188 lines

- `docs/part13_governance.md` - 24 lines

- `docs/part14_end_to_end.md` - 32 lines

- `docs/part15_operations.md` - 64 lines

- `docs/part16_error_taxonomy.md` - 17 lines

- `docs/part16_evaluation_protocol.md` - 48 lines

- `docs/part16_known_limitations.md` - 22 lines

- `docs/part16_safety_signoff.md` - 23 lines

- `docs/part17_accessibility_checklist.md` - 22 lines

- `docs/part17_demo_script.md` - 41 lines

- `docs/part17_judge_faq.md` - 38 lines

- `docs/part17_safety_one_pager.md` - 29 lines

- `docs/part17_visual_capture_plan.md` - 15 lines

- `docs/part18_final_demo_script.md` - 28 lines

- `docs/part18_release_checklist.md` - 71 lines

- `docs/part18_submission_description.md` - 19 lines

- `docs/part18_technical_appendix.md` - 36 lines

- `docs/part19_identification_calibration.md` - 45 lines

- `docs/part22_field_pilot.md` - 33 lines

- `docs/part23_competition_package.md` - 31 lines

- `docs/part24_final_release_report.md` - 54 lines

- `docs/part3_detection.md` - 135 lines

- `docs/part3_measurements.md` - 55 lines

- `docs/part4_accuracy.json` - 41 lines

- `docs/part4_depth_gate.md` - 82 lines

- `docs/part4_external_resources.md` - 51 lines

- `docs/part4_features.md` - 228 lines

- `docs/part4_provisional_benchmark.md` - 39 lines

- `docs/part5_eval_report.json` - 64 lines

- `docs/part6_baseline_dinov2_eval_report.json` - 64 lines

- `docs/part6_convnext_320px_eval_report.json` - 64 lines

- `docs/part6_effnetv2s_eval_report.json` - 64 lines

- `docs/part6_final_test_report.json` - 64 lines

- `docs/part6_final_val_report.json` - 64 lines

- `docs/part6_fusion_experiment.json` - 11 lines

- `docs/PART7_HEALTH_EVIDENCE_CONTRACT.md` - 63 lines

- `docs/PART8_DATASET_CARD.md` - 66 lines

- `docs/PART8_EXTERNAL_DATA_REVIEW.md` - 50 lines

- `docs/PART8_MENDELEY_REANNOTATION.md` - 37 lines

- `docs/PART9_CALIBRATION_REPORT.md` - 16 lines

- `docs/PART9_HEALTH_SCREENING_MODEL_CARD.md` - 19 lines

- `docs/PARTS_8_10_HANDOFF.md` - 16 lines

- `docs/pose_bakeoff.md` - 150 lines

- `docs/quality_calibration.md` - 105 lines

- `docs/SHARED_DATASETS.md` - 41 lines

- `evaluation/part17_demo_profiles.json` - 17 lines

- `evaluation/part19_manifest.schema.json` - 23 lines

- `evaluation/part22_pilot_manifest.schema.json` - 32 lines

- `frontend/package-lock.json` - 1502 lines

- `frontend/package.json` - 29 lines

- `frontend/src/App.tsx` - 81 lines

- `frontend/src/components/AuthProvider.tsx` - 108 lines

- `frontend/src/components/CareEscalationPanel.tsx` - 85 lines

- `frontend/src/components/ClickPaw.tsx` - 70 lines

- `frontend/src/components/ClinicList.tsx` - 78 lines

- `frontend/src/components/LoadingStatus.tsx` - 41 lines

- `frontend/src/components/MainNav.tsx` - 93 lines

- `frontend/src/components/OfflineBanner.tsx` - 25 lines

- `frontend/src/components/PhotoCapture.tsx` - 31 lines

- `frontend/src/components/RegistryJourney.tsx` - 38 lines

- `frontend/src/components/StarBorder.tsx` - 66 lines

- `frontend/src/components/Strands.tsx` - 142 lines

- `frontend/src/components/ThemeToggle.tsx` - 48 lines

- `frontend/src/components/UrgencyBadge.tsx` - 76 lines

- `frontend/src/components/VetLinkSection.tsx` - 175 lines

- `frontend/src/components/VisitForm.tsx` - 142 lines

- `frontend/src/hooks/useAuth.ts` - 31 lines

- `frontend/src/hooks/useSectionReveals.ts` - 48 lines

- `frontend/src/hooks/useTheme.ts` - 52 lines

- `frontend/src/hooks/useTriage.ts` - 118 lines

- `frontend/src/hooks/useVetLocator.ts` - 107 lines

- `frontend/src/lib/api.ts` - 438 lines

- `frontend/src/lib/assessmentsApi.ts` - 45 lines

- `frontend/src/lib/dogsApi.ts` - 76 lines

- `frontend/src/lib/downscale.ts` - 77 lines

- `frontend/src/lib/extractionsApi.ts` - 95 lines

- `frontend/src/lib/moodsApi.ts` - 57 lines

- `frontend/src/lib/offlineQueue.ts` - 59 lines

- `frontend/src/lib/ownersApi.ts` - 116 lines

- `frontend/src/lib/privateVeterinariansApi.ts` - 17 lines

- `frontend/src/lib/triageApi.ts` - 164 lines

- `frontend/src/lib/vetApi.ts` - 52 lines

- `frontend/src/lib/veterinariansApi.ts` - 214 lines

- `frontend/src/lib/visitsApi.ts` - 134 lines

- `frontend/src/main.tsx` - 15 lines

- `frontend/src/pages/FoundReportPage.tsx` - 33 lines

- `frontend/src/pages/LoginPage.tsx` - 92 lines

- `frontend/src/pages/MyDogsPage.tsx` - 77 lines

- `frontend/src/pages/OwnerLoginPage.tsx` - 55 lines

- `frontend/src/pages/PrivateDogPage.tsx` - 309 lines

- `frontend/src/pages/PrivateDogTimelinePage.tsx` - 85 lines

- `frontend/src/pages/PrivateVeterinarianPage.tsx` - 75 lines

- `frontend/src/pages/RegistryFollowPage.tsx` - 81 lines

- `frontend/src/pages/RegistryMatchPage.tsx` - 117 lines

- `frontend/src/pages/RegistryPage.tsx` - 82 lines

- `frontend/src/pages/RegistryProfilePage.tsx` - 229 lines

- `frontend/src/pages/SightingCapturePage.tsx` - 181 lines

- `frontend/src/pages/SignInPage.tsx` - 27 lines

- `frontend/src/pages/TriagePage.tsx` - 655 lines

- `frontend/src/styles/app.css` - 1613 lines

- `frontend/src/styles/clay.css` - 414 lines

- `frontend/src/styles/motion.css` - 91 lines

- `frontend/src/styles/redesign.css` - 664 lines

- `frontend/src/styles/theme.css` - 292 lines

- `frontend/src/types/evidence.ts` - 356 lines

- `frontend/vite.config.ts` - 18 lines

- `HARDWARE_BASELINE.md` - 75 lines

- `KNOWN_LIMITATIONS.md` - 83 lines

- `launcher/FureverLauncher.csproj` - 11 lines

- `launcher/Program.cs` - 183 lines

- `MODEL_CARD.md` - 165 lines

- `PRODUCT_CONTRACT.md` - 108 lines

- `PROJECT_PLAN.md` - 245 lines

- `PROJECT_STATE.md` - 1190 lines

- `README.md` - 221 lines

- `scripts/backup.ps1` - 9 lines

- `scripts/benchmark.ps1` - 22 lines

- `scripts/build-launcher.ps1` - 13 lines

- `scripts/check.ps1` - 98 lines

- `scripts/dev.ps1` - 82 lines

- `scripts/rehearse.ps1` - 29 lines

- `scripts/restore.ps1` - 11 lines

- `scripts/seed_demo.ps1` - 14 lines

- `scripts/setup.ps1` - 69 lines

- `scripts/setup_certs.ps1` - 62 lines

- `SETUP.md` - 109 lines

- `shared/evidence_packet.schema.json` - 1173 lines

- `TEST_REPORT.md` - 142 lines

- `UI_SPEC.md` - 340 lines
