# Furever backend, security, persistence, and operations audit

Audit date: 18 November 2026. Workspace: `E:/Furever`. Scope: current backend domain, API, database, security, storage, veterinary documents/OCR, lost/found, dependency setup, launcher, operations, and tests. `SUBMISSIONS` content is excluded.

## 1. Scope, evidence, and overall assessment

This is an audit of the working tree, including existing uncommitted implementation changes. It is not restricted to the last Git commit (`f78ec91`, “ui arrangement”). Existing application changes were preserved. The only authorized deliverable change is this report; no application fixes, operational migrations, real-account requests, cleanup, restore, package installation, or Git publication were performed.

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

### F01 — P1: registry merge/split authorization trusts a client role

`POST /registry/dogs/merge` and `/split` require a dog-authenticated caller, but copy `reviewer_role` from the submitted body into repository operations. The repository checks whether that string is in an allowed set; it does not resolve the caller's actual trusted role. The same issue permits false elevated-role attribution in match decisions. The route overwrites reviewer ID, which prevents arbitrary ID selection, but does not authenticate the role.

An isolated direct-route probe supplied `reviewer_role="administrator"` and received `status="merged"`, with no trusted-role lookup. A self-registered legacy account can satisfy the route's authentication dependency in the application. This undermines governed identity changes and the audit's role attribution. Resolve role from a server-controlled principal and test ordinary-contributor denial through HTTP.

Sources: [merge/split handlers](E:/Furever/backend/app/api/registry.py:1050), [decision handler](E:/Furever/backend/app/api/registry.py:1021), [request role fields](E:/Furever/backend/app/registry/schemas.py:168), [string-based role enforcement](E:/Furever/backend/app/registry/repository.py:33).

### F02 — P1: ordinary pet-authenticated users can alter shared veterinarian verification

Legacy veterinarian create/update routes require `get_current_dog`, but do not require veterinarian ownership or administrator authority. Both accept identity and clinic verification status from the request. Any caller with a valid legacy dog token, or an owner token and selected accessible pet, can edit a shared veterinarian row and mark it verified. This includes profiles referenced by the newer veterinarian-account system.

The newer report flow correctly remains unverified, so this does not automatically make every private report verified. It does corrupt shared identity-verification claims. Verification fields need a distinct trusted workflow; general profile editing must not grant that capability.

Sources: [create veterinarian](E:/Furever/backend/app/api/veterinarians.py:190), [update any veterinarian](E:/Furever/backend/app/api/veterinarians.py:259), [verification request fields](E:/Furever/backend/app/veterinarians/schemas.py:32), [new report provenance](E:/Furever/backend/app/api/private_veterinarians.py:122).

### F03 — P1: private-to-public migration utility can publish pet identities and history

`migrate_legacy_registry.py --apply` iterates every unlinked legacy `Dog` and creates a public RegistryDog plus a legacy link. It does not exclude legacy rows backing current PrivateDogs or require per-pet publication consent. New pet creation itself creates such a legacy row. Once linked, the anonymous registry profile reads veterinary visits, assessments, and medications through that legacy ID.

This is a conditional but concrete disclosure path: running that administrative utility against current pet data can expose private pet names/breed/sex and medical-history fields. The script defaults to a dry run, which is a useful protection, but reviewing a list of rows does not establish consent. Retire or narrowly scope this migration to explicitly approved community records; public serializers should not traverse private medical bridges indiscriminately.

Sources: [legacy bridge script](E:/Furever/backend/scripts/migrate_legacy_registry.py:25), [pet creation creates a legacy row](E:/Furever/backend/app/api/owners.py:270), [anonymous profile traverses link](E:/Furever/backend/app/api/registry.py:348), [privacy requirement](E:/Furever/PROJECT_PLAN.md:21).

### F04 — P1: backup/restore wrappers target the wrong default database

Application defaults resolve to `E:/Furever/ivp.db`. Both PowerShell wrappers default to `backend\ivp.db`, which was absent locally. SQLite's `connect(source)` creates a missing source file, so the backup helper can successfully produce a snapshot of an empty, newly created database instead of the application database. The wrappers also assume the current directory is the repository root.

Resolve paths from application settings, refuse a missing source, verify expected schema and revision, and report the resolved database path before operating. Restore must use the same configuration source.

Sources: [application database setting](E:/Furever/backend/app/config.py:58), [backup wrapper](E:/Furever/scripts/backup.ps1:1), [restore wrapper](E:/Furever/scripts/restore.ps1:1), [SQLite snapshot implementation](E:/Furever/backend/scripts/database_snapshot.py:10). Default-path mismatch was confirmed from settings and read-only file/schema inspection.

### F05 — P1: registry orphan cleanup can delete live found-report photos

FoundDogPhoto files use the same RegistryMediaStore `references/` directory as registry photos. `repair_registry_media.py` builds its live-reference set only from `DogPhoto`. With `--apply --cleanup-orphans`, a sufficiently old found-report image is therefore considered an orphan and can be deleted even though `found_dog_photos` still references it.

The registry snapshot integrity check has the same incomplete reference inventory: it only queries `registry_dog_photos`. Backup happens to copy every PNG in `references/`, but missing or corrupted found-report photos are not validated as required evidence. Inventory every table that owns that media namespace before cleanup or integrity decisions.

Sources: [found photo storage](E:/Furever/backend/app/api/lost_found.py:32), [cleanup reference collection](E:/Furever/backend/scripts/repair_registry_media.py:38), [deletion policy](E:/Furever/backend/app/registry/storage.py:128), [snapshot references](E:/Furever/backend/scripts/registry_snapshot.py:26).

### F06 — P1: current HTTP test fixture can operate on the real configured database

The shared `client` fixture opens `TestClient(app)` without replacing `get_db`, registry `SessionLocal`, or storage roots. The separate `db_session` fixture is in-memory but is not automatically connected to that client. New account, timeline, and private-veterinary HTTP tests use `client` and fixed login IDs without their own database override. They can consequently write to the default application database and collide with prior runs. The application lifespan also sweeps the configured upload root when that client starts.

This is why the audit did not run the full HTTP suite against the working environment. Establish a per-test database and all media/session roots before app initialization, override both dependency-based and manually created sessions, and prove the operational database is untouched.

Sources: [fixtures](E:/Furever/backend/tests/conftest.py:34), [HTTP client fixture](E:/Furever/backend/tests/conftest.py:58), [account HTTP tests](E:/Furever/backend/tests/test_pet_dog_accounts.py:14), [private veterinary HTTP tests](E:/Furever/backend/tests/test_part6_private_veterinary.py:69), [startup sweep](E:/Furever/backend/app/main.py:62).

### F07 — P1: Git boundaries do not match the handoff's ignored-media claim

`git ls-files` returned **3 tracked private-pet PNGs**, **5 tracked registry PNGs**, and **493 tracked files under launcher/bin and launcher/obj**. A further private-pet PNG was already untracked. `.gitignore` has no entries for `private_pet_media/`, `registry_media/`, or launcher `bin/obj`. Probe paths under those locations were not ignored.

This contradicts the state assertion that private media and launcher binaries remain ignored. The audit did not inspect image contents, so it does not assert that the tracked images contain personal data; their provenance must be reviewed. Explicitly authorize any eventual untracking/history cleanup separately. Add reproducible fixture locations and private-runtime exclusions before publication.

Sources: [ignore policy](E:/Furever/.gitignore), [state ignored-boundary claim](E:/Furever/PROJECT_STATE.md:44), plus read-only Git inventory. Existing tracked files remain tracked even after a later ignore rule is added.

### F08 — P1 for external deployment: known default signing secret and incomplete session lifecycle

All account token types use one configured HMAC secret, defaulting to a committed development value. There is no startup refusal when using that value outside development. Legacy dog tokens have no expiry. Owner and veterinarian tokens expire after seven days but have no server-side revocation, password-reset flow, refresh-session inventory, or logout endpoint. Future-issued signed tokens are accepted because verification checks only whether age exceeds the TTL; an isolated probe confirmed that behavior.

Separate owner/veterinarian payload prefixes are good scope separation, and random-salt PBKDF2 plus constant-time comparison are implemented. Those controls do not remedy a known signing key. Require a deployment secret, retire or expire legacy tokens, reject future issue times beyond a small clock allowance, and provide revocation/account-recovery policy. Browser logout only removes locally stored tokens.

Sources: [signing setting](E:/Furever/backend/app/config.py:66), [passwords and token implementations](E:/Furever/backend/app/dogs/security.py:34), [owner authentication](E:/Furever/backend/app/api/owners.py:79), [client token storage/logout](E:/Furever/frontend/src/components/MainNav.tsx:14), [documented identity limitations](E:/Furever/docs/IDENTITY_MIGRATION_CONTRACT.md).

### F09 — P1: SQLite foreign-key declarations are not enabled at connection level

The engine only configures `check_same_thread=False`; it has no SQLite connection hook issuing `PRAGMA foreign_keys=ON`. The matching memory-engine configuration reported `0`, and an invalid-owner PrivateDog insert succeeded. Database declarations alone therefore do not provide the asserted reference enforcement.

There is also an identity mismatch waiting behind enforcement: match decisions/audits declare `reviewer_id` as a contributor foreign key, but the routes supply `reviewer.id` from a legacy Dog. Health review attribution similarly uses the legacy caller identity rather than a consistently resolved reviewer principal. Fix identity mapping and validate existing rows before enabling enforcement across the application.

Sources: [engine construction](E:/Furever/backend/app/db/base.py:25), [reviewer ID assignment](E:/Furever/backend/app/api/registry.py:1021), [contributor foreign key](E:/Furever/backend/app/registry/models.py:334), [health reviewer assignment](E:/Furever/backend/app/api/registry.py:729).

### F10 — P2: lost-alert expiry fails after SQLite datetime round-trip

LostDogCase uses a timezone-naive SQLAlchemy DateTime column. Public alert/photo handlers compare the loaded expiry directly to aware `datetime.now(UTC)`; found-report matching does the same. An isolated SQLite round-trip and public alert call reproduced `TypeError: can't compare offset-naive and offset-aware datetimes` for an otherwise valid future expiry.

Naive input expiry is also accepted by schemas and can fail the initial comparison. Normalize request and persistence time conventions, require explicit timezone where needed, and test fresh-session reads, expiration, photos, and matching.

Sources: [case datetime column](E:/Furever/backend/app/accounts/models.py:128), [expiry request fields](E:/Furever/backend/app/accounts/schemas.py:91), [create validation](E:/Furever/backend/app/api/owners.py:749), [public reads](E:/Furever/backend/app/api/owners.py:798), [found matching](E:/Furever/backend/app/api/lost_found.py:52).

### F11 — P2: archive and caregiver capabilities are inconsistent

`_owner_dog` accepts the primary owner or any membership row, ignores membership role, and does not exclude archived pets. Profile editing, photo writes, mood/care/reminder writes, timeline reads, and explicit private triage rely on that helper. Archive hides pets from default listings and blocks selected compatibility/vet flows, but is not a general write lock. Members can also edit fields such as sharing mode without a distinct capability check.

There are member add/list endpoints but no member-removal endpoint. A caregiver's access cannot be revoked through the supplied API. `sharing_mode` is descriptive: membership authorization does not depend on it. Define an explicit capability matrix and consistent archive semantics; add revocation and test every route family after revocation/archive.

Sources: [authorization helper](E:/Furever/backend/app/api/owners.py:177), [profile editing and archive](E:/Furever/backend/app/api/owners.py:315), [member operations](E:/Furever/backend/app/api/owners.py:362), [compatibility archive exclusion](E:/Furever/backend/app/api/dogs.py:43), [vet grant/archive checks](E:/Furever/backend/app/api/private_veterinarians.py:112).

### F12 — P2: photo AI provenance and automatic analysis are client-controlled

Private upload saves a photo but does not submit the analysis pipeline server-side. Frontend code separately uploads to the anonymous analysis API, waits for completion, and PATCHes the supplied packet onto the photo. The backend accepts an arbitrary dictionary, analysis ID, and state without validating a server job, packet schema, image binding, or caller ownership of that analysis. A client can mark invented output as saved AI analysis; a browser interruption can leave the photo pending indefinitely.

Bind photo analysis to a server-created job and persist only validated results for that photo. Preserve the existing distinction between AI breed clues and owner-confirmed breed. Also synchronize breed confirmation to the legacy bridge where compatibility APIs still read profile values; current confirmation updates the PrivateDog only.

Sources: [photo save](E:/Furever/backend/app/api/owners.py:424), [packet persistence](E:/Furever/backend/app/api/owners.py:477), [loose update contract](E:/Furever/backend/app/accounts/schemas.py:129), [breed confirmation](E:/Furever/backend/app/api/owners.py:501), [frontend orchestration](E:/Furever/frontend/src/pages/MyDogsPage.tsx:48), [pet-page orchestration](E:/Furever/frontend/src/pages/PrivateDogPage.tsx:178).

### F13 — P2: private photo identity checks silently use an unversioned fallback

The private route calls `embedding(image)` on the full photo. That helper catches missing neural-model availability and returns a classical low-resolution pixel/edge vector. Thus the route's intended “abstained” exception path does not cover this fallback. It can label photos consistent/needs-confirmation without the production neural model, and references have no encoder-version column. Switching between fallback and neural vectors changes dimensions and similarity behavior. The public registry correctly uses `prepare_dog_image` and `production_embedding` instead.

The private upload handler also records `identity_confirmed` but does not require confirmation when the result says `needs_confirmation`; the pause is frontend behavior. Keep that distinction explicit because the check is advisory, not identity proof. Report model/fallback provenance and separate incompatible reference versions.

Sources: [private identity helper](E:/Furever/backend/app/api/owners.py:149), [upload handling](E:/Furever/backend/app/api/owners.py:424), [fallback and production embedding](E:/Furever/backend/app/registry/matching.py:195), [private photo schema](E:/Furever/backend/app/accounts/models.py:79).

### F14 — P2: mixed assistant contexts can route private results into public history

CreateSessionRequest permits private pet, registry dog, lost-alert, and found-report identifiers simultaneously. Creation gathers private context first, then adds/overwrites community context without enforcing exclusivity. Persistence gives `registry_dog_id` precedence, so a mixed request can save a conversation using private context into RegistryAssistantCheck instead of private history. The schema accepted simultaneous private and registry IDs in an isolated probe.

This is a source-confirmed routing/disclosure risk; no actual private conversation was disclosed during the audit. Enforce exactly one explicit context domain and recheck its visibility on every operation. Lost-alert assistant lookup also ignores expiry. Finally, `_render_registry_context` renders only an `observations` list; the `lost_alert` and `found_report` dictionaries constructed by the API are not rendered into that explanation prompt, so context construction does not prove useful lost/found reasoning.

Sources: [request contract](E:/Furever/backend/app/api/triage.py:53), [context assembly](E:/Furever/backend/app/api/triage.py:277), [persistence precedence](E:/Furever/backend/app/api/triage.py:169), [context renderer](E:/Furever/backend/app/triage/assessment.py:409).

### F15 — P2: legacy “verified” records can be misrepresented as veterinarian-authored

Legacy visit/medication request schemas default manual entries to `verified`, and updates accept that status. Extraction confirmation also marks visits and complete medication entries verified after owner review. The newer veterinary system appropriately leaves both owner summaries and self-registered veterinarian reports unverified, but legacy context and timeline infer author role “veterinarian” from the legacy verified flag.

An owner-confirmed transcription is not independent professional authorship or identity verification. Split transcription confirmation, author role, and clinical verification into separate provenance fields. Until then, avoid deriving veterinarian authorship from a legacy status. The medication API's `/current` applies active+verified but does not apply date bounds, whereas assistant context does, creating a second definition of current medication.

Sources: [legacy visit defaults](E:/Furever/backend/app/visits/schemas.py:29), [medication defaults](E:/Furever/backend/app/medications/schemas.py:42), [extraction save](E:/Furever/backend/app/extractions/save.py:213), [timeline author inference](E:/Furever/backend/app/api/owners.py:575), [assistant context inference](E:/Furever/backend/app/assessments/context.py:67), [current medication route](E:/Furever/backend/app/api/medications.py:215).

### F16 — P2: lost/found implements a narrow advisory prototype, not a completed recovery workflow

Matching compares the SHA-256 of a rewritten found image with selected private photos. It supports exact canonical-image overlap, not a different-camera/different-photo dog similarity search. A match creates candidate and notification rows immediately, with score 1.0 for image equality; that score is not ownership confidence. Notifications remain queued and are listed in-app. No candidate-review transition, notification acknowledgement/delivery worker, contact relay conversation, finder management credential, or found-report close/delete endpoint exists in the reviewed route inventory.

Paused lost alerts remain publicly readable because public handlers only hide closed/recovered/expired cases. Repeated found reports are not deduplicated, and creating duplicate open lost cases is protected by a pre-query rather than a database uniqueness rule. Public free-text notes/locations/markings are returned verbatim; approximate-location intent and relay enums do not redact an address or phone number a user types there.

Keep the advisory/no-transfer boundary, but label these functional limits accurately and implement reviewed recovery/contact transitions before claiming the full planned journey. Sources: [found workflow](E:/Furever/backend/app/api/lost_found.py:31), [candidate/notification tables](E:/Furever/backend/app/registry/models.py:314), [lost management and publication](E:/Furever/backend/app/api/owners.py:749), [notification listing](E:/Furever/backend/app/api/owners.py:820).

### F17 — P2: rate limiting, resource bounds, and privacy-sensitive logging are incomplete

Abuse intake has a process-local IP limiter. Account login/registration, public analysis, found reports, aliases, follows, and health-observation writes do not share equivalent intake controls. Several private/found photo routes read the whole file before checking size, unlike the bounded reads used by analysis and registry sightings. Scans allow 20 pages of up to 15 MiB each, keep all prepared bytes, and have no aggregate request budget. Photo stores decode full images and materialize pixel lists.

The global validation handler logs `exc.errors()` including input values; invalid account fields can therefore place password input in logs. Follower management secrets are embedded in request URLs, which default server access logging may retain. Logs also retain selected filenames/login IDs and extraction response snippets. Define secret redaction, retention, URL-token handling, aggregate limits, image-dimension limits, and bounded asynchronous work admission.

Sources: [abuse limiter](E:/Furever/backend/app/api/governance.py:20), [validation logging](E:/Furever/backend/app/main.py:123), [whole-file photo reads](E:/Furever/backend/app/api/owners.py:409), [found reads](E:/Furever/backend/app/api/lost_found.py:32), [scan preparation](E:/Furever/backend/app/api/scans.py:103), [photo cleaning](E:/Furever/backend/app/accounts/storage.py:29), [token URLs](E:/Furever/backend/app/api/registry.py:506).

### F18 — P2: filesystem/database consistency and complete disaster recovery are unproven

Private and registry photo file replacement is atomic, but a later database failure can still leave a file orphan. Visit/scan files use direct writes; extraction copies files before committing database rows. SQL rollback cannot undo those writes. Missing scan pages are skipped during confirmation, allowing a medical record to be saved without every original page.

The generic backup covers only SQLite. The registry snapshot covers SQLite plus `references/`, not private-pet photos or durable veterinary documents/scans. Restore is not atomic across database and media and does not coordinate running services or SQLite sidecars. An empty registry snapshot may not have a `media` directory even though restore unconditionally copies it. Add a complete application snapshot manifest, staged verification, service coordination, and failure/recovery tests.

Sources: [private file replace](E:/Furever/backend/app/accounts/storage.py:65), [document writes](E:/Furever/backend/app/visits/storage.py:34), [scan writes](E:/Furever/backend/app/api/scans.py:199), [extraction document preservation](E:/Furever/backend/app/extractions/save.py:143), [database-only backup](E:/Furever/backend/scripts/database_snapshot.py:10), [registry restore](E:/Furever/backend/scripts/registry_snapshot.py:86).

### F19 — P2: launcher health and service identity checks are too permissive

`IsHealthyAsync` and `WaitForAsync` accept every status below 500, including 401 and 404. Backend reuse does not inspect the Furever response identity, schema, or required database state; frontend reuse initially checks only port occupancy. `/health` always returns HTTP 200 and top-level status `ok`, even if its database subsection reports failure, and only tests `SELECT 1`, not migration freshness.

The launcher applies migrations before deciding whether to reuse an already-running backend. That can migrate a live process's database. On startup failure it logs/shows an error but keeps the tray context and any already-started children until the user stops it. It also launches `vite.cmd` directly with `UseShellExecute=false`; that Windows invocation needs a real launcher smoke test. No runtime failure for that invocation is claimed here.

Validate exact service identity/readiness, handle occupied wrong-service ports, coordinate migration-before-process startup, and clean up partial startup. Sources: [launcher startup](E:/Furever/launcher/Program.cs:50), [wait/health checks](E:/Furever/launcher/Program.cs:115), [health response](E:/Furever/backend/app/api/health.py:25).

### F20 — P2: setup can continue after failed native commands; dependency reproduction is incomplete

`setup.ps1` sets `$ErrorActionPreference="Stop"`, but does not consistently check native exit codes for pip, Alembic, npm, venv creation, or the GPU baseline. That preference alone does not reliably fail Windows PowerShell on nonzero native exit. The script can print “Setup complete” despite an earlier failed command. It checks only whether torch imports before skipping installation; that does not verify CUDA or compatible torchvision.

Backend dependencies are lower bounds without a Python lock; torch/torchvision are deliberately installed separately and unpinned. The frontend has a tracked package-lock, but setup uses `npm install`, not `npm ci`. Documentation says Node 20+, while the checked lock entries for Vite 8.2.2 and its React plugin require `^20.19.0 || >=22.12.0`; early Node 20 releases do not satisfy that declaration. `pip check` passed locally but is not a clean-checkout proof.

Sources: [setup](E:/Furever/scripts/setup.ps1:23), [backend dependencies](E:/Furever/backend/pyproject.toml:1), [frontend scripts](E:/Furever/frontend/package.json), [locked engine requirements](E:/Furever/frontend/package-lock.json), [setup prerequisites](E:/Furever/SETUP.md).

### F21 — P2: protected acceptance-test coverage is overstated

Only four test source files contain protected-marker references: LLM guard, triage safety, feature invariants, and ontology (some individual protected cases). The newer account isolation, photo provenance/identity, pet timeline, veterinary grants, and recent private context tests are not marked protected. Thus 126 protected passes do not prove the newly checked Part 10 security and workflow acceptance list.

The state already admits full-suite and browser-rehearsal limitations. Fix test isolation first, then add protected HTTP regressions for the findings here and run the complete gate on a functioning harness. Sources: [Part 10 checked acceptance](E:/Furever/PROJECT_PLAN.md:207), [protected configuration](E:/Furever/backend/pyproject.toml:94), [new account tests](E:/Furever/backend/tests/test_pet_dog_accounts.py), [new veterinary tests](E:/Furever/backend/tests/test_part6_private_veterinary.py), [state limitations](E:/Furever/PROJECT_STATE.md:36).

### F22 — P2: ephemeral file TTL does not expire in-memory jobs or conversations

The upload sweeper deletes directories only. AnalysisService retains job packets/current-run entries until explicit deletion; ProgressChannel retains queues until discard; TriageService retains conversations indefinitely and has no sweeper or delete endpoint. Expiring files does not make the packet unavailable, despite result-route wording. Restart loses all active in-memory state. Multiple API workers would each hold different jobs/conversations, and the single progress queue is consumed by subscribers rather than broadcasting independent copies.

Add bounded object lifetimes, coordinated cancellation/eviction, accurate retention copy, and explicit single-process deployment constraints or shared job storage. Sources: [file sweeper](E:/Furever/backend/app/storage/session_store.py:153), [analysis job maps](E:/Furever/backend/app/services/analysis_service.py:94), [conversation registry](E:/Furever/backend/app/services/triage_service.py:49), [progress channel](E:/Furever/backend/app/pipeline/progress.py:30).

### F23 — P2: first verified contributor naming is only authenticated first-writer naming

The naming route resolves an authenticated legacy dog into a Contributor with role `contributor`, then locks a previously unnamed RegistryDog. There is no independent verified-contributor state or qualifying sighting check before the audit claims `first_verified_contributor=True`. Concurrent naming requests also rely on a read/check/update sequence, not a conditional claim transaction. Anonymous alias writes have no attribution or rate limit; nullable neighborhood in the composite unique constraint weakens duplicate prevention for the default null value on SQLite.

Define contributor verification separately from login, record truthful claim provenance, and make first-claim concurrency deterministic. Sources: [contributor mapping](E:/Furever/backend/app/api/registry.py:92), [name claim](E:/Furever/backend/app/api/registry.py:547), [aliases](E:/Furever/backend/app/api/registry.py:586), [alias constraint](E:/Furever/backend/app/registry/models.py:82).

### F24 — P3: schema freshness, operational checks, and documentation need reconciliation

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

Additional gaps: same-batch duplicate pages are not checked against each other before persistence; header-only “image” data can pass sniffing and fail during decoding; only missing-OCR dependency failures are explicitly converted to unreadable results, while other engine/decode errors can become 500s. OCR confidence is exposed but there is no confidence-based clinical verification gate. Confirmed extraction data remains PATCHable, while subsequent confirmation returns the old visit rather than resynchronizing edits; deleting an extraction also removes its link/draft while leaving saved care records. These state transitions need an explicit immutable-confirmed or audited-correction policy. Raw documents preserve original metadata by design, unlike cleaned pet/registry photos. No malware/file-type policy is applied to generic visit-document uploads beyond size/nonempty checks; files are returned as downloads with caller-supplied content type.

### Community registry and lost/found

Public sighting intake includes a preview/confirm step, image validation, dog detection/crop, a production neural descriptor, canonical-image duplicate checks, approximate coordinates with consent, pending provenance, and no automatic identity merge. Matching provides conservative candidate states. Explicit human confirmation can reassign a photo and its sighting; conflicting confirmations are held. Registry merge/split is reversible and audited, subject to F01. The `visible`/permission helpers exist, but they do not form a universal route-level authorization layer. Sources: [intake](E:/Furever/backend/app/api/registry.py:759), [repository decisions](E:/Furever/backend/app/registry/repository.py:120), [governance helpers](E:/Furever/backend/app/registry/governance.py:34).

Public followers are independent subscriptions with hashed secrets and revocation. No outgoing delivery implementation was identified for the notification preference. Governance abuse intake stores reports and safe status responses; the administrator moderation helper is not a complete operational reviewer workflow. Health observation creation is anonymous and accepts client-supplied observation/model-version data after schema/evidence-link validation; it is not a trusted model-output ingestion channel.

Lost cases deliberately publish selected private photos and public fields without creating a RegistryDog. Found reports do not establish ownership. The practical matching/contact/recovery limitations are detailed in F10/F16. Do not equate “possible match,” queued notification, or a canonical image hash with recovery or verified ownership.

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

`dev.ps1` checks the venv, applies migrations with an explicit native exit check, optionally starts Ollama, and opens backend/frontend processes. It uses development reload/Vite, does not provide the launcher's service-health coordination, and is a local development entry point. `build-launcher.ps1` publishes a self-contained .NET 8 Windows launcher into `dist/Furever`; the executable still discovers a nearby repository and depends on its Python venv, frontend node_modules, source, local files and model setup. “Self-contained” describes the .NET runtime packaging, not a standalone application installer. Sources: [dev runner](E:/Furever/scripts/dev.ps1), [build script](E:/Furever/scripts/build-launcher.ps1), [root discovery](E:/Furever/launcher/Program.cs:162), [launcher project](E:/Furever/launcher/FureverLauncher.csproj).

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
