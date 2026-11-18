# ARCHITECTURE

**Scope:** how the code is organised and why. The active plan lives in `PROJECT_PLAN.md`;
the cross-device status lives in `PROJECT_STATE.md`; this file describes the architecture
and historical implementation conventions.

**Last updated:** 2026-10-31. For current implementation status and the merged 24-part
roadmap, use the root `PROJECT_STATE.md` and `PROJECT_PLAN.md`.

**Coverage note:** sections 1-10 below describe Track A through Part 3 in detail and
predate Parts 4-8. Part 4 is deferred (code-complete but not accuracy-gated - see
`PROJECT_STATE.md` §3.2) and Part 5 (the breed dataset/harness) has its own
`DATASET_CARD.md` rather than an architecture section here. Sections 11-12, added now,
cover Track B (Parts 9-10), which is complete. `PROJECT_STATE.md` is the authoritative,
continuously-updated source for anything this file hasn't caught up to yet.

---

## 1. Layout

```text
E:\IVP\
├── backend/
│   ├── app/
│   │   ├── api/            HTTP routes: health, analysis, pipeline (Track A);
│   │   │                   triage, vet (Track B)
│   │   ├── db/             SQLAlchemy engine, session, declarative base
│   │   ├── cv/             Model wrappers and geometry: detector, segmenter, masks,
│   │   │                   crops, subject selection, COCO vocabulary        (Track A)
│   │   ├── imaging/        validation, normalize, metrics, thresholds       (Track A)
│   │   ├── llm/            Ollama client + the image-isolation guard - the one hard
│   │   │                   boundary between the two domains (section 2)
│   │   ├── pipeline/       Stage contract, context, runner, progress, stages/ (Track A)
│   │   ├── triage/         Symptom ontology, red-flag rules, the LLM-adaptive
│   │   │                   conversation, the veterinary knowledge base + semantic
│   │   │                   retrieval, mock verification results          (Track B, §11)
│   │   ├── vet/            OSM-backed clinic lookup: provider, geocoding/search,
│   │   │                   opening-hours parsing, ranking, caching        (Track B, §12)
│   │   ├── schemas/        evidence.py (the CV/LLM contract), triage.py, verification.py,
│   │   │                   vet.py
│   │   ├── services/       analysis_service, triage_service - each orchestrates one
│   │   │                   domain's requests
│   │   ├── storage/        session_store - ephemeral images + TTL sweeper
│   │   ├── config.py       pydantic-settings
│   │   ├── logging_config.py
│   │   └── main.py         FastAPI app
│   ├── alembic/            Migrations (baseline; vet_geocode_cache/vet_clinic_search_cache)
│   ├── scripts/            export_schema, vram_benchmark, generate_fixtures,
│   │                       calibrate_thresholds, fetch_detection_fixtures,
│   │                       evaluate_detection, fetch/preprocess_breed_dataset,
│   │                       evaluate_breed_classifier
│   ├── tests/fixtures/     generated/ (quality) + formats/ (decoding) + small hand-authored
│   │                       Python modules (mock_verification, triage_scenarios - Track B)
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── components/     Dropzone, PreviewConfirm, AnalysingProgress, RejectionNotice,
│       │                   QualityReport, Header, UrgencyBadge, ClinicList, ...
│       ├── hooks/          useTheme, useAnalysis (Track A flow), useTriage, useVetLocator
│       ├── lib/            api client, downscale, triageApi, vetApi
│       ├── pages/          UploadPage, ResultPage (Track A); TriagePage (Track B, standalone
│       │                   until Part 11 joins it to a real breed result)
│       ├── styles/         theme.css (tokens), app.css (components)
│       └── types/          evidence.ts - GENERATED, do not edit
├── shared/
│   └── evidence_packet.schema.json   Generated from Pydantic; source for TS types
├── fixtures/part5/         Frozen breed-dataset splits (Track A, Part 5)
├── scripts/                setup.ps1, setup_certs.ps1, dev.ps1, check.ps1
├── certs/                  Machine-local CA bundle (gitignored)
└── docs/
```

## 2. The two domains and the boundary between them

The system has one boundary that matters more than any other:

```text
  CV DOMAIN  (sees pixels)          |   REASONING DOMAIN  (never sees pixels)
  ---------------------------------- | ----------------------------------------
  PipelineContext                    |   EvidencePacket
    .source_path   <- image on disk  |     structured measurements only
    .artifacts     <- masks, tensors |     no bytes, no paths, no base64
    .packet ------------------------>|   OllamaClient
                                     |     guard runs on every payload
```

`PipelineContext` holds pixels. `EvidencePacket` does not. Only the packet crosses over.

Three independent mechanisms enforce this, because one would eventually be bypassed:

| Level | Mechanism | Where |
|---|---|---|
| Type | The LLM layer accepts packets, not contexts. No code path connects image storage to the prompt builder. | `app/llm/client.py` |
| Runtime | Every outbound payload is recursively scanned for image bytes, `data:image/` URIs, base64 blobs, image paths and multimodal keys. Vision model tags are refused at construction. | `app/llm/guard.py` |
| Test | `tests/test_llm_guard.py`, marked `@pytest.mark.protected`. Also asserts structurally that the packet schema has no image-bearing field. | `backend/tests/` |

`scripts/check.ps1` runs the protected tests a second time, on their own, so a failure
cannot be lost in the noise of a full suite run.

## 3. The pipeline contract

Every CV stage implements `PipelineStage` and nothing else:

```python
class PipelineStage(ABC):
    name: str            # id, appears in logs and stages_completed
    label: str           # plain-English label shown in the UI
    version: str
    requires: Sequence[str]
    provides: Sequence[str]
    needs_gpu: bool

    def run(self, context) -> context: ...   # required
    def warmup(self) -> None: ...            # optional
    def release(self) -> None: ...           # optional
```

Conventions every stage follows:

* **Write `None`, never a placeholder.** An unmeasurable value must be distinguishable
  from a measured zero, or the reasoning layer draws conclusions from noise.
* **Abort, do not raise, for expected outcomes.** "No dog in this photo" is a result.
  Call `context.abort(reason)`; later stages skip themselves automatically.
* **Release GPU memory in `release()`.** With 6 GB this is not housekeeping (section 4).

## 4. GPU memory: the constraint that shapes everything

Measured baseline (`HARDWARE_BASELINE.md`): **5,602 MB usable** of 6,144 MB before the
allocation spills.

Two findings from Part 1 that later parts must respect:

**a) The LLM and the CV stack cannot coexist.** A 7B Q4 model needs 5,200-5,600 MB; the CV
stack needs 2,500-3,500 MB. `ModelManager.gpu_lease()` therefore serialises them: the CV
phase takes the lease, runs, releases everything, verifies VRAM came back, and only then
may the LLM phase start.

**b) This GPU oversubscribes silently.** Windows WDDM lets CUDA spill past dedicated VRAM
into shared system memory over PCIe. An oversized model does **not** raise
`OutOfMemoryError` - it loads, runs, and is dramatically slower. During the Part 1
benchmark torch cheerfully claimed to hold 12,928 MB on a 6,144 MB card.

The practical rule: **never size a model by "it didn't crash."** Check device-side usage
via `nvidia-smi`, which `device_summary()` surfaces on `/health`. Treat any sudden latency
regression as a suspected spill before looking anywhere else.

## 5. Data flow, as built

```text
Browser (5173)
   |  fetch /api/*
   v
Vite dev proxy  ->  FastAPI (8000)
                       |
                       +-- /health      dependency status, including device summary
                       +-- /version
                       +-- /pipeline/stages   the UI's stage list
                       +-- /analysis          upload, poll, SSE progress, delete
                       |
                       +-- SQLite via SQLAlchemy (Alembic-managed)
                       +-- Ollama (11434), text-only, guard-checked
```

The frontend holds no absolute backend URL - everything goes through `/api`, so the same
build works behind a reverse proxy in Part 11.

## 6. Schema generation

The Evidence Packet is defined once, in Python:

```text
app/schemas/evidence.py  (Pydantic, source of truth)
        |  backend/scripts/export_schema.py
        v
shared/evidence_packet.schema.json
        |  npm run generate:types
        v
frontend/src/types/evidence.ts  (generated, never hand-edited)
```

`check.ps1` runs `export_schema.py --check`, which fails if the committed schema is stale.
Backend and frontend therefore cannot silently disagree about the packet's shape.

## 7. Environment notes specific to this machine

**Python 3.12, not 3.11.** The roadmap specified 3.11. Python 3.11 is present but is the
Microsoft Store build (`WindowsApps\...`), which is sandboxed and unreliable for
virtualenvs and native packages. 3.12 is a normal installation with full PyTorch support.

**Norton intercepts TLS.** Norton Antivirus terminates HTTPS and re-signs it with "Norton
Web/Mail Shield Root". Windows trusts that root, so browsers work - but pip, npm and
`huggingface_hub` all ship their own bundled certificate lists that do not include it, and
fail with `CERTIFICATE_VERIFY_FAILED`.

`scripts/setup_certs.ps1` exports the Windows trust store to `certs/ca-bundle.pem` and
points pip and npm at it. `dev.ps1` and `check.ps1` also set `SSL_CERT_FILE`,
`REQUESTS_CA_BUNDLE` and `NODE_EXTRA_CA_CERTS`.

This matters well beyond Part 1: **Parts 3, 5 and 6 download models and datasets** through
`huggingface_hub` and `torch.hub`, which will fail the same way unless those variables are
set. Verification is never disabled - the real root is added instead.

## 8. The analysis request (Part 2, extended in Part 3)

```text
POST /analysis  (multipart)
   |
   +-- validate_upload()      magic bytes, size, format        -> 422 with a specific code
   +-- normalise()            EXIF orientation, strip GPS,
   |                          RGB, working + 1024px analysis    -> 422 if corrupt
   +-- session_store.save()   uploads/<analysis_id>/
   +-- create AnalysisJob, open the progress queue
   +-- asyncio.create_task ----------------------------------> background
   |                                                              |
   +-- 202 { analysis_id }                          PipelineRunner.run()
                                                        QualityStage
                                                        DetectionStage
                                                        SegmentationStage
                                                        SubjectQualityStage
                                                            |
GET  /analysis/{id}/progress   <---- SSE ---- progress_channel
GET  /analysis/{id}            ---- state + EvidencePacket
GET  /analysis/{id}/overlay    ---- the analysed photo, dog outlined (PNG, no-store)
POST /analysis/{id}/subject    ---- re-run about a different dog; 202, same id, new run
DELETE /analysis/{id}          ---- deletes images and job
```

**Two runs can share one analysis id.** `POST /subject` starts a second pipeline over the
same id rather than resuming from the detection: it is a second or two of GPU work, every
stage after the choice depends on it, and a resume would be a second code path producing a
packet meant to be identical. One path, one result.

That makes run identity matter. `AnalysisService` holds a token for the newest run per
analysis, and a run that is no longer current publishes nothing, closes no stream and
stores no result. Without it, two quick subject switches let the first run's ending close
the second run's progress stream: the client was told "finished", read back `state:
"running"`, and showed an error for a healthy analysis. The frontend guards the same case
from its side by treating `running` as "not finished yet" rather than as an outcome.

**Deletion must stick, even mid-run.** `delete` drops the run token, and only
`session_store.save` may create a session directory - every derived write checks that the
directory still exists. Both halves are needed: the pipeline's overlay write used to create
its own directory, so pressing "Delete this photo" while the analysis ran put a picture of
the user's dog back on disk moments after the deletion returned 204.

**Validation is synchronous, the pipeline is not.** A corrupt file is the user's problem to
fix right now, so it comes back immediately with a specific message rather than as a job to
poll. The pipeline is backgrounded because it is under a second today and will be several
seconds of GPU work by Part 6 — building the async path now means later stages plug in
without reshaping the API.

**Every failure carries user-facing copy.** Responses leave this application as
`{"detail": {"code", "message"}}`, where `message` is a sentence written for a person, and
the frontend renders it verbatim. FastAPI's own error responses do not use that shape -
validation errors are a list of field errors, and Starlette's 404 detail is the bare
string `"Not Found"` - so `app/main.py` converts them, and an unhandled exception gets a
handler too. Anything that reaches the browser without a `message` becomes generic copy on
a user's screen, which `UI_SPEC.md` §7 forbids.

The frontend closes the same gap from its side (`lib/api.ts`): a body it cannot parse is
not a reason to show the user a stack-trace-shaped sentence. A 502/503/504 - what the Vite
dev proxy returns when the backend is not running - says so in those words.

**Two kinds of "no", deliberately distinguished:**

| Outcome | Response | Meaning |
|---|---|---|
| File cannot be decoded | `422` + code | An error. The upload is unusable. |
| Photo fails the quality gate | `200`, `state: "rejected"` | A *successful analysis with a negative result*. The pipeline worked. |

Conflating them would make the frontend treat a blurry photo as a server fault.

### 8.1 Quality metrics

`app/imaging/metrics.py` measures; `app/imaging/thresholds.py` interprets. They are separate
because thresholds are calibrated data and the metrics are not.

Three findings from Part 2 that later stages should inherit:

**Sharpness is judged by `edge_sharpness`, not by mean gradient energy.** `Laplacian.var()`
and Tenengrad average over the whole frame, so what they actually measure is *texture
density*. That produced two distinct false rejects: a sharp but hazy image (low contrast
suppresses derivatives) and a sharp but flat-shaded one (few textured pixels to average).
`edge_sharpness` — the 99th-percentile gradient magnitude, normalised by contrast — asks
whether any genuinely sharp edge exists, which survives both. **Part 3 re-measures quality on
the detected dog; use this metric.** It is also the direct answer to the "smooth-coated black
dog on a plain background" problem the roadmap predicted for this stage.

**A metric can only be as good as the fixtures that test it.** Every generated fixture
carried heavy fine grain, so no sharp-but-low-texture case existed, and the weakness above
was completely invisible at 92.5% calibration accuracy. Driving the real UI found it in one
attempt. **A high score against fixtures you generated yourself is not evidence of
generalisation.**

**Reject and degrade are separate tiers.** Rejecting too aggressively is worse than analysing
a mediocre photo: a refused user leaves, a warned user still gets a result. So reject
thresholds sit where a human would agree the photo is hopeless, and everything else proceeds
with a caveat recorded in the Evidence Packet.

Calibration lives in `backend/scripts/calibrate_thresholds.py` and writes
`docs/quality_calibration.md`. It fails the build on a false reject, and on any warning
emitted for a `good` fixture — a warning that fires on everything teaches users to ignore
all of them.

## 9. Media storage and retention

`uploads/<analysis_id>/` holds `working.png` and `analysis.png` for one session. Paths derive
from a UUID, never from a client-supplied filename, so no traversal surface exists.

Deletion happens three ways: the user's explicit control, the TTL sweeper running in the
background, and a sweep at startup (a crash must not leave sessions behind — "ephemeral" has
to survive process death to mean anything).

Registry reference and evidence photos are different data. They live under
`registry_media/references/<photo-uuid>.png` (configurable with `IVP_REGISTRY_MEDIA_DIR`),
never under `uploads/`, and are written atomically as metadata-free PNGs. The analysis
sweeper only walks the session root, so it cannot delete registry media. Public photo serving
revalidates the generated key and returns an explicit unavailable response if the file is
missing; it never serves a caller-supplied path. Use
`backend/scripts/repair_registry_media.py` to audit/migrate legacy `uploads/registry/*`
records and, after review, remove old unreferenced durable files. Backups must include the
durable registry-media directory and the database together; restore is valid only when both
are restored as a pair.

## 10. Conventions

* Backend: `ruff` (line length 100), `mypy`, `pytest`. Google-style docstrings on anything
  non-obvious. Comments explain *why*, not *what*.
* Frontend: no hard-coded colours - every value comes from a token in `theme.css`. No
  component library; the surface area does not justify one.
* Tests: `@pytest.mark.protected` for invariant tests, `gpu` for tests needing CUDA,
  `ollama` for tests needing a running LLM.
* Migrations: always through Alembic, never `create_all()`.

---

## 11. The CV stages (added in Part 3)

`app/cv/` holds everything that touches a model, a mask or a box; `app/pipeline/stages/`
holds the decisions. The split is what lets a stage be tested without a GPU: the detection
and segmentation logic is covered by fast tests with stub models, and the models themselves
are measured by `backend/scripts/evaluate_detection.py` against a labelled fixture set.

Design reasoning and known limitations: [`part3_detection.md`](part3_detection.md).
Generated results: [`part3_measurements.md`](part3_measurements.md).

**Conventions later parts inherit:**

**Boxes in the packet are normalised**, as fractions of the analysis image. Pixels inside
the pipeline, fractions in the packet — so the packet means the same thing whatever
resolution the pipeline worked at, and the frontend can draw a box as percentages without
knowing the photo's size. `Box.to_packet` is the only place the conversion happens.

**A model's own confidence is never the measurement.** SAM reports an IoU estimate for its
mask; `app/cv/masks.py` ignores it and measures the mask itself. Part 4 derives body
proportions from that outline, so an outline that leaked into the background has to be
caught here or not at all.

**Quality is judged on the subject, not the frame.** The frame-level gate now *defers* a
marginal sharpness, exposure or contrast rejection rather than making it, because a sharp
dog against a dark room fails on the frame and passes on the dog. The deferred reason is
carried forward and used by whichever later stage ends the run, so a photo that is too dark
never gets told it contains no dog.

**Derived images have one owner.** Tight crop, background-suppressed crop and overlay all
come from `app/cv/crops.py`, so the margin and the fill colour cannot drift between the
image a classifier trains on and the image it is shown.

---

## 12. The reasoning domain (Part 9 - the LLM-adaptive triage conversation)

`app/triage/` is everything on the far side of the boundary in section 2 - it never touches
a pixel, only the structured facts a conversation produces. Built and tested against
hand-authored mock `VerificationResult`s (`app/triage/mock_verification.py`) ahead of Part
6/7/8 finishing, per the Track A/B split (`PROJECT_STATE.md` §3.4) - the frontend's setup
step (`TriagePage.tsx`) makes that mock choice explicit rather than hiding it.

**The module boundary mirrors the safety boundary.** Urgency is decided once, by
`app.triage.red_flags`, before anything LLM-adjacent runs - not as a convention, as a
structural property of the call graph:

```text
TriageSession.record_*()  ->  TriageSession.finish()  ->  TriageResult (urgency, red
                                     |                      flags, canned next steps -
                                     |                      already final here)
                                     v
                        app.triage.assessment.generate_assessment()
                                     |
                                     +-- only ever ADDS possible_explanations
                                     +-- can never touch urgency, red flags, or next steps
```

`escalate_only` (`app/triage/red_flags.py`) is the single function anything is allowed to
combine a deterministic floor with a higher-level opinion through - there is no code path
to a result below the floor it's given. Nothing in `app/triage/` currently calls it with
anything other than the floor itself (no LLM output feeds into urgency at all today), but
it exists as the one legal seam if that ever changes.

**Every LLM/embedding-adjacent call degrades to a deterministic fallback, never an
exception:**

| Call | Module | On failure |
|---|---|---|
| Pick the next question | `question_selector.py` | Falls back to the fixed ontology order (`TriageSession.pending_question`) |
| Extract symptoms from free text | `text_extraction.py` | Returns `{}` - the conversation proceeds as if nothing was typed |
| Generate possible explanations | `assessment.py` | Falls back to the knowledge base's own matched entries, verbatim |
| Semantic condition search | `embeddings.py` | Returns `[]` - exact-ID matching (below) is unaffected |

**The knowledge base (`conditions.py`) is retrieval, not training.** 62 canine conditions,
each written in this project's own words from public veterinary references - facts
gathered, never prose copied, the same image-isolation rule in `PROJECT_PLAN.md` applies to breed-standard
content. Two independent retrieval paths feed `assessment.py`, merged additively (exact
matches first, semantic matches filling remaining slots, never duplicating or reordering):

* **Exact match** (`matching_conditions`) - a condition's `associated_symptom_ids` overlap
  with the session's reported ontology symptom IDs. Free, deterministic, no network call.
* **Semantic match** (`embeddings.py`) - `nomic-embed-text` (a real embedding model, served
  locally by Ollama) embeds the knowledge base once per process and an owner's free text
  per query; cosine similarity surfaces a condition even when the owner's own wording never
  touches a fixed symptom ID. Additive only - see the failure table above.

**Free text can raise urgency, through exactly one audited path.**
`app.triage.text_extraction` maps an owner's own words onto the real symptom ontology
(validated against the ID list, same as every other controlled vocabulary in this
project), and `TriageSession.add_extracted_answers` merges the result in *monotonically* -
it can add a fact (including a red flag) the fixed question flow hasn't reached yet, or
fill a gap, but it can never downgrade a symptom already confirmed present. A red flag
named only in free text reaches `EMERGENCY_NOW` exactly as if it had been ticked, because
by the time `red_flags.py` runs, it is an ordinary `TriageAnswer` - not a second,
LLM-influenced path to a verdict.

**Model choice is its own setting, deliberately not shared with Part 8's.**
`settings.triage_llm_model` (currently `qwen2.5:3b-instruct-q4_K_M`) is separate from
`settings.ollama_model` (Part 8's future setting, still at the roadmap's 7B default) so
Part 9's choice can never quietly become Part 8's. Measured, not assumed: `qwen2.5:0.5b`
was tried first and failed specifically at free-text extraction (missed clear symptoms,
hallucinated red flags on symptom-free text) - 3B was the smallest model that measured
reliably. `OllamaClient.embed()` (`app/llm/client.py`) is the newer of the two methods on
that client, added alongside `generate()` for the embedding calls above, and routed through
the same `app.llm.guard` image-isolation check.

## 13. Vet location services (Part 10)

`app/vet/` mirrors `app/triage/`'s shape: a `LocationProvider` protocol
(`provider.py`) with one real implementation (`osm_provider.py`, Nominatim + Overpass),
kept separate so a future provider swap (Google Places, the roadmap's named escape hatch)
is contained. Also built and tested independently of Track A, per the same Track A/B split.

**Two things learned only by running this against the real public services, not by
reasoning about the API docs:**

* Overpass's public instance returns `406 Not Acceptable` for a request with no `Accept`
  header at all - httpx sends none by default. Fixed with an explicit header on the client.
* The same shared public instance rate-limits under sustained use (observed as
  inconsistent `406`/`429` responses) - handled by the existing retry/backoff and a
  graceful `503` with a specific message, exactly the failure-mode design the roadmap
  called for. Lesson recorded for future work on this part: don't manually hammer the live
  instance during development; the mocked suite (`httpx.MockTransport`, no new dependency)
  is what should absorb iteration, and `tests/test_vet_live.py` should run sparingly.

**Coordinates never sit in a URL beyond the one Overpass call that needs them.**
`POST /vet/clinics` takes a JSON body, not `GET ?lat=&lon=`, specifically so this
application's own access logs and browser history never carry them either. The same
rounding (`app/vet/geo.py::round_coordinate`, ~100 m precision) is applied client-side
before the request leaves the browser and server-side again before it reaches Overpass or
the cache key.

**Caching is a real Alembic-migrated table** (`vet_geocode_cache`,
`vet_clinic_search_cache` - migration `5fdd28feb7ee`), the project's first ORM-backed
tables since Part 1's empty baseline. Tests use a `db_session` fixture
(`tests/conftest.py`) built with `Base.metadata.create_all()` against a throwaway
in-memory database - deliberately different from production's Alembic-only rule, justified
because a disposable per-test schema needs only the current table shape, not migration
history. Part 7's breed database will want the same fixture.
