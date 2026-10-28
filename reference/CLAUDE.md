# CLAUDE.md — read this first

Guidance for any AI assistant working in this repository. This file is loaded automatically;
everything else you must open yourself.

## What this project is

A local-first web application: a user uploads a photo of a dog and gets a breed
identification from a **computer-vision pipeline**, an independent verification from a
**locally-run LLM**, an adaptive conversation about the dog's condition, a risk/urgency
assessment, and nearby veterinary clinics when professional care may be warranted.

It is decision support. It is **not** a diagnosis and not a substitute for a veterinarian.

## Before doing anything

**Read `PROJECT_STATE.md`.** It is the entry point: current status, every decision already
made, environment constraints, and the next step. Then read the relevant part's section of
`PROJECT_ROADMAP.md`.

| File | What it holds |
|---|---|
| `PROJECT_STATE.md` | **Start here.** Status, decisions, constraints, next step, workflow, deviations |
| `PROJECT_ROADMAP.md` | The 11-part plan. Each part: objective, tasks, testing, completion criteria |
| `UI_SPEC.md` | Interface design, user flow, and **binding copy rules** |
| `docs/ARCHITECTURE.md` | How the code is organised and why |
| `HARDWARE_BASELINE.md` | Measured GPU limits |
| `README.md` | Setup and troubleshooting |

## Current status

**Parts 1, 2, 3, 5, 6, 9 and 10 are complete.** Part 4 is code-complete and deliberately
deferred (view/posture classifier needs a rework, not a re-tune, confirmed on real ground
truth) — not blocking, since breed ID reads pixels directly and never consumed Part 4's
output. A user can upload a photo, see the dog found and outlined, see its coat/colour/
pattern described (body-proportion measurement mostly still doesn't work on real photos —
the Part 4 gap above), **and now see a real breed identification** — "Closest match: X
(NN%)" with ranked alternatives, calibrated, with open-set rejection, harness-verified at
86.8% top-1 on the held-out test split. The health conversation (`/triage`) and vet-clinic
finder are both built and reachable from the header nav.

**Part 6 (breed classifier) is complete** — all 12 tasks, including the `PipelineStage`
integration that makes breed ID visible end-to-end, and the optional fusion experiment
(measured, did not help, honestly reported — see `MODEL_CARD.md`). **Part 7 (breed feature
database) is next within Track A.** Two completion criteria stay open by the project
owner's own choice, not an oversight: a bigger OOD/rejection set and a ~200-photo
real-world set, both pending real photos not yet gathered.

**Track B (Parts 8-10 — LLM verification, conversational triage, vet lookup) runs in
parallel with Track A** (started 2026-09-09, alongside Part 6). **Parts 9 and 10 are both
complete**; only Part 8 remains in Track B, sequenced last by design and now genuinely
unblocked (a real classifier exists to verify against) but not yet picked up. See
`PROJECT_STATE.md` §3.4 for the decisions made alongside the split (hybrid conversation
style, GPS-first location, Mumbai as the target region). **Part 9's illness coverage was
substantially expanded 2026-09-16** — 95 conditions (was 66), 41 symptoms (was 28),
informational tier only, protected red-flag engine untouched — built and verified but not
yet committed; see `PROJECT_STATE.md` §3.7's eighth pass.

**A third, independent track, Track C, was planned and built 2026-09-14, extended
2026-09-16**: a standalone `ivp_showcase/` folder (sibling to `backend/`/`frontend/`) that
walks through Track A's image-processing stages one numbered script at a time, for
demonstration/research purposes. **Complete — see `PROJECT_ROADMAP.md`'s "TRACK C" section
and `PROJECT_STATE.md` §3.9.** All 12 numbered scripts ran end-to-end against the real
trained weights, verified on a real sample photo; the 2026-09-16 follow-up made stage 12
identify every dog in a photo, not just the ranked subject, verified on real multi-dog
photos and committed. As required throughout, it never modified anything in `backend/`,
`frontend/`, or any other existing file.

`PROJECT_STATE.md` §2.1 and §3 are authoritative — trust them over this line, which may lag.

## The one rule that must never be broken

**The LLM never sees the image.** Breed identification comes from the CV pipeline; the LLM
receives a structured `EvidencePacket` and nothing else — no bytes, no paths, no base64, no
vision models.

This keeps every claim traceable to a named measurement, keeps confidence calibrated, and
lets the classifier be replaced without re-prompting anything. It is enforced at three
levels (type, runtime, test) in `app/llm/guard.py` and `tests/test_llm_guard.py`.

If a guard test fails, **fix the calling code**. Never relax the guard.

## Three test suites that may never be skipped or deleted

1. `backend/tests/test_llm_guard.py` — the rule above. `@pytest.mark.protected`.
2. The red-flag triage safety suite — `backend/tests/test_triage_safety.py`, 43 scenarios,
   `@pytest.mark.protected`. 100% detection required.
3. The vocabulary reconciliation test — Part 7, not yet built.

## How to work on a part

`PROJECT_STATE.md` §6 defines the required five-phase workflow: **orient, plan and ask,
build, verify, record.** Follow it. In particular:

- State the plan as concrete deliverables **before** building.
- **Ask** when a decision would materially change the work; pick and document a default when
  it would not.
- Never install system software or touch anything outside this folder without asking.
- **Diagnose failures properly.** Never disable a safety mechanism to get past an error.
- **Measure rather than assume** wherever a number drives a decision.
- A part is not finished until `PROJECT_STATE.md` and `PROJECT_ROADMAP.md` are updated and
  the work is committed.

## Environment traps that will waste your time

- **Norton Antivirus intercepts TLS on this machine.** pip, npm and `huggingface_hub` fail
  with `CERTIFICATE_VERIFY_FAILED` because their bundled certificate lists lack Norton's
  root. Fix: `scripts\setup_certs.ps1`, then set `SSL_CERT_FILE` and `NODE_EXTRA_CA_CERTS`.
  **Do not use `--trusted-host`.** This will recur in Parts 3, 5 and 6 on model/dataset
  downloads.
- **That fix stopped working for `huggingface_hub`/`timm` downloads specifically, found in
  Part 6.** `huggingface_hub` now uses `httpx`, and `httpx`'s SSL verification fails
  `CERTIFICATE_VERIFY_FAILED` against Norton's interception even with `SSL_CERT_FILE` set
  *and* even with the Windows trust store appended directly into `certifi`'s own bundle -
  confirmed with a raw `ssl.create_default_context(cafile=...)` handshake test, which fails
  identically. PowerShell's `Invoke-WebRequest` reaches the exact same URL with no special
  configuration at all, because it uses Windows' native trust store and does AIA
  chain-building that a static Python-side CA bundle file cannot replicate. **The fix:
  download the weight file with PowerShell once, then load it into the model manually**
  (e.g. `safetensors.torch.load_file()` + `model.load_state_dict()`) - never call the
  `huggingface_hub`/`timm` `pretrained=True` path on this machine. See
  `backend/scripts/train_breed_baseline.py`'s `_ensure_dinov2_weights()` for a working
  pattern. Expect this to recur for every other Part 6 backbone (ConvNeXt-Tiny,
  EfficientNetV2-S) pulled through `timm`.
- **`huggingface_hub` intermittently stalls the test suite for minutes**, even with every
  weight already cached, because it revalidates each repo against the Hub over the same
  Norton-intercepted TLS connection. Symptom: `pytest` hangs partway with no output and no
  error. Fix when you only need to verify code: `HF_HUB_OFFLINE=1`. Measured: 382 tests in
  52 s offline, versus a multi-minute stall online.
- **Any other outbound HTTPS call made with `httpx` will fail `CERTIFICATE_VERIFY_FAILED`
  too, found in Part 10 when the vet-clinic finder (Nominatim/Overpass) turned out to be
  failing on every single request, not just under rate-limiting as first assumed on
  2026-09-10.** Same root cause as the `huggingface_hub` trap above, different code:
  `httpx` does not automatically honour `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` the way
  `requests` does, so `scripts/dev.ps1` setting those env vars does not help any `httpx`
  call - confirmed directly that even passing the Norton-merged bundle to `httpx` explicitly
  as `verify=` still fails identically, because the real failure is AIA chain-building, not
  a missing certificate. **The fix here: the `truststore` package** (PyPA, MIT-licensed) -
  `verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)` on the `httpx.AsyncClient`, which
  defers verification to the OS's own APIs instead of a bundled file. See
  `backend/app/vet/osm_provider.py` for the working pattern. Check every new `httpx` call
  site against a real external HTTPS endpoint before trusting it, even if `SSL_CERT_FILE`
  is set - the env var alone silently doesn't fix `httpx`.
- **Python 3.12 only.** The venv is at `backend\.venv`. 3.13 outpaces parts of the CV
  ecosystem; the installed 3.11 is the sandboxed Microsoft Store build and breaks venvs.
- **The GPU oversubscribes silently.** 6,144 MB card, **5,602 MB usable**. Windows WDDM
  spills past dedicated VRAM into system RAM instead of raising `OutOfMemoryError` — an
  oversized model loads, runs, and is an order of magnitude slower with no error. **Never
  size a model by "it didn't crash";** check `nvidia-smi`. Suspect a spill first on any
  latency regression.
- **The CV models and the LLM cannot be resident at once.** `ModelManager.gpu_lease()`
  enforces phase exclusivity. Do not bypass it.

## Commands

```powershell
.\scripts\dev.ps1      # start backend (8000) + frontend (5173) + Ollama
.\scripts\check.ps1    # full verification - must be green before a part is complete
.\scripts\setup.ps1    # first-run setup
```

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest                # all tests (~350)
.\.venv\Scripts\python.exe -m pytest -m protected   # invariant tests only
.\.venv\Scripts\python.exe -m pytest -m "not gpu"   # skip the ones that load real models
```

Part 3 measurement (re-run after changing any detection or mask threshold):

```powershell
backend\.venv\Scripts\python.exe backend\scripts\fetch_detection_fixtures.py
backend\.venv\Scripts\python.exe backend\scripts\evaluate_detection.py
backend\.venv\Scripts\python.exe backend\scripts\evaluate_detection.py --soak 50
```

Model weights download to `backend/.cache/` on first use. **Set `SSL_CERT_FILE` first** or
they fail with `CERTIFICATE_VERIFY_FAILED` (see the trap above).

## Conventions

- Backend: `ruff` (line length 100), `mypy`, `pytest`. Comments explain *why*, not *what*.
- Frontend: **no hard-coded colours** — every value comes from a token in
  `src/styles/theme.css`. No component library. That includes the canvases: the ambient
  waves and the click spark read their colours back from the document and redraw on a
  `data-theme` change, rather than baking a value in at mount.
- **Decoration never carries meaning.** The wave field, the click paw print and the paw
  cursor are all removable — everything the user must know is said in words. All three
  respect `prefers-reduced-motion`; see `UI_SPEC.md` §5.8.
- **Ambient effects render outside the content tree**, in a body-level node owned by
  `AmbientProvider`, and screens portal into it. A fixed element rendered inside
  `.container` joins its stacking context (`z-index: 1`) and paints *over* every static
  card in it, whatever its own z-index. Lowering the z-index does not fix that; moving it
  out does.
- CV stages implement `PipelineStage` and nothing else.
- **Unmeasured values are `None`, never zero and never a guess.** A missing measurement and a
  measured zero mean different things to the reasoning layer.
- **Test fixtures are generated, not committed** (80+ MB of incompressible noise). Run
  `backend/scripts/generate_fixtures.py`; `check.ps1` does it automatically when missing.
- **Boxes are normalised in the packet, pixels inside the pipeline.** `Box.to_packet` is the
  only conversion point.
- **A model's own confidence is never the measurement.** SAM's IoU estimate is a prior;
  `app/cv/masks.py` measures the mask independently, because Part 4 derives body
  proportions from that outline.
- **Masks are uint8 0/255, so coerce with `masks.as_bool` before indexing pixels with one.**
  NumPy reads a uint8 mask as *integer fancy-indexing* and silently returns the wrong
  pixels rather than raising — this was a real Part 4 bug.
- **k-means splits a solid coat by shade**, and every shade names to the same colour. Merge
  clusters by vocabulary term before reporting, or the packet claims a black dog is three
  colours and the pattern classifier calls it brindle.
- **The pose model's `id2label` is wrong for dogs.** ViTPose+ ships COCO *human* labels;
  `dataset_index=3` selects the AP-10K expert and changes what the 17 channels mean. The
  correct names are `AP10K_KEYPOINTS` in `app/cv/pose.py`.
- **Judge sharpness with `edge_sharpness`** (99th-percentile gradient magnitude, contrast
  normalised), never mean gradient energy. `Laplacian.var()` and Tenengrad measure *texture
  density*, so they call a sharp photo of a smooth-coated dog on a plain wall "out of focus".
  Part 3 re-measures quality on the detected dog with the same metric, and a marginal
  frame-level rejection is *deferred* until the dog has been located — see
  `docs/part3_detection.md`.
- Expected outcomes (no dog in the photo) call `context.abort(reason)` — they are results,
  not exceptions.
- The Evidence Packet is defined once in `app/schemas/evidence.py`; the JSON Schema and the
  frontend TypeScript types are **generated** from it. Never hand-edit
  `frontend/src/types/evidence.ts`.
- Migrations go through Alembic, never `create_all()`.
- **Every error response carries user-facing copy**: `{"detail": {"code", "message"}}`, where
  `message` is a sentence for a person. `app/main.py` converts the responses FastAPI and
  Starlette author themselves. A response without a `message` becomes generic copy on the
  user's screen, which `UI_SPEC.md` §7 forbids.
- **Only `session_store.save` may create a session directory.** Anything derived — the
  overlay, and whatever later parts add — writes only if the directory still exists.
  Otherwise a background pipeline can put a photo back on disk *after* the user pressed
  delete, which breaks the ephemeral-data promise.
- **The CV models are stubbed in every test** by an autouse fixture in `tests/conftest.py`;
  opt out with `@pytest.mark.real_models`. When a test needs a different model, patch the
  *module-level* `model_manager` name, not the manager instance's method — monkeypatch
  restores an instance method as an instance attribute, which then shadows the class
  permanently and silently disables stubbing for the rest of the session.

## Never do these

- Give the LLM the image, or use a vision model.
- Let the LLM decide triage urgency unilaterally — a deterministic red-flag engine sets a
  floor it may escalate above but never below (roadmap §5.5).
- Write UI copy asserting a definitive breed ("This is a Beagle") or a diagnosis. See
  `UI_SPEC.md` §7 for the binding rules.
- Copy AKC/FCI breed standard prose into the database — store structured attributes in your
  own words. Facts are not copyrightable; prose is.
- Introduce AGPL-licensed dependencies (e.g. Ultralytics YOLO). This project is on the
  Apache path deliberately — roadmap §4.1.
- Commit model weights, datasets, or uploaded images.
