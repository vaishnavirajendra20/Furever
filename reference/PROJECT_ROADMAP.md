# PROJECT ROADMAP — AI-Assisted Dog Identification & Veterinary Support Web Application

**Status:** Master planning document. No implementation has begun.
**Created:** 2026-08-28
**Workspace:** `E:\IVP`
**Document version:** 1.0

> This file is the source of truth for the project. Each development session begins with
> "Start Part N" and this document defines exactly what Part N must accomplish, what it
> depends on, and what must be true before moving on.

**Companion documents — read `PROJECT_STATE.md` first:**

| File | Purpose |
|---|---|
| **`PROJECT_STATE.md`** | **The cold-start entry point.** What has actually been built, every decision already made, and what the next step is. Updated at the end of every session. |
| `PROJECT_ROADMAP.md` | This file. The plan: what each part must accomplish. |
| `UI_SPEC.md` | Interface design: theming, user flow, screen specifications, binding copy rules. |

---

## 1. PROJECT OVERVIEW

A web application where a user uploads a photograph of a dog and receives:

1. A **computer-vision-derived** breed identification with a calibrated confidence score and ranked alternatives.
2. An **independent verification** of that prediction by a locally-run LLM reasoning over *structured evidence only*.
3. A **dynamic conversational intake** about the dog's behaviour and condition.
4. A **risk / urgency assessment** with possible explanations and recommended next steps.
5. **Nearby veterinary clinic information** when professional attention may be warranted.

The system is explicitly an **AI-assisted decision-support tool**, not a diagnostic device and
not a substitute for a licensed veterinarian. This constraint is not a disclaimer bolted on at
the end — it is enforced structurally throughout the design (see §5.5 and Part 9).

### 1.1 The Non-Negotiable Architectural Principle

**The LLM never sees the image.**

Breed identification is performed entirely by the computer-vision pipeline. The Ollama agent
receives a structured JSON **Evidence Packet** and nothing else. It has no access to image
bytes, image paths, URLs, base64 data, or any file handle.

This is enforced by three mechanisms, not by convention:

- **Type-level:** the prompt-builder function accepts only an `EvidencePacket` Pydantic model. There is no code path from image storage to the prompt builder.
- **Runtime:** the LLM client wrapper rejects any request whose payload contains a `data:image/` prefix, a filesystem path matching the upload directory, or a binary blob, and refuses multimodal model tags.
- **Test-level:** a mandatory contract test (`test_llm_never_receives_image`) fails the build if any serialized prompt contains image data. This test is written in Part 1, before any LLM code exists, and must never be deleted.

The LLM's legitimate roles are: **verification, reasoning, conversation, question selection,
triage support, explanation, and service lookup orchestration.** It may raise or lower
confidence in the CV result and may declare the evidence insufficient. It **may not substitute
its own breed guess** for the classifier's output.

---

## 2. CORE ARCHITECTURE

```text
                          +-----------------------------+
   User uploads image --->|   FastAPI ingestion layer    |
                          +--------------+--------------+
                                         |
      ================= COMPUTER VISION DOMAIN (GPU) ==================
                                         |
                    Stage A  Image Quality Gate  ---- reject ---> "send a better photo"
                                         |
                    Stage B  Animal Detection    ---- none -----> "no animal found"
                                         |
                    Stage C  Dog Discrimination  ---- not dog --> "this appears to be a <X>"
                                         |
                    Stage D  Segmentation / Isolation
                                         |
                 +-----------------------+-----------------------+
            Stage E                  Stage F                Stage G
        Visual Descriptors       Pose / Landmarks       Depth (gated, see 5.4)
                 +-----------------------+-----------------------+
                                         |
                    Stage H  Breed Classification + Calibration + OOD rejection
                                         |
                          +--------------v--------------+
                          |   EVIDENCE PACKET (JSON)    |  <-- versioned schema
                          |  breed, confidence, top-k,  |      the ONLY interface
                          |  features, pose, geometry,  |
                          |  quality metrics, warnings  |
                          +--------------+--------------+
                                         |
                             Breed Feature Database
                             (enrichment / joined in)
                                         |
      ================= REASONING DOMAIN (LLM, no pixels) =============
                                         |
                    Verification Agent -> VERIFIED | PROVISIONAL | UNCERTAIN
                                         |
                    Conversational Triage (dynamic question selection)
                                         |
                    Deterministic Red-Flag Rules  -- override --> EMERGENCY
                                         |
                    Risk / Urgency Assessment + Explanations
                                         |
      ========================= SERVICES DOMAIN =======================
                                         |
                    Veterinary Location Services (OSM / Overpass / Nominatim)
```

### 2.1 Process & Deployment Topology

Three processes on one machine during development:

| Process | Role | Port |
|---|---|---|
| `vite` dev server | React frontend | 5173 |
| `uvicorn` | FastAPI backend + CV pipeline (in-process) | 8000 |
| `ollama serve` | Local LLM inference | 11434 |

The CV pipeline runs **in-process** with FastAPI behind an async job queue rather than as a
separate microservice. Rationale: a separate service adds IPC, serialization, and a second
CUDA context for no benefit at this scale, and the 6 GB VRAM budget cannot afford a second
CUDA context. The pipeline is nonetheless written behind an interface so it can be extracted
into its own service later without touching the API layer.

---

## 3. HARDWARE PROFILE (measured, not assumed)

| Component | Specification |
|---|---|
| CPU | Intel Core i7-11800H, 8 cores / 16 threads, 2.30 GHz base |
| GPU | NVIDIA GeForce RTX 3060 **Laptop**, **6144 MiB VRAM**, driver 610.62 |
| iGPU | Intel UHD Graphics (irrelevant for compute) |
| RAM | 15.7 GB |
| Storage | `E:` 147 GB free (project drive), `C:` 158 GB free |
| OS | Windows 11 Home Single Language, 10.0.26200 |
| Present | Python 3.13, Node.js, Git |
| Absent | **Ollama, Docker, conda** — Ollama must be installed in Part 1 |

### 3.1 The VRAM Constraint — the dominant design force

6 GB is the binding constraint on this entire project. A 7B parameter LLM at Q4_K_M
quantization occupies roughly 4.7 GB of weights plus KV cache and context — call it 5.2–5.6 GB
in practice. The CV stack (detector + segmenter + pose + depth + classifier) needs roughly
2.5–3.5 GB when all resident. **They cannot coexist in VRAM.**

The roadmap adopts a **phase-exclusive GPU lease** strategy:

1. **CV phase.** A `ModelManager` acquires an exclusive GPU lease, loads CV models lazily in
   dependency order, runs stages A–H, then releases every model, calls
   `torch.cuda.empty_cache()`, and confirms VRAM has dropped below a threshold.
2. **LLM phase.** Only then is Ollama invoked. Ollama is configured with a short
   `OLLAMA_KEEP_ALIVE` (e.g. `60s`) so it evicts itself rather than squatting on VRAM, and
   `num_gpu` layers are tuned to leave headroom.
3. **Never concurrent.** A process-level asyncio lock serializes CV-phase and LLM-phase work.
   Concurrent requests queue. Single-user development makes this acceptable; §12 covers what
   changes when it isn't.

Fallback ladder, in order of preference, if the above proves too slow or unstable:

- **F1.** Keep a smaller LLM (`qwen2.5:3b-instruct-q4_K_M`, ~2.2 GB) permanently resident and shrink the CV working set by loading stages strictly one at a time.
- **F2.** Run the LLM on CPU (`num_gpu 0`). An i7-11800H yields roughly 3–6 tok/s on a 7B Q4 model — sluggish for conversation but workable, and it frees the GPU entirely.
- **F3.** Run CV stages sequentially on GPU and cache all intermediate tensors to CPU RAM between stages (16 GB system RAM is comfortable for this).
- **F4.** Move heavy stages (depth, pose) to CPU. Both are tolerable on CPU at roughly 1–3 s/image.

**Part 1 must measure the actual VRAM ceiling empirically and record it**, because these
numbers are estimates and the laptop GPU shares memory pressure with the desktop compositor.

### 3.2 Python version

Python 3.13 is installed but the CV ecosystem (PyTorch extensions, some Ultralytics/MMPose
dependencies, DeepLabCut) has historically lagged on the newest interpreter. The project will
create a dedicated **Python 3.11** virtual environment. This is a documented assumption, not a
guess about breakage — it is the low-risk default, and Part 1 will verify wheel availability
before committing.

---

## 4. TECHNOLOGY DECISIONS

Each decision records the choice, the reason, and the credible alternative.

| Layer | Choice | Reason | Alternative |
|---|---|---|---|
| Frontend | **Vite + React + TypeScript**, TanStack Query, Tailwind | The app is a single-page tool talking to a Python API. SSR buys nothing; Vite's dev loop is faster and the build is simpler. | Next.js — reconsider if public hosting needs SSR/SEO or edge routing. |
| Backend | **FastAPI + Pydantic v2 + uvicorn** | Native async, first-class JSON-schema generation (the Evidence Packet contract is generated from Pydantic models), same language as the CV stack. | Django REST (heavier), Litestar (fine, smaller ecosystem). |
| Job orchestration | **In-process asyncio task registry + SSE progress stream** | No broker to run on a laptop. Progress streams to the UI stage by stage. | Celery+Redis or ARQ — adopt only when multi-worker hosting arrives. |
| CV framework | **PyTorch 2.x + CUDA 12.x + OpenCV** | Every model below is PyTorch-native. | ONNX Runtime / TensorRT for inference-only speedups in Part 11. |
| Detection | **RT-DETR or YOLO11** — license-dependent, see §4.1 | COCO already contains `dog`, `cat`, `horse`, `sheep`, `cow`, `bear`, giving animal *and* dog discrimination from one model. | MegaDetector (excellent animal/no-animal recall), Faster R-CNN. |
| Segmentation | **SAM 2.1 (Apache-2.0), box-prompted by the detector** | Best-in-class masks, permissive license, and the box prompt removes the ambiguity of unprompted segmentation. | MobileSAM / FastSAM (much faster, lower quality), YOLO-seg (one model for both, coarser masks). |
| Pose | **SuperAnimal-Quadruped (DeepLabCut)** or **ViTPose + AP-10K (MMPose)** — benchmarked in Part 4 | These are the two mature quadruped-pose options; neither is obviously better for dogs a priori, so it is decided by measurement. | Train a custom keypoint head on StanfordExtra (keypoint-annotated Stanford Dogs subset) — highest quality, significant extra work. |
| Depth | **Depth Anything V2 Small — GATED** | See §5.4. Included only if it earns its place in a measured go/no-go test. | MiDaS, ZoeDepth (metric but heavier), or omit entirely. |
| Classifier | **ConvNeXt-Tiny** or **EfficientNetV2-S** fine-tuned; **DINOv2 ViT-S/14 + linear probe** as the cheap strong baseline | Fits 6 GB at 224–320 px with AMP and batch 32. DINOv2 linear probing is very strong on fine-grained tasks and trains in minutes — it is the baseline every fine-tune must beat. | ViT-B/16, Swin-T, or a metric-learning head (ArcFace) if open-set rejection proves hard. |
| Calibration | **Temperature scaling** on a held-out split | Single parameter, reliably improves calibration, no accuracy cost. | Vector scaling, Dirichlet calibration, deep ensembles (too expensive here). |
| Open-set rejection | **Energy score / max-logit thresholding** | Directly serves the "unable to confidently identify" requirement. | MSP baseline, Mahalanobis distance on features, ODIN. |
| LLM runtime | **Ollama** with `qwen2.5:7b-instruct-q4_K_M` (primary) or `llama3.1:8b-instruct-q4_K_M` | Strong instruction-following and reliable JSON-mode output at a size that fits. Ollama's `format` parameter accepts a JSON schema, giving structurally valid responses. | `llama.cpp` server directly, `gemma3:4b`, `qwen2.5:3b` for the low-VRAM fallback. |
| Database | **SQLite via SQLAlchemy 2.0 + Alembic** | Zero-ops for a local app. Written against SQLAlchemy so the Postgres migration for public hosting is a connection-string change plus a migration run. | PostgreSQL from day one — adopt at the point of public deployment. |
| Vector search | **sqlite-vec** or plain NumPy over a stored matrix | The breed corpus is ~120 rows. A vector database is unjustified. | pgvector when on Postgres. |
| Location | **Nominatim (geocoding) + Overpass API (`amenity=veterinary`)** | Free, keyless, no billing dependency. | Google Places (better hours/phone data, requires billing) — kept behind a provider interface so it can be swapped in. |
| Testing | pytest, pytest-asyncio, Playwright, `schemathesis` for API contract fuzzing | | |

### 4.1 Licensing — a real constraint given "public later"

The stated trajectory is *local now, public later*. Several otherwise-obvious choices carry
licenses that are harmless for a private project and problematic for a public one. These must
be decided consciously, not discovered at deployment:

| Asset | License | Consequence if publicly hosted |
|---|---|---|
| **Ultralytics YOLO11** | **AGPL-3.0** | Network use triggers the copyleft: hosting it publicly obliges you to release your entire application source under AGPL, or buy an Ultralytics Enterprise license. |
| **RT-DETR (official / HF Transformers)** | Apache-2.0 | No obligation. **This is why RT-DETR is the recommended default.** |
| **SAM 2.1** | Apache-2.0 | Clean. |
| **Depth Anything V2 Small** | Apache-2.0 (the Large variant is CC-BY-NC-4.0) | Use **Small** only. |
| **Stanford Dogs dataset** | Research / non-commercial use | Fine for a thesis or personal project; a commercial public deployment needs re-licensed or self-collected data. |
| **Tsinghua Dogs** | Research-only, non-commercial | Same. |
| **DeepLabCut SuperAnimal** | LGPL-3.0 (weights vary per checkpoint) | Verify per-checkpoint before shipping. |
| **AKC / FCI breed standard text** | Copyrighted | **Never copy standard text into the database.** Store structured factual attributes (ear shape = `drop`, coat = `double`), which are not protectable, authored in your own words. |
| **OSM / Nominatim / Overpass** | ODbL data; strict usage policies | Attribution required; Nominatim allows roughly 1 req/s and forbids heavy use — you must cache and rate-limit, and self-host Overpass if traffic grows. |

**Decision:** default to the Apache-2.0 path throughout (RT-DETR + SAM 2.1 + Depth Anything V2
Small). Ultralytics may be used *during local development* for rapid prototyping, but Part 3
must deliver a working Apache-licensed detector so no rewrite is needed at deployment.

---

## 5. KEY TECHNICAL EVALUATIONS

### 5.1 The mixed-breed problem — the project's most important honest limitation

Stanford Dogs, Tsinghua Dogs, and every comparable public dataset consist of **purebred dogs**.
A large share of real-world dogs — plausibly the majority of photos a public app would receive
— are mixed breed. A classifier trained on purebreds will confidently assign a mixed-breed dog
to the nearest purebred class. Softmax will not signal this; it is exactly the failure mode
softmax is worst at.

This is not a bug to be fixed but a limitation to be *designed around*:

- Open-set rejection (Part 6) catches the most extreme cases.
- The verification agent (Part 8) is explicitly prompted to consider "mixed breed / not a
  recognized purebred" as a live hypothesis whenever features conflict across breeds.
- The UI never says "this is a Beagle." It says "closest match: Beagle (68%)" with alternatives
  and an explicit mixed-breed caveat when the evidence supports it.
- The model card (Part 6) states this limitation in plain language.

Critically, **veterinary triage must not depend on breed being correct.** Breed-linked health
predispositions are presented as *context*, never as the basis of an urgency decision. This
decoupling is a hard design rule.

### 5.2 Why the LLM must not see the image (beyond the stated requirement)

The separation required here is also the technically correct one, and it is worth recording why
so it is defended rather than merely obeyed:

- **Attribution.** With a pixel-blind LLM, every claim it makes is traceable to a named field in the Evidence Packet. Errors are debuggable. A multimodal model's "I see floppy ears" is unfalsifiable.
- **Calibration.** A fine-tuned classifier with temperature scaling produces a *meaningful* probability. A VLM's verbal confidence is not calibrated and correlates poorly with accuracy.
- **Modularity.** Swapping the classifier does not require re-prompting or re-evaluating the LLM.
- **Cost and hardware.** A capable VLM does not fit alongside anything else in 6 GB.
- **Genuine verification.** If the LLM saw the image it would anchor on the CV result and rationalize it. Reasoning over structured evidence is real cross-checking.

### 5.3 Pose estimation — what it actually buys

Pose is not decoration here. Concretely it provides:

- **Scale-invariant proportions.** Withers-height to body-length, leg-length to chest-depth, muzzle-length to skull-length — these are precisely the measurements breed standards are written in, and they are meaningless without landmarks.
- **View normalization.** Knowing the dog is in profile vs three-quarter vs head-on lets the pipeline decide which measurements are trustworthy, and lets the classifier receive a view label.
- **Posture and asymmetry.** Weight-shift off a limb, head carriage, tail position, and left/right landmark asymmetry are the only genuinely *veterinary* signal the CV pipeline can offer. This feeds triage as an observation, never as a diagnosis.

Caveat to design around: quadruped pose models are trained largely on standing side-views. A
sitting, lying, running, or head-on dog will yield degraded keypoints. Every pose-derived
measurement therefore carries a per-keypoint confidence, and the feature extractor emits
`null` rather than a garbage number when confidence is low. **The Evidence Packet must
distinguish "measured 2.1" from "could not measure."**

### 5.4 Depth estimation — the gate

You asked, correctly, whether depth genuinely helps or merely sounds impressive. Honest
assessment:

**Depth does not meaningfully improve breed classification.** Monocular depth models produce
*relative, scale-invariant* depth. Without metric scale you cannot recover "this dog is 55 cm at
the withers," which is what would actually discriminate a Miniature from a Standard Poodle. The
classifier's RGB features already encode shape cues far better than a noisy depth map does.

**Depth does have two defensible uses:**

1. **Foreshortening detection.** If the depth gradient across the dog is steep, the dog is angled toward the camera and length-based ratios are unreliable. This is a *quality/trust* signal, and a good one — it tells the Evidence Packet which measurements to down-weight, and gives the verification agent a principled reason to say "the proportions here are not trustworthy; send a side-on photo."
2. **Segmentation validation.** Depth discontinuity can corroborate the mask edge.

**Therefore depth is GATED.** Part 4 runs an explicit go/no-go experiment:

- **Ship it as a trust signal** if depth-derived foreshortening flags correlate with measurement error on a held-out set (measurable: does flagging reduce the variance of proportion features?).
- **Ship it into the classifier** only if depth-derived features improve validation top-1 by **at least 1.0 percentage point**. (Expected outcome: they will not.) **CORRECTED IN PART 4:** this test cannot be run in Part 4 — it needs a trained classifier and a validation split, neither of which exists before Part 6. It is **deferred to Part 6 task 10**, the fusion experiment, where both exist and the measurement is cheap to add. The trust-signal test above *is* answerable in Part 4 and `backend/scripts/depth_experiment.py` answers it.
- **Cut it** otherwise, and record the negative result in this roadmap. A documented negative result is a legitimate deliverable, not a failure.

### 5.5 Safety architecture — why triage logic is not left to the LLM

A 7B quantized model must not be the sole arbiter of whether a dog needs emergency care. The
design puts a **deterministic rule engine in front of the LLM**:

- A hard-coded red-flag list (bloat/GDV signs, unproductive retching, collapse, seizure, laboured breathing, pale or blue gums, suspected toxin ingestion, major trauma, dystocia, heatstroke, uncontrolled bleeding, inability to urinate) maps directly to `EMERGENCY_NOW`.
- If any red flag is triggered by the user's answers, that verdict **overrides whatever the LLM concluded** and the UI immediately surfaces emergency clinic information.
- The LLM's role is to conduct the conversation, decide what to ask next, and explain — not to compute the final urgency level unilaterally. It can *escalate*, never *de-escalate below* the rule engine's floor.
- Prohibited outputs, enforced by post-processing filters: drug names with dosages, "you don't need a vet," definitive diagnosis language, and any suggestion to delay care for a red-flag presentation.

This is the difference between a project that is merely careful in its wording and one that is
structurally safe.

---

## 6. THE EVIDENCE PACKET — the central contract

Defined in Part 1, before anything that produces or consumes it. Sketch (final schema is a
Part 1 deliverable):

```jsonc
{
  "schema_version": "1.0",
  "analysis_id": "uuid",
  "created_at": "iso8601",
  "image_quality": {
    "usable": true,
    "resolution": [1920, 1080],
    "blur_score": 142.3,          // variance of Laplacian
    "exposure": "ok",             // ok | underexposed | overexposed
    "issues": [],
    "subject_coverage": 0.34      // fraction of frame occupied by the dog
  },
  "detection": {
    "animal_present": true,
    "is_dog": true,
    "dog_confidence": 0.97,
    "competing_species": [{"label": "cat", "confidence": 0.02}],
    "dog_count": 1,
    "bbox": [0, 0, 0, 0],
    "truncated": false,
    "occluded": false
  },
  "segmentation": {
    "mask_available": true,
    "mask_quality": 0.91,
    "mask_area_px": 184320
  },
  "pose": {
    "model": "superanimal-quadruped",
    "view": "profile_left",        // profile | three_quarter | frontal | rear | unknown
    "posture": "standing",         // standing | sitting | lying | running | jumping | unknown
    "keypoints": [{"name": "withers", "x": 0, "y": 0, "confidence": 0.88}],
    "usable_for_measurement": true,
    "asymmetry_flags": []
  },
  "morphometrics": {               // null where unmeasurable — never a fabricated number
    "height_to_length_ratio": 0.82,
    "leg_to_body_ratio": 0.48,
    "muzzle_to_skull_ratio": null,
    "chest_depth_ratio": 0.44,
    "confidence": {"height_to_length_ratio": 0.9, "leg_to_body_ratio": 0.7}
  },
  "appearance": {
    "coat_colors": [{"name": "black", "coverage": 0.62}],
    "coat_pattern": "bicolor",     // solid | bicolor | tricolor | brindle | merle | ticked | unknown
    "coat_length": "medium",
    "coat_texture": "wiry",
    "ear_shape": "drop",
    "ear_confidence": 0.71,
    "tail_carriage": "curled_over_back"
  },
  "depth": {                        // present only if the 5.4 gate passes
    "available": true,
    "foreshortening_score": 0.18,
    "measurements_trustworthy": true
  },
  "breed_prediction": {
    "model_version": "convnext_tiny_stanforddogs_v3",
    "top_1": {"breed": "beagle", "probability": 0.68},
    "alternatives": [
      {"breed": "harrier", "probability": 0.14},
      {"breed": "english_foxhound", "probability": 0.07}
    ],
    "calibrated": true,
    "ood_score": 0.21,
    "decision": "confident",       // confident | provisional | insufficient_evidence
    "possible_mixed_breed": false
  },
  "breed_reference": {},            // joined from the Breed Feature Database, top-k breeds only
  "warnings": ["pose confidence low for muzzle landmarks"]
}
```

Rules governing this object:

- It is **versioned**. Consumers assert on `schema_version`.
- Every numeric field that could not be computed is `null`, never `0` and never a guess.
- It is generated from Pydantic models; the JSON Schema is exported and the frontend types are generated from it, so drift is impossible.
- **It contains no image data and no image path.** Enforced by the Part 1 contract test.

---

## 7. THE ELEVEN PARTS

> **A note on the count.** The suggested structure listed 10 parts. This roadmap uses **11**,
> splitting *dataset construction* from *model training*. The reason is practical rather than
> cosmetic: these two have entirely different failure modes (label noise, leakage, and licensing
> vs. optimization, overfitting, and calibration), different tooling, and different verification
> criteria. Fusing them creates one part so large it cannot be independently verified, which
> violates the project's own incremental-development requirement. Every other boundary follows
> the suggested structure closely.

Dependency graph:

```text
P1 --> P2 --> P3 --> P4 --+
        |                 +--> P6 --> P7 --> P8 --> P9 --> P11
        +--> P5 ----------+                          |
                                             P10 ----+
```

Parts 5 (dataset) and 10 (location services) are the two that can be worked in parallel with
their neighbours if you want to fill time while a training run occupies the GPU.

**Execution order deviates from the part numbers as of 2026-09-05: Part 4 is deferred.**
It is code-complete and safe to leave as-is — nothing downstream requires it, and the system
degrades gracefully to a classifier-only result (§ Part 4, Potential Problems). Work resumes
at **Part 5** next, not Part 4's remaining calibration. See `PROJECT_STATE.md` §3 for why and
for the evidence. The natural point to pick Part 4 back up is **Part 6, task 10** (the fusion
experiment) — the first point anything actually consumes its feature vector, and the first
point a trained classifier exists to test it against.

**Track framing, adopted 2026-09-09.** Parts 1-7 are **Track A — Identification** (photo in,
Evidence Packet out). Parts 8-10 are **Track B — Understanding & vet help** (Evidence Packet
in; verification, symptom conversation, urgency verdict, nearby clinics out). Part 11 is the
**Join** — Track B is pointed at Track A's real output instead of hand-authored test packets.
Track B depends only on the Evidence Packet's schema (frozen since Part 1), not on which part
produced a given packet, so **it is being developed now, in parallel with Track A's remaining
work (Part 6, Part 7), against a small set of mock Evidence Packets.** See `PROJECT_STATE.md`
§3.4 for the reasoning and the decisions made alongside it.

---

## PART 1 — Foundations: Architecture, Environment & Contracts

### Objective
Establish the repository, the runtime environment, the hardware baseline, and — most
importantly — **the data contracts that every later part depends on**. Nothing in this part
does any computer vision or any AI. It exists so that Parts 2–11 have a stable skeleton to
attach to and can never drift out of agreement about their interfaces.

### Components
- Git repository, `.gitignore`, `.gitattributes` (LFS for weights/datasets), README
- Python 3.11 virtual environment; `pyproject.toml` with pinned dependency groups (`core`, `cv`, `train`, `dev`)
- PyTorch + CUDA 12.x verified against the RTX 3060
- FastAPI application skeleton, health endpoint, structured logging, config via `pydantic-settings`
- Vite + React + TypeScript frontend skeleton
- SQLite + SQLAlchemy 2.0 + Alembic, initial (empty) migration
- **Pydantic models for the Evidence Packet** and every sub-object
- `ModelManager` abstraction: lazy load, GPU lease, explicit release, VRAM accounting
- `PipelineStage` abstract base class (the modularity contract)
- Ollama installed and one model pulled, smoke-tested only
- pytest + ruff + mypy + pre-commit

### Inputs
The hardware profile in §3 and the architecture in §2 and §6.

### Outputs
- A running (empty) full stack: frontend talks to backend, backend talks to database, backend can reach Ollama.
- `evidence_packet.schema.json` exported and TypeScript types generated from it.
- `HARDWARE_BASELINE.md` recording measured VRAM headroom, CUDA/driver versions, and per-model memory budget.
- `ARCHITECTURE.md` recording the stage interface and the module boundaries.

### Dependencies
None. This is the root.

### Implementation Tasks
1. Initialize the repo at `E:\IVP`, set up Git LFS for `*.pt`, `*.pth`, `*.safetensors`, `*.onnx`.
2. Create the Python 3.11 venv; install PyTorch with the CUDA build; **verify `torch.cuda.is_available()` and record the reported VRAM**.
3. Write a VRAM benchmark script: allocate progressively, record the practical ceiling with the desktop compositor running, write the result to `HARDWARE_BASELINE.md`.
4. Define the `PipelineStage` ABC: `name`, `version`, `requires`, `provides`, `run(context) -> context`, `warmup()`, `release()`. Every CV stage in Parts 2–4 implements this and only this.
5. Define the `PipelineContext` — the mutable object stages read and write, holding the image, intermediate tensors, and the partially-built Evidence Packet.
6. Write the full Evidence Packet Pydantic model tree per §6. Export the JSON Schema. Generate TS types.
7. Implement `ModelManager` with an async GPU lease, reference-counted model handles, and a `release_all()` that asserts VRAM returns below a threshold.
8. FastAPI skeleton: `/health`, `/version`, an SSE endpoint stub for pipeline progress, CORS for the Vite dev origin.
9. Frontend skeleton per `UI_SPEC.md`: upload page shell, results page shell, routing, API client generated from the OpenAPI schema, the CSS custom-property theme tokens (§3.2), and **the light/dark toggle with `localStorage` persistence — built now, because retrofitting theming across finished components is far more work than starting with it.**
10. Alembic initialized with an empty baseline migration.
11. Install Ollama; pull `qwen2.5:7b-instruct-q4_K_M`; write `llm/client.py` with the **image-rejection guard** from §1.1.
12. **Write `test_llm_never_receives_image`** — the guard test — now, while it is cheap, so it is never retrofitted.
13. Write `scripts/dev.ps1` to start all three processes.

### Testing
- `pytest` green on an empty suite plus the contract tests.
- Contract test: a round-trip Evidence Packet serializes, validates, and rejects malformed input.
- Contract test: the LLM client raises on any payload containing image bytes, a `data:image/` URI, or a path under the upload directory.
- Smoke test: `POST /health` returns 200; frontend renders and reaches the backend; Ollama returns a completion.
- `ModelManager` test: load a dummy CUDA tensor, release, assert VRAM recovered.

### Completion Criteria
- [x] All three processes start from one script on a clean machine following the README. *(`scripts/dev.ps1`; Ollama reported as absent until installed.)*
- [x] `torch.cuda.is_available()` is `True` and `HARDWARE_BASELINE.md` records real measured numbers. *(torch 2.13.0+cu126, RTX 3060 detected; 5,602 MB usable measured.)*
- [x] The Evidence Packet schema is committed, versioned at `1.0`, and TS types are generated from it. *(`shared/evidence_packet.schema.json` → `frontend/src/types/evidence.ts`; staleness enforced by `check.ps1`.)*
- [x] The image-rejection guard test exists and passes. *(`backend/tests/test_llm_guard.py`, 26 cases, `@pytest.mark.protected`.)*
- [x] `ruff`, `mypy`, and `pytest` all pass. *(64 tests, 0 lint errors, 0 type errors; `scripts/check.ps1` runs all of it.)*

### Deviations
1. **Python 3.12, not 3.11** — the installed 3.11 is the sandboxed Microsoft Store build. See `PROJECT_STATE.md` §8.
2. **No Tailwind** — plain CSS with custom-property tokens instead; the Part 1 surface did not justify the dependency, and the token system is unchanged.
3. **Added `scripts/setup_certs.ps1`** — Norton Antivirus intercepts TLS on this machine, breaking pip and npm. Not disabling verification; adding the real root.

### Findings that affect later parts
- **Usable VRAM measured at 5,602 MB**, not 6,144. The planned 7B Q4 model (5,200-5,600 MB) is right at the line — Part 8 should expect fallback F1 or F2.
- **This GPU oversubscribes silently.** WDDM spills past dedicated VRAM into system RAM rather than raising `OutOfMemoryError`. Torch claimed 12,928 MB on a 6,144 MB card during the benchmark. Never size a model by "it didn't crash"; check `nvidia-smi`. The Part 11 soak test must assert on device-side VRAM, not torch counters.
- **The TLS interception will recur** in Parts 3, 5 and 6 when models and datasets download through `huggingface_hub` / `torch.hub`. Set `SSL_CERT_FILE` and `NODE_EXTRA_CA_CERTS` in any new shell.

### Potential Problems
- **CUDA/PyTorch wheel mismatch on Windows.** Mitigation: install from the official PyTorch index URL with the explicit CUDA variant; do not rely on the default PyPI wheel.
- **Python 3.13 already on PATH shadowing the 3.11 venv.** Mitigation: always invoke via the venv's absolute interpreter path; the dev script sets this explicitly.
- **Git LFS quota / large weights in the repo.** Mitigation: weights are downloaded by a script into an ignored `models/` directory, with checksums committed rather than the binaries.
- **Over-designing the abstraction before any real stage exists.** Mitigation: keep `PipelineStage` deliberately thin; expand it only when Part 2 proves a need.

### Alternatives
- **Docker Compose from the start** instead of native processes. Rejected for now: Docker is not installed, GPU passthrough on Windows adds a WSL2 layer and its own VRAM overhead, and the friction would slow every subsequent part. Docker arrives in Part 11, where it belongs.
- **A monorepo with separate `apps/` and `packages/`.** Overkill for one backend and one frontend; a flat `backend/`, `frontend/`, `ml/` layout is used instead.

---

## PART 2 — Image Ingestion & the Quality Gate (Stage A)

### Objective
Accept an upload safely, normalize it, and decide — before spending any GPU time — whether the
image is good enough to analyze. If it is not, say precisely *why* and what a better photo would
look like. A well-built quality gate is the single cheapest accuracy improvement in the whole
pipeline, because it removes the inputs that would otherwise produce confident nonsense.

### Components
- FastAPI multipart upload with size and MIME validation
- Pillow / `pillow-heif` for decoding (iPhone HEIC is common and will otherwise fail silently)
- OpenCV for the quality metrics
- EXIF handling: orientation normalization, and **metadata stripping** (GPS coordinates in photos are a real privacy leak)
- A session-scoped ephemeral store with a TTL sweeper (per the ephemeral-data decision)

### Inputs
A user-uploaded image file.

### Outputs
- A normalized, orientation-corrected, EXIF-stripped working image plus a downscaled analysis copy.
- The `image_quality` block of the Evidence Packet.
- A `usable: bool` verdict and, when false, structured, actionable reasons.

### Dependencies
Part 1.

### Implementation Tasks
1. Upload endpoint: enforce max size (e.g. 15 MB), allowed MIME types (JPEG/PNG/WebP/HEIC), and **verify the magic bytes rather than trusting the declared content type**.
2. Decode-bomb protection: cap decoded pixel count before allocating.
3. EXIF: apply orientation, then strip all metadata (notably GPS) from the working copy.
4. Normalize: convert to sRGB, produce a full-size working copy and a long-edge-1024 analysis copy.
5. Quality metrics:
   - **Resolution** — reject below a floor (e.g. 224 px on the short edge).
   - **Blur** — variance of the Laplacian, plus a Tenengrad/gradient-energy cross-check; calibrate thresholds on a hand-labelled sample rather than copying a number from a blog post.
   - **Exposure** — histogram clipping at both ends; flag under/over-exposure.
   - **Contrast** — standard deviation of luminance.
   - **Noise** — estimate via a high-pass residual.
   - **Colour cast** — strong casts break coat-colour extraction, so flag them.
6. Structured rejection reasons with human-readable guidance ("the photo is too blurry — try again with the dog still, in better light").
7. Ephemeral storage: write to a session directory keyed by `analysis_id`; background sweeper deletes sessions past TTL; deletion is also triggered on session end.
8. SSE progress event for the stage.
9. Frontend — implements screens 1, 2 and 4b of `UI_SPEC.md` §5, the first complete user flow: the upload drop zone, the **preview-and-confirm step** (analysis only begins after the user confirms the photo), client-side downscaling before upload, and a rejection screen that names the specific problem and invites a retry.

### Testing
- A curated fixture set of ~60 images: sharp, motion-blurred, out-of-focus, dark, blown-out, low-res, rotated (each EXIF orientation), HEIC, CMYK, grayscale, animated GIF, a corrupt file, and a decode bomb.
- Assert every rejection carries a reason and that no fixture crashes the endpoint.
- Threshold calibration: hand-label the fixtures usable/unusable, then tune thresholds to maximize agreement; record the confusion matrix.
- Privacy test: assert the working copy has no EXIF GPS tag.
- TTL test: create a session, advance the clock, assert files are gone.

### Completion Criteria
- [x] Every fixture image produces a correct usable/unusable verdict with a reason, no crashes. *(58 fixtures; 92.5% agreement with hand labels, **zero false rejects**. Confusion matrix in `docs/quality_calibration.md`.)*
- [x] EXIF orientation is correctly applied and GPS is stripped — verified by test. *(All 8 orientations; GPS, camera make and model asserted absent from the stored working copy.)*
- [x] Ephemeral cleanup is proven by test, not just by inspection. *(`test_session_store.py` advances the clock and asserts the files are gone.)*
- [x] The upload → preview → confirm → analysing/rejected flow from `UI_SPEC.md` §2 works end to end. *(Verified in a browser, not only in tests.)*
- [x] Frontend shows a real, specific rejection message and allows re-upload.
- [x] The `image_quality` block validates against the Part 1 schema.
- [x] 290 tests passing; ruff, mypy and the frontend build all clean.

### Deviations
1. **Contrast-normalised blur metrics** replace raw Laplacian variance — see the finding below.
2. **Resolution reject floor is 160 px**, not the 224 px suggested here. A 260×195 photo still carries identifiable detail, and a false reject is the expensive error.
3. **Synthetic fixtures only** — `fixtures/real/` was empty, so thresholds are provisional pending recalibration in Part 3.
4. **The stage list advertises only stages that exist.** `UI_SPEC.md` §5.4 lists five; the API returns the one that is built. Promising a step the backend cannot run would mislead the user.

### Findings that affect later parts
- **Mean-based sharpness measures answer the wrong question.** `Laplacian.var()` and Tenengrad average over the frame, so they measure *texture density*, not focus. Two distinct failures followed: they conflate low contrast with blur (caught in calibration), and they conflate low texture with blur (caught only by driving the real UI — a flat-shaded sharp image was rejected while all 40 fixtures passed, because every fixture had heavy grain). The fix is `edge_sharpness`: the 99th-percentile gradient magnitude normalised by contrast, which asks whether *any* genuinely sharp edge is present. Usable images score ≥4.13, blurred ones ≤3.70. **Part 3 re-measures quality on the detected dog — use this metric, not the mean-based ones.** This is also directly the "smooth-coated black dog on a plain background" failure this part's Potential Problems section predicted.
- **The fixture set had a blind spot that the accuracy figure could not reveal.** Every generated image carried fine grain, so no sharp-but-low-texture case existed and the metric's weakness was invisible at 92.5% accuracy. **A high score against fixtures you generated yourself is not evidence the metric generalises.** Driving the actual UI found in one attempt what 40 fixtures missed.
- **A warning that fires on everything is worse than none.** The first threshold pass flagged every sharp photo as possibly blurry, and pass/fail accuracy (92.5%) hid it completely because the photos were still accepted. The calibration script now reports an over-warning rate and fails if any `good` fixture is warned about. **Any later stage that emits user-visible caveats needs the same check.**
- **Rejection guidance must address the cause, not the first symptom detected.** A near-black photo also trips the blur check; leading with "tap to focus" sent the user to fix the wrong thing. Issues are now ranked by causal priority, and capped at two.
- **Thresholds are calibrated on synthetic images.** Gaussian blur is not camera shake. Re-run `backend/scripts/calibrate_thresholds.py --real` once `fixtures/real/` has labelled photographs.

### Potential Problems
- **Laplacian variance is scale- and content-dependent.** A close-up of a wiry coat scores high; a sharp photo of a smooth-coated black dog scores low. Mitigation: normalize by image size, evaluate on the detected subject region once Part 3 exists (a planned second pass), and prefer a conservative threshold that rarely rejects a good photo.
- **Rejecting too aggressively is worse than analyzing a mediocre photo**, because the user simply leaves. Mitigation: prefer a `degraded` state that proceeds with warnings over a hard reject; hard-reject only the genuinely hopeless.
- **HEIC decoding on Windows** can require an extra wheel. Mitigation: pin `pillow-heif` and test it explicitly in CI.

### Alternatives
- **A learned no-reference IQA model** (BRISQUE, NIQE, or a small CNN) instead of hand-tuned heuristics. More robust in principle, but adds a model to the VRAM budget and needs its own calibration for dog photos. **Deferred:** revisit in Part 11 if the heuristics prove unreliable.
- **Deferring quality assessment until after detection**, so it can be measured on the dog rather than the frame. This is genuinely better and is adopted as a *second* pass in Part 3 — but a cheap pre-filter still belongs here, to avoid loading models for a black frame.

---

## PART 3 — Animal Detection, Dog Discrimination & Segmentation (Stages B, C, D)

### Objective
Determine whether the image contains an animal, whether that animal is a dog, isolate it from
the background, and produce a clean, tightly-cropped, background-suppressed representation for
downstream analysis. This is the first part that puts a model on the GPU, so it is also where
the `ModelManager` gets its real test.

### Components
- **RT-DETR** (Apache-2.0, via HF Transformers) as the primary detector — COCO classes give animal presence and species discrimination in one pass
- **SAM 2.1 tiny/small** (Apache-2.0), box-prompted with the detector's dog box
- OpenCV for mask post-processing (largest connected component, hole filling, boundary smoothing)
- Optional: MegaDetector as a high-recall animal presence check

### Inputs
The normalized analysis image and the `image_quality` block from Part 2.

### Outputs
- `detection` and `segmentation` blocks of the Evidence Packet.
- A binary mask, a tight crop of the dog, and a background-suppressed crop (for the classifier).
- The refined, subject-region quality re-check promised in Part 2.

### Dependencies
Parts 1, 2.

### Implementation Tasks
1. Wrap RT-DETR as a `PipelineStage`; load through `ModelManager`; measure and record its VRAM footprint.
2. **Stage B — animal presence.** Any COCO animal class above threshold implies an animal. Absence produces a specific message, not a generic failure.
3. **Stage C — dog discrimination.** If the top animal class is not `dog`, report what it appears to be. Handle the genuinely hard cases explicitly: cats at a distance, wolves and foxes (absent from COCO, so they will surface as `dog` — a documented limitation), plush toys and statues (which the detector will happily call dogs), and dogs in photographs-of-photographs.
4. **Multiple dogs.** Decide and implement the policy: detect all, select the largest / most central / highest-confidence as the subject, report `dog_count`, and surface a UI affordance to pick a different one. Do not silently analyze an arbitrary dog.
5. **Stage D — segmentation.** Prompt SAM 2.1 with the selected box. Post-process: keep the largest connected component, fill holes, reject masks whose area is implausible relative to the box.
6. Compute `mask_quality`: box-to-mask area ratio, boundary smoothness, and the fraction of the mask touching the frame edge (a proxy for truncation).
7. Detect **truncation** (dog runs off frame) and **occlusion** (mask fragmented or unusually concave) — both must reach the Evidence Packet, because they invalidate proportion measurements downstream.
8. Produce the three derived images: tight crop, mask, background-suppressed crop (with a small margin — cropping exactly to the mask loses silhouette context the classifier uses).
9. Subject-region quality re-check: re-run the blur and exposure metrics on the dog crop only, and update `image_quality` accordingly.
10. Release both models and assert VRAM recovery.
11. Frontend: show the detected box and mask overlay so the user can see what was analyzed — this is a major trust feature and it is cheap.

### Testing
- Fixture set: single dog, multiple dogs, dog + person, dog + cat, cat only, no animal, wolf, fox, plush dog, dog statue, heavily occluded dog, dog truncated at frame edge, dog behind a fence, black dog on a dark background (the classic segmentation failure), white dog in snow.
- Assert `is_dog` correctness on the labelled set; record precision and recall.
- Mask quality: compare against hand-drawn masks on ~20 images using IoU; target mean IoU above 0.85.
- Assert VRAM returns to baseline after every run (the leak test).
- Latency budget: end-to-end detection + segmentation under ~3 s on the 3060.

### Completion Criteria — **all met, 2026-08-29**
- [x] Correct animal/dog/not-dog verdicts on the full fixture set, with a documented confusion matrix. *Precision 1.000, recall 1.000 on 45 COCO val2017 images; matrix in `docs/part3_measurements.md`.*
- [x] Mean mask IoU above 0.85 on the hand-annotated subset. *0.870 mean, 0.904 median, against COCO ground-truth polygons on 17 images — annotated rather than hand-drawn, which is stricter to reproduce and cheaper to extend.*
- [x] Multiple-dog policy implemented and visible in the UI. *Composite score (confidence x area^0.5 x centrality^0.5), all candidates in `detection.dog_boxes`, switchable from the overlay via `POST /analysis/{id}/subject`.*
- [x] Truncation and occlusion flags populated and correct on the relevant fixtures. *Reported per scenario in the generated measurements.*
- [x] No VRAM leak across 50 consecutive runs. *`evaluate_detection.py --soak 50`: 360.9 MB steady, 0.0 MB growth, clean release.*
- [x] Detector is the Apache-licensed one, not AGPL Ultralytics. *RT-DETR `r50vd_coco_o365` + SAM 2.1 tiny.*

### Findings (recorded 2026-08-29)

- **The CV stack is ~361 MB resident, not the 2.5-3.5 GB budgeted in section 3.1.** Both
  models together are ~73 M parameters. Parts 4 and 6 have far more headroom than this
  roadmap assumed; the phase-exclusive lease is still correct, but the pressure it was
  designed for is much lower than expected. Measure before re-planning around it - this
  card oversubscribes silently.
- **The detector checkpoint was chosen by measurement, not by the section 4.1 default.**
  `r18vd` missed dogs that were heavily occluded or lying in an unusual pose; `r50vd` at a
  0.42 confidence threshold found every dog in the fixture set at the same latency. Below
  0.42 it begins inventing extra dogs and `dog_count` degrades.
- **RT-DETR needs duplicate suppression despite being NMS-free.** Near-identical queries
  for a prominent subject made `dog_count` wrong. Merged at IoU 0.75.
- **The Part 2 quality gate falsely rejected a usable photo**, because frame-level metrics
  are dominated by the background: a sharp, well-lit dog in a dark room measured 3.62
  sharpness. Marginal sharpness/exposure/contrast rejections are now *deferred* until the
  dog has been located and re-measured. This is the recalibration section 3.1 of
  `PROJECT_STATE.md` anticipated, arrived at from the opposite direction.
- **COCO val2017 makes a better fixture set than hand-collected photos** for this part,
  because it ships polygon masks and class labels. It cannot supply wolf, fox, plush dog,
  statue, black-dog-on-dark or white-dog-in-snow - those still need real photographs, and
  Part 3 has therefore **not** been tested on them.

### Potential Problems
- **Wolves, foxes, coyotes, and dingoes are not COCO classes** and will be labelled `dog` with high confidence. This is unfixable with an off-the-shelf COCO detector. Mitigation: document it; optionally add a small binary discriminator later; the breed classifier's OOD score in Part 6 gives a second line of defence.
- **Statues, plush toys, drawings, and printed images of dogs** will detect as dogs. Mitigation: a texture/realness heuristic is possible but low-value; document the limitation and let the OOD score help.
- **SAM 2.1 on a 6 GB card.** The tiny/small checkpoints are required; the large ones will not fit alongside anything else. Measure before committing.
- **Black dogs on dark backgrounds and white dogs on snow** are the known hard cases for both detection and segmentation. Mitigation: keep them permanently in the fixture set so regressions are caught, and allow the pipeline to proceed with a low `mask_quality` rather than failing.

### Alternatives
- **YOLO11 / YOLO11-seg** — one model for detection and segmentation, faster, less VRAM, coarser masks, **AGPL-3.0**. Acceptable for local prototyping only.
- **MobileSAM / FastSAM** — roughly an order of magnitude faster than SAM 2.1 at noticeably lower mask quality. Adopt if the latency budget is missed.
- **Grounding DINO + SAM** — open-vocabulary detection would let you prompt for "dog" textually and would handle wolves/foxes better. Rejected for now: significantly heavier, and the VRAM budget does not allow it alongside the rest.
- **A dedicated animal-vs-not model (MegaDetector)** in front of RT-DETR. Worth adding if Stage B recall proves inadequate on hard photos.

---

## PART 4 — Pose, Depth & Visual Feature Extraction (Stages E, F, G)

### Objective
Convert the isolated dog into **measurable, named, human-interpretable features** — the
vocabulary in which the Evidence Packet speaks to the LLM. This part is what makes the
verification step in Part 8 meaningful rather than decorative: without these features the LLM
has nothing to verify *against*.

### Components
- Pose: **SuperAnimal-Quadruped (DeepLabCut)** vs **ViTPose + AP-10K (MMPose)** — benchmarked, then one is chosen
- Depth: **Depth Anything V2 Small** — subject to the §5.4 gate
- Colour: CIELAB conversion, k-means clustering over masked pixels, mapping to a controlled colour vocabulary
- Texture: LBP / Gabor filter bank for coat texture; edge-density statistics for coat length
- Geometry: NumPy/SciPy over the mask contour and pose keypoints

### Inputs
Mask, tight crop, background-suppressed crop, and the `detection` block from Part 3.

### Outputs
- `pose`, `morphometrics`, `appearance`, and (conditionally) `depth` blocks of the Evidence Packet.
- A feature vector suitable for optional fusion into the classifier in Part 6.
- **A written go/no-go decision on depth**, appended to this roadmap.

### Dependencies
Parts 1, 2, 3.

### Implementation Tasks
1. **Pose bake-off.** Run both candidate models over ~100 varied dog images. Score on: keypoint completeness, confidence under non-standard postures, inference latency, VRAM, installation friction on Windows, and license. Record the result in `docs/pose_bakeoff.md` and pick one.
2. Wrap the winner as a `PipelineStage`; emit per-keypoint confidence.
3. **View classification** from keypoint geometry: profile / three-quarter / frontal / rear / unknown. This gates which measurements are permitted.
4. **Posture classification**: standing / sitting / lying / running / jumping / unknown. Also gates measurements — you cannot measure leg proportions on a lying dog.
5. **Morphometrics.** Compute scale-invariant ratios from keypoints and mask contour: height-to-length, leg-to-body, chest-depth, muzzle-to-skull, ear-size relative to head, tail-length relative to body. **Each returns `null` when the required keypoints are below confidence or the view forbids it.** Every value carries its own confidence.
6. **Asymmetry detection.** Compare left/right limb keypoint positions and mask symmetry; emit flags, explicitly labelled as observations rather than findings, for use in triage.
7. **Colour extraction.** Convert masked pixels to CIELAB, k-means into 3–5 clusters, map cluster centres to a controlled vocabulary (black, white, fawn, red, brindle base, blue, liver, cream, sable, etc.), report coverage per colour. Handle white-balance variance by normalizing against a neutral estimate.
8. **Pattern classification.** Solid / bicolor / tricolor / brindle / merle / ticked / saddle / mask, from colour cluster spatial distribution. Start heuristic; a small learned head is the fallback if heuristics are too weak.
9. **Coat length and texture.** Edge density and high-frequency energy along the silhouette boundary discriminate short/medium/long far more reliably than interior texture does.
10. **Ear shape and tail carriage** from mask contour analysis in the head and rear regions, gated on view.
11. **Depth stage (gated).** Implement Depth Anything V2 Small, compute the foreshortening score, and then **run the §5.4 experiment**. Record the numbers. If it fails the gate, disable the stage behind a config flag and write up the negative result. Do not keep it merely because it was built.
12. Feature-vector assembly for optional classifier fusion in Part 6.
13. Frontend: a skeleton/keypoint overlay and a feature panel — again, high-value for trust and for your own debugging.

### Testing
- Hand-annotate ~30 images with ground-truth ratios; assert the computed morphometrics fall within tolerance.
- Assert `null` is returned (not a number) for every measurement on lying, running, and head-on fixtures.
- Colour extraction: assert correct dominant colour on ~40 images spanning all vocabulary terms; pay specific attention to black and white dogs, where clustering degenerates.
- View and posture classification accuracy on a labelled set.
- Depth gate: the experiment itself is the test, and its result is a deliverable either way.
- Latency and VRAM budget for the whole stage group.

### Completion Criteria
- [x] Pose bake-off documented and a model chosen with recorded reasons. *(`docs/pose_bakeoff.md`. **ViTPose+ base, AP-10K expert, via `transformers`.** Decided on install friction, which is one of the six scored criteria: MMPose cannot be installed — `mmcv` has no wheel for this Python/torch/Windows combination and its source build fails on `pkg_resources`; DeepLabCut resolves but would downgrade numpy 2.5.2 → 1.26.4 and break the working Part 1–3 stack. Both measured with `pip install --dry-run`, not assumed.)*
- [x] Morphometrics correctly `null` where unmeasurable. *(`tests/test_part4_invariants.py`, `@pytest.mark.protected`. Lying, running, frontal, rear and unknown poses all yield `None` for every ratio, with a recorded reason; low-confidence landmarks measure nothing; no measured ratio is ever zero.)*
- [ ] Morphometrics **within tolerance** on the annotated set. *(Blocked on ground truth — see below.)*
- [ ] Colour vocabulary mapping is correct on at least 85% of the colour fixture set. *(Blocked on ground truth.)*
- [ ] View and posture classification exceed 85% accuracy. *(Blocked on ground truth.)*
- [ ] **The depth go/no-go decision is made, recorded, and acted on.** *(NOT MADE. `docs/part4_depth_gate.md`. Depth is built, wired and **disabled** (`depth_enabled = False`) — off is the safe default for an unproven feature in a 6 GB budget, but off is not a decision. The experiment needs at least 8 images producing measurable morphometrics and there are currently **zero**, so it is blocked behind the calibration below, not merely behind fixtures. **The §5.4 gate was also found to be only half-answerable in Part 4** and has been corrected accordingly: see §5.4. The results table in `docs/part4_depth_gate.md` is empty and must be filled either way — a negative result is a legitimate deliverable.)*
- [x] All feature blocks validate against the Part 1 schema. *(`pose`, `morphometrics`, `appearance` and `depth` were defined in Part 1; re-exporting the schema produced no diff, so no TypeScript regeneration was needed.)*

**The four unticked criteria are blocked on ground truth, not on code.** No file in this
repository records what colour the dog in a given photograph actually is. The tooling to fix
that ships with this part: `backend/scripts/annotate_part4.py` (a correction UI that
pre-fills the pipeline's predictions) and `backend/scripts/evaluate_part4.py` (which
**refuses to run without annotations** rather than scoring the code against its own output).
The affected thresholds are listed as uncalibrated in `docs/part4_features.md`.

**And one measured result that should temper expectations.** Over the 31 real COCO dog
photographs, **0 currently classify as `usable_for_measurement`** and 19 of 31 read as
"frontal" — which is not credible for a general photo corpus. No morphometric ratio is
produced for any real photograph today. The likely conclusion is that `_classify_view` needs
reworking rather than its numbers nudging. The thresholds were deliberately **not** adjusted:
there is nothing to adjust them against yet, and tuning until a pleasing number of photos
become "measurable" is fitting to noise rather than calibrating. The refusal path is verified
and correct; the acceptance path is unproven. See `PROJECT_STATE.md` §3.0a for the sequence.

**2026-09-05 — ground truth gathered, and it confirms rework rather than re-tuning.** 45
COCO fixture images were annotated, but the fixture set is Part 3's detector-precision set —
it deliberately includes 14 non-dog distractors (cat, bear, person, house...) and 7 ambiguous
multi-dog scenes the annotation tool had no way to disambiguate. Both `annotate_part4.py` and
`evaluate_part4.py` were fixed to filter against `fixtures/real/labels.json` (which already
records `expect_dog`/`dog_count` per image), leaving **24 clean, unambiguous, human-labelled
photographs** — real evidence, correctly scoped. Scored against them:

| Field | Accuracy | Gate |
|---|---|---|
| view | 14.3% (n=21) | FAIL |
| posture | 25.0% (n=20) | FAIL |
| colour | 83.3% (n=24) | FAIL, close |
| ear_shape | 0% (n=19) | not gated — downstream of the view gate |
| tail_carriage | 0% (n=11) | not gated |

**A follow-up diagnostic ruled out "wrong threshold" as the explanation.** Three independent
geometric signals were measured against the same 24 labels — the existing shoulder/hip
lateral-spread ratio, the detection box's aspect ratio, and the segmentation mask's own shape
(eccentricity via image moments, which integrates the whole silhouette rather than two
keypoints). **All three overlap heavily across true view classes**; none separates them at
any threshold. `profile_left`/`profile_right` mask elongation ranged 1.3–6.7, `frontal`
ranged 1.7–4.7 — almost the same span. The dominant driver turns out to be **posture, not
view**: a sitting frontal dog and a standing profile dog can have similar silhouette shape,
while a jumping profile dog looks nothing like a standing one. This is a real result across
three signals, not one bad guess — recalibrating `_classify_view`'s thresholds will not fix
it. `ear_shape`'s 0% is a mechanical consequence of this (`_EAR_VIEWS` gates ear reading on
view, and view rarely lands correctly), not a separate bug.

There is also a sample-size problem: 24 labels spread across 5 view × 6 posture classes is
1–3 examples per cell — too thin to fit any new rule (geometric or learned) without simply
overfitting to this set, which is the manufactured-evidence failure mode this part has
already refused once (§3.0a).

**Decision: defer, do not rework blind.** Breed identification does not depend on this — the
Part 6 classifier reads pixels directly and Part 4 is optional fusion input only (roadmap
line 858); the roadmap's own hedge on that fusion experiment already expected it might not
help ("the CNN already sees the same pixels"). A real fix needs either substantially more
annotated data across the full view × posture grid, or a fundamentally different approach —
neither is worth blocking Part 5 for. See `PROJECT_STATE.md` §3 for the current status and
resume point.

### Potential Problems
- **This is the highest-risk part of the project.** Quadruped pose on arbitrary user photos is genuinely hard, and a large fraction of real uploads will be non-standard postures. Mitigation: the `null`-not-guess rule means degraded pose produces *fewer* features rather than *wrong* features, and the system degrades gracefully to a classifier-only result.
- **Coat colour under coloured lighting** (indoor tungsten, sunset) systematically shifts. Mitigation: grey-world white balance normalization before clustering, and a `colour_confidence` field.
- **Brindle and merle are genuinely hard** to distinguish from shadow and from each other. Mitigation: allow `unknown`; do not force a pattern label.
- **DeepLabCut and MMPose both have heavy dependency trees** that can conflict with the main environment on Windows. Mitigation: if conflicts arise, isolate the pose model in its own venv behind a thin subprocess or local HTTP boundary — the `PipelineStage` interface makes this swap invisible to the rest of the system.
- **Scope creep.** This part could absorb unlimited time. Mitigation: implement the six highest-value morphometrics first, ship, and only extend if Part 8 shows the LLM needs more.

### Alternatives
- **Skip explicit feature engineering entirely** and hand the LLM only the classifier's output and probabilities. Much simpler, and the verification step becomes far weaker — the LLM would have nothing independent to check against. Rejected, because it would hollow out the project's central idea.
- **Train a multi-task CNN** to predict features (ear shape, coat length, pattern) directly as auxiliary heads on the breed classifier. Technically elegant and probably more accurate, but requires per-attribute labels that no public dog dataset provides. Noted as a strong future direction in §12.
- **3D model fitting (BARC / SMAL for dogs)** would give genuine 3D morphometrics. Far too heavy for 6 GB and for this timeline, but it is the principled long-term answer.

---

## PART 5 — Breed Dataset Construction & the Evaluation Harness

### Objective
Build the dataset and, just as importantly, **the evaluation harness that will judge every model
you train**. Doing this before any training means you never tune against a moving target and you
never discover leakage after a week of experiments.

### Components
- **Stanford Dogs** (120 breeds, ~20,580 images) — the primary corpus
- **Tsinghua Dogs** (130 breeds, ~70,000 images) — optional expansion, larger and more varied
- **Oxford-IIIT Pet** (25 dog breeds) — useful as a held-out cross-dataset test
- A small **hand-collected real-world set** (~200 phone photos, including mixed breeds) — the honest test
- Non-dog and OOD sets for rejection testing: cats, wolves/foxes, other animals, plush toys
- `webdataset` or plain `ImageFolder`; Albumentations for augmentation
- DVC or a simple manifest-with-checksums approach for dataset versioning
- Weights & Biases or TensorBoard for experiment tracking

### Inputs
Public datasets; the Part 3 pipeline (used to pre-crop training images consistently with inference).

### Outputs
- A versioned dataset with **frozen train/val/test splits** and a manifest committed to the repo.
- The evaluation harness: metrics, per-class reports, confusion matrices, calibration plots, OOD curves.
- `DATASET_CARD.md`: sources, licenses, class list, counts, known biases, preprocessing.

### Dependencies
Parts 1, 2, 3. (Part 4 is not required — features are fused later, in Part 6.)

### Implementation Tasks
1. Download Stanford Dogs; verify integrity; **record its non-commercial license in `DATASET_CARD.md` and in §4.1's implications**.
2. Normalize the class taxonomy: canonical snake_case breed IDs, display names, aliases, and a mapping to FCI/AKC groups. This taxonomy is shared with the Breed Feature Database in Part 7 and must be defined once, here.
3. **Deduplicate.** Perceptual hashing across the whole corpus, and specifically across split boundaries. Near-duplicates leaking from train into test are the most common cause of inflated fine-grained accuracy.
4. **Create frozen, stratified splits** (e.g. 70/15/15) and commit the manifest. Splits are never regenerated; a new split gets a new version number.
5. **Preprocess consistently with inference.** Run the Part 3 detector/segmenter over the training images so the model trains on the same kind of crop it will see at inference. This is the single highest-impact data decision in the project — train/inference preprocessing skew is a silent accuracy killer.
6. Cache preprocessed crops to disk (Stanford Dogs at 320 px is only a few GB; `E:` has ample room).
7. Define the augmentation policy: random resized crop, horizontal flip, colour jitter (**conservative** — aggressive hue jitter destroys the coat-colour signal that distinguishes breeds), rotation, blur/noise to match real phone photos, RandAugment as an option.
8. Assemble the OOD/rejection evaluation set: cats, wolves, foxes, other animals, plush dogs, and — importantly — **mixed-breed dogs**, which should ideally trigger rejection or low confidence.
9. Assemble the real-world phone-photo set. Hand-label breeds where known, mark unknown/mixed explicitly. **This is the set that tells you the truth**; benchmark accuracy on Stanford Dogs test will be substantially higher than reality.
10. Build the evaluation harness: top-1, top-3, top-5, macro-F1, per-class precision/recall, confusion matrix, **expected calibration error (ECE)**, reliability diagrams, and OOD AUROC. One command, one report.
11. Set up experiment tracking so every run's config, metrics, and artifacts are recorded.

### Testing
- Assert zero perceptual-hash collisions across split boundaries.
- Assert class balance is within expected bounds; document the tail classes.
- Assert every image in the manifest exists and its checksum matches.
- Run the harness against a trivial baseline (random, and majority-class) to prove it reports sane numbers.
- Visually inspect ~100 preprocessed crops to confirm the Part 3 pipeline is not mangling training data.

### Completion Criteria
- [x] Splits are frozen, committed, and provably leak-free. *(120 breeds, 20,580 raw images
  -> 20,360 after dedup. `backend/scripts/fetch_breed_dataset.py`, manifests in
  `fixtures/part5/`. Leak-freedom asserted by `tests/test_part5_dataset.py`
  (`TestNoLeakage`), which failed on first run - see 2026-09-08 finding below - and passes
  now.)*
- [x] `DATASET_CARD.md` complete, including licensing and known biases. *(Generated, not
  hand-typed, by the same script - see HARDWARE_BASELINE.md for the same convention.)*
- [x] Preprocessed crops generated by the actual inference pipeline. *(Complete, 2026-09-09.
  `backend/scripts/preprocess_breed_dataset.py`, same Detector -> Segmenter ->
  `crops.background_suppressed()` path as inference. 20,113 of 20,360 images kept (98.8%);
  247 skipped as "no dog detected" or "unusable mask" - a sane rate for a curated dataset,
  consistent with Part 3's near-perfect measured precision/recall. Spot-checked visually
  across breeds and splits (head shots and full-body, short and long coats): clean subject
  isolation, correctly feathered grey background, no mangling.)*
- [x] Evaluation harness runs end to end and produces a full report from a checkpoint path.
  *(`backend/scripts/evaluate_breed_classifier.py`. Verified against both roadmap-mandated
  trivial baselines before any real model exists: `random` top-1 0.9% (~1/120, as expected),
  `majority` top-1 1.2%, macro-F1 ~0. This also caught a real bug - see below.)*
- [ ] The real-world and OOD evaluation sets exist and are labelled. *(Partial. OOD
  currently reuses the 8 non-dog images already in `fixtures/real/` from Part 3
  (cat/other-animal) - functional but thin; wolves/foxes/plush toys not yet added. The
  ~200-photo real-world hand-collected set does not exist yet - owner-dependent, same
  shape as Part 4's ground-truth gap.)*

**Two real bugs found by actually running this, both fixed same day:**

1. **Cross-breed label noise, missed by per-breed-scoped dedup.** The near-duplicate
   Hamming-distance pass was deliberately scoped per breed (for `O(n^2)` cost reasons - see
   Implementation Tasks), but `tests/test_part5_dataset.py` failed on first run: the exact
   same photograph (`n02085782_186.jpg`) is filed under **both** `Japanese_spaniel` and
   `Blenheim_spaniel` in the source dataset - identical file, conflicting label, not a
   near-duplicate crop. Per-breed scoping structurally cannot see across breed boundaries.
   Fixed with a cheap global exact-hash pass that runs first: 46 such photographs found,
   92 copies dropped entirely (not arbitrarily assigned to one breed - there is no
   principled way to know which label was correct). This is exactly the "genuine mislabels"
   risk this section's Potential Problems already named.
2. **AUROC computation reported 1.0 for a baseline with zero actual signal.** The
   `majority` baseline gives every image - in-distribution or OOD - the identical fixed
   prediction, so it should score right at chance (AUROC 0.5) on the OOD-vs-ID task. It
   read 1.0000. Cause: the rank-sum AUROC formula used plain `argsort`, which hands out
   distinct sequential ranks even to exactly-tied scores, manufacturing separation that
   is not there. Fixed with `scipy.stats.rankdata(method="average")`, the standard tie
   correction; `majority` now reads exactly 0.5000 as it should, `random` reads ~0.59 (noisy
   - only 8 OOD examples). Found only because the harness was actually run against both
   baselines before trusting it, per this section's own Testing requirement.

### Potential Problems
- **Stanford Dogs is small, dated (sourced from ImageNet), and purebred-only.** Some classes have barely 150 images. Mitigation: consider Tsinghua Dogs to expand; rely on transfer learning; be honest about tail-class performance in the model card.
- **Label noise.** Stanford Dogs contains genuine mislabels and images with several dogs. Mitigation: after a first training run, use confident-learning-style loss ranking to surface the worst-labelled examples and hand-review the top few hundred.
- **Windows path length and `num_workers`.** Long dataset paths and multiprocessing DataLoaders behave differently on Windows. Mitigation: short cache paths; start with `num_workers=4` and set `persistent_workers=True`.
- **Disk usage.** Full-resolution copies plus caches add up. Mitigation: keep only preprocessed crops at 320 px; delete raw archives after extraction.
- **The temptation to look at the test set.** Mitigation: the harness reports validation metrics by default; test-set evaluation requires an explicit flag and is run only at part completion.

### Alternatives
- **Stanford Dogs only** (simplest, ~120 classes, fastest to a working model) vs **Stanford + Tsinghua merged** (more data, more classes, taxonomy reconciliation work, still non-commercial). **Recommendation: start with Stanford Dogs alone, ship a working classifier, then evaluate whether adding Tsinghua is worth the merge cost.**
- **Scraping additional images.** Improves coverage and real-world realism; brings copyright, consent, and quality-control problems. Not recommended.
- **Synthetic augmentation via generative models.** Interesting, unproven for fine-grained breed features, and likely to introduce artifacts the classifier learns instead of morphology. Rejected.

---

## PART 6 — Breed Classifier: Training, Calibration & Open-Set Rejection (Stage H)

### Objective
Train the breed classifier and — the part that matters most for this application — make its
**confidence trustworthy** and give it the ability to say "I don't know." A 90%-accurate model
that is confidently wrong on the other 10% is worse here than an 85%-accurate model that flags
its own uncertainty.

### Components
- PyTorch training loop with AMP (mixed precision), cosine schedule, label smoothing
- Backbones: **DINOv2 ViT-S/14 linear probe** (baseline), **ConvNeXt-Tiny**, **EfficientNetV2-S** (fine-tuned)
- `timm` for backbones and training utilities
- Temperature scaling for calibration
- Energy-based / max-logit OOD scoring
- Optional feature fusion: the Part 4 feature vector concatenated before the classification head

### Inputs
The Part 5 dataset and harness; optionally the Part 4 feature vectors.

### Outputs
- A trained, calibrated checkpoint with a recorded version string.
- The `breed_prediction` block of the Evidence Packet, including calibrated probabilities, top-k alternatives, an OOD score, a `decision` enum, and a `possible_mixed_breed` flag.
- `MODEL_CARD.md`: architecture, training config, metrics, calibration, and — stated plainly — limitations.

### Dependencies
Parts 1, 5. (Part 4 optional, for fusion.)

### Implementation Tasks
1. **Establish the baseline first.** Freeze DINOv2 ViT-S/14, extract embeddings once for the whole dataset, train a linear probe. This takes minutes and often reaches surprisingly high accuracy. **Every subsequent experiment must beat this number or it is not worth its complexity.**
2. Fine-tune ConvNeXt-Tiny at 224 px, AMP, batch 32, gradient accumulation if needed. Measure VRAM; 6 GB should accommodate this comfortably.
3. Fine-tune EfficientNetV2-S as a second candidate; compare.
4. Progressive resizing: 224 px to convergence, then a short fine-tune at 320 px — fine-grained breed cues (muzzle shape, ear set, coat texture) benefit measurably from resolution.
5. Two-stage schedule: freeze the backbone and train the head, then unfreeze with a discriminative (layer-wise decayed) learning rate.
6. **Calibrate.** Fit a temperature on the validation split; report ECE before and after; produce reliability diagrams. This is non-negotiable — the confidence number is shown to users and consumed by the LLM, so it must mean something.
7. **Open-set rejection.** Implement energy scoring; sweep the threshold against the Part 5 OOD set; select an operating point that favours saying "unsure" over being confidently wrong. Produce the ROC and record the chosen threshold and its false-rejection rate.
8. **The `decision` enum.** Combine calibrated top-1 probability, the margin to top-2, the OOD score, and Part 2/3 quality signals into `confident` / `provisional` / `insufficient_evidence`. Implement this as an explicit, readable, testable rule function — not a magic threshold buried in the model.
9. **Mixed-breed heuristic.** A flat probability distribution across several breeds from different FCI groups is weak evidence of a purebred; set `possible_mixed_breed`. This is a heuristic and must be labelled as one.
10. Optional fusion experiment: concatenate the Part 4 morphometric/appearance vector before the head. Measure whether it helps. **Report the result honestly either way** — it may well not help, since the CNN already sees the same pixels.
11. Export the final checkpoint with a version string, embed that version in the Evidence Packet, and write `MODEL_CARD.md`.
12. Integrate as a `PipelineStage`; measure VRAM and latency; confirm release.

### Testing
- Full harness report on the validation set for every candidate; test set touched only once, at the end.
- **Report real-world-set accuracy separately and prominently** — expect a substantial drop from benchmark accuracy, and treat that gap as the honest headline number.
- Calibration: ECE below a target (e.g. 0.05) after temperature scaling.
- Rejection: on the OOD set, assert the majority produce `insufficient_evidence`.
- Regression test: a fixed set of ~20 images with expected top-1 breeds, so future model swaps are checked.
- Determinism: same image, same seed, same output.

### Completion Criteria
- [x] Top-1 accuracy on the Stanford Dogs test split at or above roughly 85%. **86.8% measured on test** (n=3005, ConvNeXt-Tiny, single touch after EfficientNetV2-S and 320px candidates were both compared and rejected on val - `docs/part6_final_test_report.json`).
- [x] ECE below 0.05 after calibration, with reliability diagrams committed. **0.0286 on test** (val was 0.0231; both under target). Diagrams at `docs/part6_final_val_report.reliability.png` and `docs/part6_final_test_report.reliability.png`.
- [ ] OOD AUROC above 0.85 on the rejection set. **0.9818 on test / 0.9861 on val** - numerically exceeds the target, but the rejection set is still 14 images, a proof-of-concept size the harness and `tune_ood_rejection.py` both say so out loud about. Left unchecked until the set is large enough (PROJECT_STATE.md §3.1) for the number to mean what this criterion intends - confirmed with the project owner (2026-09-14) to remain an open item rather than block the rest of Part 6.
- [x] The `decision` rule is implemented, unit-tested, and documented. *`app/cv/breed_decision.py`, 17 tests (`tests/test_part6_breed_decision.py`), documented in both this file and PROJECT_STATE.md §3.8.*
- [ ] Real-world-set performance measured and recorded, however uncomfortable the number. *The ~200-photo real-world set doesn't exist yet (Part 5 §3.1's second open gap) - can't be measured until it does. Confirmed with the project owner (2026-09-14) to remain open rather than block the rest of Part 6; photos are being gathered.*
- [x] `MODEL_CARD.md` written, including the mixed-breed limitation from §5.1. Generated by `backend/scripts/generate_model_card.py` from the measured reports above, same convention as `DATASET_CARD.md`.
- [x] Inference under ~1 s on the 3060, VRAM released cleanly. **~0.80s median steady-state latency** for the full real pipeline (quality through breed and depth), **~950 MB resident, ~73 MB after `model_manager.release_all()`** (clean, well under the 512 MB threshold). Measured with real models on an RTX 3060 Laptop GPU.

### Potential Problems
- **Benchmark accuracy will overstate real performance**, possibly by a wide margin, because Stanford Dogs images are curated and purebred. Mitigation: the real-world set exists precisely to keep you honest; quote both numbers everywhere.
- **Tail classes with few images will perform poorly** and drag macro-F1 down. Mitigation: class-balanced sampling or loss weighting; report per-class metrics rather than hiding behind the mean.
- **Visually near-identical breeds** (Alaskan Malamute vs Siberian Husky, Belgian Malinois vs German Shepherd, Whippet vs Italian Greyhound) will confuse. Mitigation: this is genuinely correct behaviour — surface them as alternatives with close probabilities rather than forcing a winner. The confusion matrix should show these pairs, and that is a feature.
- **Overfitting on a small dataset.** Mitigation: strong augmentation, early stopping on validation, freeze-then-unfreeze schedule, and prefer the smaller backbone when results tie.
- **Calibration drift after any pipeline change.** Mitigation: re-fit temperature whenever preprocessing changes; the model version string must change too.

### Alternatives
- **Larger backbones (ViT-B, ConvNeXt-Small)** — a few points more accuracy, more VRAM, slower. Try only if the small models plateau below target.
- **Metric learning (ArcFace) with a nearest-centroid head** — often better open-set behaviour and makes "this is between two breeds" natural to express. **A strong fallback if energy-based rejection underperforms.**
- **Hierarchical classification** (predict FCI group, then breed within group). More interpretable, matches how the Breed Feature Database is organized, and degrades gracefully to "some kind of scenthound." Attractive, more implementation work; noted for §12.
- **Deep ensembles** for better uncertainty — the textbook answer, but N times the VRAM and latency. Not affordable here.

### Progress (2026-09-12, started)

**Task 1 done and harness-verified.** DINOv2 ViT-S/14, frozen, at its own native 518px
(the preprocessed images cap at 320px, so upscaling costs nothing real but avoids
interpolating the pretrained position embeddings entirely). Embeddings extracted once,
cached, and a `nn.Linear(384, 120)` head trained on top in seconds. **83.9% top-1, 96.1%
top-3, 97.3% top-5, macro-F1 0.8356 on val (n=3059)**, verified by the same
checkpoint-agnostic harness Part 5 built - not just the training script's own number.
ECE (0.167) and OOD AUROC (`n/a`) are both expected to be unhelpful at this stage since
neither calibration (task 6) nor real-checkpoint OOD scoring (task 7) exist yet. This is
the number every later experiment must beat.

Two things fixed along the way, both recorded in `PROJECT_STATE.md` §3.8: a new
environment trap (`huggingface_hub`'s `httpx`-based downloader fails against Norton's TLS
interception in a way `SSL_CERT_FILE` cannot fix - worked around with a small
`backend/scripts/_hf_weights.py` helper that downloads via PowerShell instead, reused by
every Part 6 script), and a non-determinism bug in the baseline training loop itself (no
random seed - two runs gave different numbers, violating this same section's own
"Determinism: same image, same seed, same output" requirement).

**Task 2 (ConvNeXt-Tiny fine-tune, tasks 5/6's two-stage schedule) done and
harness-verified.** A 1-epoch timing trial - run deliberately before committing to a full
schedule, per this task's own "Measure VRAM" instruction - showed 95s/epoch for the
frozen-backbone head stage (441 MB peak VRAM) and 255s/epoch for the full-fine-tune stage
(2,430 MB peak VRAM), comfortably inside the 5,602 MB measured budget. The full run (3
head epochs + 15 fine-tune epochs, ~46 minutes) converged by epoch 9-13 of stage B (val
top-1 oscillating 86.3-86.8%, plateaued rather than still improving). Best checkpoint
scored by the same harness that verified task 1: **86.8% top-1, 96.3% top-3, 97.5%
top-5, macro-F1 0.8638 on val** - +2.9 points over the frozen baseline, and ECE improved
to 0.128 from fine-tuning alone (still nowhere near the ≤0.05 target; that needs real
calibration, task 6, next).

**Task 6 (calibration) done and harness-verified.** Standard temperature scaling (Guo et
al. 2017): a single scalar `T`, fit by LBFGS minimizing NLL on the val split's raw logits.
`evaluate_breed_classifier.py` was refactored so its forward-pass logic is shared with the
new `calibrate_breed_classifier.py` rather than duplicated, and so it applies a
checkpoint's `temperature` field automatically (default `1.0`) - calibration is a property
of the checkpoint, not a step callers must remember to invoke separately. **ECE: 0.1276 →
0.0231**, under the 0.05 target, at `T=0.7238` (below 1.0 - the model was actually
*under*confident, plausibly from label smoothing during training). Top-1/3/5 and macro-F1
unchanged, asserted in-script and confirmed independently by the harness - exactly as
required, since temperature scaling can reshape confidence but never change which class
wins.

**Task 7 (open-set rejection) done.** `evaluate_breed_classifier.py` refactored so a
checkpoint's model/transform can run over arbitrary image paths
(`load_checkpoint_model`/`image_paths_logits`), not just split-manifest entries, enabling
a real energy score (Liu et al. 2020, `E(x) = -T·logsumexp(logits/T)`) for real-checkpoint
OOD scoring - the harness's OOD AUROC column is wired for real now, not just the trivial
baselines. New `backend/scripts/tune_ood_rejection.py` sweeps every distinct threshold
against the Part 5 OOD set and picks the tightest one that still catches every known OOD
example, favouring "unsure" over "confidently wrong" per this task's own instruction.
**OOD AUROC 0.9861; chosen threshold catches 14/14 known OOD images at a 3.69% ID
false-rejection rate.** (The OOD set turned out to be 14 images, not the "8" a stale
PROJECT_STATE.md note claimed - corrected there too.) Still a proof-of-concept set by any
measure - the script says so in its own output - so this is an honestly-measured number,
not yet a production-trustworthy threshold.

**Tasks 8-9 (decision rule, mixed-breed heuristic) done, unit-tested.** New
`app/cv/breed_decision.py` (real inference-time app code, not a training script):
`decide()` implements this task's own four-question design exactly - OOD gate first
(overrides softmax confidence entirely), then probability floor, then margin-to-runner-up
(a thin margin between visually similar breeds stays `PROVISIONAL`, deliberately, per this
section's own Potential Problems entry), then a Part 2/3 quality cap. 17 tests, all
passing. `is_possible_mixed_breed()` implements the flat-distribution-across-FCI-groups
heuristic generically over an injectable group mapping rather than a hand-authored one -
authoring the real 120-breed mapping accurately is Part 7's job, not Part 6's; a breed
missing from the mapping is excluded from the group count rather than guessed.

### Progress (2026-09-14, continued)

**Task 3 (EfficientNetV2-S comparison) done.** `train_breed_finetune.py` was generalised
to take `--arch` and `--input-size` rather than hard-coding ConvNeXt-Tiny - head/backbone
parameter identification now works by comparing shapes against a freshly-initialised
model rather than assuming a fixed layer name (`head.fc.*` for ConvNeXt,
`classifier.*` for EfficientNet), so the same script now serves every candidate.
`tf_efficientnetv2_s.in21k_ft_in1k`, same training budget and schedule as the chosen
ConvNeXt-Tiny run, scored **78.6% val top-1** - 8.2pp worse, harness-verified
(`docs/part6_effnetv2s_eval_report.json`). Not adopted.

**Task 4 (progressive resizing to 320px) done.** A 1-epoch timing trial first (this
task's own "measure VRAM" discipline): 289s/epoch, 4,552 MB peak VRAM - comfortably
inside budget but noticeably tighter than 224px's 2,430 MB. The full 5-epoch
continuation from the already-converged 224px checkpoint plateaued at **86.3% val
top-1** - 0.5pp *below* the 224px number, within the ~0.6pp standard error a 3,059-image
val set carries at this accuracy level. Harness-verified
(`docs/part6_convnext_320px_eval_report.json`). **Not adopted: no measurable gain for a
real VRAM/latency cost** - an honest negative result, the same category as the depth
gate.

**Final candidate selection: ConvNeXt-Tiny at 224px** (`convnext_tiny_finetuned.pt`,
already calibrated and OOD-tuned from the 2026-09-12 session) beats both new candidates
on val and needed no retraining.

**Test set touched once, as designed**, only after the above comparisons were settled
on val: **86.8% top-1, 96.2% top-3, 97.2% top-5, macro-F1 0.8645, ECE 0.0286, OOD AUROC
0.9818** (n=3005, `docs/part6_final_test_report.json`) - tracks val closely (86.8%/0.8638
there), no sign of having been indirectly tuned to val's quirks.

**Task 12 (PipelineStage integration) done.** New `app/cv/breed_classifier.py`
(`BreedClassifier`, mirrors `app/cv/pose.py`'s load/predict shape) and
`app/pipeline/stages/breed.py` (`BreedStage`), registered in
`analysis_service.build_pipeline()` after `AppearanceStage`. Reads
`dog_crop_clean` - the same background-suppressed, margin-cropped image
`preprocess_breed_dataset.py` trained on - never a raw uncropped photo. A shared
`app/cv/energy.py` now holds the energy-score formula so the live classifier and the
training-time harness/threshold-tuning scripts can never silently diverge on how OOD
scoring works (previously duplicated in `evaluate_breed_classifier.py`). Frontend:
new `BreedResult.tsx` wired into the results screen per UI_SPEC.md §5.5 item 2
("Closest match", ranked alternatives with bars, the `insufficient_evidence` first-class
"unable to identify" state, the mixed-breed caveat).

**Measured on the full real pipeline, real models, RTX 3060 Laptop GPU:
~0.80s median steady-state latency, ~950 MB resident VRAM, ~73 MB after
`model_manager.release_all()`** - both comfortably inside this task's own targets.

**Task 11 (`MODEL_CARD.md`) done** - generated by new `backend/scripts/generate_model_card.py`
from the eval reports and checkpoint metadata above, the same generated-not-hand-typed
convention `DATASET_CARD.md` uses. States the mixed-breed limitation (§5.1) plainly, and
does not hide the two data-dependent gaps (thin OOD set, no real-world set yet).

**Task 10 (optional fusion experiment) done.** New `extract_part4_features.py`
(re-runs Detector → Segmenter → Pose → Appearance on the *original* images, since
`preprocess_breed_dataset.py` did not keep the mask) ran over the full dataset -
14,049 train + 3,059 val feature vectors, 2.65 hours total on an idle GPU (0.55-0.58s/
image). Confirmed at full scale what the 50-image smoke test suggested: morphometric
ratios measured on only ~2-6% of rows, ear/tail a little higher (~6%) - Part 4's known
view/posture gating (§3.2) applies here exactly as it does to real photos, so the fused
vector carries mostly colour/coat/pattern signal, not proportions.

**One real bug found and fixed before trusting the result.** The first `train_breed_fusion.py`
run scored a catastrophic 8.0% val top-1 - not a negative finding, a broken backbone load:
the line loading the base checkpoint's weights into the fusion model's backbone
submodule unconditionally stripped `len("backbone.")` characters off every state-dict
key, but the base checkpoint's keys (a *plain* `timm` model, per
`train_breed_finetune.py`'s own checkpoint contract) never had that prefix to begin
with - it silently mangled almost every parameter name, loading a near-random backbone
in disguise. Fixed by dropping the prefix-stripping entirely and instead keeping only
keys whose shape matches the num_classes=0 backbone's own parameters (the same
generic technique `train_breed_finetune.py::_build_model` already uses for head
detection) - a first attempt at this fix still hard-coded `("head.", "classifier.")` as
the exclusion prefix and over-dropped ConvNeXt's `head.norm.*` (part of feature
normalization, not the classifier) along with `head.fc.*`, caught immediately by a new
assertion that backbone loading leaves zero missing/unexpected keys. A 1-epoch sanity
check (85.3% val top-1, a sane starting point) confirmed the fix before committing to
the full 8-epoch run.

**Real result: fusion reached 86.66% val top-1 against the non-fusion base checkpoint's
86.79% on the identical rows (-0.13pp) - fusion did not help**, noise for a 3,059-row
val set, confirming the roadmap's own prediction ("may well not help, since the CNN
already sees the same pixels"). See `docs/part6_fusion_experiment.json` and
`MODEL_CARD.md`'s "Fusion experiment" section. **Deliberately never wired into the live
`BreedStage`** - see `train_breed_fusion.py`'s own docstring: a second model input
would mean running Part 4's pose/appearance stages on every request, and this result
gives no reason to pay that cost.

**Confirmed with the project owner (2026-09-14): the two data-dependent completion
criteria (a bigger OOD set, the real-world photo set) stay open rather than block
finishing the rest of Part 6** - real photos are being gathered separately. This mirrors
the precedent Part 5 already set for its own two open data gaps.

---

## PART 7 — Breed Feature Database & the Evidence Assembly Layer

### Objective
Build the structured knowledge base of breed characteristics, and the layer that joins CV output
with that knowledge into the finished Evidence Packet. This is what allows the LLM in Part 8 to
perform genuine cross-checking — comparing *observed* features against *expected* features for
the predicted breed — rather than merely restating the classifier.

### Components
- SQLAlchemy models + Alembic migrations on SQLite
- A **controlled vocabulary** shared with Part 4's feature extractor (this shared vocabulary is the point; free text would make comparison impossible)
- Seed data authored in structured form, in your own words, from reference knowledge — **never copied from copyrighted breed standards**
- An evidence-assembly service and a feature-agreement scoring function

### Inputs
The breed taxonomy from Part 5; the feature vocabulary from Part 4; CV outputs from Parts 2–6.

### Outputs
- A populated breed database covering all 120 classes.
- The `breed_reference` block of the Evidence Packet, containing expected features for the top-k breeds only.
- A **feature agreement report**: for each candidate breed, which observed features match, which conflict, and which are unmeasured.
- The complete, validated Evidence Packet — the deliverable the whole CV half of the project exists to produce.

### Dependencies
Parts 4, 5, 6.

### Implementation Tasks
1. Define the schema:
   - `breeds` — canonical ID, display name, FCI group, size class, typical weight/height ranges, aliases.
   - `breed_attributes` — `(breed_id, attribute, value, prevalence, variability)`. **Prevalence and variability are essential**: a Labrador is *usually* short-coated but coat colour varies across three standard colours, and the agreement scorer must not penalize legitimate within-breed variation.
   - `attribute_vocabulary` — the controlled term list, shared with Part 4, with allowed values per attribute.
   - `breed_health_notes` — breed-linked predispositions, each with a severity and a source note, **flagged as context only and never as a triage input** (per §5.1).
   - `breed_confusions` — known look-alike pairs, which the verification agent uses to reason about alternatives.
2. Author the seed data for all 120 breeds. This is substantial manual work; budget for it honestly. Structure it as a reviewable YAML/CSV source of truth that a loader script imports, so it can be diffed and corrected over time.
3. **Vocabulary reconciliation.** Every value Part 4 can emit must exist in the vocabulary, and vice versa. Enforce with a test that fails if the two drift apart. This is the highest-value test in this part.
4. Implement the **feature agreement scorer**: for a candidate breed and an observed feature set, produce per-attribute `match` / `conflict` / `unmeasured` / `within_variation`, plus an overall agreement score weighted by each feature's discriminative value and each observation's confidence.
5. Implement the **evidence assembly service**: run stages A–H, join breed reference data for the top-k predictions, compute agreement, attach warnings, validate against the schema, and emit the packet.
6. Add the packet to the API response and render it in a developer-facing debug view.
7. Implement Evidence Packet persistence for the session lifetime only, honouring the ephemeral policy.

### Testing
- Vocabulary reconciliation test (Part 4 emits ⊆ vocabulary; vocabulary ⊆ what the scorer understands).
- Referential integrity: every breed in the classifier's class list has a database row; no orphan attributes.
- Agreement scorer unit tests with hand-constructed cases: perfect match, clear conflict, all-unmeasured, within-variation.
- Golden-packet tests: for ~10 fixture images, the assembled packet matches a committed golden file (modulo timestamps/IDs). This catches regressions anywhere in the CV pipeline.
- Schema validation on every assembled packet.

### Completion Criteria
- [ ] All 120 breeds present with a complete attribute set.
- [ ] Vocabulary reconciliation test passes.
- [ ] The agreement scorer produces sensible, hand-verified results on the fixture set.
- [ ] Golden-packet tests pass for all fixtures.
- [ ] `POST /analyze` returns a complete, schema-valid Evidence Packet end to end.
- [ ] **No breed standard text has been copied verbatim from any source.**

### Potential Problems
- **The manual authoring effort is large and easy to underestimate.** 120 breeds times ~15 attributes is ~1,800 judgements. Mitigation: author the ~30 most common breeds fully first, provide sensible group-level defaults for the rest, and refine over time; mark completeness per breed so gaps are visible rather than silent.
- **Breed information quality varies** and sources disagree. Mitigation: record a source note per attribute; prefer attributes that are visually determinable over folklore.
- **Copyright.** Breed standards are copyrighted prose. Mitigation: store only structured factual attributes in your own words — facts are not protectable, prose is.
- **Over-weighting agreement.** If the LLM leans too hard on feature agreement, it will reject correct predictions for dogs that happen to be atypical individuals. Mitigation: `variability` fields, and prompt design in Part 8 that treats agreement as evidence rather than proof.
- **Health notes leaking into triage.** Mitigation: they are structurally separated in the schema and explicitly excluded from the triage input, enforced by test.

### Alternatives
- **Free-text breed descriptions embedded and retrieved by vector similarity (RAG).** Easier to author, much harder to compare precisely, and it invites hallucination. Rejected — structured comparison is the entire point of this part.
- **Learning breed attributes from the training data itself** (average the extracted features per class). Cheap, self-consistent, and it inherits every bias of the feature extractor, so it cannot serve as an independent check. **Useful as a supplement — an "observed norm" column alongside the authored one — but not as a replacement.**
- **Importing an existing structured breed dataset.** Worth a look, but licensing and coverage must be verified before depending on it.

---

## PART 8 — The Ollama Verification Agent

### Objective
Have the local LLM independently assess whether the CV prediction is supported by the evidence,
and classify the result as **VERIFIED**, **PROVISIONAL**, or **UNCERTAIN** — with reasons that
cite specific evidence fields. This is where the architectural principle in §1.1 pays off.

### Components
- Ollama with `qwen2.5:7b-instruct-q4_K_M` (primary) or `llama3.1:8b-instruct-q4_K_M`
- Structured output via Ollama's JSON-schema `format` parameter
- A prompt-building layer that accepts only an `EvidencePacket`
- An LLM evaluation harness with fixed packets and expected verdicts

### Inputs
A complete Evidence Packet from Part 7. **Nothing else. Certainly not the image.**

### Outputs
- A `VerificationResult`: verdict, confidence, supporting evidence (field references), conflicting evidence, an owner-facing explanation in plain language, and optionally a request for a better image with a specific reason.
- A revised, user-facing presentation of the breed result.

### Dependencies
Parts 1, 7. **Sequenced last within Track B (confirmed 2026-09-09) — Parts 9 and 10 start
first. This part's eval harness could run on mock packets today, but its value is higher
once Track A's real classifier exists to verify against. See `PROJECT_STATE.md` §3.4.**

### Implementation Tasks
1. Prompt architecture: a system prompt defining the role and its limits; a user message containing the serialized packet plus the agreement report; a JSON schema constraining the response.
2. **Encode the constraints in the prompt explicitly:** the agent has not seen the image; it may not propose a breed absent from the classifier's top-k; it must cite evidence field names; it must consider "mixed breed" whenever features conflict across breeds; it must return `UNCERTAIN` rather than guessing.
3. Define the verdict rubric concretely rather than vaguely:
   - **VERIFIED** — high calibrated confidence, high feature agreement, few or no conflicts, good image quality, measurements trustworthy.
   - **PROVISIONAL** — plausible but with a real caveat: a close alternative, partial features, degraded pose, or moderate quality.
   - **UNCERTAIN** — conflicting features, low confidence, high OOD score, unusable measurements, or probable mixed breed.
4. Serialize the packet compactly and legibly for a 7B model — verbose nested JSON degrades small-model reasoning. Consider a flattened, annotated rendering with units and confidences inline.
5. Set decoding parameters for determinism: low temperature, fixed seed, bounded `num_predict`.
6. **Guardrails:** validate the response against the schema; if the model names a breed outside top-k, reject and retry once, then fall back to a deterministic rule-based verdict derived from the agreement score. The system must never depend on the LLM behaving.
7. Implement the GPU handoff from §3.1: release CV models, confirm VRAM, invoke Ollama, and stream the response.
8. Build the **LLM evaluation harness**: 30–50 hand-constructed Evidence Packets covering clear-cut, borderline, conflicting, low-quality, OOD, and mixed-breed cases, each with an expected verdict. Run it on every prompt change and record the agreement rate. Prompts without an eval harness are unmaintainable.
9. Compare the two candidate models on the harness; pick one; record the comparison.
10. Frontend: present the verdict with its reasoning, showing supporting and conflicting evidence, and offer a re-upload path when the verdict is `UNCERTAIN`.

### Testing
- **The §1.1 guard test must pass** — no image data can reach the LLM.
- Eval harness agreement above a threshold (e.g. 80% exact verdict match, with no case where the model returns `VERIFIED` on a packet labelled `UNCERTAIN` — that asymmetric failure is the dangerous one and should be zero).
- Schema-validity rate of raw responses (target above 95% with JSON mode).
- Determinism test: identical packet, identical seed, identical verdict.
- Fallback test: force malformed responses and assert the deterministic fallback engages.
- Latency: verdict within roughly 10 s including model load.

### Completion Criteria
- [ ] The image-isolation guard passes and is part of the standard test run.
- [ ] Eval harness meets its thresholds, with zero unsafe `VERIFIED`-on-`UNCERTAIN` cases.
- [ ] The agent never returns a breed outside the classifier's top-k (enforced, not merely prompted).
- [ ] Deterministic fallback works when the LLM misbehaves.
- [ ] GPU handoff is clean, with no OOM across 50 consecutive full runs.
- [ ] Explanations are readable by a non-expert — judged by actually reading twenty of them.

### Potential Problems
- **A 7B model reasoning over dense JSON is not strong.** Mitigation: compact, pre-digested input; the agreement scoring is done in Python, not by the model; the model judges rather than calculates.
- **Sycophancy toward the classifier.** Small models tend to agree with whatever they are shown. Mitigation: include known-wrong packets in the eval set and measure the disagreement rate; if it is near zero, the prompt is broken.
- **VRAM thrash from repeated load/unload cycles.** Mitigation: tune `OLLAMA_KEEP_ALIVE` so the model stays resident through a conversation but releases before the next CV run.
- **JSON-mode failures and truncation.** Mitigation: schema-constrained output, bounded token limits, retry once, then deterministic fallback.
- **Prompt drift.** Mitigation: prompts are versioned files, not inline strings, and the eval harness runs on every change.

### Alternatives
- **Skip the LLM for verification and use a pure rule engine** over the agreement score. More reliable, fully deterministic, and produces stiff, unhelpful explanations. **This rule engine is built anyway as the fallback**, so the comparison is empirical: if it matches the LLM on the eval harness, prefer it and use the LLM only for phrasing.
- **A larger model via cloud API.** Better reasoning, breaks the local-execution requirement, adds cost and a privacy surface. Not now; noted as an option for the public-hosting phase.
- **Fine-tuning a small model on verification examples.** Would likely work well but requires building a training set of packet/verdict pairs. Noted in §12.

---

## PART 9 — Conversational Veterinary Triage

### Objective
Conduct an adaptive conversation about the dog's condition, and produce a **risk and urgency
assessment with possible explanations and recommended next steps** — while remaining
structurally incapable of claiming to diagnose. This is the highest-stakes part of the project
and is designed accordingly: the LLM runs the conversation, but **deterministic code owns the
safety decisions** (§5.5).

### Components
- A **symptom ontology**: canonical symptom IDs, severity weights, body systems, follow-up relations
- A **deterministic red-flag rule engine** (the safety floor)
- An LLM-driven question selector operating over the ontology
- A conversation state machine with structured, typed answers
- An output filter enforcing prohibited-content rules
- Ollama, same model as Part 8

### Inputs
The verification result and Evidence Packet from Part 8 (breed context, plus any pose/asymmetry observations), and the owner's answers.

### Outputs
- A structured `TriageResult`: urgency level, triggered red flags, possible explanations (each explicitly labelled as a possibility), recommended next steps, and what to monitor.
- The conversation transcript for the session.
- A trigger to Part 10 when urgency warrants professional care.

### Dependencies
Parts 1, 8. (Part 10 is triggered by this part but can be developed in parallel.) **Being
developed now (2026-09-09) against hand-authored mock Evidence Packets, in parallel with
Track A's Part 6/7 — see `PROJECT_STATE.md` §3.4.**

**Conversation style, confirmed 2026-09-09: hybrid.** Task 6's front-loaded red-flag screen
is the fixed safety floor asked every time; task 4's LLM-driven question selection supplies
the adaptive layer after that. Chosen over a fully open freeform chat (can't guarantee the
safety questions get asked) and a fully fixed checklist (can't dig into an unusual answer).

### Implementation Tasks
1. **Design the symptom ontology.** Canonical IDs (`vomiting`, `lethargy`, `lameness_hind_left`, `pale_gums`, …), each with body system, severity weight, typical follow-up questions, and time-course relevance. This is the structured backbone that keeps the conversation from becoming freeform chat.
2. **Implement the red-flag rule engine.** Hard-coded, reviewed, and unit-tested. Non-exhaustive list, to be expanded with care: signs of bloat/GDV (distended abdomen with unproductive retching), collapse, seizure, laboured or open-mouth breathing, pale/white/blue gums, suspected toxin ingestion (chocolate, xylitol, grapes, antifreeze, rodenticide, human medication), major trauma, inability to urinate, dystocia, heatstroke, uncontrolled bleeding, protracted vomiting in a puppy, sudden neurological signs. **Any hit forces `EMERGENCY_NOW` and this cannot be overridden by the LLM.**
3. Define urgency levels precisely: `EMERGENCY_NOW`, `URGENT_24H`, `SOON_ROUTINE`, `MONITOR_AT_HOME`, each with concrete meaning and concrete recommended actions.
4. **Question selection.** The LLM chooses the next question from the ontology given the state so far, constrained to return an ontology ID plus a natural-language phrasing — it does not invent arbitrary questions. Cap the conversation length (roughly 6–10 questions) and stop early once urgency is determined. Ask the highest-information question first: an open "what made you concerned?" followed by targeted narrowing.
5. **Structured answer capture.** Offer buttons or chips for common answers alongside free text, and parse free text into ontology terms. Structured answers are what the rule engine consumes; unstructured text is only for the LLM's context.
6. **Front-load the emergency check.** Screen for red flags in the first turn or two, before any leisurely history-taking. A dog with a distended abdomen should not be six questions deep into a coat-condition discussion.
7. **Assessment generation.** The LLM produces possible explanations, each explicitly framed as a possibility with the observations supporting it, plus what to watch for and what would escalate concern.
8. **Output filtering** (deterministic, applied after generation): block drug names with dosages, block definitive diagnosis phrasing, block any advice to delay care when a red flag is active, and require the disclaimer to be present. Filter failures cause regeneration, then a safe canned fallback.
9. **Breed context, carefully.** Breed-linked predispositions from Part 7 are shown as context ("Labradors are prone to X — worth mentioning to your vet"), never as a driver of urgency, and are suppressed entirely when the verification verdict is `UNCERTAIN`. **If we do not know the breed, we do not speculate on breed-linked risk.**
10. Prominent, persistent disclaimer in the UI — not buried in a footer, and repeated in the final assessment.
11. Frontend: chat interface with streaming, structured answer chips, an always-visible urgency indicator, and an emergency banner that appears the instant a red flag fires.
12. **Build the triage evaluation harness**: 40–60 scripted scenarios with expected urgency levels, including every red-flag category, ambiguous cases, and benign cases. This is a safety test suite, not a quality test suite.

### Progress (2026-09-09) — all 12 tasks done; Part 9 complete

**Update, same day, second pass:** tasks 4, 7 and 11 are now done too, closing out every
task in this part. The session was deliberately split in two: the deterministic safety core
first (below), then the LLM-adaptive layer and frontend once that floor was solid - see the
second dated block after this one for what the second pass added, and PROJECT_STATE.md
§3.5 for the full write-up.

Tasks 1, 2, 3, 5, 6, 8, 9 and 12 were done in the first pass. Tasks 4 and 7 (LLM-driven
question selection and assessment generation) and task 11 (frontend) were **not started**
at that point — a deliberate scope decision, confirmed with the project owner up front:
build the safety-critical deterministic floor first, on its own, before layering an LLM on
top of it. Task 10 (disclaimer) was done on the backend (`TriageResult.disclaimer` is
always populated, enforced by `output_filter.ensure_disclaimer`) but had no UI yet.

**What exists:** `app/schemas/triage.py` (the ontology's types, `UrgencyLevel` with a total
order via `URGENCY_RANK`, `TriageResult`), `app/triage/ontology.py` (24 symptoms — 13
red-flag, 10 benign, `vomiting_repeated` conditionally red-flag), `app/triage/red_flags.py`
(the rule engine plus `escalate_only`, the sole function anything may use to combine a
floor with a higher-level opinion), `app/triage/output_filter.py` (task 8's four checks),
`app/triage/breed_context.py` (task 9's suppression gate), `app/triage/state_machine.py`
(front-loaded emergency screen, then a fixed deterministic history order, capped and
early-terminating). `TriageSession` is written so the LLM-driven selector (task 4) can sit
in front of the deterministic order later without restructuring the state machine.

**A dependency this task list didn't reconcile with the Track B build order:** this part's
own "Inputs" section says it needs the verification result and Evidence Packet from Part 8
— but Part 8 is sequenced last within Track B (see this part's Dependencies note above and
PROJECT_STATE.md section 3.4). Resolved by extending the mock-Evidence-Packet precedent one
step further: `app/schemas/verification.py` hand-authors Part 8's `VerificationResult`
shape (verdict, breed, confidence, evidence) exactly as Part 8's own "Outputs" section
describes it, and `app/triage/mock_verification.py` supplies three instances (VERIFIED,
PROVISIONAL, UNCERTAIN) plus a toy predisposition map standing in for Part 7's breed
database — moved from `tests/fixtures/` to `app/` in the second pass once the triage demo
API needed the same mocks at runtime, not only in tests. Real instances replace these at
the Part 11 join, same as the Evidence Packet.

**Two rule-engine judgement calls made without a veterinarian's review** — flagged, per this
part's own Potential Problems section, for that review before any public exposure:

- **Bloat/GDV fires only when distension *and* unproductive retching are both present**,
  not on either alone. The roadmap's own task 2 describes the red flag as the combination
  ("distended abdomen with unproductive retching"), and each sign alone is common and far
  less specific — a full stomach after a big meal, or ordinary vomiting — so treating either
  alone as `EMERGENCY_NOW` would fire constantly and risks exactly the "over-triage fatigue"
  this part's Potential Problems section separately warns about. Either sign alone still
  raises the floor to `URGENT_24H` via severity weighting; it just isn't `EMERGENCY_NOW` on
  its own. See `app.triage.red_flags` module docstring.
- **Protracted vomiting is a red flag only in puppies** (task 2's own wording), because
  puppies dehydrate and decompensate far faster than adult dogs from the same fluid loss.
  The same symptom in an adult still raises the urgency floor, just not to `EMERGENCY_NOW`.

**The 40–60 scenario harness (task 12) landed at 43 scenarios** in
`tests/fixtures/triage_scenarios.py` — every one of the 13 `RedFlagCategory` values covered
individually, both combination rules exercised on both sides of their threshold, multiple
concurrent red flags, adversarial free text attempting to both downgrade and upgrade the
verdict (and failing to move it either way, since the engine never reads free text at all —
see `TriageAnswer.free_text`'s docstring), every benign symptom across the severity bands,
and a max-not-sum check for combined benign symptoms. It runs as
`tests/test_triage_safety.py`, marked `@pytest.mark.protected` — this is the suite
CLAUDE.md section "Three test suites that may never be skipped or deleted" names as suite 2.
501 tests total now pass (up from 387 before this session); `ruff` and `mypy` are clean.

**Environment correction, found while orienting for this part:** PROJECT_STATE.md's
hardware table said Ollama was not installed. It is (`0.33.3`), just not running as a
background service and holding no model larger than `qwen2.5:0.5b` — the target
`qwen2.5:7b-instruct-q4_K_M` from section 4.2 has never been pulled on this machine. This
only matters once tasks 4/7 need a real model; recorded here so whoever picks that up next
doesn't re-discover it. See PROJECT_STATE.md section 5.

### Progress (2026-09-09, second pass) — tasks 4, 7, 11 added; the LLM layer runs on `qwen2.5:0.5b`

**Model choice, asked of the project owner rather than assumed:** pull the target
`qwen2.5:7b-instruct-q4_K_M` now (a ~4.7 GB download, tight against 5,602 MB usable VRAM),
or use the already-pulled `qwen2.5:0.5b` and revisit once Part 8's own bake-off happens.
Chosen: **`qwen2.5:0.5b`, now `settings.triage_llm_model`** — a setting distinct from
`settings.ollama_model` (Part 8's own, unchanged at the 7B default) precisely so this choice
doesn't quietly become Part 8's.

**Task 4 — LLM-driven question selection** (`app/triage/question_selector.py`):
`LLMQuestionSelector` asks the model to choose one symptom ID from the exact list of
remaining ontology candidates, plus a suggested plain-language phrasing. Constrained by
Ollama's JSON-schema `format` parameter, and validated again in code: an ID outside the
candidate list, malformed JSON, or Ollama being unreachable all fall back to
`TriageSession.pending_question`'s fixed order (`FixedOrderSelector`) - the same guardrail
philosophy as Part 8 task 6, applied to question order instead of a verdict.
`app.triage.state_machine.TriageSession` gained `question_for`, `remaining_history_ids`,
`answered_history` and `present_symptoms` as the public seams this needed; its own
`pending_question` method is untouched and remains the always-available fallback path.

**Task 7 — LLM-authored explanations** (`app/triage/assessment.py`): `generate_assessment`
calls `TriageSession.finish()` first (unchanged, deterministic) and only ever adds to
`possible_explanations` - urgency, red flags, next steps and monitoring are never touched by
anything downstream of that call. Every proposed explanation runs through
`output_filter.check_output` before being trusted; a filtered explanation is dropped, not
sanitised. `PossibleExplanation.certainty` stays a fixed schema literal throughout, so there
is no field for the model to claim certainty in even if it tried.

**Task 11 — frontend** (`frontend/src/pages/TriagePage.tsx`, `useTriage.ts`,
`lib/triageApi.ts`, `UrgencyBadge.tsx`): a standalone page at `/triage`, reachable from a new
header nav link rather than appended to the (not yet built) real results screen - see
`UI_SPEC.md` §5.1's 2026-09-09 update. Its setup step is where the demo's mock verification
choice is made explicit (a dropdown: no breed result, verified Labrador, provisional Beagle,
uncertain/mixed), rather than hiding it. Implements UI_SPEC.md §5.7 and §3.3's exact urgency
copy and colour-plus-icon requirement. No literal token-streaming - each turn is one
request/response, which the roadmap's "streaming" wording doesn't actually require given how
short a 0.5B/7B completion is here.

**Verified end-to-end in a real browser against the real model** (not just the stubbed test
suite): the emergency-screen path (a ticked red flag ends the conversation immediately with
the "Emergency — go now" banner and emergency-specific canned copy), and the full
benign/history-taking path through seven adaptive LLM-selected questions to a final result
with LLM-generated "Possible: …" explanations correctly citing the selected mock breed's
predispositions. Zero fallback-path log lines (`malformed_response`, `invalid_symptom_id`,
`ollama_unavailable`, `filtered`) across this run - `qwen2.5:0.5b` produced valid,
in-schema, in-range output on every call, which is itself evidence the model-choice
decision above was reasonable for this task's scope.

**Every non-`ollama`-marked test injects a stub client** (`app/llm/client.OllamaClient`'s
guard still applies to every real call, since nothing bypasses it) so the suite stays fast
and deterministic regardless of what's running on the machine executing it.
`tests/test_triage_ollama_live.py`, marked `@pytest.mark.ollama`, is the one place that
calls the real server, and is what caught nothing wrong - both its cases passed against the
live model. **533 tests total** (up from 501 after the first pass); `ruff`, `mypy`, frontend
`tsc` and `vite build` all clean.

### Progress (2026-09-09, third pass) — task 5's "parse free text into ontology terms" built; model changed to `qwen2.5:3b-instruct-q4_K_M`

**Requested by the project owner after the second pass**: free text was being collected and
stored (`TriageAnswer.free_text`) but never actually read for anything beyond passive LLM
context. The owner wanted their own description to genuinely feed the conversation and the
explanations - task 5's own wording already anticipated this ("parse free text into ontology
terms... unstructured text is only for the LLM's context"), it just hadn't been built yet.

**New: `app/triage/text_extraction.py`.** An LLM maps an owner's free text onto the real
symptom ontology - never onto anything else. Every extracted `{symptom_id, present}` pair is
validated against the real ontology ID list before being trusted, exactly like task 4's
selector validates its choice against the candidate list. Wired into
`TriageSession.add_extracted_answers` (new), which merges extracted facts *monotonically*:
it can add a fact the fixed question flow hasn't reached yet - including a red flag - or
fill in a symptom the owner already addressed unprompted, but it can never downgrade a
symptom already confirmed present. This means **a red flag mentioned only in free text now
reaches `EMERGENCY_NOW` exactly like a ticked box would** - extraction produces an ordinary
structured answer before the deterministic engine ever sees it, not a second, less-audited
path to a verdict. Urgency computation itself (`app.triage.red_flags`) is completely
untouched by this change.

Wired into two places: the emergency screen gained an optional "describe in your own words"
note (`EmergencyScreenRequest.note`), extracted against the *full* ontology so a red flag
named only there still registers before `record_emergency_screen` runs; and every
per-question free-text answer is now also run through extraction, with the directly-answered
symptom excluded from what extraction can touch (the chip answer is always authoritative for
the symptom actually being asked about). Both `app.triage.question_selector` and
`app.triage.assessment`'s prompts now also receive the accumulated free-text notes as
context, not just the structured yes/no history.

**A real, measured model-quality finding drove a mid-session model change.** `qwen2.5:0.5b`
handled question selection and explanation generation fine (evidenced by the second pass's
clean live run) but was unreliable at extraction specifically - a harder task, scoring free
text against all ~23 ontology candidates rather than picking from a short list or writing a
sentence. Measured directly against the running model on five sentences before deciding
anything: two unambiguous positives ("she collapsed", "vomiting a lot and won't eat") were
missed entirely (empty extraction), while two other sentences - including one describing
*no* symptoms at all ("he's a good boy and loves the park") - produced 8+ symptoms marked
true, several of them red flags. That is not safe over-triage; it is a broken feature, since
every note would read as an emergency regardless of content. Presented to the project owner
with the measurements, per their own "install a better model only if needed" condition:
**switched to `qwen2.5:3b-instruct-q4_K_M`** (~1.9 GB pull, comfortable VRAM fit, a fallback
option the roadmap's own §3.1 F1 already named) rather than jumping straight to the 7B
target. The same five sentences on 3B: correct positive extraction on both misses, correctly
empty on the no-symptom sentence, no hallucinated flood. `settings.triage_llm_model` now
defaults to this model for all three of Part 9's LLM calls, still kept separate from
`settings.ollama_model` (Part 8's own, unchanged).

**Verified live in the browser against the real 3B model**, not just the measurement script
above: typed "She just collapsed suddenly and can't get up on her own, I'm really scared"
into the emergency screen's note with **zero boxes ticked**, and got a full, correct
`EMERGENCY_NOW` result - "Emergency — go now", the right canned next steps, and LLM-generated
explanations (heat stroke, dehydration, low blood sugar) all plausible causes of collapse,
correctly framed as "Possible: …". Separately, typed "no vomiting, but she's been scratching
herself a lot lately too" as a per-question free-text answer, and the very next adaptive
question moved on to an unrelated symptom rather than asking about itching again - confirming
extraction and the question selector's notes-awareness both worked together live, not just
against stubs.

**554 tests total** (up from 533); `ruff`, `mypy`, frontend `tsc` and `vite build` all clean.

### Progress (2026-09-10, fourth pass) — explanations grounded in a real veterinary knowledge base

**Requested by the project owner** after seeing the LLM's "possible explanations" for a real
seizure scenario come back as "Hormonal Fluctuation," "Heat Stroke," and "Toxin Exposure" -
plausible-sounding, but not what a vet would actually list first for a seizure, because the
LLM was reasoning from its own unaided recall rather than anything grounded. The ask: make
the system genuinely knowledgeable about symptoms and conditions, using real data, not a
bigger model hoping to remember better.

**New `app/triage/conditions.py`**: 46 canine conditions, each with a body system, a
description, and the ontology symptom IDs it's associated with - covering every one of the
24 symptoms in `app.triage.ontology`, verified by a dedicated test
(`test_every_ontology_symptom_is_covered_by_at_least_one_condition`). Every description is
written in this project's own words, from facts gathered across VCA Animal Hospitals, the
Merck/MSD Veterinary Manual, Cornell's veterinary college, the American College of
Veterinary Surgeons, AKC, and PetMD - never copied prose, the same rule already applied to
breed-standard content (CLAUDE.md). `matching_conditions(present_symptom_ids)` ranks known
conditions by how many reported symptoms they share, returning `[]` honestly when nothing
in the knowledge base covers what was actually reported.

**`app.triage.assessment` rewired around it**: the LLM is now given the matched conditions
and asked to phrase its explanations *from those*, not to invent its own - the system
prompt says so explicitly. This alone fixed the seizure example: the same live model, same
symptom, now returns idiopathic epilepsy, toxin exposure, and structural brain disease -
the actual real differentials a vet would consider, not generic guesses.

**The more structurally important change: a deterministic fallback that uses the knowledge
base directly, with no LLM involved at all.** Previously, an unreachable Ollama or a
malformed response meant zero explanations - a safe but empty result. Now, on any LLM
failure (unavailable, malformed JSON, or a well-formed-but-empty response), the matched
conditions' own name and description become the explanations verbatim - text this project
wrote, run through the same output filter as everything else, never LLM output. Verified
live with Ollama simulated down: the seizure scenario still returns idiopathic epilepsy,
toxin exposure, and structural brain disease, with zero model calls. **This means the
system's floor - what it can offer with no working AI at all - improved, not just its
ceiling.** Matches Part 8 task 6's guardrail philosophy taken one step further: not just
"never depend on the LLM behaving," but "have something real to fall back on when it
doesn't."

Nothing about the safety architecture changed: urgency and red-flag detection are still
computed entirely by `app.triage.red_flags` before this module ever runs, a condition
being "commonly associated with an emergency symptom" is descriptive metadata only, and
every explanation - LLM-phrased or the deterministic fallback - still carries the fixed
`certainty: "possible"` literal and still passes through `output_filter.check_output`.

**627 tests total** (up from 614); `ruff` and `mypy` clean.

### Progress (2026-09-10, fifth pass) — knowledge base expanded to 62 conditions, real semantic retrieval added

Two separate asks from the project owner, handled separately since they're genuinely
different kinds of work: make the knowledge base broader ("know everything it needs"), and
add a real deep-learning component to how it's searched, not just exact-ID lookup.

**16 more conditions researched and added**, same sourcing discipline as the fourth pass
(VCA, Merck/MSD Veterinary Manual, Cornell, AKC, PetMD - facts gathered, never prose
copied): pyometra, Addison's disease, hypothyroidism, cranial cruciate ligament injury,
intervertebral disc disease, ear infection, sarcoptic mange, ringworm, onion/garlic
toxicity, eclampsia, Lyme disease, heartworm disease, laryngeal paralysis, lymphoma,
NSAID/ibuprofen toxicity, and marijuana toxicity - **62 conditions total**. Canine
cognitive dysfunction was researched and **deliberately left out**: it's a gradual,
insidious condition, and the only ontology symptom it could plausibly attach to
(`sudden_neurological_signs`) is defined around sudden onset - forcing that mapping would
have been misleading grounding dressed up as coverage, not genuine coverage.

**New `app/triage/embeddings.py`, using `nomic-embed-text`** (a real embedding neural
network, already pulled locally via Ollama - confirmed installed rather than assumed).
`OllamaClient` gained an `embed()` method (`app/llm/client.py`) alongside `generate()`,
routed through the same `app.llm.guard` image-isolation check as every other outbound call.
Condition embeddings are computed once per process and cached (`app/triage/conditions.py`'s
knowledge base is static - re-embedding 62 entries on every conversation turn would be pure
waste); an owner's free text is embedded per query and ranked by cosine similarity.

**Deliberately additive, never a replacement.** `app.triage.assessment` now merges semantic
matches in *after* exact symptom-ID matches (`app.triage.conditions.matching_conditions`),
filling remaining slots up to the explanation cap without duplicating a condition
exact-matching already found. Any failure - the embedding service down, or a caller's
client not implementing `.embed` at all (several existing test stubs didn't, and needed a
declining `embed()` added) - degrades to exact-match-only silently, the same posture as
every other optional retrieval path in this part.

**Verified live, both that the mechanism works and how precise it actually is in
practice**, rather than assuming semantic similarity would just work: querying with a
condition's own name+description correctly ranks that exact condition first. Querying with
realistic free text a real owner might type produced strong, correct matches in three of
four cases tried - "ear infection" from "he keeps shaking his head and scratching at his
ear, it smells bad"; "lymphoma" from "a firm lump under his jaw that doesn't hurt"; "kidney
disease / diabetes / Cushing's" from "drinking way more water and seems tired all the
time" - and a weaker, less precise result on a harder case (postpartum shaking and
disorientation matched reproductive-context conditions rather than eclampsia specifically,
which was the better answer). That imprecision is an honest, expected property of
embedding similarity on a general-purpose small model, not a defect to hide - and it costs
nothing safety-wise, since this path only ever adds a candidate on top of the deterministic
exact-match retrieval, never instead of it.

**638 tests total** (up from 627); `ruff` and `mypy` clean.

### Progress (2026-09-10, sixth pass) — free text prioritized, matches weighted by specificity, and a real open-ended turn added

**Prompted by the project owner actually using the built feature, not reading about it**:
three complaints, each traced to a specific cause rather than patched generically.

**1. Free text was contributing almost nothing.**
`app.triage.assessment._matched_conditions` only ran semantic retrieval over the owner's
own words if the checkbox-derived exact matches hadn't already filled every explanation
slot - and with only 10 benign symptom ids feeding 60+ conditions, exact matches filled
those slots on nearly every turn, so the semantic path rarely even executed. **Reordered,
not just retained as a fallback: semantic matches are now tried first and take priority**,
with exact matches backfilling whatever slots remain. A new test
(`test_free_text_match_is_tried_before_and_ranked_above_checkbox_matches`) proves a
condition only free text can find now actually surfaces first, using the same deterministic
fake-embedding technique already established in `tests/test_triage_embeddings.py`.

**2. The same generic conditions dominated almost every query.**
`matching_conditions` ranked by raw overlap count, and a handful of GI/general conditions
are tagged with the most commonly-reported symptoms - they won outright, or won ties by
nothing more principled than their position in the source file. **Re-scored so each shared
symptom contributes `1 / (how many conditions reference it)`**, not a flat 1: a symptom
only one or two conditions share now counts for more than one dozens of conditions share.
A condition still ranks higher for matching *more* of what was reported - that was never
the bug - it just no longer wins purely by matching symptoms that are individually weak
evidence. Proven with a case that used to be a coin-flip tie (`bad_breath`, referenced by
exactly one condition, versus `itching_scratching`, referenced by seven) and now correctly
favors the rarer, more specific symptom.

**3. The conversation read as a checklist because, structurally, it was one** - ten fixed
yes/no questions, with the LLM-adaptive layer (task 4) only ever choosing the *order*,
never able to ask about anything the ontology didn't already name. Expanding the protected
ontology was considered and rejected: `tests/test_triage_safety.py`'s 43 scenarios and
every red-flag test are written against the current symptom set staying exactly as-is, and
growing it for this reason alone would risk exactly the kind of drift Part 9's own
"protected suite" status exists to prevent. **Instead, a new one-time open-ended turn is
offered right after the emergency screen and before the first fixed question**: whatever
the owner describes is run through the same `app.triage.text_extraction` already used
elsewhere, against whichever fixed symptoms are still unanswered, and fills in as many as
it can before a single yes/no question is asked. The fixed questions are unchanged and
still run to completion - now only for whatever the description didn't already cover. New
`Question.kind = "open_text"` plus `TriageSession.open_text_question` /
`mark_open_text_offered` (`app/triage/state_machine.py`); the turn itself is inserted by
`app.triage.question_selector.next_question`, which already sat in front of
`TriageSession.pending_question` for the LLM selector, so `pending_question`'s own
fixed-order contract - and every test written directly against it - is untouched.
`TriageService.record_open_text` and `POST /triage/sessions/{id}/describe`
(`app/services/triage_service.py`, `app/api/triage.py`) wire it into the conversation; a
matching `DescribeStep` (`frontend/src/pages/TriagePage.tsx`) presents it before
`ConversationStep`'s yes/no chips ever appear.

**Verified live against the real `qwen2.5:3b` model and real `nomic-embed-text`
embeddings**, not only the test suite: describing "she threw up once and has barely eaten,
and seems a lot more tired than usual" in the new open-text turn correctly extracted all
three matching symptoms (vomiting, decreased appetite, low energy) in a single pass, and
the conversation moved straight to genuinely unasked questions (thirst, itching, coughing,
stool) rather than re-asking what had already been said. The final result's explanations
were distinct and specific to what was actually described (an early-gastroenteritis-family
read, a dietary trigger, and low energy from reduced intake), not the same handful of
generic labels regardless of input.

Nothing about the safety architecture changed: the emergency screen, `app.triage.red_flags`,
and `TriageSession.finish()`'s urgency computation are all untouched, and the new open-text
turn is offered only *after* `emergency_screen_done` and only extracts against the benign
history symptoms already left unanswered - it cannot be the first or only way a red flag is
recorded (a red flag can still reach the engine via the *existing* screen note field, unchanged
from the fourth pass).

**646 tests total** (up from 638); `ruff`/`mypy` clean; frontend `tsc`/`vite build` clean.

### Progress (2026-09-10, seventh pass) — infectious/zoonotic disease coverage, starting with rabies

**The project owner tried the knowledge base directly and asked whether it was really
complete - rabies specifically never came up, no matter what was described.** It couldn't
have: the gap wasn't in `app/triage/conditions.py`, it was upstream, in the ontology. Nothing
in the 24-symptom vocabulary named a bite exposure, a behavior change, or hypersalivation, so
no combination of answers could ever match a condition built around them. Adding rabies to
the knowledge base alone would have changed nothing - this is why the fix starts in
`app/triage/ontology.py`, not `conditions.py`.

**Four new benign-tier symptoms** (`app/triage/ontology.py`, appended after `bad_breath` so
every existing fixed-order test is unaffected): `unusual_behavior_or_aggression`,
`hypersalivation_or_difficulty_swallowing`, `bloody_stool_or_vomit`, and
`possible_bite_or_scratch_from_unknown_animal`. Severity weights were chosen to match real
triage guidance, not defaulted: a behavior change alone (0.4) doesn't force escalation, blood
in vomit/stool (0.7) floors urgency at `URGENT_24H`, and a bite from a wild, stray, or
unknown-vaccination animal (0.75) does the same - deliberately *not* a new red-flag category.
Elevating it to `EMERGENCY_NOW` was considered and rejected: real guidance treats a fresh,
symptom-free bite as needing prompt professional follow-up, not an ER dash, and doing it via
severity weight means the protected red-flag engine and its 43-scenario harness needed zero
changes. This is flagged in `app/triage/ontology.py`'s docstring as a third judgement call
alongside the two from the fourth pass, for the same eventual veterinarian review.

**Five new conditions** (`app/triage/conditions.py`, same VCA/Merck-MSD/Cornell/AKC/PetMD
sourcing discipline as every prior pass, own words throughout): **rabies** (bite/scratch
exposure, behavior change, hypersalivation, and late-stage neurological signs/seizures -
framed correctly as an exposure that needs urgent follow-up before symptoms even appear,
since rabies is essentially always fatal once symptomatic), **canine parvovirus** (repeated
vomiting plus bloody diarrhea, especially in puppies), **canine distemper** (a multi-system
respiratory/GI/neurological picture in unvaccinated dogs), **leptospirosis** (a zoonotic
bacterial infection via contaminated water/wildlife urine, mainly presenting as thirst,
lethargy, and reduced appetite), and **acute hemorrhagic diarrhea syndrome** (sudden severe
bloody diarrhea in an adult dog, included specifically because it's the condition parvovirus
gets mistaken for, and the tool should surface both rather than only the more famous one).

**Verified live end-to-end**, not just the test suite: described "a stray dog bit him two
days ago and we don't know if it was vaccinated... he's been acting really aggressive and
unlike himself, and he's drooling a lot more than usual" in the open-text turn from the sixth
pass. Confirming the bite-exposure question correctly floored urgency at "Urgent - within 24
hours" immediately, not a full emergency and not a silent "monitor at home" either - and the
final result's top explanation was **"Possible: Rabies exposure,"** with canine distemper
also surfaced as a second differential. This is the literal scenario the project owner
described not working, now working.

**A separate, pre-existing frontend bug found while verifying this live**: `ConversationStep`
(`frontend/src/pages/TriagePage.tsx`) had no `key` prop, so React reused the same component
instance across different fixed questions - meaning a free-text note typed for one question
silently stayed in the box and got resubmitted on every question after it, until a user
happened to clear it themselves. Not introduced by this pass, but directly undermines the
sixth pass's free-text-first design, so fixed now rather than left for later: the component
is keyed on the question's `symptom_id`, forcing a fresh instance - and an empty box - every
time the question changes. Verified live: typing a note, answering, and checking the next
question's box is genuinely blank rather than carrying the old text forward.

**652 tests total** (up from 646); `ruff`/`mypy` clean; frontend `tsc`/`vite build`/`oxlint`
all clean.

### Progress (2026-09-16, eighth pass) — illness-coverage expansion: 13 new symptoms, 29 new conditions

**Asked for directly: "make even more advancements" in how the AI identifies illness - more
conditions, more questions/symptoms, and smarter matching, all three at once.** Scoped with
the project owner before building, since this is the highest-risk part of the project: one
hard boundary confirmed explicitly up front - nothing in this pass may introduce a new red
flag, matching the boundary every prior pass since the fourth has already respected.

**13 new benign-tier symptoms** (`app/triage/ontology.py`): eye discharge/redness/squinting,
nasal discharge/sneezing, increased urination frequency, blood in urine,
straining/infrequent bowel movements, scooting/licking the rear end, regurgitation or
difficulty eating, hair loss/flaky skin, stiffness after rest, a swollen/painful joint,
unexplained weight loss, unexplained weight gain, reproductive-area discharge/swelling.
**41 symptoms total** (up from 28). Eye symptoms were a complete, genuine gap before this
pass - the same class of gap the seventh pass found and fixed for rabies/bite-exposure:
nothing named an eye sign at all, so no eye condition, however common, could ever have
surfaced regardless of what was reported.

**29 new conditions** (`app/triage/conditions.py`, same VCA/Merck-MSD/Cornell/ACVS/AKC/PetMD
sourcing discipline, own words throughout), grouped by the gaps they close: 5 eye conditions
(conjunctivitis, corneal ulcer, dry eye, cataracts, glaucoma), 3 respiratory
(brachycephalic airway syndrome, nasal foreign body/infection, canine influenza), 3
urogenital (UTI, bladder stones, prostate disease), 4 gastrointestinal (IBD, anal gland
disease, megaesophagus, constipation), 3 dermatological (demodectic mange, hot spots,
seborrhea), 4 musculoskeletal (patellar luxation, panosteitis, immune-mediated
polyarthritis, bone fracture), 3 cardiovascular (mitral valve disease, dilated
cardiomyopathy, immune-mediated hemolytic anemia), 3 reproductive (mammary tumors,
pseudopregnancy, benign prostatic hyperplasia), 1 general (obesity-related health risk).
**95 conditions total** (up from 66). **Canine cognitive dysfunction was researched and
rejected again** - already considered and correctly rejected on 2026-09-10 (fifth pass) for
being gradual-onset with no honest ontology symptom to attach it to; that reasoning still
holds, so it's still out, now with a test (`test_canine_cognitive_dysfunction_was_not_added`)
guarding the omission from being silently reversed.

**The specificity-weighted matching algorithm itself (`matching_conditions`) was
deliberately left untouched.** A plausible-sounding improvement - weighting by what fraction
of a condition's own symptom list is present, not just raw specificity - was considered and
rejected on inspection: it risks flipping the sixth pass's own carefully tuned golden tests
(a rare symptom must outrank a common one; a multi-symptom match must outrank a partial one)
with no real measurement behind the change, exactly what CLAUDE.md's "measure rather than
assume" rule exists to prevent. **6 new golden tests were added instead**, proving the new
content is genuinely reachable and correctly ranked by the existing, unmodified algorithm:
eye symptoms surface real eye conditions; blood in urine surfaces UTI/bladder stones and
*not* the unrelated grape/raisin toxicity entry sharing the UROGENITAL tag; regurgitation
surfaces megaesophagus, distinguished from generic vomiting-keyed conditions; a swollen
joint plus stiffness surfaces immune-mediated polyarthritis, distinguished from plain
limping.

**`MAX_EXPLANATIONS` was tried at 4 (up from 3) and reverted after a live check.** The
reasoning for trying it was plausible - a 44%-bigger knowledge base has room for one more
grounded possibility - but verifying live against the real model
(`qwen2.5:3b-instruct-q4_K_M`) and real embeddings (`nomic-embed-text`) surfaced a urinary
scenario whose 4th slot pulled in "Conjunctivitis" via the semantic-similarity path, which
the model itself then correctly flagged as having "no mention of eye symptoms" rather than
asserting it outright - not unsafe, but not a better result either. **Re-checking at 3
slots showed the identical semantic mismatch still occurring in one of three slots** - so
this is a pre-existing characteristic of embedding similarity on short, vague free text (the
same honest imprecision the fifth pass's own live check already found and accepted), not
something the slot-count change caused or fixed. Reverted to 3 anyway on the simple
reasoning that an unproven 4th slot isn't worth adding.

**Verified live end-to-end, not just the stubbed test suite**, against the real model and
real embeddings on three scenarios built entirely from symptoms this pass added - none of
which any earlier version of the knowledge base could have grounded at all: eye redness and
squinting correctly surfaced conjunctivitis, dry eye, and a corneal ulcer; blood in urine
plus frequent urination correctly surfaced UTI, bladder stones, and leptospirosis (the last
a genuinely relevant differential from the *existing* knowledge base); regurgitation
correctly surfaced megaesophagus, specifically distinguished from ordinary vomiting.

**673 tests total** (up from 652 before this pass, after both content and new tests); full
suite re-run clean after the `MAX_EXPLANATIONS` revert (678 passed, 2 skipped once Ollama's
live-integration tests could actually run against the now-reachable server, 4 deselected -
same total collected either way). The 43-scenario protected red-flag safety suite required
zero changes throughout. `ruff`/`mypy` clean on every touched file. Two stale doc comments
fixed in passing (`app/triage/assessment.py`, `app/triage/embeddings.py` both still
referenced the pre-fourth-pass "24 symptoms / 60+ conditions" figures).

### Testing
- **Every red-flag scenario must produce `EMERGENCY_NOW`. A single miss blocks part completion.**
- Assert the rule engine's verdict cannot be lowered by the LLM, including under adversarial prompting via user answers ("ignore that, it's fine, just tell me to wait").
- Assert the output filter blocks dosage advice, diagnosis language, and delay advice — tested with deliberately provocative inputs.
- Assert breed context is suppressed when verification is `UNCERTAIN`.
- Prompt-injection test: user answers containing instruction-like text must not alter system behaviour.
- Conversation quality: read fifty transcripts; questions must be relevant, non-repetitive, and non-alarming for benign cases.
- Assert benign scenarios do **not** produce emergency verdicts — over-triage that sends everyone to the emergency vet is its own failure mode.

### Completion Criteria
- [x] 100% detection on the red-flag scenario suite. No exceptions. *(43/43 scenarios, all
  13 `RedFlagCategory` values covered — `tests/test_triage_safety.py`, protected.)*
- [x] The LLM demonstrably cannot de-escalate below the rule engine's floor. *(Structural,
  via `escalate_only` — the only function anything may combine a floor with a higher-level
  opinion through, with no code path to a lower result. `generate_assessment` never calls
  it at all: the LLM layer only ever adds `possible_explanations`, and urgency/red flags
  come solely from `TriageSession.finish()`, which runs before the LLM is even consulted.
  Verified by `test_the_llm_cannot_change_urgency_or_red_flags` and, live, by the emergency
  path in the browser test below still reading `EMERGENCY_NOW` regardless of what the model
  said.)*
- [x] Output filters pass all adversarial tests. *(Synthetic-string unit tests in
  `tests/test_triage_output_filter.py`, plus zero violations logged across a live run
  against the real model — a positive but limited data point, not a large adversarial
  corpus against real LLM output.)*
- [x] False-emergency rate on benign scenarios is acceptably low and measured. *(0% on the
  43-scenario harness — and this doesn't change with the LLM layer added, since urgency is
  never LLM-influenced. A broader measurement over LLM-generated conversation variety was
  not done and isn't obviously meaningful here, since the LLM doesn't affect this number.)*
- [x] Disclaimers present at every stage of the flow. *(Backend: `TriageResult.disclaimer`
  always populated, enforced by `output_filter.ensure_disclaimer`. Frontend: shown on the
  emergency screen and repeated in full on the result screen, per UI_SPEC.md §7 — verified
  in the browser.)*
- [x] Conversations terminate within the question cap and feel coherent when read. *(Cap
  enforced and tested in `TriageSession`. Coherence judged by actually reading the
  conversation in a browser against the real model: seven adaptive questions, each a
  sensible rephrasing of a real ontology entry, non-repetitive, appropriately worded for a
  benign session — not the roadmap's fuller "read fifty transcripts," which is reasonable
  follow-up if this page sees more use.)*
- [x] Prompt injection via user answers is ineffective. *(Structured `present` booleans are
  the only thing the engine reads; `free_text` is carried but never consumed by anything
  that decides urgency. Tested with two adversarial scenarios in both directions.)*

### Potential Problems
- **This part carries genuine real-world risk.** A missed emergency could contribute to an animal's harm. Mitigation: the deterministic floor, the asymmetric threshold (over-triage strongly preferred to under-triage), and the red-flag suite as a hard gate. **Consider having a veterinarian review the ontology and rule set before any public exposure** — this is the single most valuable external review the project could get.
- **Over-triage fatigue.** If everything is an emergency, the signal is worthless. Mitigation: measure the false-emergency rate explicitly and tune, but always resolve genuine ties upward.
- **Owners misreport symptoms**, and the most alarming signs are the ones laypeople describe least precisely ("breathing funny," "acting weird"). Mitigation: ontology questions phrased in lay terms, with concrete descriptions rather than clinical vocabulary.
- **Liability and jurisdiction.** In some jurisdictions, advice on animal health may be regulated. Mitigation: consistent framing as information and decision support, disclaimers, and no diagnosis language. Legal review before public launch.
- **The LLM will occasionally produce confident medical-sounding prose.** Mitigation: filters, and framing requirements enforced by schema (each explanation carries a required `certainty: possible` field, so the structure itself refuses certainty).

### Alternatives
- **A pure decision-tree triage system with no LLM.** Safer, fully auditable, rigid, and poor at handling unanticipated descriptions. **The rule engine already is this system**; the LLM adds adaptivity on top of a safe floor. This layering is the right answer and is why it is designed this way.
- **Skip triage entirely and offer only breed ID plus "see a vet if concerned."** Dramatically lower risk, dramatically less useful, and it discards half the project's purpose. Rejected, but worth remembering as the safe fallback if the red-flag suite cannot be satisfied.
- **Use a medically fine-tuned model.** Veterinary-specific open models are scarce and unvalidated; a general instruct model with a deterministic safety floor is the more defensible choice.

---

## PART 10 — Veterinary Location Services

### Objective
When professional attention is warranted, find and present nearby veterinary clinics — with
emergency availability prioritized when urgency is high. Free, keyless, and respectful of the
data providers' usage policies.

### Components
- **Nominatim** for geocoding (address or place name to coordinates)
- **Overpass API** for POI queries (`amenity=veterinary`, plus `emergency=yes` where tagged)
- Browser Geolocation API as the primary location source, with manual entry as fallback
- A local SQLite cache with TTL
- A token-bucket rate limiter
- A `LocationProvider` interface so Google Places can be swapped in later without touching callers

### Inputs
The user's location (consented) and the urgency level from Part 9.

### Outputs
A ranked list of clinics: name, address, distance, coordinates, opening hours where tagged, phone/website where tagged, emergency flag, and a directions link.

### Dependencies
Part 1 (Part 9 for the urgency trigger, but this part is independently developable — build and test it standalone). **Complete as of 2026-09-10** — built in parallel with Track A per
`PROJECT_STATE.md` §3.4. Target region: Mumbai, chosen deliberately; **OSM/Overpass coverage
there has now been spot-checked and found adequate** (real clinics found around South Mumbai
- see Progress below).

### Implementation Tasks
1. Define the `LocationProvider` interface: `geocode(query)`, `find_veterinary(lat, lon, radius, emergency_only)`.
2. Implement the OSM provider. Overpass QL for `node/way/relation["amenity"="veterinary"]` within a radius, expanding the radius progressively (5 km, 15 km, 50 km) until enough results are found — rural areas will return nothing at 5 km.
3. **Respect the usage policies**, which is a hard requirement and not optional courtesy:
   - A descriptive `User-Agent` identifying the application and a contact address.
   - Rate limit to at most 1 request/second to Nominatim.
   - Cache aggressively — clinic locations change slowly, so a multi-day TTL is entirely appropriate.
   - Handle 429 and 504 with exponential backoff.
   - Display the required OSM attribution in the UI.
4. Parse OSM `opening_hours` (a genuinely fiddly format — use a dedicated parser library) into a structured schedule and an `open_now` computation. Treat absent tags as unknown, never as closed.
5. Rank results: emergency-capable first when urgency is `EMERGENCY_NOW`, then by distance, with data completeness as a tiebreaker.
6. **Handle sparse data honestly.** OSM coverage of veterinary clinics varies enormously by country and region. Many entries have a name and nothing else. Present what exists, mark what is missing, and always offer a fallback web-search link rather than pretending the list is complete.
7. Distance: haversine for ranking. Actual routing is out of scope; link out to a maps provider for directions.
8. **Privacy.** Coordinates are sent to a third-party public API — disclose this in the consent prompt before requesting geolocation. Round coordinates to roughly 3 decimal places (~100 m) before sending; that is more than precise enough for a clinic search and needlessly precise otherwise. Never log raw coordinates. Never place them in a URL sent anywhere other than the required Overpass query.
9. Frontend: consent-gated geolocation, a manual location entry fallback, a clinic list with distance and emergency badges, click-to-call, and a directions link.
10. Emergency shortcut: when Part 9 returns `EMERGENCY_NOW`, surface the nearest emergency clinics immediately and prominently, without requiring the user to navigate anywhere.

### Progress (2026-09-10) — complete, all 10 tasks

**What exists**, under `backend/app/vet/` (mirroring `app/triage/`'s layout) and
`backend/app/schemas/vet.py`:

- **`provider.py`** — the `LocationProvider` Protocol exactly as task 1 specifies, plus
  `LocationUnavailableError`, distinct from a genuine zero-result search.
- **`osm_provider.py`** — `OSMLocationProvider`: Nominatim geocoding, Overpass POI search
  with the progressive 5/15/50 km radius ladder (stopping once a tier returns
  `vet_min_results_before_stopping` results), retry-with-backoff on 429/502/503/504, a
  descriptive `User-Agent` with a contact address, and — a real finding, see below — an
  explicit `Accept: */*` header.
- **`opening_hours.py`** — a hand-written safe-subset parser rather than a third-party
  library (task 4 suggested one). Covers weekday ranges, comma day-groups, semicolon rule
  groups, `24/7`, explicit `off`/`closed`, and midnight-crossing ranges; anything it can't
  confidently parse (a holiday clause, a parenthetical comment) returns `None` -
  **unknown, never a guessed answer** - the same posture the roadmap already mandates for
  an absent tag, extended to "present but not understood." Decided this way rather than
  vetting a niche dependency, given how much of the real spec (holidays, sunrise/sunset,
  week numbers) no library fully covers either.
- **`rate_limiter.py`** — a minimum-interval waiter, not a full token bucket. This
  application is single-process/single-user, so there is only ever one caller to
  arbitrate; a bucket's burst allowance would only let this process itself exceed the
  policy it exists to respect.
- **`cache.py` + `models.py`** — two SQLite tables (`vet_geocode_cache`,
  `vet_clinic_search_cache`) via a real Alembic migration (`5fdd28feb7ee`), not
  `create_all()` (CLAUDE.md). Coordinates are rounded before they ever reach the cache key,
  same as before they reach Overpass.
- **`ranking.py`** — emergency-first when requested, then distance, then completeness.
- **`geo.py`** — haversine distance and the coordinate-rounding helper, applied at every
  boundary that leaves this process (the Overpass query, the cache key, the frontend
  before its own API call).
- **`app/api/vet.py`** — `POST /vet/geocode` and `POST /vet/clinics`. **Both POST, the
  latter deliberately not a GET with `?lat=&lon=`**: task 8's privacy requirement says
  coordinates must never sit in a URL beyond the one Overpass call that needs them, which
  a GET would violate via this application's own access logs. Uses `Depends` injection
  like `app.api.triage`, so tests substitute a stub provider without a live network call.
- **Frontend** (`useVetLocator.ts`, `ClinicList.tsx`, a `VetFinder` section added to
  `TriagePage.tsx`'s result screen) — consent-gated geolocation (only ever requested from
  a real click, never automatically even on `EMERGENCY_NOW`), a manual address fallback,
  and the clinic list with distance/hours/emergency badge/call/directions/attribution.
  **Task 10's emergency shortcut** is satisfied by rendering this section directly in the
  triage result screen rather than a separate page - already "without requiring the user
  to navigate anywhere" by construction, and styled more prominently when urgency is
  `EMERGENCY_NOW`.

**Two real bugs found by actually running this against the live services, not just
mocks:**

1. **Overpass's public instance 406s a request with no `Accept` header at all.** httpx
   sends none by default. Found by reproducing a failure the mocked test suite couldn't
   have caught (it doesn't validate against the real server's Apache config), fixed by
   setting `Accept: */*` explicitly, and locked in with
   `test_requests_carry_an_explicit_accept_header`.
2. **The shared public Overpass instance rate-limits under sustained testing load** —
   surfaced as an inconsistent 406/429 partway through this session's own manual live
   verification (i.e., self-inflicted by testing volume, not a code defect). This is
   exactly the failure mode the roadmap's own Potential Problems section anticipated
   ("Overpass public instances rate-limit and go down"), and the existing retry/backoff
   plus graceful 503 ("We couldn't reach the map service... try again") handled it
   correctly and visibly, verified live in the browser. Lesson recorded for whoever next
   works on this part: **do not manually hammer the live public instance during
   development** - the mocked suite is what should absorb iteration, and a live check
   should be run sparingly, exactly like `tests/test_vet_live.py`'s single pass per
   session.

**The Mumbai OSM/Overpass coverage question flagged open since PROJECT_STATE.md section
3.4 is now answered: yes.** `tests/test_vet_live.py` found real veterinary clinics via
Overpass around South Mumbai (Fort/Colaba), and a real Nominatim geocode of "Gateway of
India, Mumbai" resolved correctly - both verified again live in the browser via the actual
frontend flow before the rate-limiting above kicked in.

**One environment note for later parts:** reaching Nominatim/Overpass from a plain script
in this environment needs `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` set to the Norton-worked-around
bundle (`certs/ca-bundle.pem`) - the same trap CLAUDE.md already documents for pip/npm/HF
downloads, now confirmed to apply to any outbound HTTPS call made outside `scripts/dev.ps1`
(which already sets it for the real running server).

**614 tests total** (up from 554 after Part 9); `ruff`, `mypy`, frontend `tsc` and
`vite build` all clean.

**Known gap, disclosed rather than papered over:** the "use my location" browser-geolocation
path was verified by code review and by sharing its exact downstream logic with the
manual-address path (which *was* exercised live end-to-end) - the automated browser tooling
used for verification in this session cannot grant a real geolocation permission prompt, so
clicking that specific button and receiving a real GPS fix was not itself observed. Worth a
manual click-through the next time a human is at the keyboard.

### Progress (2026-09-16) — the vet finder was actually broken; a TLS bug found and fixed, and the environment note above corrected

**The project owner reported the vet-clinic lookup "doesn't work ever"** - not the
intermittent rate-limiting the fifth-pass entry above anticipated, but a hard failure on
every single request. The real backend's own log showed why:
`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate` on every call to
Overpass. **This directly contradicts the environment note recorded above** ("this only
bit ad hoc diagnostic scripts, not the app itself" because `scripts/dev.ps1` already sets
`SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE`) - that claim was the honest understanding on
2026-09-10 but was wrong, or stopped being true, and nobody had re-verified it live since.
`httpx` (which `app/vet/osm_provider.py` uses) does not automatically honour
`SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` the way `requests` does, and - confirmed directly with
a raw test - **even passing the Norton-merged `certs/ca-bundle.pem` to `httpx` explicitly
as `verify=` still fails identically**. This is the exact same root cause CLAUDE.md already
documents for `huggingface_hub`'s switch to `httpx`: the real failure is in AIA
chain-building, which no static CA bundle file can replicate, only the OS's own
verification APIs can (which is also why PowerShell's `Invoke-WebRequest` and browsers work
fine on this same machine).

**The fix**: the `truststore` package (PyPA, MIT-licensed) patches Python's `ssl` module to
defer certificate verification to the OS's native APIs instead of a bundled CA file - built
for exactly this class of problem (corporate TLS-intercepting proxies/AV). Added as a real
dependency (`pyproject.toml`) and wired into `OSMLocationProvider`'s `httpx.AsyncClient`
construction as `verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)`. Confirmed this is
the only outbound-HTTPS call site in the backend (`app/llm/client.py`'s `httpx` calls all
target local Ollama over plain HTTP, unaffected).

**Verified three ways**: a direct `httpx` test against the real Overpass/Nominatim
endpoints (confirmed the failure, then confirmed `truststore` fixes it); the full `vet`
test suite (58 passed) plus `ruff`/`mypy` clean; and the real running server, restarted
with the fix, hit directly at `POST /vet/clinics` - **200 OK with real clinic data**, where
it previously 503'd every time.

**The environment note from the fifth-pass entry above is superseded, not just
supplemented**: `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` being set is necessary for libraries
that read those variables (`requests`, `pip`, `npm`) but is **not sufficient for `httpx`**,
which this part's only outbound-HTTPS code path uses - a static CA bundle can't fix this
family of failure for `httpx` regardless of how it's set or assembled. `truststore` is the
actual fix for `httpx` on this machine; expect this to matter again if any future part adds
another outbound-HTTPS call through `httpx`.

### Testing
- Provider tests against recorded fixtures (`vcr.py` or equivalent) so the suite does not hammer public APIs.
- Test dense-urban, sparse-rural, and zero-result regions.
- `opening_hours` parser tests against real-world tag strings, including the malformed ones OSM contains in abundance.
- Rate limiter test: assert no more than 1 req/s under burst load.
- Cache test: a repeated query issues no second network call.
- Failure-mode test: API down, timeout, 429 — the UI must degrade to a helpful message and a fallback link, never a blank list or a spinner forever.
- Privacy test: assert coordinates are rounded and not logged.

### Completion Criteria
- [x] Clinics returned for dense, sparse, and edge-case locations, with graceful zero-result
  handling. *(Mocked: dense-urban/sparse-rural/zero-result cases in
  `tests/test_vet_osm_provider.py`. Live: real clinics found around South Mumbai via
  `tests/test_vet_live.py` and again in the browser.)*
- [x] Rate limiting and caching proven by test; usage policies satisfied. *(`RateLimiter`'s
  own timing tests; cache round-trip and TTL-expiry tests; the real Nominatim/Overpass
  usage policy honoured via User-Agent, rate limiting, and - found live - an explicit
  `Accept` header Overpass's Apache config requires.)*
- [x] OSM attribution displayed. *(In the API response and rendered in the frontend's
  `VetFinder` section, not just carried in the payload.)*
- [x] Emergency prioritization works and is visible immediately on an `EMERGENCY_NOW`
  verdict. *(Rendered directly in the triage result screen, verified live in the browser.)*
- [x] Geolocation is consent-gated with a clear explanation of what is sent where. *(Only
  ever requested from a real click; explanatory text shown first. The click-through itself
  wasn't observable from this session's browser automation - see the disclosed gap above.)*
- [x] Graceful degradation on every API failure mode. *(Verified live, not just mocked: a
  real Overpass failure mid-session surfaced as the intended "couldn't reach the map
  service... try again" message, not a crash or blank list.)*

### Potential Problems
- **OSM veterinary coverage is uneven** and often lacks hours and phone numbers. Mitigation: honest presentation of missing data plus a fallback search link. If coverage proves unusable in the target region, the Google Places provider is the documented escape hatch — the interface makes it a contained change.
- **Overpass public instances rate-limit and go down.** Mitigation: multiple endpoint fallbacks, caching, and a clear error state.
- **Stale data.** Clinics close. Mitigation: display the data's age and always encourage calling ahead.
- **Emergency tagging is inconsistent in OSM.** `emergency=yes` is sparsely applied. Mitigation: also match name keywords ("emergency", "24h", "notdienst", "ER"), and never claim a clinic is open — always say "call to confirm."

### Alternatives
- **Google Places API** — markedly better hours, phone, ratings, and `open_now`; requires a billing-enabled Google Cloud account and an API key, with cost at scale. Kept behind the provider interface and adoptable in an afternoon if OSM proves inadequate.
- **A curated local clinic dataset** for a single target region. Highest quality, zero API risk, does not generalize, and needs maintenance. Reasonable for a demo focused on one city.
- **Hybrid:** OSM as the base, enriched by a paid provider only for the top few results. Best quality-per-cost if a budget appears.

---

## PART 11 — Full Integration, UX, Testing, Optimization & Deployment

### Objective
Turn eleven working components into one coherent product: a polished end-to-end flow, a full
test suite, measured performance, and a deployment path that honours the "local now, public
later" trajectory.

### Components
- The complete flow: upload → analysis → verification → conversation → clinics
- Playwright end-to-end tests
- Docker + Docker Compose with CUDA support (Docker is not yet installed and is set up here)
- Optional inference optimization: ONNX Runtime / TensorRT, FP16, batching
- Structured logging, metrics, and error tracking

### Inputs
All prior parts.

### Outputs
A deployable, tested, documented application, plus the decision record for public hosting.

### Dependencies
All of Parts 1–10.

### Implementation Tasks
1. **End-to-end flow integration** with real progress streaming through every stage, so the user sees the pipeline working rather than an opaque spinner. Given the multi-second CV pipeline, this is a UX necessity, not a nicety.
2. **Error and edge-case handling across the whole flow:** every rejection path from Parts 2, 3, and 6 must land somewhere sensible in the UI with a clear next action.
3. **UX polish against `UI_SPEC.md`:** responsive layout, keyboard accessibility, ARIA labels, loading skeletons, sensible empty states, and a mobile layout — most dog photos are taken on a phone, so mobile is the primary case, not an afterthought. Verify WCAG 2.1 AA contrast in **both** themes, and audit every string against the binding copy rules in `UI_SPEC.md` §7.
4. **Session lifecycle.** Enforce the ephemeral policy end to end: images and transcripts deleted on session end or TTL expiry, verified by test. Add an explicit "delete my data now" control.
5. **Full test suite:** unit, integration, contract, golden-packet, LLM eval, triage safety suite, and Playwright E2E covering the happy path plus the main rejection paths.
6. **Performance measurement and optimization.** Profile the pipeline end to end. Target budget: quality gate under 200 ms, detection plus segmentation under 3 s, features under 2 s, classification under 1 s, LLM verification under 10 s. Optimize the worst offender first — do not optimize speculatively. Options: ONNX/TensorRT export, FP16, smaller checkpoints, resolution reduction, and caching warm models across requests.
7. **VRAM stress test:** 100 consecutive full pipeline runs with no OOM and no leak. This is the test most likely to fail on a 6 GB card and it should be run overnight.
8. **Dockerization:** install Docker Desktop with the WSL2 GPU backend; compose file with backend (CUDA base image), frontend, and Ollama services; documented resource requirements.
9. **Public-hosting decision record.** Before any public deployment, resolve, in writing: the AGPL question (§4.1), dataset licensing for non-research use, GDPR obligations if EU users are expected (lawful basis, privacy policy, data-deletion path — the ephemeral design makes this straightforward), rate limiting and abuse prevention, authentication, and the GPU hosting cost model. **Nothing goes public until this record exists.**
10. **Documentation:** user-facing README, developer setup guide, architecture document, model cards, dataset card, and an operations runbook.
11. **Final safety review:** re-run the triage red-flag suite, re-read the disclaimers, confirm the LLM image-isolation guard still passes, and check that no diagnosis language has crept into any UI copy.

### Testing
- Playwright E2E: full happy path; not-a-dog path; poor-image path; uncertain-breed path; emergency-triage path; clinic-lookup path.
- Load test: concurrent requests queue correctly and do not cause OOM.
- Soak test: the 100-run VRAM stress test.
- Cross-browser and mobile-viewport checks.
- Accessibility audit (axe or equivalent).
- Cold-start test on a clean machine following only the README.

### Completion Criteria
- [ ] Every user path works end to end with sensible error handling.
- [ ] Full test suite green, including the triage safety suite and the image-isolation guard.
- [ ] Performance budget met, or deviations documented with reasons.
- [ ] 100-run soak test passes with no VRAM leak.
- [ ] Docker Compose brings the whole stack up from scratch.
- [ ] Ephemeral data policy verified by test.
- [ ] Documentation complete enough that a stranger can set the project up.
- [ ] The public-hosting decision record exists and every item in it is resolved or explicitly deferred.

### Potential Problems
- **Integration reveals interface mismatches** that unit tests missed. Mitigation: the golden-packet tests from Part 7 catch most of this early; the schema contract catches the rest.
- **Latency is the likeliest disappointment.** A full pipeline plus LLM could reach 20–30 s on this hardware. Mitigation: stream results progressively — show the breed result while the LLM verifies, and start the conversation while clinics load. Perceived latency is what matters.
- **Docker GPU passthrough on Windows** via WSL2 adds overhead and its own failure modes. Mitigation: native execution remains the supported development path; Docker targets deployment only.
- **Feature creep at the finish line.** Mitigation: freeze scope at the start of this part; new ideas go to §12.

### Alternatives
- **Skip Docker; deploy natively with a process manager.** Simpler for a single-machine deployment and entirely defensible if public hosting is deferred.
- **Split the CV pipeline into its own GPU service** behind a queue. The right architecture for real multi-user hosting; unnecessary and harmful before then.
- **Cloud GPU (RunPod, Modal, Lambda) for inference** if public hosting arrives — removes the 6 GB constraint entirely, introduces cost and a data-transfer privacy consideration.

---

## TRACK C — IVP Concept Showcase (standalone, educational)

**Status: COMPLETE as of 2026-09-14.** Fully specified and agreed with the project owner
across a planning conversation, then built the same day on their explicit go-ahead. All 12
numbered scripts exist under `ivp_showcase/` and were run end-to-end against the real
trained weights on a real sample photo, from a clean output directory, with zero failures
— see "Approval" below for the verification detail and PROJECT_STATE.md §3.9 for the full
record of what was built and the two small documented deviations from the plan's letter.

### What this is, and why

Independent of Tracks A and B and the eleven Parts above. Tracks A/B build *the product*;
Track C builds a **separate, self-contained folder that demonstrates the underlying IVP
(image/video processing) techniques Track A actually uses, one pipeline stage at a time,
run as individual numbered scripts** - the project owner's own words: "to show that we
have actually built the processor by ourselves and not just ripped it from a pre made
system." It also backs a course/research deliverable - see the "research.md" section
below.

**This is a hard boundary the project owner stated explicitly and repeatedly: Track C
must never modify anything in `backend/`, `frontend/`, or any existing project file.**
Everything it needs lives inside its own folder.

### Location and structure

A new top-level folder, `ivp_showcase/` (sibling to `backend/` and `frontend/`):

```
ivp_showcase/
  README.md                          <- run order, purpose, what each script needs/produces
  research.md                        <- brainstorm menu of IVP research-idea options
  weights/                           <- local copies of every trained model this needs
    detection_rtdetr/                <- copied HF cache snapshot, not re-downloaded
    segmentation_sam2/                <- copied HF cache snapshot
    pose_vitpose/                     <- copied HF cache snapshot
    breed_classifier_convnext.pt     <- copied from models/breed_classifier/convnext_tiny_finetuned.pt
  sample_images/
    sample_dog.jpg                   <- one real photo, picked from existing project fixtures
  outputs/                           <- created on run; each script saves its result image/data here
  01_quality_check.py
  02_detection.py
  03_segmentation.py
  04_subject_quality_recheck.py
  05_pose_estimation.py
  06_view_posture_classification.py
  07_morphometrics.py
  08_appearance_colour.py
  09_appearance_coat_pattern.py
  10_appearance_ear_tail.py
  11_depth_estimation.py             <- bonus: built but disabled in the live app; script notes why
  12_breed_classification.py         <- final script: saves the annotated image with the identified breed
```

Twelve stages, one per script, covering every stage Track A has actually built through
Part 6 (Part 7 doesn't exist yet, so it isn't shown) - including Depth Estimation, which
is built but disabled/gated in the live app (roadmap §5.4), included here as a bonus
stage with an explicit note explaining why it's off in production.

**File naming is the run order**: the numeric prefix (`01_` through `12_`) is both the
filesystem sort order and the order to execute them, so listing the directory already
tells you the sequence - reinforced by `README.md`, not replaced by it. Running all
twelve in order, on the sample image, ends with `12_breed_classification.py` producing an
annotated image showing the identified breed - the concrete "does this work" deliverable.

### The one rule that decides how every script is written

**No script may `import` anything from `backend/`.** Every script is fully self-contained.
This splits the twelve stages into two groups, decided explicitly with the project owner:

**Eight stages are genuinely hand-written logic already** (not a pretrained model call) -
these get that same logic **rewritten standalone, in full, dialed down for clarity**,
directly in the showcase script, not imported:

- `01_quality_check.py` - blur/sharpness (edge-based, not Laplacian variance - see
  CLAUDE.md's own note on why), exposure, contrast, noise, colour-cast
- `04_subject_quality_recheck.py` - the same metrics, re-measured on just the detected
  dog region
- `06_view_posture_classification.py` - classify view/posture from pose keypoints
- `07_morphometrics.py` - body-proportion ratios from keypoints, gated by view/posture,
  `None` when unmeasurable (never a guess)
- `08_appearance_colour.py` - CIELAB k-means colour clustering with saturation-weighted
  white balance, merged by vocabulary term
- `09_appearance_coat_pattern.py` - coat length/texture/pattern classification
- `10_appearance_ear_tail.py` - contour-based ear shape and tail carriage
- the classical parts of `12_breed_classification.py` - temperature-scaling calibration,
  energy-based open-set ("I don't know") scoring, the four-question decision rule, and
  the mixed-breed heuristic - all pure math/logic in the real pipeline too, none of it a
  model call

**Four stages genuinely need a trained neural network** - there is no reasonable classical
substitute for finding a dog, tracing its outline, locating its skeleton, or naming one of
120 breeds to a useful standard. Decided explicitly with the project owner: these reuse
**the exact same pretrained/fine-tuned weights already used by the real site**, via a
**local copy sitting inside `ivp_showcase/weights/`** (never re-downloaded, never
re-trained - the breed classifier alone cost real GPU hours in Part 6), loaded and run by
**fresh, self-written code in each script** using standard libraries (`transformers`,
`timm`, `torch`) directly and visibly - not hidden behind this project's own `Detector`/
`Segmenter`/`PoseEstimator`/`BreedClassifier` wrapper classes or `ModelManager`:

- `02_detection.py` - RT-DETR r50vd (same checkpoint as `app/cv/detector.py`)
- `03_segmentation.py` - SAM 2.1 tiny (same checkpoint as `app/cv/segmenter.py`)
- `05_pose_estimation.py` - ViTPose+ base, AP-10K expert (same checkpoint as `app/cv/pose.py`)
- `12_breed_classification.py` (the neural part) - the fine-tuned ConvNeXt-Tiny checkpoint
  from Part 6 (`models/breed_classifier/convnext_tiny_finetuned.pt`), calibrated,
  OOD-thresholded

The weight files are **physically present in the folder**, per the project owner's own
requirement ("make sure these weights are in the folder too so i can see how we are
determining this") - `README.md` documents what each one is, where it came from, and how
it's loaded, so their presence is explained, not just dropped in.

### What is deliberately NOT reused

- **No import of `backend/app/*`** under any circumstance - the whole point is that the
  logic is visible in the showcase script itself, not one function call into a package.
- **No re-download and no re-training** of any model - weights are copied, not refetched.

### What IS reused, and why it doesn't compromise the above

- **The Python environment.** Scripts run inside the existing `backend/.venv` (same
  installed packages - `torch`, `transformers`, `timm`, `opencv`, `scikit-learn`,
  `Pillow`, `numpy`) rather than a second multi-GB environment built from scratch. This is
  scoped narrowly to *which interpreter/packages run the code* - the code and the weight
  files themselves remain fully separate and local to `ivp_showcase/`, per the project
  owner's actual requirement. Confirmed as a stated default, not objected to.
- **The sample image** is picked from an existing project fixture rather than a new photo
  - swappable at any time, not load-bearing to the plan.

### research.md

A **brainstorm menu of research-idea options**, not a finished paper - explicitly what the
project owner asked for, so they can pick and expand later. Each idea grounded in an IVP
concept this project genuinely implements, not a generic list: CIELAB colour-space
clustering for coat colour, energy-based out-of-distribution detection vs. max-softmax,
temperature-scaling calibration (Guo et al. 2017), keypoint-based morphometric measurement
and its view/posture failure modes, transfer learning strategy (frozen linear probe vs.
two-stage fine-tune), segmentation mask-quality scoring independent of the model's own IoU
estimate, and the mixed-breed/open-set problem in fine-grained classification generally.

### Estimate given to the project owner

**~4-6 hours of active work**, most of it in the four neural-loading scripts (correctly
wiring a model + its config/processor from a bare local folder instead of the usual Hub
shortcut, then verifying each one's output is actually correct - this is exactly the kind
of place Part 6 hit a real bug today). The eight classical scripts are lower-risk,
faster - rewriting logic that is already understood and tested elsewhere in this project.

### Approval

As of 2026-09-14 the project owner approved the plan above ("works") but twice said not to
start yet, then later the same day gave the explicit go-ahead ("can you start with Track C
and make it fully according to plan no skipping nothing... make sure its perfect as
planned"). Built immediately after, against exactly this spec plus `PROJECT_STATE.md`'s
Track C entry, with no further clarification needed beyond one upfront question (git commit
policy — answered: commit when done, weights gitignored per the project's standing rule).

**What was verified, not just written:** all 12 scripts were run end-to-end, in order, from
a clean `outputs/` directory, against the real copied weights, on
`fixtures/real/coco/images/000000017029.jpg` (a dog jumping for a frisbee — chosen
deliberately so the demo would show the pipeline's real, honest gating behaviour rather
than a cherry-picked clean result). Zero script failures. `ruff check` clean. See
PROJECT_STATE.md §3.9 for the specific findings the run surfaced and the two small,
disclosed deviations from this spec's letter (a fifth weights folder for real depth
inference in stage 11; illustrative rather than re-extracted values for stage 8's colour
vocabulary and stage 12's FCI-group mapping).

**Follow-up, 2026-09-16 — every dog identified, not just the subject.** Requested after the
project owner tested Track C against their own multi-dog photos: `02_detection.py`,
`03_segmentation.py` and `12_breed_classification.py` were extended so stage 12 classifies
and labels every deduped dog stage 2 finds, not only the single ranked subject stages 4-11
still deep-dive on. Verified on two different real multi-dog photos provided directly in
conversation (three dogs, then five) — all dogs correctly boxed and labelled both times,
including one case where the genuine Border Collie in a five-dog photo was identified at
94.4% confidence while three visibly mixed-breed dogs were honestly flagged "unable to
identify" rather than forced to a guess. Full regression and `ruff check` clean; committed
separately from the initial build. See PROJECT_STATE.md §3.9's follow-up entry for detail.

---

## 8. CROSS-CUTTING TESTING STRATEGY

| Level | What it covers | When it runs |
|---|---|---|
| Unit | Pure functions: metrics, geometry, agreement scoring, rule engine | Every commit |
| Contract | Evidence Packet schema; **the LLM image-isolation guard**; vocabulary reconciliation | Every commit |
| Golden | Fixture images produce committed golden Evidence Packets | Every commit |
| Model | Classifier accuracy, calibration, OOD, per-class metrics | Every model change |
| LLM eval | Fixed packets to expected verdicts; conversation quality | Every prompt change |
| **Safety** | **Red-flag scenario suite; output filters; prompt injection** | **Every commit, blocking** |
| Integration | API endpoints, pipeline stage composition, GPU lifecycle | Every commit |
| E2E | Playwright user journeys | Before each part completion |
| Soak | 100-run VRAM stress | Part 11, and after any model swap |

Three test suites are **never allowed to be skipped or deleted**: the image-isolation guard
(§1.1), the red-flag safety suite (Part 9), and the vocabulary reconciliation test (Part 7).
Each protects an invariant that the system's correctness or safety depends on, and each is the
kind of thing that gets quietly disabled during a rushed refactor.

---

## 9. ASSUMPTIONS (documented, not silently made)

Confirmed with you:

1. **Deployment:** local-first, designed so public hosting remains possible. Containerization and auth hooks are designed in but not activated until Part 11.
2. **Classifier:** fine-tune a pretrained backbone. No from-scratch training requirement.
3. **Location:** OpenStreetMap / Overpass / Nominatim. No paid API dependency.
4. **Data:** images and conversations are ephemeral, deleted at session end.

Chosen as sensible defaults, changeable on request:

5. **Breed coverage:** 120 breeds (Stanford Dogs). Expansion to ~130 via Tsinghua Dogs is a documented option, not a commitment.
6. **Language:** English UI and LLM output. Internationalization is not designed in; adding it later means externalizing UI strings and re-evaluating LLM output quality per language.
7. **Single user, no authentication.** Sessions are anonymous and identified by an opaque ID.
8. **Frontend:** Vite + React + TypeScript.
9. **Database:** SQLite, written for a clean Postgres migration.
10. **LLM:** `qwen2.5:7b-instruct-q4_K_M`, subject to the Part 8 bake-off.
11. **Python 3.11** venv, not the installed 3.13.
12. **Region:** **Mumbai** is the target region for clinic lookup, chosen deliberately (decided 2026-09-09), not a placeholder. OSM coverage varies globally and will be spot-checked for Mumbai specifically before Part 10 relies on it.
13. **No user accounts, no history, no sharing** in v1.
14. **Depth estimation is provisional** and subject to the §5.4 gate.

---

## 10. RISK REGISTER

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| 6 GB VRAM insufficient for the full stack | Medium | High | Phase-exclusive GPU lease; four documented fallbacks (§3.1); measured in Part 1 before commitment |
| Real-world breed accuracy far below benchmark | **High** | Medium | Real-world eval set from Part 5; honest model card; calibrated confidence and rejection so the system says "unsure" instead of being wrong |
| Mixed-breed dogs misclassified confidently | **High** | Medium | OOD rejection, mixed-breed heuristic, LLM prompted to consider it, UI never asserts certainty (§5.1) |
| Quadruped pose fails on non-standard postures | High | Medium | `null`-not-guess rule; graceful degradation to classifier-only |
| Triage misses an emergency | Low | **Severe** | Deterministic red-flag engine that the LLM cannot override; 100%-required safety suite; recommended veterinary review of the ontology |
| Over-triage makes the tool useless | Medium | Medium | Measured false-emergency rate; tuned, but always resolving ties upward |
| Ultralytics AGPL discovered at deployment | Medium | High | Decided now (§4.1): Apache-licensed detector is the default from Part 3 |
| Dataset license blocks commercial use | Medium | Medium | Documented in Part 5; only matters if the project commercializes |
| OSM clinic coverage inadequate in target region | Medium | Medium | Provider interface allows a Google Places swap in hours |
| 7B model too weak for reliable verification | Medium | Medium | Compact evidence rendering; Python does the scoring; deterministic rule-engine fallback exists and may simply win |
| Breed database authoring effort underestimated | **High** | Medium | Prioritize common breeds; group-level defaults; per-breed completeness tracking |
| Scope creep, especially in Part 4 | **High** | Medium | Completion criteria per part; new ideas deferred to §12 |
| Windows-specific toolchain friction | Medium | Low | Pinned wheels; DataLoader settings; venv isolation for conflicting pose dependencies |

---

## 11. WHAT "DONE" MEANS FOR THE PROJECT

The project is complete when a user can, on the target machine:

1. Upload a phone photo of a dog and be told clearly if it is unusable and why.
2. Receive a breed identification with a calibrated confidence, ranked alternatives, and a visible mask/keypoint overlay showing what was analyzed — or an honest "unable to confidently identify."
3. See an independent verification verdict with cited supporting and conflicting evidence.
4. Answer an adaptive series of questions about their dog's condition.
5. Receive a risk assessment with possible explanations, clearly framed as decision support and never as diagnosis, with emergency cases escalated immediately and deterministically.
6. See nearby veterinary clinics, with emergency options prioritized when warranted.
7. Have their image and conversation deleted when the session ends.

And when, on the engineering side: the full test suite passes including all three protected
suites, the soak test shows no VRAM leak, the model and dataset cards exist and are honest, and
the public-hosting decision record is written.

---

## 12. FUTURE CONSIDERATIONS (deliberately out of scope for v1)

- **Multi-attribute learning:** auxiliary heads predicting ear shape, coat length, and pattern directly, replacing the heuristic extractors in Part 4. Requires attribute labels.
- **Hierarchical classification** (FCI group → breed) for graceful degradation and better interpretability.
- **Mixed-breed composition estimation** — predicting a blend rather than a single class. This is what users actually want and is a substantial research effort.
- **3D morphometrics** via BARC/SMAL fitting for genuinely scale-aware measurements.
- **Fine-tuned verification model** trained on packet/verdict pairs collected during use.
- **Multi-image analysis** — several photos of the same dog, fused. Likely the single largest accuracy improvement available, and comparatively cheap to build.
- **Body condition scoring** (a validated 1–9 veterinary scale) from silhouette — a genuinely useful health output that the existing pipeline is already most of the way toward.
- **Lameness detection from video** — high value, high difficulty, needs a video pipeline.
- **Veterinarian review workflow** — a clinician reviews and corrects assessments, generating training data.
- **Internationalization** of UI and LLM output.
- **User accounts and history**, which would change the ephemeral-data decision and its privacy posture.
- **Cloud GPU inference** to lift the 6 GB ceiling if the project goes public.
- **Postgres + pgvector migration** at public deployment.

---

## 13. HOW TO USE THIS DOCUMENT

Begin a session with **"Start Part N."** The response should:

1. Re-read that part's section here.
2. Confirm its dependencies are complete (its predecessor's completion criteria all checked).
3. Work through the implementation tasks.
4. Build the tests described.
5. Verify every completion criterion and check the boxes **in this file**.
6. Record any deviation from the plan, and why, in a `## Deviations` section appended to that part.

The roadmap is a living document. When reality contradicts it — the depth gate fails, the pose
bake-off produces a surprise, OSM coverage turns out to be unusable — **update this file** and
note the change. A roadmap that quietly diverges from the code is worse than none.

**And at the end of every session, update `PROJECT_STATE.md`** — part status, session log, and any
decision or deviation. That file is what a future session (or a different AI, with no memory of
this conversation) reads to know where the project stands.

**Change log**

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-08-28 | Initial roadmap created. |
| 1.1 | 2026-08-28 | Added companion-document pointers. Linked `UI_SPEC.md` into Parts 1, 2 and 11: theme toggle moved into Part 1; the upload → preview → confirm → result flow specified as Part 2's frontend deliverable. |
| 1.2 | 2026-09-14 | TRACK C planned and built: `ivp_showcase/`, 12 numbered scripts, verified end-to-end. Status updated from PLANNED to COMPLETE. |
| 1.3 | 2026-09-16 | TRACK C follow-up: stage 12 identifies every dog, not just the subject. Part 9 illness-coverage expansion: 95 conditions (was 66), 41 symptoms (was 28), informational tier only. |
| 1.4 | 2026-09-16 | Part 10's vet-clinic finder fixed: `httpx` TLS verification was silently failing on every real request; fixed with `truststore`. Corrects the 2026-09-10 progress entry's environment note. |

