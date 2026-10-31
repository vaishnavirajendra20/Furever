# ARCHITECTURE — Dog Health AI Application (N085/N091)

**Scope:** the application's structure, the local AI + OCR pipeline, and the data flow,
as actually built. The governing plan is `PROJECT_STRUCTURES.txt`; this file describes the
code and the local-AI decisions behind it.

**Last updated:** Task 3.1 (on-device AI + OCR architecture). Extended by Task 3.6.

---

## 1. What this application is

A local-first web app (FastAPI + React/TypeScript/Vite, SQLite) that helps a dog owner:

1. Identify a dog's breed from a photo (computer-vision pipeline).
2. Run an adaptive symptom conversation with a risk/urgency assessment (AI Assist).
3. Keep a per-dog medical record — veterinary visits, medications, documents — with
   authentication so one dog's records never appear in another's account.
4. (Part 3) Import veterinary documents (prescriptions, discharge summaries) by
   photographing or uploading them, OCR them locally, and convert them into structured
   records for review.

Everything AI-related runs **on-device**: the CV models, the LLM, the embeddings, and the
OCR all execute on the local machine. The only outbound network calls are the vet-locator's
OSM/Nominatim/Overpass lookups (Part 10, gated by explicit user consent).

## 2. The one architectural rule that matters

**The LLM never sees an image.** Breed identification is the CV pipeline's job; the
reasoning layer receives only structured facts. This is enforced at three levels:

| Level | Mechanism | Where |
|---|---|---|
| Type | The LLM client accepts prompts built from structured data; there is no code path from image storage to a prompt builder. | `app/llm/client.py` |
| Runtime | Every outbound LLM payload is recursively scanned for image bytes, `data:image/` URIs, base64 blobs, image paths and multimodal keys; vision-model tags are refused at construction. | `app/llm/guard.py` |
| Test | A protected test that must never be skipped or deleted. | `tests/test_llm_guard.py` |

This rule also shapes Part 3: OCR (which *must* see the image) and interpretation (which
*must not*) are deliberately separate stages — see §6.

## 3. The two domains

```text
  CV DOMAIN  (sees pixels)               |  REASONING DOMAIN  (never sees pixels)
  --------------------------------------- | ----------------------------------------
  detector → segmenter → pose → breed     |  OllamaClient (text-only, guard-checked)
  produces structured measurements        |  triage knowledge base + LLM phrasing
                                          |  embeddings (nomic-embed-text)
```

### 3.1 CV domain — breed identification (inherited from IVP)

All local, served by `transformers`/`timm` on CUDA. Stages run in a phase-exclusive GPU
lease (`app/pipeline/model_manager.py`) because the CV stack and the LLM cannot be VRAM
resident at once (§7).

| Stage | Model | Purpose |
|---|---|---|
| Detect | `PekingU/rtdetr_r50vd_coco_o365` (Apache-2.0) | find the dog(s), box them |
| Segment | `facebook/sam2.1-hiera-tiny` (Apache-2.0) | isolate the dog from the background |
| Pose | `usyd-community/vitpose-plus-base`, AP-10K expert | 17 landmarks, view/posture gates |
| Depth | `depth-anything/Depth-Anything-V2-Small-hf` | **built but disabled** (gated, off by default) |
| Breed | `convnext_tiny_finetuned.pt` (in `models/breed_classifier/`) | 120-breed classifier, 86.8% top-1, ECE 0.029, OOD AUROC 0.982 |

Model choices and their measurements are documented in `MODEL_CARD.md` and
`HARDWARE_BASELINE.md`. The active 4-phase, 24-part continuation plan is in
`PROJECT_PLAN.md`; the cross-device status is in `PROJECT_STATE.md`.

### 3.2 Reasoning domain — the local LLM

Ollama runs locally at `http://127.0.0.1:11434`. The client (`app/llm/client.py`) is a
thin wrapper whose every call passes through `app/llm/guard.py`. JSON-schema-constrained
output (`format_schema`) is already established as the project's extraction pattern.

| Model | Used for | Pulled locally |
|---|---|---|
| `qwen2.5:3b-instruct-q4_K_M` | triage question selection, explanation generation, free-text symptom extraction | ✅ |
| `nomic-embed-text` | semantic retrieval over the 95-condition knowledge base | ✅ |
| `qwen2.5:7b-instruct-q4_K_M` | `ollama_model` default (Part 8's reserved setting) | ❌ (never pulled — ~4.7 GB, tight against VRAM) |

The triage engine (`app/triage/`) is a deterministic rule base (41-symptom ontology,
red-flag engine, urgency floor) with the LLM used **only** to phrase explanations and to
map free text onto the fixed symptom ontology. Urgency/red-flags are computed by
deterministic code first and can never be lowered by the LLM.

## 4. The medical-record layer (added in Part 2)

On top of the inherited app, Part 2 added per-dog accounts and a shared medical record:

- `app/dogs/` — `Dog` model (UUID `id`, `login_id`, salted password hash, profile fields),
  PBKDF2-HMAC-SHA256 + HMAC-signed bearer tokens, and `get_current_dog` (the auth
  dependency every dog-scoped route resolves against).
- `app/visits/` — `VeterinaryVisit`, `VisitDocument` (durable on-disk storage, content-hash
  dedup), `VisitAuditEntry`.
- `app/medications/` — per-dog medication records with `status` and `verification_status`.
- `app/assessments/` — saved AI assessments (structurally distinct from a visit's confirmed
  diagnosis: `source="ai_assessment"`, `verification_status="unconfirmed"`).
- `app/assessments/context.py` — `gather_dog_context`, the single shared medical context
  handed to AI Assist (profile, recent visits, current medications, recent assessments),
  every fact carrying `source` + `verification_status`.
- `app/veterinarians/` (added in Part 3, Task 3.5) — `Veterinarian` (identity + verification
  status), `VetReview` (owner ratings, owner- and visit-scoped), `TreatmentOutcome` (per
  follow-up, linked to one visit). `VeterinaryVisit.veterinarian_id` links a visit to a
  normalized profile; `app/veterinarians/matching.py` matches identified veterinarians to
  existing records by registration id first, then name/phone/email. Public reviews and the
  effectiveness summary strip `dog_id`/`visit_id`; the summary is owner-reported only,
  shows its sample sizes, and refuses to summarize below a minimum sample — no ranking.

Isolation is enforced at the data-access layer: every route resolves the dog from the
signed token; no route accepts a client-supplied dog id.

## 5. Authentication and data isolation

Each dog is its own login identity (`login_id` + password). Login issues a signed bearer
token; `get_current_dog` verifies it and loads the dog. All dog-scoped tables carry a
`dog_id` foreign key, and each `_get_owned_*` helper 404s on cross-dog access rather than
returning another dog's row.

## 6. Part 3 — document recognition vs. document interpretation

Task 3.1 establishes the architecture that Tasks 3.2–3.4 build on. The key separation
(requirement 4) is:

```text
document image  ──OCR──▶  plain text  ──LLM (local)──▶  structured fields  ──review──▶  records
   (pixels)                (text only)    JSON-schema         (owner confirms)     (visits/
                                                                                    meds)
```

**OCR converts pixels to text. The LLM interprets text into structure. They are never the
same step**, and only OCR is allowed to see the image.

### 6.1 OCR — selected and tested: RapidOCR (PaddleOCR PP-OCR on ONNX Runtime)

Evaluation (Task 3.1 requirement 5) considered, against the existing platform (Windows 11,
Python 3.12, FastAPI backend, local-first, numpy ≥2.0, opencv-headless already present):

| Candidate | Verdict |
|---|---|
| **RapidOCR** (PP-OCR models on ONNX Runtime) | **Selected.** Same PP-OCR models as PaddleOCR, but the ONNX-Runtime packaging avoids the heavy `paddlepaddle` dependency (finicky on Windows, conflicts with numpy 2.x). CPU-only inference — no GPU contention with the CV stack. |
| Full PaddleOCR | Rejected: `paddlepaddle` dependency tree is heavy and known-fragile on Windows/numpy-2.x. |
| ML Kit Text Recognition | Rejected: Google's on-device OCR is an Android/iOS SDK; not usable in-process in this Python backend. |
| Tesseract | Rejected: needs a separate native binary install; PP-OCR models measure better on the mixed-case printed medical text this app ingests. |

**Tested** (`backend/scripts/ocr_test.py`): a synthetic printed prescription was rendered
and run through RapidOCR. All 14 lines recovered, per-line confidence **0.976–1.000**
(clinic name, address/phone, veterinarian name, date, patient, diagnosis, both medications
with strength and instructions, follow-up date). The models are
`PP-OCRv6_det_small.onnx` / `ch_ppocr_mobile_v2.0_cls_mobile.onnx` /
`PP-OCRv6_rec_small.onnx`, downloaded once and cached locally — no network at inference.

**Handwriting is NOT claimed.** PP-OCR models are trained primarily on printed text.
Handwritten prescriptions (especially medication names, decimal points, concentrations,
doses) are treated as uncertain until confirmed — see §6.3 and Task 3.2's handwriting rules.
Printed-text capability is what was measured; handwriting capability has not been and will
not be assumed.

### 6.2 Interpretation — the local LLM converts OCR text into structure

**Evaluated** (`backend/scripts/llm_extract_test.py`): the OCR text above was fed to the
already-pulled `qwen2.5:3b-instruct-q4_K_M` with a JSON schema (the same
`format_schema` path `OllamaClient.generate` uses). Result:

- Veterinarian, clinic, address, phone, dates, patient name, diagnosis, follow-up — all
  extracted correctly.
- Medications: both recovered, **strength correctly separated from dose**
  (`"250 mg"` strength vs `"one tablet"` dose), and the ear-cleaner's `strength` correctly
  returned `null` (120 ml is a volume, not a concentration).
- **No fabrication:** the one field not clearly present (`patient_age`) was reported in
  `uncertain_fields`, not invented.

**Conclusion:** the existing local model *can* reliably convert OCR text into structured
medical records. Two things to note, both handled by the Task 3.3 review screen rather than
by switching models:

- Fine field boundaries can drift (the model merged "one tablet" + "twice daily" into
  `dose` on one medication, and put "for 10 days" into `frequency`). The *information* is
  correct; the *partitioning* is imperfect. This is exactly what owner review + manual
  correction exists for (master prompt Rule 6: extraction ≠ verification).
- The 7B model was not needed — 3B is the smallest model already measured reliable at
  free-text extraction, and it handled structured extraction here too.

### 6.3 Safety posture (unchanged from Part 2)

- Unknown fields stay `null` — never invented (Rule 5).
- A medication's **strength is never confused with its dose**.
- Extracted-but-unverified text stays unverified until the owner confirms it on the review
  screen; nothing becomes a "verified prescription" without confirmation (Rule 6).
- Every saved fact carries `source` + `verification_status` provenance (Rule 7).
- The deterministic triage urgency floor and red-flag engine are untouched by any of this.

## 7. Hardware and platform requirements

| Component | Specification |
|---|---|
| CPU | Intel Core i7-11800H (8c/16t) |
| GPU | NVIDIA GeForce RTX 3060 **Laptop**, 6144 MiB VRAM (≈5,602 MB usable) |
| RAM | ~15.7 GB |
| OS | Windows 11 |
| Python | 3.12 (3.13/3.11 present; 3.11 is the broken sandboxed Store build) |
| Runtime | PyTorch 2.x + CUDA; Ollama; onnxruntime (OCR) |

Two constraints shape every decision:

- **6 GB VRAM is the dominant limit.** The CV stack and the LLM cannot be resident at once,
  so they run under a phase-exclusive GPU lease. The 7B target LLM was deliberately not
  pulled; 3B fits comfortably.
- **The GPU oversubscribes silently.** Windows WDDM lets CUDA spill past dedicated VRAM
  into system RAM — a model that "didn't crash" may be spilling and running slowly. Size by
  `nvidia-smi`, not by absence of an OOM error. OCR is CPU-only precisely so it never adds
  GPU pressure.

## 8. Inherited IVP documentation (now restored in-repo)

The original project's documentation was copied into this repo so the working tree is
self-contained and no file is read from `E:\IVP`:

- Root: `PROJECT_PLAN.md`, `PROJECT_STATE.md`, `MODEL_CARD.md`,
  `HARDWARE_BASELINE.md`, `DATASET_CARD.md`, `UI_SPEC.md`, `IDEA.md`, `README.md`.
- `docs/`: `ARCHITECTURE.md` (the inherited IVP architecture), `part3_*`, `part4_*`,
  `part5_*`, `part6_*`, `pose_bakeoff.md`, `quality_calibration.md`, and the eval
  reports/figures.

Some implementation comments and older documents describe the original IVP project and
its Track A/B/C history. They explain why certain CV/model choices exist, but they do not
override the current product roadmap. Use `PROJECT_PLAN.md` and `PROJECT_STATE.md` for
active street-dog registry work. This file remains the current project's architecture
reference; `docs/ARCHITECTURE.md` is a historical detailed architecture note.

## 9. Data flow (as built)

```text
Browser (5173)
   |  fetch /api/*
   v
Vite dev proxy  ->  FastAPI (8000)
                     |  /dogs/*          auth + profile
                     |  /visits/*        visit records + documents (durable)
                     |  /medications/*   medication records
                     |  /assessments/*   saved AI assessments
                     |  /triage/*        symptom conversation
                     |  /scans/*         document scanning (OCR, Part 3)
                     |  /vet/*           clinic lookup (OSM, consent-gated)
                     |
                     +-- SQLite via SQLAlchemy (Alembic-only migrations)
                     +-- Ollama (11434), text-only, guard-checked
                     +-- (Part 3) RapidOCR, CPU, on the uploaded document's bytes
```

Analysis images are ephemeral (`data_dir`, TTL-swept); registry reference/evidence photos
live in the separate durable `registry_media_dir`, and preserved veterinary documents live
in the durable `documents_dir` (neither durable root is swept). All derive paths from UUIDs, never from
client filenames.
