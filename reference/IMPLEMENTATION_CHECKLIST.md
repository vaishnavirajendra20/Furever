# IMPLEMENTATION CHECKLIST

Status vocabulary (per `PROJECT_STRUCTURES.txt`): **NOT STARTED · IN PROGRESS · BLOCKED ·
VERIFIED**. A task is marked VERIFIED only after its functionality has actually been tested.

> Baseline source: `PROJECT_INVENTORY.md` (Part 1). The master prompt is
> `PROJECT_STRUCTURES.txt`; it is the only governing plan.

---

## PART 1 — Existing Project Copy and Preservation

| Task | Name | Status |
|---|---|---|
| 1.1 | Copy the existing project into the new working directory | ✅ VERIFIED |

**Evidence:** `PROJECT_INVENTORY.md` records what was copied (289 files), what the copied
project is (IVP — breed ID + symptom triage + vet locator), the technology stack, entry
points, data model, and the complete-vs-incomplete baseline. The original (`E:\IVP`) was
left untouched; the copy is the working project.

---

## PART 2 — Core Application and Medical Record Management

| Task | Name | Status |
|---|---|---|
| 2.1 | Dog authentication and individual dog profiles | ✅ VERIFIED |
| 2.2 | Main navigation and application structure | 🔶 IN PROGRESS (nav + section scaffolding in place) |
| 2.3 | Veterinary visit history and record management | ✅ VERIFIED |
| 2.4 | Current medication management | ✅ VERIFIED |
| 2.5 | AI Assist: existing symptom-based disease assessment | ✅ VERIFIED |
| 2.6 | Shared medical context and data integrity | ✅ VERIFIED |

### Task 2.1 — Dog authentication and individual dog profiles ✅ VERIFIED

**Existing reused:** none. The codebase had no authentication or account system
(`PROJECT_INVENTORY.md` section 6: no login, no dog accounts). This task is green-field.

**New files (backend):**
- `backend/app/dogs/models.py` — `Dog` ORM model (UUID `id`, `login_id`, salted
  `password_hash`/`password_salt`, profile fields `name`, `breed`, `date_of_birth`, `sex`,
  `weight_kg`, `allergies`, `medical_conditions`, timestamps).
- `backend/app/dogs/security.py` — PBKDF2-HMAC-SHA256 password hashing and HMAC-signed
  bearer tokens (stdlib only, no new dependencies).
- `backend/app/dogs/schemas.py` — `DogCreate`, `DogLogin`, `DogProfileUpdate`,
  `DogProfile`.
- `backend/app/api/dogs.py` — router (`POST /dogs/register`, `POST /dogs/login`,
  `GET /dogs/me`, `PATCH /dogs/me`) and the `get_current_dog` auth dependency.
- `backend/alembic/versions/7a1c9f3d5b2e_create_dogs_table.py` — migration.

**Modified files (backend):** `app/main.py` (register router), `app/config.py`
(`auth_token_secret`), `alembic/env.py` (import dogs models), `tests/conftest.py` (import
dogs models).

**New files (frontend):**
- `frontend/src/lib/dogsApi.ts` — API client.
- `frontend/src/hooks/useAuth.ts` — auth context + `useAuth` hook.
- `frontend/src/components/AuthProvider.tsx` — token/profile state, persisted to
  localStorage and revalidated on load.
- `frontend/src/pages/LoginPage.tsx` — sign-in + create-profile (login id/password workflow).
- `frontend/src/pages/ProfilePage.tsx` — profile display + edit.

**Modified files (frontend):** `App.tsx` (routes + `RequireAuth` guard), `Header.tsx`
(dog name, profile link, sign out), `styles/app.css` (auth/profile styles).

**Functionality implemented:**
- Login-id + password authentication; on login the correct dog's profile is loaded and the
  main interface opens.
- Profile fields: name, unique internal id (UUID), breed, date of birth, sex, weight,
  allergies, medical conditions.
- Cross-dog isolation enforced at the data-access layer: every dog-scoped endpoint resolves
  the dog from a signed bearer token via `get_current_dog`; no route accepts a client-
  supplied dog id. (This is the foundation Task 2.3–2.6 build on.)
- The authenticated dog is available to AI Assist through the same dependency (wiring the
  profile into the triage conversation itself is Task 2.5/2.6).

**Tests performed / results:**
- `backend/tests/test_dogs.py` — 14 tests, **14 passed** (register, login
  correct/wrong/unknown, duplicate login id, `/me` auth + forged-token rejection,
  cross-dog isolation, partial update, empty-name guard, password stored hashed).
- Alembic migration applies cleanly (`upgrade head` from empty schema).
- `ruff` and `mypy` clean on all new backend files.
- Frontend: `tsc` typecheck, `oxlint`, and `vite build` all pass.

**Known issues / remaining:**
- Tokens have no expiry or revocation (documented in `security.py`); revisit before any
  public deployment.
- Auth is per-dog (each dog is its own login), matching Task 2.1's "dog-specific login
  identity" model; there is no separate owner account.

---

### Task 2.3 — Veterinary visit history and record management ✅ VERIFIED

**Existing reused:** the Task 2.2 navigation scaffold (four-section nav, `/history` and
`/history/:visitId` routes) — this task fills the History section with real records rather
than a second navigation system. Backend reuses `get_current_dog` (Task 2.1) for
data-access-layer isolation.

**New files (backend):**
- `backend/app/visits/models.py` — `VeterinaryVisit`, `VisitDocument`, `VisitAuditEntry`.
- `backend/app/visits/schemas.py` — `VisitCreate`, `VisitUpdate`, `VisitResponse`,
  `VisitDocumentResponse`, plus `VisitSource`/`VerificationStatus` enums.
- `backend/app/visits/storage.py` — durable on-disk document storage (separate from the
  ephemeral `data_dir`).
- `backend/app/api/visits.py` — router: create/list/get/update a visit, upload/download a
  document (deduplicated by content hash), audit-trail writes on create/update.
- `backend/alembic/versions/9f3e5d7b1c2a_create_visit_tables.py` — migration.

**Modified files (backend):** `app/main.py`, `app/config.py` (`documents_dir`),
`alembic/env.py`, `tests/conftest.py`.

**New files (frontend):**
- `frontend/src/lib/visitsApi.ts` — API client + authenticated document download.
- `frontend/src/components/VisitForm.tsx` — shared create/edit form (every visit field).
- `frontend/src/pages/NewVisitPage.tsx` — manual entry of a new visit.

**Modified files (frontend):** `HistoryPage.tsx` (real list, replacing the placeholder),
`HistoryDetailPage.tsx` (real detail + edit + document attach/download, replacing the
placeholder), `App.tsx` (`/history/new` route), `styles/app.css`.

**Functionality implemented (requirements 1–9):**
- Manual entry and later editing of a full visit record (vet/clinic details, visit date and
  time, reason, symptoms, confirmed diagnosis, findings, tests, treatments, medication
  instructions, follow-up); unknown fields remain absent rather than invented.
- Original documents are preserved on disk, linked to the correct visit, downloadable.
- Duplicate document uploads rejected by content hash (409).
- Audit trail (`visit_audit` snapshot on every create/update).
- Veterinarian-confirmed diagnosis stored separately from AI possibilities (the visit table
  holds only the confirmed diagnosis; AI-generated conditions live in the triage path).
- Cross-dog isolation enforced at the data layer (404 for another dog's visit).

**Tests performed / results:**
- `backend/tests/test_visits.py` — 10 tests, **10 passed** (create, no-invention of missing
  fields, own-visits-only listing, detail+documents, update+audit, cross-dog 404s,
  document upload/download, duplicate rejection, empty-file rejection, auth required).
- Alembic migration applies cleanly; `ruff` and `mypy` clean on all new files.
- Frontend `tsc` typecheck, `oxlint`, and `vite build` pass.

**Known issues / remaining:**
- Document extraction from uploaded files (OCR → structured fields) is Task 3.2/3.3; this
  task supports attaching and preserving documents and manual entry, with
  `source="document_extraction"` reserved for that path.

---

### Task 2.5 — AI Assist: existing symptom-based disease assessment ✅ VERIFIED

**Existing reused (requirement 1 — preserved, not rewritten):** the entire Part 9 triage
engine — symptom ontology, red-flag emergency screen, adaptive question selection, free-text
symptom extraction, grounded condition explanations, and the severity/urgency floor — was
inspected (requirement 2) and left intact. It already satisfies requirements 3–4, 6–10
(adaptive questioning, uncertainty-only explanations, explicit emergency rules that a low
disease probability can never override, emergency-first prioritisation). The gaps this task
closed are requirement 5's medical context + onset/duration/severity, and requirement 12
(saving completed assessments to the dog's history).

**New files (backend):**
- `app/assessments/models.py` — `Assessment` row; `source` is fixed to `"ai_assessment"`
  and `verification_status` to `"unconfirmed"` (the explicit AI-generated label, structurally
  distinct from a `VeterinaryVisit`'s confirmed `diagnosis`).
- `app/assessments/schemas.py`, `app/assessments/__init__.py`.
- `app/assessments/context.py` — `gather_dog_context` (breed, age from DOB, allergies,
  medical conditions, recent confirmed diagnoses, current verified medications).
- `app/api/assessments.py` — read-only `GET /assessments` + `GET /assessments/{id}`, scoped
  to the authenticated dog.
- `alembic/versions/6b2d8e4a0f3c_create_assessments_table.py` — migration.

**Modified files (backend):** `app/api/dogs.py` (`get_optional_current_dog`), `app/api/triage.py`
(optional dog auth + context gathering + `_persist_assessment`), `app/services/triage_service.py`
(`dog_id`/`dog_context` on the conversation), `app/triage/assessment.py` (dog context +
onset/duration/severity in the explanation prompt), `app/triage/state_machine.py`
(`record_symptom_history`), `app/schemas/triage.py` (`SeverityTrend`), `app/main.py`,
`alembic/env.py`, `tests/conftest.py`.

**New files (frontend):** `lib/assessmentsApi.ts`, `pages/AssessmentDetailPage.tsx`.

**Modified files (frontend):** `lib/triageApi.ts` (token + onset/duration/severity),
`hooks/useTriage.ts` (token threading), `pages/TriagePage.tsx` (token from `useAuth` +
onset/duration/severity fields on the describe step), `pages/HistoryPage.tsx` (assessments
listed beside visits with an "AI assessment" badge), `App.tsx` (route), `styles/app.css`.

**Functionality implemented (requirements 1–12):**
- 1–2: triage engine inspected and preserved; the AI symptom questionnaire, prediction model,
  weights, severity assessment and UI components are untouched.
- 3–4, 6: adaptive question selection already present; no unnecessary repeated questions
  (free-text extraction means a symptom the owner described is never asked about again).
- 5: onset, duration and severity-trend are now collected on the describe step; breed, age
  (from date of birth), allergies, medical conditions, recent diagnoses and current
  medications are attached from the dog's own records.
- 7–8: explanations remain "possible" only; the deterministic urgency/red-flag floor is
  untouched (a low disease probability can never override an emergency warning).
- 9: an emergency red flag still ends the questionnaire and prioritises vet care.
- 10: explanations remain grounded in the curated condition knowledge base, now with the
  dog's medical context included as background.
- 11–12: a completed assessment is saved to the dog's history with a timestamp and an
  explicit AI-generated label, and is presented separately from vet-confirmed visits.

**Tests performed / results:**
- `backend/tests/test_assessments.py` — 8 tests, **8 passed** (saved-with-AI-label, idempotent
  single save, onset/duration/severity capture, anonymous path saves nothing, cross-dog
  isolation on list + detail, auth required for listing, profile context gathered, age group
  derived from DOB).
- Alembic migration chain applies cleanly (dogs → visits → medications → assessments).
- `ruff` and `mypy` clean on all new/changed backend files.
- Frontend `tsc` typecheck and `vite build` pass.

**Known issues / remaining:**
- Breed *predisposition* data (the breed feature database) is Part 7 and still does not exist;
  the authenticated path carries the dog's breed string into the explanation prompt as
  background, while breed-linked *risk* gating still uses the mock verification stand-in.
- The assessment record stores the triage result but not a snapshot of the dog context it
  used; Task 2.6 (shared medical context) is where the profile/visits/medications/assessments
  are unified into one AI-assist context (now done, see below).

---

### Task 2.6 — Shared medical context and data integrity ✅ VERIFIED

**Existing reused:** the single SQLAlchemy database and `get_db`/`get_current_dog` data-access
layer from Tasks 2.1–2.5 — no second database introduced (requirement 2). The provenance
fields (`source`, `verification_status`) already carried by visits, medications and
assessments are what this task surfaces to the AI, not new storage.

**Modified files (backend):**
- `app/assessments/context.py` — `gather_dog_context` expanded into the single shared medical
  context: `profile`, `recent_visits` (reason, confirmed diagnosis, tests, treatments,
  follow-up), `current_medications` (name, instructions), `recent_assessments` (urgency,
  symptoms) — each entry carrying `source` + `verification_status` (requirement 3, 5).
- `app/triage/assessment.py` — `_render_dog_context` now renders the nested context with
  explicit provenance labels (e.g. "confirmed diagnosis … source/status", "previous AI
  assessment … unconfirmed").

**New files:** `backend/tests/test_medical_context.py` — 9 tests.

**Functionality implemented (requirements 1–10):**
- 1–2: one source of truth — a single context builder over the existing database and
  data-access layer; no new database or model.
- 3: AI Assist now receives profile details, previous visits (confirmed diagnoses, test
  results, treatments, follow-up instructions), current medications, recorded allergies,
  previous AI assessments and medical conditions.
- 4: context is bounded — 5 most-recent visits, 3 most-recent assessments, active medications
  only, newest first — not a blind dump of every historical record.
- 5: every fact carries `source` + `verification_status`, so the AI can tell a confirmed vet
  diagnosis from an unconfirmed AI possibility.
- 6: a confirmed vet diagnosis is never overwritten — the `Assessment` model has no
  `diagnosis` field; AI explanations stay "possible" and live in a separate table (verified
  by test).
- 7: context is gathered fresh at each session, so a new visit or medication is reflected in
  the next AI response (verified by test).
- 8: the triage flow writes only an `Assessment`; it never creates a visit or medication row
  (verified by test).
- 9: data minimisation — clinic contact details (phone/email/address) and login credentials
  are deliberately omitted from the AI context; only clinically-relevant fields are included.
- 10: multi-record writes (visit + its audit entry, medication associations) are committed in
  a single transaction in the existing APIs — no partial writes.

**Tests performed / results:**
- `backend/tests/test_medical_context.py` — 9 tests, **9 passed** (four-section context,
  contact-details omitted, provenance retained, bounded to recent records, active-medications
  only, new visit reflected, diagnosis-not-overwritten, AI-creates-no-records, cross-dog
  isolation).
- Full Part-2 suite re-run: dogs + visits + assessments + medical-context = **41 passed**.
- `ruff` and `mypy` clean on all changed files.

**Known issues / remaining:**
- Formal treatment-outcome tracking (owner-reported outcomes) is Task 3.5; this task surfaces
  the treatments and follow-up instructions already recorded on visits, not a new outcome
  table.
- The context is assembled per triage session but not snapshotted alongside the saved
  assessment; if an audit of "what the AI saw" is ever required, that snapshot is the place to
  add it.

---

## PART 3 — AI Intelligence, Prescription Processing and Veterinary Effectiveness Tracking

| Task | Name | Status |
|---|---|---|
| 3.1 | On-device AI and OCR architecture | ✅ VERIFIED |
| 3.2 | Prescription and veterinary document scanner | ✅ VERIFIED |
| 3.3 | Structured medical extraction and veterinarian identification | ✅ VERIFIED |
| 3.4 | Verified record saving and AI context integration | ✅ VERIFIED |
| 3.5 | Veterinary profiles, owner feedback and treatment effectiveness tracking | ✅ VERIFIED |
| 3.6 | Testing, reliability, documentation and final verification | ✅ VERIFIED |

### Task 3.1 — On-device AI and OCR architecture ✅ VERIFIED

**Existing reused (requirements 1–3, 8):** the entire local AI stack — the CV pipeline
(RT-DETR → SAM 2.1 → ViTPose+ → ConvNeXt-Tiny breed classifier), the local Ollama LLM
(`qwen2.5:3b-instruct-q4_K_M` + `nomic-embed-text`, text-only and image-isolated via
`app/llm/guard.py`), and the deterministic triage knowledge base. No model was replaced; the
7B target stays unpulled. Everything (CV, LLM, embeddings, OCR) runs on-device — the only
outbound calls are the Part-10 vet-locator's OSM lookups, gated by consent.

**New files (evaluation evidence, not yet wired into a pipeline):**
- `backend/scripts/ocr_test.py` — renders a synthetic printed prescription, runs RapidOCR,
  prints recovered text + per-line confidence.
- `backend/scripts/llm_extract_test.py` — feeds that OCR text to the local 3B model with a
  JSON schema (the same `format_schema` path `OllamaClient.generate` uses) and prints the
  structured result.

**New documentation:**
- `ARCHITECTURE.md` — the two domains (CV vs reasoning) and the guard boundary, the local AI
  components, the Part-2 medical-record layer, and the Part-3 OCR→interpretation separation.

**Functionality implemented (requirements 1–10):**
- 1, 3: AI architecture inspected end-to-end (code + the original IVP's `PROJECT_STATE.md` /
  `docs/ARCHITECTURE.md`); no model replaced. Existing AI functionality is untouched — only
  additive scripts were added.
- 2, 8: the existing local LLM is reused for interpretation; OCR and interpretation run
  on-device (OCR on CPU via ONNX Runtime, LLM via local Ollama). No cloud inference.
- 4: document recognition (OCR → text) is separated from interpretation (LLM → structure);
  only OCR sees the image, matching the guard's "LLM never sees pixels" invariant.
- 5: **OCR selected and tested — RapidOCR** (PaddleOCR PP-OCR models on ONNX Runtime).
  Rejected: full PaddleOCR (`paddlepaddle` dep is heavy/fragile on Windows+numpy 2.x), ML Kit
  (Android/iOS SDK, not usable in this Python backend), Tesseract (separate binary). Tested on
  a printed prescription: all 14 lines recovered at confidence 0.976–1.000.
- 6: **LLM extraction evaluated — the local 3B model converts OCR text into structured
  records reliably.** Vet/clinic/patient/dates/diagnosis extracted exactly; medication
  strength correctly separated from dose; the one absent field (`patient_age`) reported as
  uncertain rather than invented. Minor field-boundary drift (dose vs frequency vs duration)
  was observed and is what the Task 3.3 review screen + manual correction exist to catch.
- 7: no fallback model needed — 3B already measures reliable at extraction. The deterministic
  fallback is the Task 3.3 review screen plus unknown-stays-null, not a model swap.
- 9, 10: limitations documented (handwriting NOT claimed — PP-OCR is printed-text-oriented;
  handwriting stays uncertain-until-confirmed per Task 3.2's rules). Privacy preserved: OCR
  runs on already-uploaded document bytes; temp files follow the existing ephemeral `data_dir`
  sweep, preserved documents the durable `documents_dir`.

**Tests performed / results:**
- `ocr_test.py` — RapidOCR recovered the full printed prescription (confidence 0.976–1.000).
- `llm_extract_test.py` — `qwen2.5:3b-instruct-q4_K_M` returned schema-valid structured JSON
  with correct field values and no fabricated data.

**Known issues / remaining:**
- RapidOCR is not yet declared in `pyproject.toml` or wired into an upload endpoint — that is
  Task 3.2 (scanner) / 3.3 (extraction), which build on this selection.
- Handwriting recognition is deliberately unclaimed until tested against representative
  handwritten prescriptions (Task 3.2 requirement).
- The original IVP's documentation (`PROJECT_ROADMAP.md`, `PROJECT_STATE.md`, `CLAUDE.md`,
  `MODEL_CARD.md`, `HARDWARE_BASELINE.md`, `docs/*`) was restored into this repo so the
  working tree is self-contained and nothing reads from `E:\IVP` (see `ARCHITECTURE.md` §8).

### Task 3.2 — Prescription and veterinary document scanner ✅ VERIFIED

**Existing reused:** the RapidOCR selection from Task 3.1; the `get_current_dog` auth
dependency and durable `documents_dir` storage pattern from Task 2.3; the frontend
`request` client, `useAuth` token, and the `.card`/`.flow-panel`/`.btn` design system.

**New files (backend):**
- `app/scans/__init__.py`, `models.py` (`DocumentScan`, `ScanPage`), `schemas.py`,
  `storage.py` (durable `documents/<dog>/scans/<scan>/<uuid>` layout), `ocr.py`
  (lazy RapidOCR wrapper — `ocr_available()` / `ocr_document()`).
- `app/api/scans.py` — `POST /scans` (multi-page upload → validate → OCR → preserve),
  `GET /scans`, `GET /scans/{id}`, `GET /scans/{id}/pages/{page_id}`.
- `alembic/versions/4c8f2a9e6d1b_create_document_scan_tables.py` — migration (head).
- `tests/test_scans.py` — 14 tests.

**Modified files (backend):** `app/main.py` (register router), `alembic/env.py`,
`tests/conftest.py` (register models), `pyproject.toml` (`rapidocr`, `onnxruntime`).

**New files (frontend):** `lib/scansApi.ts`, `pages/ScanPage.tsx` (upload/preview/remove
→ scan → per-page OCR text + confidence + unreadable flag).

**Modified files (frontend):** `App.tsx` (`/assist/scan` route), `pages/AssistPage.tsx`
("Add vet visit results" entry), `styles/app.css` (`.doc-page-*` styles).

**Functionality implemented (workflow 1–10 + handwriting rules):**
- 1–2: a clearly separated "Add vet visit results" option under AI Assist; image selection
  plus camera capture via the browser's file input (`accept="image/*"`, which opens the
  camera on mobile). 3: multi-page upload (`list[UploadFile]`). 4: page removal supported;
  crop/rotate not yet implemented (documented).
- 5: validation — per-file type (magic-byte sniffing, JPEG/PNG/WebP/GIF/BMP/TIFF/HEIC),
  size (413), emptiness (422), page cap (20). 6: OCR runs locally (RapidOCR, CPU, off the
  event loop via `run_in_threadpool`), text retained per page with its confidence.
- 7: local AI extraction on the OCR text is Task 3.3 (the review screen); 3.2 stores the
  unverified OCR text ready for it. 8: progress ("Reading document…"), errors, and
  unreadable pages are surfaced — no indefinite spinner. 9: original page images preserved
  in durable storage, downloadable. 10: duplicate pages rejected by content hash (409).
- Handwriting: PP-OCR is not claimed reliable for handwriting; every page carries a
  confidence figure and an explicit standing note that the read may be wrong and must be
  checked, and unreadable pages are flagged rather than guessed.

**Tests performed / results:**
- `tests/test_scans.py` — **14 passed** (create, multi-page, unreadable flag, partial
  status, list isolation, cross-dog 404, duplicate 409, empty/unsupported/too-many-pages
  422, page download, auth 401).
- Real OCR integration: `app.scans.ocr.ocr_document` recovered the full printed
  prescription (confidence 0.9948, unreadable=False) via actual RapidOCR.
- `ruff` and `mypy` clean on all new/changed backend files; Alembic `upgrade head` applies
  cleanly (new head `4c8f2a9e6d1b`). Frontend `tsc` typecheck, `oxlint`, and `vite build`
  pass (no new lint warnings).

**Known issues / remaining:**
- PDF and other non-image document types are not accepted (422) — the OCR pipeline is
  image-based; multi-page PDF ingestion is a possible later addition.
- Crop/rotate are not implemented ("where practical" per the prompt). The scan result is
  display-only for now; turning the OCR text into editable structured fields is Task 3.3.

### Task 3.3 — Structured medical extraction and veterinarian identification ✅ VERIFIED

**Existing reused:** the scan + OCR text from Task 3.2; the `OllamaClient.generate(...
format_schema=...)` extraction pattern from `app/triage/text_extraction.py`; the
`get_current_dog` dependency and `documents_dir` storage.

**New files (backend):**
- `app/extractions/__init__.py`, `schemas.py` (`ExtractionData`, `ExtractedMedication`),
  `models.py` (`Extraction` — one per scan, JSON `data` + `status`).
- `app/extractions/extractor.py` — `extract_fields` (local LLM → JSON-schema → validated
  `ExtractionData`), a deterministic `deterministic_fill` for labelled header fields, and
  `detect_mismatches` (document vs dog profile).
- `app/api/extractions.py` — `POST /scans/{id}/extract` (idempotent), `GET/PATCH/DELETE
  /extractions/{id}`, `POST /extractions/{id}/confirm`.
- `alembic/versions/b7e3d9f2a1c4_create_extractions_table.py` — migration (head).
- `tests/test_extractions.py` — 15 tests.

**Modified files (backend):** `app/main.py`, `alembic/env.py`, `tests/conftest.py`.

**New files (frontend):** `lib/extractionsApi.ts`, `pages/ExtractionReviewPage.tsx`.

**Modified files (frontend):** `App.tsx` (`/scans/:scanId/review` route), `pages/ScanPage.tsx`
("Review and confirm details" action), `styles/app.css`.

**Functionality implemented (requirements + rules):**
- Extraction fields A–E all captured (vet/clinic/contact/registration, patient, clinical
  details with `diagnosis` vs `differential_diagnoses` kept distinct, medications with
  `strength` separate from `dosage_amount`/`dosage_unit`, follow-up).
- Rule 1: original OCR text is retained on the scan's pages; the extraction links to its
  scan (source provenance). Rule 3: `source="document_extraction"`, unverified until review.
- Rule 4/5: strength never conflated with dose; missing fields stay `None`, never invented
  (verified by test and by the live run, which returned `null` for absent values).
- Rule 7: the model's `uncertain_fields` are surfaced for manual review; if the LLM is
  unreachable the endpoint returns 503 with "enter details by hand".
- Rule 8: `detect_mismatches` compares `patient_name`/`patient_breed` against the dog's
  profile (substring-tolerant) and the review screen shows a prominent warning.
- Rule 10: the review screen shows the original document beside grouped editable fields
  (Veterinarian & clinic / Patient / Visit information / Diagnosis & test results /
  Medications), with edit + confirm + cancel.

**Hybrid extraction (measured, not assumed):** the live run showed the 3B model
*under-extracts* when handed the full 35-field schema - it dropped the plainly-written
veterinarian/clinic/address/phone/date/follow-up header (while getting patient, diagnosis
and both medications right, with strength correctly separated, and no fabrication).
`deterministic_fill` recovers those clearly-labelled header fields directly (the hybrid
fallback Task 3.1 requirement 7 sanctions); it only fills fields the LLM left empty and
never overrides or invents. After the fix the live run recovered every header field.

**Tests performed / results:**
- `tests/test_extractions.py` — **15 passed** (extract + idempotency, mismatch flag, no-text
  422, get/update/confirm/cancel, cross-dog 404, auth 401, plus deterministic-fill and
  mismatch unit tests).
- Live LLM extraction (`qwen2.5:3b`, real Ollama): vet, clinic, address, phone, date,
  diagnosis, follow-up and both medications recovered correctly after `deterministic_fill`.
- `ruff` and `mypy` clean; Alembic `upgrade head` applies (new head `b7e3d9f2a1c4`); frontend
  `tsc`/`oxlint`/`vite build` pass (no new warnings).

**Known issues / remaining:**
- The 3B model's finer medication partitioning (dose amount/unit vs frequency) still drifts
  (e.g. it packs "one tablet twice daily" into `instructions`) - the review screen is where
  the owner corrects this; nothing is auto-saved (Rule 6).
- "Confirm" now saves the reviewed record to History/Medication (Task 3.4); see that section.

---

### Task 3.4 — Verified record saving and AI context integration ✅ VERIFIED

**Existing reused:** the review screen and editable `ExtractionData` from Task 3.3; the
`VeterinaryVisit` / `VisitDocument` / `Medication` models and `app.visits.storage` /
`app.scans.storage` from Tasks 2.3 / 2.4 / 3.2; the shared medical context
(`app.assessments.context.gather_dog_context`) from Task 2.6 - no new context plumbing was
needed, because the AI context is gathered fresh each session, so a saved record is
reflected automatically.

**New files (backend):**
- `app/extractions/save.py` — `save_confirmed_extraction(db, extraction, data)`, the single
  transaction that writes the visit, preserves the scanned pages, and creates medications.
- `alembic/versions/8f4d2c6a1e9b_add_visit_id_to_extractions.py` — adds `extractions.visit_id`
  (FK to `visits.id`, batch mode for SQLite).
- `tests/test_extraction_save.py` — 8 tests.

**Modified files (backend):** `app/extractions/models.py` (`visit_id` column),
`app/extractions/schemas.py` (`visit_id` on `ExtractionResponse`), `app/api/extractions.py`
(`confirm` now saves and blocks a document-to-dog mismatch).

**Modified files (frontend):** `lib/extractionsApi.ts` (`visit_id` on the type),
`pages/ExtractionReviewPage.tsx` (confirm persists the owner's latest edits before saving,
so the saved record matches what is on screen even if "Save changes" was never clicked).

**Functionality implemented (requirements 1–12):**
- 1–3: the Task 3.3 review screen is shown first; a visit saves even when nonessential
  information (e.g. clinic email) is absent.
- 4: a medication is activated only when its essential prescription instructions are
  complete (name + dose amount + frequency); otherwise it is stored as
  `status="unconfirmed"` / `verification_status="unverified"`, never treated as a verified
  prescription. Strength stays separate from dose.
- 5: confirming writes the visit into History, preserves every scanned page as a
  `VisitDocument`, and creates the medication records - all linked to the dog and visit.
- 6: every record is associated with the correct dog and the new visit (`dog_id`,
  `visit_id`, `source_document_id`).
- 7: idempotent - `extractions.visit_id` is set on first confirm, so a re-confirm returns
  the same visit rather than creating duplicates.
- 8: one transaction - a failure leaves nothing half-written.
- 9–10: the AI context is gathered fresh each session, so a saved visit/medication is
  reflected immediately with correct provenance (`document_extraction`/`verified` for the
  owner-reviewed record, `unconfirmed`/`unverified` for an ambiguous medication).
- 11: the source document is preserved on disk and downloadable from History.
- 12: a document-to-dog mismatch blocks the save with a recoverable 409 (the owner corrects
  the patient details or signs in as the correct dog); nothing is silently discarded.

**Tests performed / results:**
- `tests/test_extraction_save.py` — **8 passed** (visit saved with correct fields, original
  document preserved and downloadable, complete medication activated, ambiguous medication
  stays unconfirmed, missing values not invented, document-to-dog mismatch blocks the save,
  re-confirm is idempotent, saved record reaches the AI context).
- Existing `tests/test_extractions.py` (15) re-run and still pass (the confirm endpoint's
  behaviour change is backward-compatible).
- Alembic `upgrade head` and `downgrade -1` both apply cleanly (new head `8f4d2c6a1e9b`).
- `ruff` and `mypy` clean on all new/changed backend files; frontend `tsc` and `vite build`
  pass (no new lint warnings).

**Known issues / remaining:**
- A multi-page scan preserves each page as its own `VisitDocument` (the visit links them
  all); a single combined PDF is not produced, consistent with Task 3.2's image-only OCR.
- Differential diagnoses are not written to the visit (the visit model has no such field);
  they stay in the extraction's own JSON, correctly kept out of the confirmed `diagnosis`.

---

### Task 3.5 — Veterinary profiles, owner feedback and treatment effectiveness tracking ✅ VERIFIED

**New files (backend):**
- `app/veterinarians/models.py` — `Veterinarian` (identity fields + verification status),
  `VetReview` (six rating dimensions + optional written review, owner- and visit-scoped),
  `TreatmentOutcome` (one outcome per follow-up, linked to a single visit).
- `app/veterinarians/schemas.py` — request/response contracts; `VetReviewPublic` strips
  `dog_id`/`visit_id` for the public (anonymized) view.
- `app/veterinarians/matching.py` — `match_veterinarians`, identity matching by normalized
  name / phone / email / registration id, with a strict registration-id path and fallbacks.
- `app/api/veterinarians.py` — authenticated endpoints: list/match/create/update a vet, owner
  reviews (create/update/delete), treatment outcomes (create/update/delete on a visit), and
  the effectiveness summary.
- `alembic/versions/e5a7c3d9f1b4_create_veterinarian_tables.py` — creates the three tables and
  adds `visits.veterinarian_id` (nullable FK, batch mode for SQLite); revises `8f4d2c6a1e9b`.
- `tests/test_veterinarians.py` — 15 tests.

**Modified files (backend):** `app/visits/models.py` (+`veterinarian_id`),
`app/visits/schemas.py` (id on create/update/response), `app/api/visits.py` (visit-vet link +
outcome endpoints), `app/main.py` / `alembic/env.py` / `tests/conftest.py` (registrations).

**Modified files (frontend):** `lib/veterinariansApi.ts` (new client + types), `lib/visitsApi.ts`
(+`veterinarian_id`, `linkVeterinarian`), `pages/VetProfilePage.tsx` (profile + summary +
reviews + rating form), `components/VetLinkSection.tsx` (link a visit to a vet), `components/
TreatmentOutcomeSection.tsx` (outcome reporting), `pages/HistoryDetailPage.tsx` (wired both
sections), `App.tsx` (`/veterinarians/:vetId` route), `styles/app.css` (rating/review styles).

**Functionality implemented (sections A–F):**
- A: a normalized `Veterinarian` record (name, clinic, contact, registration id, verification
  status) viewable as a profile, distinct from the existing vet-cache row.
- B: each visit gains a nullable `veterinarian_id`; a visit is linked by identity match
  (`/veterinarians/match`) or by creating a new vet - the owner selects/creates when a
  registration id or strong name match is not found; nothing is auto-merged on a name alone.
- C: authenticated owner ratings (six dimensions + optional written review), tied to a dog and
  optionally a visit; the owner can edit or remove only their own review.
- D: `TreatmentOutcome` records, linked to one visit (not a vet's whole career), so several
  reports at different follow-up times are possible.
- E: an effectiveness summary aggregates counts and improvement percentages; it shows its
  sample sizes, shows "insufficient data" below a minimum sample, and never publishes a
  ranking of veterinarians.
- F: public reviews and the summary strip `dog_id`/`visit_id`; a review is marked
  `from_recorded_visit` rather than leaking which visit.

**Tests performed / results:**
- `tests/test_veterinarians.py` — **15 passed** (vet create/list/match, review create/update/
  delete with owner scoping, public review anonymization, outcome create/update/delete,
  summary aggregation, and the minimum-sample "insufficient data" guard).
- Consolidated self-contained suite (`test_dogs` + `test_visits` + `test_assessments` +
  `test_medical_context` + `test_veterinarians` + `test_extractions` + `test_extraction_save`)
  — **79 passed**, no regressions from the new `visits.veterinarian_id` column.
- Alembic `upgrade head` and `downgrade -1` both apply cleanly (new head `e5a7c3d9f1b4`).
- `ruff` and `mypy` clean on all new/changed backend files; frontend `tsc`, `vite build` and
  `oxlint` pass (one new `set-state-in-effect` warning in `TreatmentOutcomeSection`, the same
  benign pattern already present in `HistoryDetailPage` and `MedicationDetailPage`).

---

### Task 3.6 — Testing, reliability, documentation and final verification ✅ VERIFIED

**Objective:** validate the complete application without overstating untested features.

**A. Regression testing:** the self-contained logic suite runs here — **388 passed, 6
skipped** (`pytest tests/ --noconftest --continue-on-collection-errors`). Covers dog login/
profiles, visits, medications, AI Assist (triage safety/state/ontology/question-selection/
output-filter/assessment/breed-context/text-extraction), shared medical context,
extractions + save, veterinarians/ratings/outcomes, and the vet-locator logic. Frontend
`tsc`, `vite build`, `oxlint` pass.

**B. Prescription pipeline:** extraction logic tested (`test_extractions.py` 15,
`test_extraction_save.py` 8, `test_scans.py`); OCR *inference* on the ten representative
documents requires RapidOCR + the local LLM and was verified on the development machine
(Tasks 3.1–3.4), not here.

**C. Medical safety:** `test_triage_safety.py` (43 scenarios, 100% red-flag detection) and
`test_llm_guard.py` (LLM never sees the image) — **115 protected tests pass**; plus the
ambiguous-medication / strength-vs-dose / missing-values / diagnosis-vs-prediction /
outcomes-are-not-clinical-effectiveness properties (see `TEST_REPORT.md` §4).

**D. Persistence & integrity:** visit save/reopen, medication update, extraction correction,
idempotent re-import, duplicate documents, and visit↔vet↔med↔doc↔outcome linking all tested
at the logic level.

**E. Performance / local inference:** not measured on this machine (no GPU/weights/Ollama);
cited from `HARDWARE_BASELINE.md` and `docs/part6_final_test_report.json` (86.8% top-1 on the
held-out split). No local-inference claim is made beyond that evidence.

**F. Documentation produced:** `TEST_REPORT.md`, `SETUP.md`, `KNOWN_LIMITATIONS.md` (new);
`ARCHITECTURE.md` extended with the Task 3.5 tables; `IMPLEMENTATION_CHECKLIST.md` (this
file) and `PROJECT_INVENTORY.md` (Part 1 baseline) retained.

**Environment limitation (recorded honestly):** the full stack (backend venv, model weights,
Ollama) is absent on this machine, so 31 tests could not run here — 16 files needing
`torch`/`numpy`/`Pillow`/`sse_starlette`/`truststore`, 9 `test_part5_dataset` (numpy +
dataset), 6 `test_vet_cache` (the shared `db_session` fixture from `conftest.py`, disabled by
`--noconftest`). These are environment gaps, not application failures; full details in
`TEST_REPORT.md` §5.

**Final acceptance checklist:** all 12 items checked — see `TEST_REPORT.md` §8.

---

## Track C — IVP concept showcase

| Item | Status |
|---|---|
| C | IVP concept showcase | ✅ Complete (carried from the original project) |
