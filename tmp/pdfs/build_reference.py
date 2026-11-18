from __future__ import annotations

import ast
import hashlib
import html
import json
import re
import subprocess
import textwrap
import unicodedata
from collections import Counter
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Preformatted, Table, TableStyle,
    KeepTogether, Flowable,
)
from reportlab.platypus.tableofcontents import TableOfContents
from pypdf import PdfReader

ROOT = Path(r'E:\Furever')
OUT = ROOT / 'output' / 'pdf'
TMP = ROOT / 'tmp' / 'pdfs'
OUT.mkdir(parents=True, exist_ok=True)
MD = OUT / 'Furever_Complete_Project_Reference.md'
PDF = OUT / 'Furever_Complete_Project_Reference.pdf'

def read(p):
    return (ROOT / p).read_text(encoding='utf-8-sig', errors='replace')

def expr(node):
    return ast.unparse(node) if node is not None else ''

def tree(p):
    return ast.parse(read(p))

def rel(p):
    return p.relative_to(ROOT).as_posix()

def clean(s):
    return s.replace('\u2014', ' - ').replace('\u2013', '-').replace('\u2011', '-').replace('\u00a0', ' ').replace('\u2192', ' -> ').replace('\u2265', '>=').replace('\u2264', '<=').replace('\u2713', 'yes').replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')

parts = []
def section(title, content):
    parts.append('# ' + title + '\n\n' + clean(content.strip()) + '\n')

section('Reading this project reference', '''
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
''')

section('Product purpose, actors and domain boundaries', '''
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
''')

section('System architecture and complete request journeys', '''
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
''')

section('Working-tree findings that change how the project should be understood', '''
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
''')

section('Repository structure and where to change each concern', '''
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
''')

section('Visual design, interaction language and responsive rules', '''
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
''')

section('Setup, launch, operation and recovery guide', '''
The supported documented workstation is Windows 11, Python 3.12, Node and npm, an NVIDIA CUDA
environment for the developed CV path, and optional Ollama. .NET 8 SDK is needed to publish
the launcher from source. Check frontend/package-lock.json package engines for the installed
Vite version: the old blanket Node 20+ prose does not express every minimum minor version.

Start from a clean source checkout or extract the source ZIP into a writable folder. Open
PowerShell at the project root. Run .\\scripts\\setup.ps1. It generates a certificate bundle,
locates per-user Python312, creates backend/.venv, upgrades pip, configures the CA certificate,
installs torch/torchvision from the CUDA index if absent, installs backend development
dependencies, applies Alembic migrations, installs frontend packages and runs a GPU baseline.
This can download substantial files and requires network access. A failure must be checked;
PowerShell ErrorActionPreference is not by itself a reliable native-program exit-code gate.

To start developer services run .\\scripts\\dev.ps1. It checks the environment, applies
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

For the tray launcher, run .\\scripts\\build-launcher.ps1 after installing .NET SDK. Keep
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
''')

def add_audits():
    for title, name in [('Every page, component and frontend workflow','frontend-audit.md'),
                        ('Computer vision, AI reasoning and data pipeline','ai-audit.md'),
                        ('Backend domains, permissions, storage and operations','backend-audit.md')]:
        p = TMP / name
        if not p.exists():
            raise RuntimeError('Audit not yet ready: ' + str(p))
        text = p.read_text(encoding='utf-8-sig')
        text = re.sub(r'^# ', '## ', text, flags=re.M)
        section(title, text)

def inventories():
    s = ['All routes below are read from the active App.tsx declaration, including redirects.']
    for line in read('frontend/src/App.tsx').splitlines():
        if '<Route path=' in line:
            s.append('- `' + line.strip().replace('<Route ', '').replace(' />', '') + '`')
    section('Exact frontend route map', '\n'.join(s))

    s = ['Inventory includes retained backend APIs even when the current navigation no longer exposes their old screens. Prefixes are read from each router. Dependencies and request annotations show the implemented contract; they do not replace a live authorization test.', '## Application root and generated documentation\n\n- GET / - application name/version and documentation/health paths, defined in backend/app/main.py.\n- GET /openapi.json - FastAPI generated OpenAPI service contract.\n- GET /docs - generated interactive Swagger documentation.\n- GET /redoc - generated ReDoc API documentation.\n- GET /docs/oauth2-redirect - framework helper for the interactive documentation.\n\nThese generated documentation surfaces describe API calls; they are not custom React screens.']
    for p in sorted((ROOT/'backend/app/api').glob('*.py')):
        t = tree(rel(p)); prefix = ''
        for n in ast.walk(t):
            if isinstance(n, ast.Call) and expr(n.func) == 'APIRouter':
                prefix = next((ast.literal_eval(k.value) for k in n.keywords if k.arg=='prefix'), '')
        rows=[]
        for n in t.body:
            if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): continue
            for d in n.decorator_list:
                if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr in ('get','post','patch','put','delete','head','options'):
                    path = ast.literal_eval(d.args[0]) if d.args else ''
                    rows.append(f'### {d.func.attr.upper()} {prefix}{path}\n\nSource: `{rel(p)}:{n.lineno}`; handler `{n.name}`.\n\nContract: `{expr(n.args)}`.\n\n' + (ast.get_docstring(n) or 'Behavior is implemented in the handler; see the domain workflow chapter and the named source.'))
        if rows: s.append('## '+p.stem+' router\n\n'+'\n\n'.join(rows))
    section('Complete API endpoint and request inventory', '\n\n'.join(s))

    s=['Every annotated class field in ORM models and schema modules is listed. ORM declarations include defaults, keys and relationships. Pydantic fields show validation arguments. API-specific inline checks are discussed in the domain audit.']
    paths = [p for p in (ROOT/'backend/app').rglob('*.py') if p.name in ('models.py','schemas.py') or p.parent.name=='schemas']
    for p in sorted(paths):
        t=tree(rel(p)); blocks=[]
        for c in t.body:
            if not isinstance(c,ast.ClassDef): continue
            fields=[]
            for n in c.body:
                if isinstance(n, ast.AnnAssign):
                    val=expr(n.value)
                    fields.append(f'- `{expr(n.target)}`: `{expr(n.annotation)}`' + (f'; declaration `{val}`' if val else ''))
                elif isinstance(n,ast.Assign) and any(expr(x) in ('__tablename__','__table_args__') for x in n.targets):
                    fields.append('- Mapping: `' + expr(n) + '`')
            if fields:
                blocks.append('### '+c.name+'\n\n'+(ast.get_docstring(c) or '')+'\n\n'+'\n'.join(fields))
        if blocks: s.append('## '+rel(p)+'\n\n'+'\n\n'.join(blocks))
    section('Complete database and validation field dictionary','\n\n'.join(s))

    s=['Environment prefix, load rules, derived properties and exact defaults come from backend/app/config.py. The secret default is intentionally described rather than printed as a usable secret. Runtime .env files are not read.']
    t=tree('backend/app/config.py')
    for c in t.body:
        if isinstance(c,ast.ClassDef) and c.name=='Settings':
            for n in c.body:
                if isinstance(n,ast.AnnAssign):
                    name=expr(n.target)
                    value='[insecure development default; replace for deployment]' if 'secret' in name else expr(n.value)
                    s.append(f'- `{name}` (`{expr(n.annotation)}`): `{value}`')
                elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    s.append(f'- Derived member `{n.name}`: ' + (ast.get_docstring(n) or expr(n.body[-1])))
    section('Complete configuration reference','\n\n'.join(s))

    s=['Migration ancestry is extracted from the files, not inferred from filenames. Some historical filenames resemble duplicate revisions; use the revision values. Current head is determined by the graph.']
    revisions={}; parents=set()
    for p in sorted((ROOT/'backend/alembic/versions').glob('*.py')):
        t=tree(rel(p)); vals={}
        for n in t.body:
            if isinstance(n,ast.Assign):
                for target in n.targets:
                    try: vals[expr(target)]=ast.literal_eval(n.value)
                    except (ValueError,TypeError): pass
            elif isinstance(n,ast.AnnAssign):
                try: vals[expr(n.target)]=ast.literal_eval(n.value)
                except (ValueError,TypeError): pass
        revision=vals.get('revision'); parent=vals.get('down_revision')
        if revision: revisions[revision]=parent
        if isinstance(parent,str): parents.add(parent)
        elif isinstance(parent,(list,tuple)): parents.update(parent)
        s.append(f'## {p.name}\n\n{ast.get_docstring(t) or ""}\n\nRevision `{revision}`; parent `{parent}`.\n\n'+'\n'.join('- '+line.strip() for line in read(rel(p)).splitlines() if re.search(r'op\.(create|add|drop)|batch\.(create|add|drop)',line)))
    s.insert(1,'Source graph head(s): '+', '.join('`'+x+'`' for x in sorted(set(revisions)-parents))+'.')
    section('Schema migration history','\n\n'.join(s))

    s=['The complete first-party Python application module map follows. Module docstrings are source explanations; exported classes/functions locate the code. Empty package initializers are included in the file manifest instead.']
    for p in sorted((ROOT/'backend/app').rglob('*.py')):
        t=tree(rel(p))
        if not t.body: continue
        symbols=[n.name for n in t.body if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef))]
        purpose=(ast.get_docstring(t) or 'Domain implementation module; see its symbols and relevant API/schema chapter.').split('\n\n')[0]
        s.append(f'## {rel(p)}\n\n'+purpose+'\n\n' + ('Defined symbols: '+', '.join('`'+n+'`' for n in symbols)+'.' if symbols else 'Provides constants or package exports.'))
    section('Backend module-by-module implementation map','\n\n'.join(s))

    s=['Each first-party TS/TSX file is listed, including retained components that are not necessarily mounted by an active route. The page audit distinguishes these cases.']
    for p in sorted((ROOT/'frontend/src').rglob('*')):
        if p.suffix not in ('.ts','.tsx'): continue
        text=read(rel(p))
        exports=re.findall(r'export\s+(?:async\s+)?(?:function|class|interface|type|const)\s+(\w+)',text)
        comments=re.findall(r'/\*\*([\s\S]*?)\*/',text)
        note=' '.join(re.sub(r'\s*\*\s*',' ',comments[0]).split()) if comments else ''
        s.append(f'## {rel(p)}\n\n'+note+'\n\n'+'Exported contracts: '+(', '.join('`'+x+'`' for x in exports) or 'internal/entry module')+'.')
    section('Frontend file and contract map','\n\n'.join(s))

    s=['These exact CSS variables, breakpoint rules and named animations are extracted in import order. Later layers can override earlier declarations. Data-URL cursor/inline artwork bytes are omitted; their purpose is described in the visual chapter.']
    for name in ('theme','app','redesign','clay','motion'):
        text=read(f'frontend/src/styles/{name}.css'); s.append('## '+name+'.css')
        tokens=re.findall(r'(--[\w-]+)\s*:\s*([^;]+);',text)
        if tokens:
            s.append('### Token declarations\n\n'+'\n'.join('- `'+k+'`: `'+(v.strip() if 'data:image' not in v else '[inline SVG paw cursor]')+'`' for k,v in tokens))
        queries=re.findall(r'@media\s*([^\{]+)',text)
        if queries: s.append('### Responsive/accessibility conditions\n\n'+'\n'.join('- `'+q.strip()+'`' for q in dict.fromkeys(queries)))
        anim=re.findall(r'@keyframes\s+([\w-]+)',text)
        if anim: s.append('### Named animations\n\n'+', '.join('`'+a+'`' for a in anim))
    section('Visual tokens, responsive breakpoints and motion inventory','\n\n'.join(s))

    s=['Versions below are declarations, not a claim that every machine resolves identical dependencies. package-lock.json locks the frontend tree; backend uses range declarations. The exact first-party manifests are preserved here for reproducibility.']
    for p in ['backend/pyproject.toml','frontend/package.json','launcher/FureverLauncher.csproj','frontend/vite.config.ts']:
        s.append('## '+p+'\n\n```\n'+read(p)+'\n```')
    section('Dependencies, package versions and build configuration','\n\n'.join(s))

    s=['All repository operation/training/evaluation scripts are catalogued. Running a script may download data, train models or replace outputs; read its arguments before use.']
    for p in sorted(list((ROOT/'backend/scripts').glob('*.py'))+list((ROOT/'scripts').glob('*.ps1'))):
        text=read(rel(p)); desc=''
        if p.suffix=='.py':
            desc=ast.get_docstring(ast.parse(text)) or ''
            args=re.findall(r'add_argument\(([^\n]+)',text)
        else:
            m=re.search(r'\.SYNOPSIS\s+([\s\S]*?)(?:\.DESCRIPTION|\.EXAMPLE|#>)',text)
            desc=m.group(1).strip() if m else '\n'.join(text.splitlines()[:3])
            args=[]
        s.append('## '+rel(p)+'\n\n'+desc+ ('\n\nCLI options: '+ '; '.join('`'+x.strip()+'`' for x in args) if args else ''))
    section('Setup, dataset, training, evaluation and maintenance scripts','\n\n'.join(s))

    s=['This is a test coverage inventory, not a fresh test execution report. Each test module includes its source description and exact test names so untested live behavior is not hidden by a historical aggregate count. Parameterized tests can produce more cases than the count of named functions.']
    count=0
    for p in sorted((ROOT/'backend/tests').glob('test_*.py')):
        t=tree(rel(p)); tests=[n.name for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test_')]; count+=len(tests)
        s.append('## '+p.name+'\n\n'+(ast.get_docstring(t) or '')+'\n\n'+ '; '.join('`'+x+'`' for x in tests))
    s.insert(1,f'Source inventory: {count} named test functions across {len(list((ROOT/"backend/tests").glob("test_*.py")))} modules.')
    section('Complete test coverage inventory','\n\n'.join(s))

def support():
    chosen=['PROJECT_PLAN.md','docs/IDENTITY_MIGRATION_CONTRACT.md','MODEL_CARD.md','DATASET_CARD.md','TEST_REPORT.md','docs/PART7_HEALTH_EVIDENCE_CONTRACT.md','docs/PART8_DATASET_CARD.md','docs/PART9_HEALTH_SCREENING_MODEL_CARD.md','docs/SHARED_DATASETS.md','docs/part19_identification_calibration.md','docs/part15_operations.md','HARDWARE_BASELINE.md','docs/part16_known_limitations.md','docs/part22_field_pilot.md','docs/part17_accessibility_checklist.md']
    for p in chosen:
        source=read(p)
        source=re.sub(r'^(#{1,5}) ',r'#\1 ',source,flags=re.M)
        section('Supporting contract: '+p, 'The following is preserved repository documentation. It may contain historical targets or planned gates; current source findings earlier in this guide take precedence for actual behavior.\n\n'+source)

def vocabularies():
    s=['This chapter records the application\'s fixed vocabularies as software data. Condition descriptions are the repository\'s curated retrieval text, not independently medically verified guidance in this reference. Presence in the knowledge base does not mean the product diagnoses a condition. Source URLs are provenance pointers stored by the code.']
    for p, names in [('backend/app/triage/ontology.py', {'Symptom'}),('backend/app/triage/conditions.py', {'Condition'})]:
        t=tree(p); s.append('## '+p)
        for n in ast.walk(t):
            if isinstance(n,ast.Call) and expr(n.func) in names:
                vals={k.arg:k.value for k in n.keywords}
                ident=vals.get('id'); label=vals.get('label',vals.get('name'))
                def val(x):
                    try: return str(ast.literal_eval(x))
                    except (ValueError,TypeError): return expr(x)
                s.append('### '+(val(ident) if ident else expr(n.func))+' - '+(val(label) if label else ''))
                for key,v in vals.items():
                    if key not in ('id','label','name'): s.append('- '+key+': '+val(v))
    for p in ['backend/app/schemas/triage.py','backend/app/schemas/evidence.py','backend/app/registry/health.py','backend/app/moods/models.py']:
        if not (ROOT/p).exists(): continue
        t=tree(p)
        for n in t.body:
            if isinstance(n,ast.ClassDef) and any('Enum' in expr(b) for b in n.bases):
                entries=[expr(f) for f in n.body if isinstance(f,(ast.Assign,ast.AnnAssign))]
                s.append('## '+p+' / '+n.name+'\n\n'+'\n'.join('- `'+e+'`' for e in entries))
    section('Fixed symptom, condition and evidence vocabularies','\n\n'.join(s))

def manifest():
    allowed={'.py','.ts','.tsx','.css','.json','.toml','.ini','.md','.ps1','.cs','.csproj','.mako','.html','.svg','.txt','.yml','.yaml'}
    excluded={'SUBMISSIONS','output','tmp','node_modules','.venv','.cache','.git','__pycache__','dist','bin','obj','.pytest_cache','.mypy_cache','.ruff_cache','data','models','reference','uploads','private_pet_media','registry_media','documents','certs'}
    paths=[]
    for base in ['backend/app','backend/scripts','backend/tests','backend/alembic','frontend/src','scripts','launcher','docs','shared','evaluation']:
        for p in (ROOT/base).rglob('*'):
            if p.is_file() and p.suffix in allowed and not any(x in excluded for x in p.relative_to(ROOT).parts) and 'fixtures' not in p.parts:
                paths.append(p)
    paths+= [p for p in ROOT.iterdir() if p.is_file() and p.suffix=='.md']
    paths+= [ROOT/p for p in ['backend/pyproject.toml','backend/alembic.ini','frontend/package.json','frontend/package-lock.json','frontend/vite.config.ts']]
    paths=sorted(set(paths))
    s=['First-party source and reference files covered by the inventory, with line counts. Third-party packages, generated artifacts and private/runtime files are outside this manifest. Source hashes in the companion build manifest tie the reference to this snapshot.']
    records=[]
    for p in paths:
        data=p.read_bytes(); lines=len(data.splitlines()); records.append({'path':rel(p),'lines':lines,'sha256':hashlib.sha256(data).hexdigest()}); s.append(f'- `{rel(p)}` - {lines} lines')
    section('Complete source and documentation file manifest','\n\n'.join(s))
    (TMP/'reference_source_manifest.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

class ProjectFigure(Flowable):
    def __init__(self): Flowable.__init__(self); self.width=475; self.height=178
    def draw(self):
        c=self.canv
        boxes=[(0,110,145,52,'Community registry','Public sightings + follow links','#ded0f9'),(165,110,145,52,'Pet Dogs','Private multi-pet portfolios','#f6a3ca'),(330,110,145,52,'Veterinarians','Owner-granted collaboration','#c0efdc'),(165,15,145,54,'FastAPI + persistence','Structured evidence + records','#f9e7a8')]
        for x,y,w,h,title,sub,col in boxes:
            c.setFillColor(colors.HexColor(col)); c.roundRect(x,y,w,h,12,fill=1,stroke=0)
            c.setFillColor(colors.HexColor('#383139')); c.setFont('Helvetica-Bold',10); c.drawCentredString(x+w/2,y+31,title); c.setFont('Helvetica',7); c.drawCentredString(x+w/2,y+15,sub)
        c.setStrokeColor(colors.HexColor('#624c70'))
        for x in [72,237,402]: c.line(x,110,237,69)

class PaletteFigure(Flowable):
    def __init__(self): Flowable.__init__(self); self.width=490; self.height=112
    def draw(self):
        c=self.canv
        swatches=[('Ground','#f1f2fa'),('Surface','#fffdf7'),('Accent','#f6a3ca'),('Compare','#ded0f9'),('Support','#c0efdc'),('Warm','#f9e7a8'),('Cool','#c5e5fb'),('Ink','#383139')]
        for i,(name,col) in enumerate(swatches):
            x=(i%4)*123; y=64-(i//4)*53
            c.setFillColor(colors.HexColor(col)); c.roundRect(x,y,35,35,8,fill=1,stroke=0)
            c.setFillColor(colors.HexColor('#383139')); c.setFont('Helvetica-Bold',8); c.drawString(x+41,y+22,name)
            c.setFont('Helvetica',7); c.drawString(x+41,y+9,col)

class ReferenceDoc(SimpleDocTemplate):
    def afterFlowable(self,f):
        if isinstance(f,Paragraph) and f.style.name=='Chapter':
            key='chapter-'+str(self.seq.nextf('chapter'))
            self.canv.bookmarkPage(key); self.canv.addOutlineEntry(f.getPlainText(),key,0)
            self.notify('TOCEntry',(0,f.getPlainText(),self.page,key))

def inline(s):
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'\1 (\2)',clean(s))
    s=s.replace('`','').replace('**','')
    s=s.replace('\u03b1','alpha').replace('\u03b2','beta').replace('\u03c3','sigma').replace('\u00b1','+/-').replace('\u00d7','x').replace('\u2714','yes').replace('\u2717','no').replace('\u2022','-')
    s=unicodedata.normalize('NFKD',s).encode('ascii','replace').decode('ascii')
    return html.escape(s)

def footer(c,d):
    c.saveState(); w,h=d.pagesize
    c.setStrokeColor(colors.HexColor('#ded0f9')); c.line(48,42,w-48,42)
    c.setFont('Helvetica',8); c.setFillColor(colors.HexColor('#62566b'))
    c.drawString(48,28,'FUREVER / COMPLETE PROJECT REFERENCE / 18 NOV 2026')
    c.drawRightString(w-48,28,str(d.page)); c.restoreState()

def render(markdown):
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Chapter',fontName='Helvetica-Bold',fontSize=20,leading=24,textColor=colors.HexColor('#553c58'),spaceAfter=16,keepWithNext=True))
    styles.add(ParagraphStyle(name='Sub',fontName='Helvetica-Bold',fontSize=12,leading=14,textColor=colors.HexColor('#624c70'),spaceBefore=8,spaceAfter=4,keepWithNext=True))
    styles.add(ParagraphStyle(name='SmallHead',fontName='Helvetica-Bold',fontSize=10,leading=12,spaceBefore=6,spaceAfter=3,keepWithNext=True))
    styles.add(ParagraphStyle(name='Copy',fontName='Helvetica',fontSize=9.4,leading=12.4,spaceAfter=3.5,splitLongWords=True))
    styles.add(ParagraphStyle(name='BulletCopy',parent=styles['Copy'],leftIndent=12,firstLineIndent=-7,spaceAfter=2))
    styles.add(ParagraphStyle(name='CodeSmall',fontName='Courier',fontSize=7.4,leading=10,spaceBefore=4,spaceAfter=6))
    styles.add(ParagraphStyle(name='ReferenceCopy',parent=styles['Copy'],fontSize=8.8,leading=11,spaceAfter=2.5))
    styles.add(ParagraphStyle(name='ReferenceBullet',parent=styles['BulletCopy'],fontSize=8.8,leading=11,spaceAfter=1.5))
    styles.add(ParagraphStyle(name='ReferenceSub',parent=styles['Sub'],fontSize=11,leading=13,spaceBefore=6,spaceAfter=3))
    styles.add(ParagraphStyle(name='ReferenceHead',parent=styles['SmallHead'],fontSize=9.5,leading=11,spaceBefore=5,spaceAfter=2))
    story=[Spacer(1,65),Paragraph('FUREVER',ParagraphStyle(name='Cover',fontName='Helvetica-Bold',fontSize=42,leading=48,textColor=colors.HexColor('#553c58'))),Spacer(1,15),Paragraph('Complete project reference',styles['Title']),Paragraph('Product, pages, visual system, architecture, AI, data, APIs, operations and verification',styles['Sub']),Spacer(1,22),ProjectFigure(),Spacer(1,25),Paragraph('Personal reference edition | 18 November 2026',styles['Copy']),Paragraph('Source-based documentation of the current working tree. Includes known implementation gaps and historical evidence boundaries.',styles['Copy']),PageBreak(),Paragraph('Contents',styles['Title'])]
    toc=TableOfContents(); toc.levelStyles=[ParagraphStyle(name='ContentsEntry',fontName='Helvetica',fontSize=9,leading=14,leftIndent=0,firstLineIndent=0,spaceBefore=3)]; story += [toc,PageBreak()]
    lines=markdown.splitlines(); buf=[]; incode=False; code=[]; compact=False
    def sty(name):
        return styles[{'Copy':'ReferenceCopy','BulletCopy':'ReferenceBullet','Sub':'ReferenceSub','SmallHead':'ReferenceHead'}.get(name,name)] if compact else styles[name]
    def flush():
        if buf: story.append(Paragraph(inline(' '.join(buf)),sty('Copy'))); buf.clear()
    for line in lines:
        if line.startswith('```'):
            flush()
            if incode:
                wrapped=[]
                for l in code: wrapped.extend(textwrap.wrap(clean(l),width=104,replace_whitespace=False,drop_whitespace=False) or [''])
                story.append(Preformatted('\n'.join(wrapped),styles['CodeSmall'])); code=[]
            incode=not incode; continue
        if incode: code.append(line); continue
        if line.startswith('# '):
            flush()
            if line[2:]=='Exact frontend route map': compact=True
            if story and not isinstance(story[-1],PageBreak): story.append(PageBreak())
            story.append(Paragraph(inline(line[2:]),styles['Chapter']))
            if line[2:]=='Visual design, interaction language and responsive rules': story.append(PaletteFigure())
            continue
        if line.startswith('## '): flush(); story.append(Paragraph(inline(line[3:]),sty('Sub'))); continue
        if re.match(r'^#{3,6} ',line): flush(); story.append(Paragraph(inline(re.sub(r'^#+ ','',line)),sty('SmallHead'))); continue
        if not line.strip(): flush(); continue
        if re.match(r'^\s*([-*]|\d+\.) ',line):
            flush(); story.append(Paragraph(inline(line.strip()),sty('BulletCopy'))); continue
        if line.startswith('|'):
            flush()
            if not re.match(r'^\|[\s:|\-]+\|?$',line): story.append(Paragraph(inline(' | '.join(x.strip() for x in line.strip('|').split('|'))),sty('Copy')))
            continue
        if line.strip() in ('---','***'): flush(); continue
        buf.append(line.lstrip('> '))
    flush()
    doc=ReferenceDoc(str(PDF),pagesize=(595.28,841.89),leftMargin=42,rightMargin=42,topMargin=43,bottomMargin=52,title='Furever - Complete Project Reference',author='Furever project reference',allowSplitting=True)
    doc.multiBuild(story,onFirstPage=footer,onLaterPages=footer)

if __name__=='__main__':
    add_audits(); inventories(); vocabularies(); support(); manifest()
    text='\n\n'.join(parts)
    toc='\n'.join('- ['+part.splitlines()[0][2:]+'](#'+re.sub(r'\s','-',re.sub(r'[^\w\s-]','',part.splitlines()[0][2:].lower()))+')' for part in parts)
    MD.write_text('# Furever - Complete Project Reference\n\nPersonal reference edition - 18 November 2026.\n\n## Contents\n\n'+toc+'\n\n'+text,encoding='utf-8')
    render(text)
    pdf=PdfReader(PDF); page_count=len(pdf.pages)
    if page_count>200: raise RuntimeError(f'PDF exceeds limit: {page_count}')
    extracted='\n'.join(p.extract_text() or '' for p in pdf.pages)
    stats={'pages':page_count,'markdown_words':len(text.split()),'markdown_bytes':MD.stat().st_size,'pdf_bytes':PDF.stat().st_size,'chapters':len(parts),'blank_pages':[i+1 for i,p in enumerate(pdf.pages) if len((p.extract_text() or '').strip())<100]}
    (TMP/'build_stats.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print(json.dumps(stats,indent=2))
