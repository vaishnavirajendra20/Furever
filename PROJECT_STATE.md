# PROJECT STATE — START HERE

> **If you are an AI assistant or a developer opening this folder for the first time: read this
> file first.** It tells you what this project is, what has actually been built, every decision
> that has already been made, and exactly what the next step is. Then read `PROJECT_ROADMAP.md`.

**Last updated:** 2026-09-16
**Workspace:** `E:\IVP`
**Current phase:** Part 4 code-complete and **deferred** (see §3.2); Part 5 dataset and
evaluation harness built and passing; **Track B (Parts 8-10) now starting in parallel with
Track A** (see §3.4). **Part 9 (conversational triage) is complete** — all 12 tasks done,
including the LLM-adaptive layer and a standalone frontend (see §3.5), **and its
explanations are now grounded in a 95-condition veterinary knowledge base** (expanded
2026-09-16, see §3.7's eighth pass) searched by both exact symptom matching and real
semantic embeddings (`nomic-embed-text`), rather than
an LLM's unaided recall (see §3.7). **Part 10 (vet location services) is also complete** —
all 10 tasks done (see §3.6). **Only Part 8 remains in Track B**, sequenced last by design.
**Part 6 (breed classifier) is COMPLETE, all 12 tasks done** (see §3.8) —
EfficientNetV2-S (task 3) and progressive resizing to 320px (task 4) were both measured
against the incumbent ConvNeXt-Tiny checkpoint and both lost; the ConvNeXt-Tiny checkpoint
from 2026-09-12 remains the final model, now **harness-verified on test, touched exactly
once: 86.8% top-1, ECE 0.029, OOD AUROC 0.982**. **Task 12 (`PipelineStage` integration) is
done** — breed identification is now visible end-to-end in the running app, both in the API
response and the results screen. `MODEL_CARD.md` (task 11) is written. **Task 10 (the
optional fusion experiment) is also done**: fusion scored 86.66% val top-1 against the
non-fusion checkpoint's 86.79% on identical rows — a real, honestly-measured negative
result, not adopted, exactly as the roadmap predicted. Two completion criteria remain open
by the project owner's own choice, not an oversight: a bigger OOD/rejection set and the
~200-photo real-world set, both needing real photos not yet gathered (see §3.1, §3.8).

**A new, third track was planned the same day and built the same day: Track C, an
independent standalone `ivp_showcase/` folder that walks through Track A's
image-processing stages one script at a time, for demonstration/research purposes (see
§3.9).** Built on the project owner's explicit go-ahead — all 12 numbered scripts run
end-to-end against the real trained weights, verified on a real sample photo, with
`README.md` and `research.md` written and the work committed. As planned throughout, it
never touched `backend/`, `frontend/`, or any other existing file.

---

## 1. WHAT THIS PROJECT IS

A local-first web application. A user uploads a photo of a dog and receives:

1. A breed identification produced by a **computer-vision pipeline** — with calibrated confidence and ranked alternatives.
2. An **independent verification** of that result by a locally-run LLM (Ollama).
3. An **adaptive conversation** about the dog's condition.
4. A **risk/urgency assessment** with possible explanations — explicitly decision support, never a diagnosis.
5. **Nearby veterinary clinics** when professional care may be warranted.

**The single most important architectural rule:** the LLM never sees the image. The CV pipeline
identifies the breed on its own and hands the LLM a structured JSON *Evidence Packet*. The LLM
verifies, reasons, and converses — it does not look at pixels and guess. This is enforced at
type, runtime, and test level. See `PROJECT_ROADMAP.md` §1.1.

---

## 2. CURRENT STATUS

**Parts 1, 2 and 3 are complete. Part 4 is code-complete and deliberately deferred** (see
§3.2 — the view/posture classifier needs a rework, not a re-tune, confirmed on real ground
truth; nothing downstream depends on it). **Part 5's dataset and evaluation harness are
built, tested, and committed** — 120 breeds, 20,360 images, frozen splits, preprocessed
through the real Part 3 pipeline. A user can still only upload a photo, confirm it, and see
the dog found, outlined, and *partially* measured (colour/coat mostly work; build
proportions mostly don't yet on real photos) or be told what was there instead. **No breed
identification and no AI yet** — the classifier itself is Part 6, next.

From Part 1:

- Git repository, Python 3.12 venv, **PyTorch 2.13.0+cu126 with CUDA on the RTX 3060**
- Evidence Packet schema → JSON Schema → generated TypeScript types
- `PipelineStage` / `PipelineContext` contracts, `ModelManager` with GPU lease
- Ollama client with the image-isolation guard (Ollama is installed on this machine as of
  2026-09-09, per §3.5, but holds no model larger than `qwen2.5:0.5b` — the target
  `qwen2.5:7b-instruct-q4_K_M` from §4.2 has never been pulled)
- SQLite + Alembic baseline migration

From Part 2:

- **Upload → preview → confirm → analysing → result / rejected**, working in the browser
- Magic-byte validation, decode-bomb guard, HEIC support, EXIF orientation, **GPS stripping**
- Quality metrics (blur, exposure, contrast, noise, colour cast) with **calibrated** thresholds
- Ephemeral session store with a TTL sweeper, plus a user-facing delete control
- Background pipeline execution with real SSE progress
- **290 tests passing**, lint/types clean, frontend builds

From Part 4:

- **ViTPose+ base, AP-10K expert** via `transformers` — chosen by a bake-off that excluded
  both roadmap candidates on measured install friction, then rejected the *small* variant
  because its AP-10K expert is broken (`docs/pose_bakeoff.md`). 478 MB VRAM, 26 ms/photo.
- View and posture classification, used as **gates** on what may be measured at all
- Six morphometric ratios, each `None` with a recorded reason when unmeasurable
- Asymmetry observations, worded and tested so they can never read as findings
- CIELAB colour extraction with saturation-weighted white balance, pattern, coat length
  and texture, ear shape and tail carriage
- Depth Anything V2 Small, **built and disabled** behind the §5.4 gate
- A fixed-length feature vector for Part 6's optional fusion experiment
- Frontend skeleton overlay and feature panel
- **380 tests**, lint/types clean, frontend builds
- **Measured on 31 real dog photos: 0 are currently classified measurable.** The refusal path
  is verified; the acceptance path is not. See `docs/part4_features.md`.

From Part 3:

- **RT-DETR r50vd** detection and **SAM 2.1 tiny** segmentation, both Apache-2.0
- Animal / dog / not-dog verdicts that **name what was seen instead** of a dog
- Composite subject selection for multi-dog photos, with a **UI switcher**
- Mask post-processing and an **independently measured** mask quality score
- Truncation and occlusion flags; tight, background-suppressed and overlay images
- The subject-region quality re-check Part 2 promised, and a **deferred-rejection rule**
  that stops a dark background from rejecting a perfectly good photo of a dog
- **Precision 1.000, recall 1.000, mean mask IoU 0.870** on a 45-image labelled COCO set;
  no VRAM growth over 50 runs; 0.25 s median per photo (`docs/part3_measurements.md`)

From Part 5 (in progress — dataset and harness done, classifier itself is Part 6):

- **Stanford Dogs** downloaded and deduplicated: 120 breeds, 20,580 raw images → **20,360**
  after dropping 220 duplicates/mislabels (126 within-breed near-duplicate groups, plus 46
  photographs genuinely filed under two different breed folders in the source data)
- Frozen, stratified **70/15/15 splits** committed as small manifests in `fixtures/part5/`
  — 14,211 train / 3,098 val / 3,051 test — leak-freedom enforced by test
- `DATASET_CARD.md`, **generated from the measured numbers**, not hand-typed (same
  convention as `HARDWARE_BASELINE.md`)
- Every image **preprocessed through the real Part 3 detector → segmenter → background-
  suppressed-crop path**, at the same margin the live pipeline uses — 20,113 of 20,360 kept
  (98.8%), visually spot-checked
- A checkpoint-agnostic **evaluation harness**: top-1/3/5, macro-F1, per-class P/R,
  confusion matrix, ECE with a reliability diagram, OOD AUROC — verified against two
  trivial baselines (`random`, `majority`) before any real model exists, which is what
  caught two real bugs (see §7, 2026-09-08/09)
- **Two data gaps remain, neither blocking Part 6**: the OOD set is thin (8 images), and
  the ~200-photo real-world hand-collected set doesn't exist yet
- **387 tests**, lint/types clean

| File | Purpose |
|---|---|
| `CLAUDE.md` | Auto-loaded orientation for AI sessions: the core rule, traps, conventions. |
| `PROJECT_STATE.md` | **This file.** Entry point, current status, decisions, next step. |
| `PROJECT_ROADMAP.md` | The master development plan, 11 parts. |
| `UI_SPEC.md` | Interface design specification: theming, user flow, screens, copy rules. |
| `README.md` | Setup and troubleshooting. |
| `docs/ARCHITECTURE.md` | How the code is organised and why. |
| `HARDWARE_BASELINE.md` | **Measured** GPU limits — generated, not estimated. |

### 2.0 What the application actually does today

Start it with `.\scripts\dev.ps1`, then open **http://localhost:5173**.

| You can | Result |
|---|---|
| Upload a photo (click, drag-drop, or phone camera roll) | Preview screen |
| Confirm or pick a different photo | Analysis starts only on confirm |
| Watch the pipeline run | Live stage list driven by server-sent events |
| Submit a good photo of a dog | "A dog was found", the photo with the dog outlined and its skeleton drawn, a breed result ("Closest match: X — NN% confidence" with ranked alternatives, or an honest "unable to identify" state), and a panel describing its build, coat colour, pattern, ears and tail |
| Submit a dog that is sitting, lying or facing the camera | Told its proportions could not be measured from that position, and what photo would measure better |
| Submit a photo of a cat, or of nothing | Told specifically what was seen instead |
| Submit a photo with several dogs | All dogs boxed; click another to re-analyse about it |
| Submit a flawed-but-usable photo | Accepted **with a specific warning** |
| Submit an unusable photo | Rejected, naming the problem and how to fix it |
| Submit a non-image or a corrupt file | Immediate, specific error |
| Submit a HEIC photo from an iPhone | Decoded and analysed normally |
| Press "Delete this photo" | Image, overlay and result removed from the server at once - including mid-analysis |
| Upload an animation (GIF, animated WebP, APNG) | Refused, naming the problem |
| Upload while the backend is down | Told the analysis service is not responding, and how to restart it |
| Toggle light/dark | Persists across reloads; opens light by default |

**Not yet possible**: an LLM cross-check of the breed call (Part 8), and the breed feature
database's own agreement/conflict evidence (Part 7). The health conversation (Part 9) and
clinic lookup (Part 10) are both built, but reached from a separate `/triage` page rather
than a continuation of the result screen — that join is Part 11's job.

### 2.1 Part completion

| Part | Track | Name | Status |
|---|---|---|---|
| 1 | A | Foundations: architecture, environment, contracts | **COMPLETE** (2026-08-28) |
| 2 | A | Image ingestion & quality gate | **COMPLETE** (2026-08-28) |
| 3 | A | Animal/dog detection & segmentation | **COMPLETE** (2026-08-29) |
| 4 | A | Pose, depth & visual feature extraction | **CODE-COMPLETE, DEFERRED** (2026-09-03; deferral decided 2026-09-05) — **4 criteria still open**: 3 accuracy + the depth gate. Not blocking; see §3.2. |
| 5 | A | Breed dataset & evaluation harness | **IN PROGRESS** (2026-09-08/09). Dataset built, deduped, split, preprocessed through the real Part 3 pipeline, `DATASET_CARD.md` generated; harness built and verified against both trivial baselines. **Two open gaps, both owner/data-dependent, not blocking Part 6**: OOD set is thin (14 images), real-world hand-collected set doesn't exist yet. See §3.1. |
| 6 | A | Breed classifier: training, calibration, rejection | **COMPLETE** (started 2026-09-12, continued 2026-09-14). All 12 tasks done: baseline (task 1, 83.9% val top-1), ConvNeXt-Tiny fine-tune (task 2, **86.8% val top-1**), EfficientNetV2-S compared and rejected (task 3, 78.6%), 320px progressive resize compared and rejected (task 4, 86.3% — no measurable gain), calibration (task 6, ECE 0.023 val / 0.029 test), open-set rejection (task 7, OOD AUROC 0.986 val / 0.982 test), decision rule + mixed-breed heuristic (tasks 8-9, tested), the optional fusion experiment (task 10, 86.66% vs the non-fusion checkpoint's 86.79% on identical rows — did not help, honestly reported), `MODEL_CARD.md` (task 11), and `PipelineStage` integration (task 12) — **breed identification is now visible end-to-end** in the running app (~0.80s median latency, clean VRAM release). Test split touched exactly once: **86.8% top-1**. Two completion criteria remain open by the project owner's own choice (bigger OOD set, real-world photo set). See §3.8. |
| 7 | A | Breed feature database & evidence assembly | Not started — Track A |
| 8 | B | Ollama verification agent | Not started — Track B, but **sequenced last within it** (see §3.4); not hard-blocked, just deferred until Track A has a real classifier to verify against. |
| 9 | B | Conversational veterinary triage | **COMPLETE** (2026-09-09) — all 12 tasks done: ontology, red-flag engine, urgency floor, output filter, breed-context gate, state machine, 43-scenario protected safety harness, LLM-driven question selection and explanation generation (`qwen2.5:0.5b`), and a standalone frontend at `/triage`. Verified end-to-end in a browser against the real model. **Illness-coverage substantially expanded 2026-09-16**: 95 conditions (up from 66), 41 symptoms (up from 28), including a full eye-disease category that didn't exist before. Informational tier only — the protected red-flag engine and its 43-scenario suite are untouched. Not yet committed. See §3.5 and §3.7's eighth pass. |
| 10 | B | Veterinary location services | **COMPLETE** (2026-09-10) — all 10 tasks: OSM-backed `LocationProvider` (Nominatim geocoding, Overpass search with radius ladder), an opening_hours parser, rate limiting, a real Alembic-migrated cache, ranking, and a consent-gated frontend wired into the triage result screen. Mumbai OSM coverage spot-checked live and found adequate. **A real bug found and fixed 2026-09-16**: every live request was silently failing TLS verification (`httpx` doesn't honour `SSL_CERT_FILE` the way the 2026-09-10 note assumed); fixed with `truststore`, verified against the real API. See §3.6. |
| 11 | Join | Integration, UX, testing, optimization, deployment | Not started — joins Track A's real output to Track B, replacing the mock packets |
| — | **C** | **IVP Concept Showcase** (`ivp_showcase/`, standalone) | **COMPLETE** (2026-09-14; extended 2026-09-16) — all 12 numbered scripts built and run end-to-end against the real trained weights on a real sample photo; `README.md` and `research.md` written; committed. **2026-09-16 follow-up**: stage 12 now identifies every dog in a photo, not just the ranked subject — verified on two different multi-dog photos, also committed. Independent of Parts 1-11; never touched `backend/`/`frontend/`. See §3.9. |

---

## 3. THE NEXT STEP

**Part 4 is code-complete, committed, and deliberately deferred as of 2026-09-05. Part 5's
dataset and evaluation harness are built, tested, and committed as of 2026-09-09. Part 6
(train the breed classifier) is next, not yet started.**

**As of 2026-09-09, Track B also starts now, in parallel with Part 6 — beginning with Part 9
(Part 10 alongside it), with Part 8 sequenced last within Track B. See §3.4 for what that
means and the decisions made alongside it.**

**Update: Part 9 is complete** (§3.5) — all 12 tasks, including the LLM-adaptive layer and
a standalone frontend. **Update, 2026-09-10: Part 10 is complete too** (§3.6) — all 10
tasks. **Only Part 8 remains in Track B**, sequenced last by design (§3.4).

**Update, 2026-09-14: Part 6 is complete** (§3.8) — all 12 tasks, including the
`PipelineStage` integration that finally makes breed identification appear in the running
app and the optional fusion experiment (measured, did not help, honestly reported).
**Part 7 (breed feature database) is next within Track A.** Part 8 remains last within
Track B, now genuinely unblocked (a real classifier exists to verify against), though
still not picked up yet.

**Also as of 2026-09-14: Track C was planned and built the same day** (§3.9) - a standalone
`ivp_showcase/` folder, independent of Parts 1-11, that walks through Track A's
image-processing stages one numbered script at a time. Built on the project owner's
explicit go-ahead; all 12 scripts verified end-to-end. `PROJECT_ROADMAP.md`'s "TRACK C"
section is the spec it was built from, and now also records what was actually done.

**Update, 2026-09-16, two separate pieces of work, both requested directly:**

1. **Track C follow-up, committed**: stage 12 now identifies every dog in a photo, not
   just the ranked subject - see §3.9's follow-up entry. Verified on two multi-dog test
   photos provided live in conversation.
2. **Part 9 illness-coverage expansion, built and verified but not yet committed**: the
   knowledge base grew from 66 to 95 conditions and the symptom ontology from 28 to 41,
   closing a complete gap (no eye condition could previously surface at all) and several
   others (urinary, GI, musculoskeletal, cardiovascular, reproductive). Informational tier
   only, as agreed before building - the protected red-flag engine and its 43-scenario
   suite needed zero changes. Verified both via a full regression run (678 passed) and live
   against the real model and embeddings, including through the actual browser UI. See
   §3.7's eighth pass for full detail, including one reverted change (`MAX_EXPLANATIONS`
   3→4) caught by the live check rather than assumed safe.

**Part 7 (breed feature database) remains the next unstarted work within Track A**; Part 8
remains the next unstarted work within Track B. Both were next before today's two pieces of
work and still are - today's work extended what already existed rather than starting either.

Part 4 blocks none of this: Part 5's dependency line in the roadmap reads "Parts 1, 2, 3.
(Part 4 is not required — features are fused later, in Part 6.)", and Part 6 lists Part 4
as *optional, for fusion*. Breed identification itself comes from a classifier that reads
the photo's pixels directly (Part 6) — it does not consume Part 4's output at all. What
would be weaker without Part 4 is Part 8's verification step (less independent evidence to
cross-check the classifier's breed call against) and the optional Part 6 fusion experiment
— both several parts away, and the roadmap already hedged that fusion "may well not help,
since the CNN already sees the same pixels" (§Part 6). Deferring costs real precision later,
not correctness now, and nothing downstream is blocked: the system degrades gracefully to a
classifier-only result, which is the documented mitigation for this exact risk (roadmap
§10, "Scope creep, especially in Part 4" — High).

---

### 3.1 Part 5 — dataset and harness done; two data gaps remain

The dataset and evaluation harness are built, tested, and passing:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\fetch_breed_dataset.py       # already run
backend\.venv\Scripts\python.exe backend\scripts\preprocess_breed_dataset.py  # already run
backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_classifier.py --baseline random
backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_classifier.py --baseline majority
```

120 breeds, 20,360 images after dedup (see `DATASET_CARD.md` for the full breakdown),
20,113 preprocessed crops (98.8%) through the real Part 3 detector/segmenter path, frozen
70/15/15 splits committed in `fixtures/part5/`. The harness computes top-1/3/5, macro-F1,
per-class P/R, a confusion matrix, ECE with a reliability diagram, and OOD AUROC, and reads
sane numbers against both trivial baselines (roadmap-mandated proof before any real model is
trusted) — see `PROJECT_ROADMAP.md`, Part 5, for the two real bugs this caught and fixed
(cross-breed label noise in the dedup pass; a tied-rank bug in the AUROC calculation).

**Two gaps left, both need real data from outside this repo, neither blocks Part 6:**

- **OOD/rejection set is thin.** Currently just the 14 non-dog images already in
  `fixtures/real/` from Part 3 (cat, other-animal) - corrected 2026-09-12 from an earlier,
  stale "8" count; measure `fixtures/real/labels.json` directly rather than trusting this
  note before relying on the exact number again. Wolves, foxes, and plush-toy photos
  are not yet sourced. Expand `fixtures/real/labels.json`-style coverage when there's time,
  or before Part 6 needs a trustworthy OOD AUROC rather than a proof-of-concept one.
- **The ~200-photo real-world hand-collected set does not exist.** This is the "honest
  test" that catches benchmark-accuracy inflation — the same role your Part 4 annotations
  played. Needs real phone photos of real dogs (mixed breed included) from you. Nothing
  blocks on it now; it matters once Part 6 has a checkpoint to evaluate honestly.

Read the "PART 5" section of `PROJECT_ROADMAP.md` for the full task list and the Oxford-IIIT
Pet / Tsinghua Dogs expansion options (both skipped by default - see roadmap Alternatives).
**Part 6 (the actual breed classifier) is next** and is not blocked by either gap above.

---

### 3.2 Returning to Part 4 (deferred, not abandoned)

**Resume trigger: Part 6, task 10** (the fusion experiment) — the first point anything
actually consumes Part 4's feature vector, and the first point a trained classifier exists
to measure fusion against. Revisit earlier only if Part 8's verification turns out to need
richer evidence than the classifier's own output provides.

**Do not resume by re-tuning `app/cv/view_posture.py`'s thresholds. That was tried and
ruled out on real evidence, on 2026-09-05:**

45 COCO fixture images were annotated by hand, but that fixture set is Part 3's
detector-precision set — it deliberately mixes in 14 non-dog distractors and 7 ambiguous
multi-dog scenes. (Both `annotate_part4.py` and `evaluate_part4.py` were fixed to filter
these via `fixtures/real/labels.json`, so re-running them today serves/scores only the 24
clean, unambiguous images — that fix is already committed and does not need repeating.)

Scored against those 24: **view 14.3%, posture 25.0%, colour 83.3%** — all below the 85%
gate. A follow-up diagnostic then measured three independent geometric signals (the
existing shoulder/hip lateral-spread ratio, detection-box aspect ratio, and mask
eccentricity via image moments) against the same 24 labels. **All three overlap heavily
across true view classes** — profile and frontal dogs span nearly the same range on every
signal tried. The dominant driver is posture, not view: a sitting frontal dog and a standing
profile dog can look similarly shaped in 2D, while a jumping profile dog looks nothing like
a standing one. This is not a threshold problem; it is a signal problem, confirmed three
independent ways. Full numbers and the reasoning are in `PROJECT_ROADMAP.md`, Part 4, under
the 2026-09-05 entry.

There is also a sample-size ceiling: 24 labels across 5 view × 6 posture classes is 1–3 per
cell — too thin to fit any new rule, geometric or learned, without overfitting to this
specific set. **A real fix needs either a substantially larger, class-balanced annotated
set (dozens per view × posture combination, not 1–3), or a fundamentally different signal**
(candidates not yet tried: posture-conditioned features, or a small learned classifier —
though 24 samples is too few to train one reliably either). Whoever picks this back up
should plan for one of those, not for a quick recalibration.

**The fixture shortfall behind it, if more data is the route taken:** `fixtures/part4/images/`
is empty. Missing: the hard cases COCO has no class for (wolf, fox, plush dog, dog statue,
black dog on a dark background, white dog in snow) and — the one morphometrics actually
needs — standing side-on dogs across a range of breeds and lighting. Photographs dropped
into `fixtures/part4/images/` are picked up automatically by both the annotation tool and
the evaluator.

**The depth gate stays undecidable until view/posture improve.** It needs ≥8 images that
produce measurable morphometrics; there are currently zero. Depth ships built, wired,
disabled, and undecided — that remains the correct safe state until this is unblocked.

**Once view/posture are fixed for real, the remaining steps are unchanged:** tick the four
open criteria in `PROJECT_ROADMAP.md` (view >85%, posture >85%, colour ≥85%, morphometrics
within tolerance), then run `backend\scripts\depth_experiment.py` for the depth go/no-go.

---

### 3.3 Environment prerequisites

**Nothing to install by hand.** Weights download automatically into `backend/.cache/`. Set
`SSL_CERT_FILE` to `E:\IVP\certs\ca-bundle.pem` first (§4.4) or they fail with
`CERTIFICATE_VERIFY_FAILED`.

Three things worth knowing before planning:

1. **There is far more VRAM headroom than the roadmap assumed.** With pose loaded the whole
   CV stack measures **654 MB** resident against 5,602 MB usable — not the budgeted
   2.5–3.5 GB. Models can be sized generously, but measure with `nvidia-smi`, because this
   card oversubscribes silently (§4.4).
2. **`HF_HUB_OFFLINE=1` if the test suite stalls.** `huggingface_hub` revalidates cached
   weights against the Hub over Norton's intercepted TLS and intermittently hangs `pytest`
   for minutes with no output. Offline: 382 tests in 52 s.
3. **A model that loads and returns confident output can still be entirely wrong.** Part 4
   shipped on a pose checkpoint whose landmarks were stacked on top of each other at
   0.85–1.00 confidence, with VRAM releasing cleanly and nothing amiss in any log. Only
   checking the geometry against a real photograph found it. See `docs/pose_bakeoff.md`.

### 3.4 Track A / Track B — parallel development, started 2026-09-09

The remaining parts split cleanly into two independently-buildable tracks, joined only at
Part 11:

- **Track A — Identification** (Parts 1-7). Photo in, Evidence Packet out. Parts 1-3 are
  done; Part 4 is deferred (§3.2); Part 5's dataset/harness are done. **Part 6 (train the
  classifier) and Part 7 (breed database) are the remaining Track A work.**
- **Track B — Understanding & vet help** (Parts 8-10). Evidence Packet in; LLM verification,
  the symptom conversation, the urgency verdict, and the nearby-clinic list out. Track B
  depends only on the Evidence Packet's shape (frozen since Part 1) — not on which part
  produced it, or whether it came from a real photo at all.
- **Part 11 is the join**: point Track B at Track A's real output instead of test packets.

**Decision: Track B starts now, in parallel with Track A's remaining work (Part 6, Part 7),
against a small set of hand-authored mock Evidence Packets** (a confident match, an
uncertain/mixed-breed one, a low-quality-photo one, an emergency-symptom scenario, etc.)
rather than waiting for the real classifier to exist. This mirrors the Part 4 deferral
precedent: a part can proceed once its actual input *contract* exists, independent of which
upstream part currently satisfies it.

**Caveat, recorded so it isn't forgotten:** mock packets are good enough to build and test
Track B's logic (conversation flow, safety rules, urgency mapping, clinic ranking), but the
real classifier's confidence behaviour and mixed-breed patterns will differ from anything
hand-authored. Track B's behaviour must be re-verified against Track A's real output once
Parts 6-7 exist — that re-verification is Part 11's job, not optional polish.

**Decisions made alongside this split**, so they don't need re-litigating:

- **Build order within Track B, confirmed 2026-09-09: start with Part 9, Part 10 alongside
  or right after it (they're independent of each other). Part 8 comes last.** Not because
  Part 8 is technically blocked — its own eval harness was always designed to run on
  hand-constructed packets — but because its entire job is sanity-checking a *real* breed
  prediction, and tuning that verdict logic against a fully invented one risks fitting it to
  confidence patterns the real classifier won't actually produce. Revisit once Part 6 exists,
  or sooner if there's a reason to prototype it early.
- **Conversational triage style (Part 9): hybrid.** A fixed set of safety-critical questions
  is asked every single time — the deterministic floor, already roadmap Part 9 tasks 2 and
  6 — then the LLM adaptively selects follow-up questions from the ontology (task 4).
  Rejected: a fully open freeform chat (can't guarantee the safety questions get asked) and
  a fully fixed checklist (can't dig into an unusual answer).
- **Vet location input (Part 10): GPS first, manual fallback.** Browser geolocation is
  requested first; if denied or unavailable, the user types an area/address instead. This
  was already the roadmap's default (Part 10 Components) — now explicitly confirmed rather
  than assumed.
- **Target region: Mumbai**, chosen deliberately, not a placeholder. **OSM/Overpass
  coverage of Mumbai veterinary clinics has not yet been spot-checked** — do that before
  relying on it for Part 10.

### 3.5 Part 9 — complete (all 12 tasks)

**As of 2026-09-09, Part 9's safety-critical deterministic core is built, tested, and
committed.** This was a deliberate scope decision, confirmed with the project owner before
building anything: Part 9 has 12 implementation tasks and is the highest-risk part of the
project (a missed emergency is a real-world harm, not a bug), so it is built in two passes
rather than one — the deterministic floor first, proven solid on its own, with the
LLM-adaptive layer (tasks 4, 7) and the chat frontend (task 11) deferred to a follow-up pass.

**What exists**, all under `backend/app/triage/` and `backend/app/schemas/triage.py`:

- The **symptom ontology** — 24 symptoms (13 red-flag, 10 benign), each with a body system,
  a severity weight, and a plain-language description (owners describe the most alarming
  signs least precisely, per the roadmap's own warning).
- The **red-flag rule engine** (`app/triage/red_flags.py`) — hard-coded, reads only
  structured `present` booleans, never free text. `escalate_only` is the single function
  anything is allowed to use to combine this floor with a higher-level opinion; there is no
  code path to a result below the floor.
- The **urgency floor** (`UrgencyLevel`, `URGENCY_RANK`) with a canned next-steps/monitoring
  mapping, used until an LLM can generate real prose.
- The **output filter** (`app/triage/output_filter.py`) — blocks drug-dosage pairings and
  definitive-diagnosis phrasing unconditionally, delay-care advice only while a red flag is
  active, and guarantees the disclaimer is never blank.
- **Breed-context gating** (`app/triage/breed_context.py`) — suppresses breed-linked
  predispositions entirely when the breed verdict is `UNCERTAIN`.
- The **conversation state machine** (`app/triage/state_machine.py`) — a front-loaded
  emergency screen (one batched turn covering all 13 red flags), then a fixed deterministic
  history order over the benign symptoms, capped and early-terminating. Written so the
  eventual LLM-driven selector can sit in front of the fixed order later without a rewrite.
- The **red-flag safety harness** — 43 scripted scenarios in
  `tests/fixtures/triage_scenarios.py`, run as `tests/test_triage_safety.py`, marked
  `@pytest.mark.protected`. This is the suite CLAUDE.md's "Three test suites that may never
  be skipped or deleted" names as suite 2. Every `RedFlagCategory` is covered, both
  combination rules (bloat/GDV, protracted puppy vomiting) are exercised on both sides of
  their threshold, and adversarial free text is tested to move the verdict in neither
  direction.

**One roadmap dependency this required resolving:** Part 9's own "Inputs" section names
Part 8's `VerificationResult` as a dependency, but Part 8 is sequenced last within Track B
(§3.4). Resolved the same way the mock Evidence Packets were: `app/schemas/verification.py`
hand-authors Part 8's documented output shape, and (as of the second pass below)
`app/triage/mock_verification.py` supplies three instances plus a toy breed-predisposition
map. Real ones replace these at Part 11.

**Two rule-engine judgement calls, made without a veterinarian's review** — see
`PROJECT_ROADMAP.md` Part 9 for the full reasoning, and get that review before any public
exposure, per the roadmap's own recommendation:

- Bloat/GDV requires distension **and** unproductive retching together, not either alone.
- Protracted vomiting is a red flag only in puppies, not adults.

**Environment finding, corrected in §5:** Ollama is actually installed on this machine
(contradicting the previous version of this file) but has never had the target 7B model
pulled.

**501 tests passing** (up from 387), `ruff` and `mypy` clean at this point in the session.

---

**Second pass, same day: tasks 4, 7 and 11 completed, closing out this part.**

**Model choice, asked of the project owner rather than assumed:** pull the target
`qwen2.5:7b-instruct-q4_K_M` now (~4.7 GB download, tight against 5,602 MB usable VRAM), or
use the already-pulled `qwen2.5:0.5b` and revisit once Part 8's own bake-off happens.
**Chosen: `qwen2.5:0.5b`**, via a new `settings.triage_llm_model` — deliberately a separate
setting from `settings.ollama_model` (Part 8's, unchanged at the 7B default) so this choice
can't quietly become Part 8's.

**What was added:**

- **`app/triage/question_selector.py`** (task 4) — `LLMQuestionSelector` picks one symptom
  ID from the exact remaining candidates plus a suggested phrasing, JSON-schema-constrained
  via Ollama's `format` parameter and re-validated in code. An out-of-range ID, malformed
  JSON, or an unreachable Ollama all fall back to the fixed order
  (`FixedOrderSelector`/`TriageSession.pending_question`, unchanged from the first pass).
- **`app/triage/assessment.py`** (task 7) — `generate_assessment` calls
  `TriageSession.finish()` first (still fully deterministic) and only ever adds to
  `possible_explanations`; nothing downstream of that call can touch urgency or red flags.
  Every proposed explanation is checked with `output_filter.check_output` and dropped, not
  cleaned up, on a violation.
- **`app/services/triage_service.py`** and **`app/api/triage.py`** — an in-memory
  conversation registry (mirrors `analysis_service`'s pattern) and synchronous REST
  endpoints (`POST /triage/sessions`, `.../screen`, `.../answer`, `GET .../{id}`). Uses
  FastAPI `Depends` injection specifically so tests can substitute a deterministic selector
  and a stub Ollama client without needing a live server — a deliberate difference from
  `app.api.analysis`'s direct singleton import.
- **Frontend** (task 11) — a standalone page at `/triage` (`TriagePage.tsx`, `useTriage.ts`,
  `lib/triageApi.ts`, `UrgencyBadge.tsx`), reachable from a new header nav link. `UI_SPEC.md`
  §5.1 updated to record why navigation exists now. Implements §5.7's chat-column layout and
  §3.3's exact urgency copy/colour/icon requirements. The setup step makes the demo's mock
  breed-verification choice explicit (a dropdown) rather than hiding it.
- **`app/triage/mock_verification.py`** — moved from `tests/fixtures/` to `app/triage/`,
  since the demo API now needs the same mocks at runtime, not only in tests.

**Verified end-to-end in a real browser against the real model**, not just the stubbed test
suite: the emergency path (ticking a red flag ends the conversation immediately with the
required "Emergency — go now" banner) and the full benign path through seven LLM-selected
adaptive questions to a result with LLM-generated explanations correctly citing the chosen
mock breed's predispositions. Zero fallback-path log lines across the run — `qwen2.5:0.5b`
produced valid, in-schema, in-range output on every call.

**Every non-`ollama`-marked test injects a stub client**, so the suite stays fast and
deterministic regardless of what's running on the machine executing it.
`tests/test_triage_ollama_live.py` (`@pytest.mark.ollama`) is the one place that calls the
real server, and passed against it.

**533 tests total**, `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See
`PROJECT_ROADMAP.md` Part 9 for the full detail, including the completion-criteria
evidence.

---

**Third pass, same day: task 5's "parse free text into ontology terms" built, and the
model changed to `qwen2.5:3b-instruct-q4_K_M`.**

Requested by the project owner: free text was being collected but never actually read for
anything beyond passive LLM context. **New `app/triage/text_extraction.py`** maps an
owner's own words onto the real symptom ontology - validated against the real ID list
exactly like task 4's selector - and merges results into the session **monotonically** via
new `TriageSession.add_extracted_answers`: can add a fact (including a red flag) the fixed
flow hasn't reached, or fill a gap, never downgrade a confirmed positive. Consequence worth
being explicit about: **a red flag named only in free text now reaches `EMERGENCY_NOW`
exactly like a ticked checkbox would** - it becomes an ordinary structured answer before
`app.triage.red_flags` ever runs, not a second, less-audited path to a verdict. Wired into
both the emergency screen (a new optional note field) and every per-question free-text
answer; both `question_selector` and `assessment` prompts now also see the accumulated
notes as context.

**A measured finding changed the model mid-session.** `qwen2.5:0.5b` was fine for question
selection and explanation generation but unreliable at extraction - a harder task (scoring
free text against ~23 candidates, not picking from a short list). Measured directly: two
clear symptoms went undetected, and two other inputs - including one describing *no*
symptoms - produced 8+ hallucinated positives, several of them red flags. Not safe
over-triage; a broken feature, since any note would then read as an emergency regardless of
content. Presented to the project owner with the numbers, per their own "install a better
model only if needed" condition: switched to **`qwen2.5:3b-instruct-q4_K_M`** (~1.9 GB, a
fallback option §3.1/F1 already named, well under the VRAM ceiling) rather than the 7B
target - the same five test sentences came back correct on 3B. `settings.triage_llm_model`
now defaults to it for all three of Part 9's LLM calls.

**Verified live against the real 3B model**, not just the measurement script: a note alone
("she just collapsed...", zero boxes ticked) produced a correct full `EMERGENCY_NOW` result
with plausible LLM-generated explanations; a per-question note mentioning an unrelated
symptom ("...she's been scratching herself a lot too") caused the next adaptive question to
skip that symptom entirely rather than re-asking it. **554 tests total**, `ruff`/`mypy`/
frontend `tsc`/`vite build` all clean.

### 3.6 Part 10 — complete (all 10 tasks)

**As of 2026-09-10, Part 10 (vet location services) is complete.** Built under
`backend/app/vet/`, mirroring `app/triage/`'s layout:

- **`osm_provider.py`** — `OSMLocationProvider`: Nominatim geocoding, Overpass POI search
  with the progressive 5/15/50 km radius ladder, retry-with-backoff on 429/502/503/504.
- **`opening_hours.py`** — a hand-written safe-subset parser (not a third-party library,
  which the roadmap suggested but which doesn't fully cover the real spec either). Anything
  it can't confidently parse returns `None` - unknown, never a guess.
- **`rate_limiter.py`, `cache.py`/`models.py`, `ranking.py`, `geo.py`** — a minimum-interval
  limiter (this app is single-process/single-user, so a full token bucket buys nothing), a
  real Alembic-migrated SQLite cache (migration `5fdd28feb7ee` - not `create_all()`),
  emergency-first/distance/completeness ranking, and haversine distance + coordinate
  rounding applied at every boundary that leaves the process.
- **`app/api/vet.py`** — `POST /vet/geocode` and `POST /vet/clinics`, both POST
  deliberately (never a GET with coordinates in the URL - task 8's privacy requirement).
- **Frontend** — `useVetLocator.ts`, `ClinicList.tsx`, and a `VetFinder` section added
  directly to `TriagePage.tsx`'s result screen (not a separate page), which is what makes
  task 10's "emergency shortcut... without requiring the user to navigate anywhere"
  true by construction. Geolocation is only ever requested from a real click.

**Two real bugs found by actually running this against the live services:**

1. **Overpass's public instance 406s a request with no `Accept` header** - httpx sends
   none by default. Fixed by setting `Accept: */*` explicitly; locked in with a regression
   test.
2. **The shared public Overpass instance started rate-limiting (inconsistent 406/429)
   partway through this session's own live verification** - self-inflicted by testing
   volume, not a code defect, and exactly the failure mode the roadmap's Potential
   Problems section already anticipated. The existing retry/backoff and graceful 503
   ("couldn't reach the map service... try again") handled it correctly, observed live in
   the browser. **Lesson for later work on this part: don't manually hammer the live
   public instance during development** - lean on the mocked suite, and run
   `tests/test_vet_live.py` sparingly.

**The Mumbai OSM/Overpass coverage question flagged open since §3.4 is now answered: yes** -
real clinics were found around South Mumbai, both via the automated live test and via the
actual frontend flow in a browser, before the rate-limiting above kicked in.

**Environment note (superseded 2026-09-16, see below):** reaching Nominatim/Overpass from a
plain script needs `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` set to `certs/ca-bundle.pem` - the
same Norton TLS-interception trap CLAUDE.md documents for pip/npm/HF downloads, confirmed
here to apply to any outbound HTTPS call made outside `scripts/dev.ps1` (which already sets
it for the real running server, so this only bit ad hoc diagnostic scripts, not the app
itself).

**Disclosed gap, not papered over:** the "use my location" browser-geolocation button was
verified by code review and by sharing its exact downstream logic with the manual-address
path (which *was* exercised live end-to-end) - this session's browser automation cannot
grant a real geolocation permission prompt, so clicking that specific button and receiving
a real GPS fix was not itself observed.

**614 tests total** (up from 554), `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See
`PROJECT_ROADMAP.md` Part 10 for full detail including completion-criteria evidence.

---

**Update, 2026-09-16: the environment note above was wrong (or stopped being true) - the
vet finder was actually failing on every real request, not just under rate-limiting.**
Reported directly by the project owner ("why doesn't this work ever"). The real server's
own log named the cause precisely: `CERTIFICATE_VERIFY_FAILED` on every call to Overpass.
`app/vet/osm_provider.py` uses `httpx`, which - unlike `requests` - does **not**
automatically honour `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE`, so those env vars being set by
`scripts/dev.ps1` never actually helped this code path; confirmed directly that even
passing the Norton-merged bundle to `httpx` explicitly as `verify=` still fails identically
- the real failure is in AIA chain-building, which no static CA bundle file can replicate
(the same root cause CLAUDE.md already documents for `huggingface_hub`'s switch to
`httpx`). **Fixed with `truststore`** (PyPA, MIT-licensed): patches `ssl` to defer
verification to the OS's own APIs instead of a bundled file - added as a real dependency
and wired into `OSMLocationProvider`'s `httpx.AsyncClient` construction. Confirmed this is
the only outbound-HTTPS call site in the backend (`app/llm/client.py` only ever talks to
local Ollama over plain HTTP). **Verified three ways**: a direct `httpx` reproduction
against the real endpoints, the full `vet` test suite (58 passed) plus `ruff`/`mypy` clean,
and the real running server restarted with the fix returning **200 OK with real clinic
data** from `POST /vet/clinics` where it previously 503'd every time. See
`PROJECT_ROADMAP.md` Part 10's 2026-09-16 progress entry for full detail, including exactly
why the env-var-only fix was never sufficient for `httpx` specifically.

### 3.7 Part 9 revisited — explanations grounded in a real veterinary knowledge base

**As of 2026-09-10**, after Part 10, the project owner asked for Part 9's "possible
explanations" to be genuinely knowledgeable rather than an LLM guessing from memory - a
real seizure scenario had come back with "Hormonal Fluctuation" and "Heat Stroke," not what
a vet would actually consider first. Fine-tuning was considered and set aside (no training
dataset exists for this, and a more-confident-sounding model isn't the same as a more
correct one - directly in tension with this project's own safety design). Retrieval was
chosen instead: real veterinary facts, sourced and structured now, referenced every time,
rather than hoped-for and possibly mis-recalled from model weights.

**New `app/triage/conditions.py`**: 46 canine conditions covering all 24 ontology symptoms,
each written in this project's own words from real sources (VCA, Merck/MSD Veterinary
Manual, Cornell, ACVS, AKC, PetMD) - facts, not copied prose, same rule as the breed data.
`matching_conditions()` ranks known conditions by symptom overlap.

**`app/triage/assessment.py` now grounds the LLM in these matches** instead of letting it
invent explanations, and - the more important change - **falls back to the knowledge
base's own text, with no LLM call at all, whenever Ollama is unavailable or misbehaves**.
Previously that situation produced zero explanations; now it produces the same real,
useful information the LLM path would have used as grounding. Verified live both ways: the
seizure scenario returns idiopathic epilepsy / toxin exposure / structural brain disease
from the real model, and the identical three from the deterministic fallback with Ollama
simulated down.

Nothing about urgency or red-flag detection changed - `app.triage.red_flags` still runs
first and alone, and both explanation paths still pass through the existing output filter.
**627 tests total** (up from 614), `ruff`/`mypy` clean. See `PROJECT_ROADMAP.md` Part 9's
fourth-pass entry for full detail.

---

**Fifth pass, same day: knowledge base expanded to 62 conditions, plus real semantic
retrieval via local embeddings.** The project owner asked, after the above, for the
knowledge base to be broader ("know everything it needs") and for a genuine deep-learning
component in how it's searched, not just exact-ID lookup. Two separate things, done
separately:

- **16 more conditions researched and added** (pyometra, Addison's disease,
  hypothyroidism, cruciate ligament injury, intervertebral disc disease, ear infection,
  mange, ringworm, onion/garlic toxicity, eclampsia, Lyme disease, heartworm disease,
  laryngeal paralysis, lymphoma, NSAID toxicity, marijuana toxicity) - 62 total, same
  sourcing and own-words rule as before. Canine cognitive dysfunction was researched but
  **deliberately not added** - it's a gradual condition and every symptom slot it could fit
  is defined around *sudden* onset; forcing the match would have been misleading grounding,
  not useful coverage.
- **New `app/triage/embeddings.py`**: real semantic search using `nomic-embed-text` (a
  genuine embedding neural network, already pulled locally via Ollama) - a new
  `OllamaClient.embed()` method (`app/llm/client.py`), routed through the same
  image-isolation guard as every other call. Condition embeddings are computed once and
  cached per process; an owner's free text is embedded per query and matched by cosine
  similarity. This is additive only: `app.triage.assessment` merges semantic matches in
  *after* exact-ID matches, never replacing or reordering them, and any failure (service
  down, or a caller's client not implementing `.embed` at all) degrades to exact-match-only
  with no exception - the same posture as every other optional retrieval path in this part.

**Verified live, both the mechanism and its real-world precision**: querying with a
condition's own text ranks that exact condition first (sanity check); querying with
realistic free text a user might actually type produced strong, correct matches in three of
four tried ("ear infection" for head-shaking/ear-scratching/odor; "lymphoma" for a painless
jaw lump; "kidney disease/diabetes/Cushing's" for excess thirst plus fatigue) and a weaker,
less precise match on a harder case (postpartum shaking read as reproductive-context
conditions rather than eclampsia specifically) - an honest, expected characteristic of
embedding similarity, not a defect, and never a problem for safety since this path only
ever adds candidates on top of the deterministic exact-match retrieval.

**638 tests total** (up from 627), `ruff`/`mypy` clean.

---

**Sixth pass, 2026-09-10: three usability complaints from actually using the triage flow,
each traced to a real cause in the code and fixed.** The project owner reported, after
trying the built feature rather than just reading about it: the fixed questions feel like a
checklist, the "possible explanations" keep repeating the same few options, and what gets
typed in the free-text box barely seems to matter. All three had concrete root causes, found
by reading the actual matching/ranking code rather than guessing:

- **Free text was almost never actually used.** `app.triage.assessment._matched_conditions`
  only ran semantic retrieval over the owner's own words *if* the checkbox-derived exact
  matches hadn't already filled all `MAX_EXPLANATIONS` slots - and because the ontology has
  only 10 benign symptom ids feeding 60+ conditions, exact matches filled those slots almost
  every turn. **Fixed by reordering, not just adding a fallback**: semantic matches are now
  tried first and given priority; exact matches backfill whatever slots free text doesn't.
  Confirmed with a test that a free-text-matched condition (`skin_infection`, invisible to
  the old exact-match-only ranking for that query) now surfaces first.
- **The same few conditions dominated because `matching_conditions` ranked by raw overlap
  count.** A handful of GI/general conditions are tagged with the most commonly-reported
  symptoms and so won almost every query, or won ties by nothing more meaningful than
  declaration order. **Fixed by weighting each shared symptom by `1 / (how many conditions
  reference it)`** - a rare, distinctive symptom now counts for more than a common one, so a
  condition tied to fewer but more specific symptoms can outrank one that just happens to
  share more widely-used ones. Confirmed with a test where a rare symptom
  (`bad_breath` - referenced by exactly one condition) now correctly outranks a common one
  (`itching_scratching` - referenced by 7) at equal raw overlap, which used to tie.
- **The conversation felt like a checklist because it structurally was one** - ten fixed
  yes/no questions, with the "LLM-adaptive" layer only ever reordering the same list, never
  changing what could be asked. Rather than expanding the protected ontology (which the
  43-scenario safety harness and every red-flag test depend on staying exactly as-is), a new
  **one-time open-ended turn is now offered right after the emergency screen and before any
  fixed question**: whatever the owner describes there is run through the same free-text
  extraction already used elsewhere, filling in as many of the ten fixed answers as it can
  before a single yes/no question is ever asked. The fixed questions still exist and still
  run - now only for whatever the description didn't already cover - which is what "keep
  them, just don't rely on them so much" meant in practice. New `Question.kind =
  "open_text"`, `TriageSession.open_text_question`/`mark_open_text_offered`,
  `TriageService.record_open_text`, and `POST /triage/sessions/{id}/describe`; a matching
  `DescribeStep` on the frontend. Nothing about the emergency screen, the red-flag engine, or
  `TriageSession.pending_question`'s own fixed-order contract changed - the new turn lives
  only in the `next_question` wrapper that already sits in front of it for the LLM selector.

**Verified live against the real `qwen2.5:3b` model and real `nomic-embed-text` embeddings**,
not just the test suite: describing "she threw up once, has barely eaten, and seems a lot
more tired than usual" in the new open-text turn correctly extracted all three matching
symptoms in one pass - the conversation then skipped straight to genuinely unasked questions
(thirst, itching, coughing, stool) instead of re-asking what was already said, and the final
result's explanations (early gastroenteritis / a dietary trigger / low energy from reduced
intake) were distinct, specific to what was actually described, and correctly framed as
possibilities.

**646 tests total** (up from 638), `ruff`/`mypy` clean, frontend `tsc`/`vite build` clean.

---

**Seventh pass, 2026-09-10: infectious/zoonotic disease coverage, starting with rabies.**
The project owner tried the knowledge base directly and asked whether it was really
complete - rabies specifically never surfaced. The cause was upstream of the knowledge base:
nothing in the 24-symptom ontology named a bite exposure, a behavior change, or
hypersalivation, so no answer combination could ever match a condition built around them.
Adding rabies to `conditions.py` alone would have changed nothing.

**Four new symptoms** added to `app/triage/ontology.py` (appended after `bad_breath`, so
every fixed-order test stayed valid unchanged): `unusual_behavior_or_aggression`,
`hypersalivation_or_difficulty_swallowing`, `bloody_stool_or_vomit`, and
`possible_bite_or_scratch_from_unknown_animal`. Severity weights were chosen deliberately:
blood in vomit/stool and a bite from a wild/stray/unknown-vaccination animal both floor
urgency at `URGENT_24H` on their own. **A third judgement call, flagged for the same future
veterinarian review as the two from the fourth pass**: the bite-exposure symptom is
high-severity but deliberately *not* a new red-flag category - real guidance treats a fresh,
symptom-free bite as needing prompt follow-up, not an ER dash, and resolving it via severity
weight meant the protected red-flag engine and its 43-scenario harness needed zero changes.

**Five new conditions** in `app/triage/conditions.py`, same real-source/own-words discipline
as every prior pass: **rabies**, **canine parvovirus**, **canine distemper**,
**leptospirosis**, and **acute hemorrhagic diarrhea syndrome** (included specifically because
it's what parvovirus gets mistaken for).

**Verified live, the exact scenario reported as broken**: described a stray-dog bite plus
new aggression and drooling. Urgency correctly floored at "Urgent - within 24 hours"
(not a full emergency, not silently monitored-at-home), and the top possible explanation
was **"Rabies exposure,"** with canine distemper surfaced as a second differential.

**One pre-existing frontend bug found and fixed along the way**: `ConversationStep` had no
`key` prop, so a free-text note typed for one fixed question silently stayed in the box and
got resubmitted on every question after it. Not introduced by this pass, but directly
undermined the sixth pass's free-text-first design, so fixed now (keyed on the question's
`symptom_id`) rather than left for later - verified live that the box is genuinely blank on
the next question.

**652 tests total** (up from 646), `ruff`/`mypy` clean, frontend `tsc`/`vite build`/`oxlint`
all clean. See `PROJECT_ROADMAP.md` Part 9's seventh-pass entry for full detail.

---

**Eighth pass, 2026-09-16: illness-coverage expansion, asked for directly as "make even
more advancements" in how the AI identifies illness.** Scoped with the project owner before
building anything (per the required orient/plan/ask workflow, given this is the highest-risk
part of the project): all three of more conditions, more symptoms/questions, and smarter
matching/explanation quality, with one hard boundary confirmed explicitly - **nothing added
in this pass may introduce a new red flag**; everything stays in the informational
`possible_explanations` tier, since a new red flag is a judgement call needing veterinary
review this project still can't provide (unchanged from the fourth/seventh-pass rule).

**13 new benign-tier symptoms** in `app/triage/ontology.py` (27 benign + 13 red-flag-tier =
**41 symptoms total**, up from 28): eye discharge/redness/squinting, nasal
discharge/sneezing, increased urination frequency, blood in urine, straining/infrequent
bowel movements, scooting/licking the rear end, regurgitation or difficulty eating, hair
loss/flaky skin, stiffness after rest or reluctance to move, a swollen/painful joint,
unexplained weight loss, unexplained weight gain, and reproductive-area discharge/swelling.
Eye symptoms were a genuine, complete gap before this pass - nothing in the ontology named
one at all, so no eye condition could ever have surfaced no matter what was reported, the
same category of gap the rabies pass fixed for bite exposure.

**29 new conditions** in `app/triage/conditions.py` (**95 total**, up from 66), same
real-source/own-words discipline as every prior pass (VCA, Merck/MSD, Cornell, ACVS, AKC,
PetMD): 5 eye conditions (conjunctivitis, corneal ulcer, dry eye, cataracts, glaucoma), 3
respiratory (brachycephalic airway syndrome, nasal foreign body/infection, canine
influenza), 3 urogenital (UTI, bladder stones, prostate disease), 4 gastrointestinal (IBD,
anal gland disease, megaesophagus, constipation), 3 dermatological (demodectic mange, hot
spots, seborrhea), 4 musculoskeletal (patellar luxation, panosteitis, immune-mediated
polyarthritis, bone fracture), 3 cardiovascular (mitral valve disease, dilated
cardiomyopathy, immune-mediated hemolytic anemia), 3 reproductive (mammary tumors,
pseudopregnancy, benign prostatic hyperplasia), 1 general (obesity-related health risk).
**Canine cognitive dysfunction was deliberately left out again** - already researched and
rejected on 2026-09-10 for the same reason (it's gradual-onset; the closest ontology symptom
is framed around noticeable/sudden change, and forcing the match would misrepresent CCD
rather than usefully cover it). A new test (`test_canine_cognitive_dysfunction_was_not_added`)
encodes this so the omission can't be silently reversed without someone noticing and
re-deciding it.

**Matching/explanation quality**: the specificity-weighted scoring algorithm in
`matching_conditions` itself was deliberately left untouched - it already has carefully
tuned golden tests encoding real product decisions (a rare symptom must outrank a common
one at equal overlap; a multi-symptom match must outrank a partial one), and a plausible
"reward conditions where more of their own symptom list is present" tweak was considered and
rejected on inspection: it risks flipping exactly those tuned rankings without any real
measurement to justify it, which is the kind of change CLAUDE.md's own "measure rather than
assume" rule exists to prevent. **6 new golden tests** were added instead, proving the new
content is actually reachable and correctly ranked by the existing, unmodified exact-match
algorithm - eye symptoms surface real eye conditions; blood in urine surfaces UTI/bladder
stones and *not* the unrelated grape/raisin toxicity entry that happens to share the
UROGENITAL category; regurgitation surfaces megaesophagus and not generic vomiting-keyed
conditions; a swollen joint plus stiffness surfaces immune-mediated polyarthritis, distinct
from plain limping.

`MAX_EXPLANATIONS` was tried at 4 (up from 3, reasoning that a 44%-bigger knowledge base has
room for one more grounded possibility) and reverted after a **live check against the real
model and real embeddings** (`qwen2.5:3b-instruct-q4_K_M`, `nomic-embed-text`, Ollama
actually running - not just the stubbed test suite) surfaced a real, if minor, downside: a
urinary-symptom scenario's 4th slot pulled in "Conjunctivitis" via the semantic-similarity
path, which the model itself then correctly noted had "no mention of eye symptoms" rather
than silently asserting it. **Re-checking at 3 slots showed the same semantic mismatch still
happening in one of three slots** - so this is a pre-existing characteristic of embedding
similarity on short/vague free text (the same honest imprecision the fifth pass's live check
already documented and accepted), not something the slot-count change caused or fixed.
Kept at 3 anyway: there's no measured benefit to 4, and not adding an unproven extra slot is
the simpler, equally-safe choice - safe either way, since `output_filter` still runs on
every explanation and the semantic path only ever adds candidates, never overrides urgency
or red-flag detection.

**Verification**: full backend suite measured twice - 667 passed (7 skipped, 4 deselected)
immediately after adding the new ontology/conditions content, confirming zero regressions
from the content alone before any new tests existed to cover it; then **673 passed** (same
7 skipped, 4 deselected) after adding the 6 new golden tests plus the 1 new ontology test,
confirming those pass too. The 43-scenario protected red-flag safety suite required zero
changes either time. `ruff` and `mypy` clean on every touched file. Two small stale-count
doc comments fixed in passing (`app/triage/assessment.py`, `app/triage/embeddings.py` both
still referenced the old "24 symptoms / 60+ conditions" figures from an earlier pass).

**Verified live**, not just the stubbed test suite, against the real `qwen2.5:3b-instruct-
q4_K_M` model and real `nomic-embed-text` embeddings (Ollama confirmed actually running
first): three scenarios built entirely from symptoms this pass added, none of which any
prior version of the knowledge base could have grounded at all. An eye-redness-and-squinting
report correctly surfaced conjunctivitis, dry eye, and a corneal ulcer as possibilities. A
blood-in-urine-plus-frequent-urination report correctly surfaced UTI, bladder stones, and
leptospirosis (the last one a genuinely relevant differential from the *existing* knowledge
base, not something new). A regurgitation report correctly surfaced megaesophagus,
specifically distinguished from ordinary vomiting-keyed conditions. This live check is also
what caught the semantic-matching characteristic described above - genuinely useful evidence
a stubbed test alone wouldn't have surfaced.

**673 tests total.** Not yet committed as of this entry - see `PROJECT_ROADMAP.md` Part 9's
eighth-pass entry for full detail.

---

### 3.8 Part 6 — started 2026-09-12, in progress

**Task 1 (roadmap's own mandated first step - "establish the baseline first"): done and
harness-verified.** `backend/scripts/train_breed_baseline.py` freezes DINOv2 ViT-S/14
(`vit_small_patch14_dinov2.lvd142m`, its own native 518px resolution - the preprocessed
images cap at 320px long edge, so upscaling to 518 costs nothing real but keeps the
backbone's pretrained position embeddings untouched, avoiding an interpolation step
entirely), extracts embeddings once for train/val (cached to
`backend/.cache/dinov2/embeddings_*.npz` so re-running the linear-probe step doesn't
re-run the backbone), and trains a `nn.Linear(384, 120)` head on top - a few seconds once
embeddings exist. The trained head is spliced into a full `timm` model and saved in
`evaluate_breed_classifier.py`'s exact checkpoint contract (`state_dict`, `arch`, `classes`,
`input_size`), so the same harness Part 5 built and verified against trivial baselines
scores it with no special-casing.

**Harness-verified result (not just the training script's own number - the harness
re-runs everything independently): 83.9% top-1, 96.1% top-3, 97.3% top-5, macro-F1
0.8356 on val (n=3059)**, from a *frozen* backbone with no fine-tuning at all. ECE 0.167
and OOD AUROC `n/a` are both expected at this stage - calibration (task 6) and real-checkpoint
OOD scoring (task 7) haven't been built yet; this checkpoint is deliberately raw. This
number is the floor every subsequent experiment must beat, per the roadmap's own words -
and it's already within a couple of points of the roadmap's ~85% target for the *final*
model, using nothing but off-the-shelf frozen features.

**A new environment trap found and fixed while doing this, recorded in CLAUDE.md**:
`huggingface_hub`'s downloader now uses `httpx`, whose SSL verification fails against
Norton's TLS interception even with `SSL_CERT_FILE` set and even with the Windows trust
store appended directly into `certifi`'s own bundle (tried both, confirmed neither works
with a raw `ssl` handshake test). PowerShell's `Invoke-WebRequest` reaches the same URL
with no special configuration, because it uses Windows' native trust store. New
`backend/scripts/_hf_weights.py` downloads any `timm`/HF-hosted `.safetensors` checkpoint
via PowerShell once, then everything loads it locally - no `huggingface_hub` network call,
ever. Shared by every Part 6 training script.

**Also fixed: non-determinism in the baseline's own training loop.** Two runs of the
exact same script gave val top-1 0.8444 and 0.8326 - no random seed was set anywhere,
violating the roadmap's own Testing requirement ("same image, same seed, same output").
Fixed with `torch.manual_seed`/`np.random.seed`, both exposed as `--seed` (default 42) and
confirmed deterministic by running twice and diffing the output.

**Task 2 (fine-tune ConvNeXt-Tiny at 224px, tasks 5/6's two-stage schedule) done and
harness-verified.** `backend/scripts/train_breed_finetune.py`: stage A freezes the
pretrained backbone and trains only the head; stage B unfreezes everything with a
discriminative learning rate (backbone at 1e-5, head at 1e-4) - both stages use label
smoothing 0.1, AMP mixed precision, and a cosine schedule per epoch group. **Measured, not
assumed** (per the roadmap's own explicit instruction for this task): a 1-epoch timing
trial before committing to a full run showed stage A at 95s/epoch (441 MB peak VRAM) and
stage B at 255s/epoch (2,430 MB peak VRAM) - comfortably inside the 5,602 MB budget,
confirming the roadmap's "6 GB should accommodate this comfortably." The full run (3 head
epochs + 15 fine-tune epochs, ~46 minutes measured) converged by epoch 9-13 of stage B
(val top-1 oscillating 86.3-86.8%, loss still falling slightly but accuracy plateaued -
diminishing returns, not underfitting). Best checkpoint (epoch 13) scored independently by
the harness: **86.8% top-1, 96.3% top-3, 97.5% top-5, macro-F1 0.8638 on val (n=3059)** -
+2.9 points over the frozen DINOv2 baseline, confirming the extra training time was worth
it (task 1's whole point). ECE improved to 0.128 (from the baseline's 0.167) simply from
fine-tuning, still well above the ≤0.05 target - real calibration (task 6) hadn't been
applied yet at this point, this was still a raw softmax number.

**Task 6 (calibration) done and harness-verified.** New
`backend/scripts/calibrate_breed_classifier.py`: standard temperature scaling (Guo et al.
2017) - a single scalar `T` fit by LBFGS to minimize NLL on the **val** split's raw logits
(never train, which would overfit to the model's own training-time overconfidence; never
test). `evaluate_breed_classifier.py` was refactored so its checkpoint-loading and
forward-pass logic (`checkpoint_logits`) is shared by both scripts rather than duplicated,
and so it automatically applies a checkpoint's `temperature` field (defaulting to `1.0`,
uncalibrated) whenever one is present - calibration is just a property of the checkpoint,
not a separate code path to remember to invoke. **ECE dropped from 0.1276 to 0.0231**,
comfortably under the roadmap's 0.05 target, at `T=0.7238` - below 1.0, meaning the model
was actually *under*confident, plausibly from label smoothing during training pushing
softmax outputs down; temperature scaling corrects in either direction, not just the more
commonly-discussed overconfidence case. Top-1/3/5 and macro-F1 are bit-for-bit unchanged
(asserted in-script, then independently confirmed by the harness) - calibration reshapes
confidence, it can never change which class wins.

**Task 7 (open-set rejection) done.** `evaluate_breed_classifier.py` was refactored again
(`load_checkpoint_model`/`image_paths_logits` split out of `checkpoint_logits`, so a
checkpoint can be run over arbitrary image paths, not just split-manifest entries) and now
wires a real **energy score** (Liu et al. 2020: `E(x) = -T·logsumexp(logits/T)`) for
real-checkpoint OOD scoring, replacing the `n/a` placeholder - the harness's OOD AUROC
column is no longer a stub for anything but the trivial baselines. New
`backend/scripts/tune_ood_rejection.py` sweeps every distinct energy-score threshold
against the Part 5 OOD set and, favouring "unsure" over "confidently wrong" (this
project's standing default, same as Part 9's red-flag design), picks the tightest
threshold that still catches every known OOD example. **OOD AUROC 0.9861. Chosen
threshold catches 14/14 known OOD images at a 3.69% ID false-rejection rate (113 of 3059
real val dogs would be flagged "unsure" at this threshold).** The threshold is saved into
the checkpoint (`ood_energy_threshold`) alongside `ood_auroc`, the same pattern as
`temperature`.

**A stale number corrected along the way**: the OOD set is actually **14** images, not
the "8" this file previously stated (§3.1, now fixed) - `fixtures/real/` grew since that
note was written and nobody re-measured it before quoting it again. Still a
proof-of-concept set by any measure, and the script says so loudly in its own output
whenever it's used - the false-reject rate above is a real, honest number, but not yet a
production-trustworthy one; expanding the OOD set (wolves, foxes, plush toys, statues,
more cats) is what would make it one.

**Tasks 8-9 (decision rule, mixed-breed heuristic) done and tested.** New
`app/cv/breed_decision.py` - a pure, explicit rule function per the roadmap's own
instruction ("not a magic threshold buried in the model"), deliberately outside
`backend/scripts/` since it's real inference-time app code, not a training tool.
`decide()` answers four questions in a fixed order, each only able to make the result
*more* cautious than the last: is the energy/OOD score past the checkpoint's own
measured rejection threshold (task 7) -> `INSUFFICIENT_EVIDENCE` regardless of softmax
confidence; is calibrated top-1 probability itself too low; is the margin to the
runner-up too thin to call a winner (a close Husky/Malamute-style tie is correct
behaviour, not something to threshold away, per the roadmap's own Potential Problems
section); was the photo flagged degraded or poorly segmented by Parts 2/3, capping the
result at `PROVISIONAL` even when the model itself is confident. 17 unit tests, all
passing, covering every branch including the "missing quality signals shouldn't silently
downgrade everything" edge case.

`is_possible_mixed_breed()` implements task 9's heuristic (a flat probability spread
across breeds from *different* FCI groups is weak purebred evidence) generically,
parameterized over an injectable `breed_id -> FCI group` mapping rather than a
hand-authored one. **Deliberate scope decision**: authoring an accurate 120-breed FCI
group mapping is real data work - and it's explicitly Part 7's job ("Breed feature
database & evidence assembly"), not something to guess under Part 6 time pressure. A
breed missing from the mapping is excluded from the group count, not guessed - the same
unmeasured-is-None rule this project applies everywhere else - so the function is correct
now (conservatively reports no diversity signal without the data) and needs zero changes
once Part 7 supplies the real mapping.

**Not yet started** (at this point in the session): EfficientNetV2-S (task 3), progressive
resizing to 320px (task 4), the optional Part 4 fusion experiment (task 10), and
`MODEL_CARD.md` / `PipelineStage` integration (tasks 11-12).

---

**Continued, 2026-09-14: tasks 3, 4, 11 and 12 done, closing out everything except the
optional fusion experiment.**

**Task 3 (EfficientNetV2-S) done.** `train_breed_finetune.py` was generalised to accept
`--arch` and `--input-size` instead of hard-coding ConvNeXt-Tiny - head-parameter
identification now works generically (compare shapes against a freshly-initialised model
rather than assume a fixed layer name), since ConvNeXt names its head `head.fc.*` and
EfficientNet names it `classifier.*`. `tf_efficientnetv2_s.in21k_ft_in1k`, same schedule
and budget as the chosen candidate, scored **78.6% val top-1** - 8.2pp worse,
harness-verified. Not adopted.

**Task 4 (320px progressive resize) done.** A 1-epoch timing trial (289s/epoch, 4,552 MB
peak VRAM - tighter than 224px's 2,430 MB but inside budget) before committing to a full
5-epoch continuation from the already-converged 224px checkpoint. Plateaued at **86.3% val
top-1** - 0.5pp *below* the 224px number, within the ~0.6pp standard error a 3,059-image
val set carries here. **Not adopted: no measurable gain for a real VRAM/latency cost** -
an honest negative result, harness-verified.

**Final model: unchanged** - the 2026-09-12 ConvNeXt-Tiny checkpoint
(`convnext_tiny_finetuned.pt`) beat both new candidates and needed no retraining.

**Test set touched exactly once**, only now that candidate selection was fully settled on
val: **86.8% top-1, 96.2% top-3, 97.2% top-5, macro-F1 0.8645, ECE 0.0286, OOD AUROC
0.9818** (n=3005). Tracks val closely (86.8%/0.8638 there) - no sign of indirect tuning to
val's own quirks.

**Task 12 (`PipelineStage` integration) done - breed identification is now visible
end-to-end.** New `app/cv/breed_classifier.py` (`BreedClassifier`, mirrors
`app/cv/pose.py`'s load/predict shape) and `app/pipeline/stages/breed.py` (`BreedStage`),
registered in `analysis_service.build_pipeline()` right after `AppearanceStage`. Reads
`dog_crop_clean` - the exact background-suppressed, margin-cropped image
`preprocess_breed_dataset.py` trained on, never a raw uncropped photo (the same
train/inference skew that script exists to prevent). New `app/cv/energy.py` holds the
energy-score formula so the live classifier and the training-time harness/threshold-tuning
scripts can never silently diverge on how OOD scoring works - previously duplicated in
`evaluate_breed_classifier.py`, now shared. Frontend: new `BreedResult.tsx`, wired into the
results screen ahead of `FeaturePanel` per UI_SPEC.md §5.5 item 2 - "Closest match" wording,
ranked alternatives with small bars, the `insufficient_evidence` first-class "unable to
identify" state with a "Try another photo" action, and the mixed-breed caveat.

**Measured on the full real pipeline (quality → detection → segmentation →
subject-quality → pose → appearance → breed → depth), real models, RTX 3060 Laptop GPU:
~0.80s median steady-state latency** (the breed classifier itself ~15-20ms of that),
**~950 MB resident VRAM, ~73 MB after `model_manager.release_all()`** - clean release, well
under the 512 MB leak-warning threshold. Both comfortably inside the roadmap's own targets.

**Task 11 (`MODEL_CARD.md`) done.** New `backend/scripts/generate_model_card.py` writes it
from the checkpoint's own metadata and the harness eval reports already on disk - generated,
not hand-typed, the same convention `DATASET_CARD.md` uses. States the mixed-breed
limitation (roadmap §5.1) plainly and does not hide the two data-dependent open gaps below.

**Task 10 (optional fusion experiment): done.** New `extract_part4_features.py` re-runs
Detector → Segmenter → Pose → Appearance on the *original* images (Part 5's own
preprocessing didn't keep the mask, only the crop) to cache Part 4's fixed-length feature
vector per image; `train_breed_fusion.py` concatenates it before the head, continuing from
the chosen checkpoint's backbone so the comparison isolates the vector's own effect rather
than re-measuring how well the backbone fine-tunes. Full extraction: 14,049 train + 3,059
val vectors, 2.65 hours on an idle GPU. Confirmed at full scale what a 50-image smoke test
suggested: morphometric ratios measured on only ~2-6% of rows, ear/tail a little higher
(~6%) - Part 4's known view/posture gating (§3.2) bites here exactly as it does on real
photos, so the fused vector carries mostly colour/coat/pattern signal, not proportions.

**A real bug was found and fixed before trusting the first result.** The initial run
scored a catastrophic 8.0% val top-1 - not a negative finding but a broken backbone load:
the line copying the base checkpoint's weights into the fusion model unconditionally
stripped a `"backbone."` prefix that the base checkpoint's keys (a plain `timm` model)
never actually had, mangling almost every parameter name into garbage and silently
training from a near-random backbone. Fixed by keeping only state-dict keys whose shape
matches the target submodule's own parameters - the same generic technique
`train_breed_finetune.py` already uses for head detection - with a new assertion that
backbone loading leaves zero missing/unexpected keys, so this class of bug can't recur
silently. A 1-epoch sanity check (85.3%, a sane number) confirmed the fix before the full
8-epoch run.

**Real result: fusion 86.66% val top-1 vs. the non-fusion checkpoint's 86.79% on the
identical rows (-0.13pp) - fusion did not help**, noise for a 3,059-row val set and
exactly what the roadmap predicted ("may well not help, since the CNN already sees the
same pixels"). `MODEL_CARD.md` regenerated with the real number.
`docs/part6_fusion_experiment.json` has the full comparison. **Deliberately never wired
into the live `BreedStage`** - a second model input would mean running Part 4's pose/
appearance stages on every request, and this result gives no reason to pay that cost.

**Two completion criteria confirmed open with the project owner (2026-09-14), not an
oversight:**

- **The OOD/rejection set is still 14 images** - `docs/part6_final_test_report.json` and
  `docs/part6_final_val_report.json` both put OOD AUROC numerically above the 0.85 target
  (0.982 test / 0.986 val), but a 14-image set doesn't yet support the number meaning what
  the completion criterion intends. Expand `fixtures/real/labels.json` (wolves, foxes,
  plush-toy dogs, dog statues, more cats) when there's real data to add.
- **The ~200-photo real-world hand-collected set still doesn't exist.** The project owner
  is gathering these separately; nothing in Part 6, 7, or 8 blocks on it, but it remains the
  honest headline number this project's own testing philosophy asks for before quoting
  Stanford Dogs accuracy as if it were real-world accuracy.

**671+ tests passing** (up from 664; see §7's session-log entry for the exact count),
`ruff`/`mypy`/schema-check/frontend `tsc`/`vite build` all clean at this point in the
session. See `PROJECT_ROADMAP.md` Part 6's 2026-09-14 progress entry for the same detail
in roadmap form.

### 3.9 Track C — IVP Concept Showcase (complete)

**A third track, independent of Track A/Track B and the eleven Parts.** Planned in full
with the project owner on 2026-09-14, and built the same day on their explicit go-ahead
("can you start with Track C and make it fully according to plan no skipping nothing...").
Full spec lives in `PROJECT_ROADMAP.md`'s "TRACK C" section (placed after Part 11); this
entry records what was actually built against that spec.

**What exists, all under `ivp_showcase/`:**

- Twelve numbered scripts, `01_quality_check.py` through `12_breed_classification.py`,
  each one pipeline stage, each independently runnable and reading only the previous
  scripts' saved `outputs/` (not recomputing the whole pipeline each time — this also means
  only one model is ever resident on the GPU at once, same spirit as the real app's phase
  exclusivity).
- Three small shared modules — `_common.py` (IO/drawing helpers only), `_quality.py`
  (stages 1 and 4 are genuinely the same metrics module in the real pipeline too, so this
  showcase doesn't duplicate it), `_pose_constants.py` (the AP-10K keypoint layout, shared
  by stages 5/6/7/10). None of the three contain pipeline *logic* — that stays inline in
  each numbered script, per the plan's "no import from backend/, rewritten standalone"
  rule, which none of these three violate (they don't import from `backend/` either).
- `weights/` — local copies of RT-DETR r50vd, SAM 2.1 tiny, ViTPose+ base, and the Part 6
  ConvNeXt-Tiny checkpoint (exactly the four the plan named), **plus a fifth: Depth
  Anything V2 Small**, added so the bonus depth script actually runs real inference rather
  than just describing why it's off — a documented small addition to the plan's letter, not
  its spirit (see script 11's docstring for the full explanation it prints). Also
  `breed_taxonomy.json` (breed id → display name, copied from `fixtures/part5/taxonomy.json`)
  so stage 12 can print real breed names. None of this is committed to git — same
  never-commit-weights rule as the rest of the project, enforced by a new `.gitignore` entry
  (`ivp_showcase/weights/*`) exactly mirroring the existing `fixtures/real/*` pattern.
- `sample_images/sample_dog.jpg` — `fixtures/real/coco/images/000000017029.jpg`, a dog
  jumping for a frisbee. Chosen deliberately, not for a clean result: it's a photo the
  view/posture gate correctly refuses for most of stages 7 and 10's measurements, which is
  the same "unmeasured is `None`, never a guess" behaviour §3.2 above documents failing on
  31/31 real photos — a showcase that only ever demonstrated a cherry-picked success case
  would be misrepresenting what was actually built. See `ivp_showcase/README.md`'s "About
  the sample photo" section.
- `README.md` (run order, folder layout, per-script needs/produces table, weights
  provenance) and `research.md` (7 research-idea entries, each grounded in a concept this
  project actually implements: CIELAB clustering, energy OOD vs. max-softmax, temperature
  scaling, the view/posture failure mode, transfer-learning ablation, mask-quality vs. the
  model's own IoU estimate, and the mixed-breed/open-set problem).

**Verification, not just code review:** every one of the 12 scripts was run for real
against the real weights on the sample photo, from a clean `outputs/` directory, in order,
with zero failures — not just written and assumed correct. The run surfaced genuinely
interesting, honest behaviour rather than a uniformly "everything succeeded" demo: stage 6
classifies the jumping dog's view as FRONTAL (posture UNKNOWN), which correctly gates off
3 of stage 7's 4 ratios and both of stage 10's contour ratios; stage 8's k-means splits the
dog's black coat into 4 shade clusters that merge back down to one "black" region at 94.2%
coverage (the exact failure mode CLAUDE.md's own colour-vocabulary note describes); stage 3
correctly flags the mask as `occluded` (solidity 0.60 < the 0.72 threshold) precisely
because the dog is mid-jump with a leg thrown out; and stage 12 returns `PROVISIONAL` (not
`CONFIDENT`) because that same low mask quality (0.40 < 0.5) trips the decision rule's
quality gate even though the top prediction's margin over the runner-up was comfortable.
`ruff check` is clean across the folder.

**Two small, documented deviations from the plan's letter**, both disclosed rather than
silently made:

1. The fifth weights folder (`depth_anything/`) noted above — the plan's folder tree only
   listed four, but the per-script breakdown already called stage 11 a real script, not
   documentation-only, so running real inference there seemed truer to the plan's own
   "prove it was built" purpose than a text-only stub.
2. Stage 8's 14 CIELAB colour-vocabulary reference points and stage 12's dozen-breed
   FCI-group mapping are this showcase's own reasonable illustrative values, not
   re-extracted from the real project's private tables (which weren't needed to
   demonstrate the *mechanism* faithfully) — both scripts say so directly in their own
   docstrings and console output, and stage 12 additionally notes that the real
   mixed-breed heuristic is a no-op in production today because Part 7 (the real
   breed→group database) was never built.

**Follow-up, 2026-09-16: every dog in a photo now gets identified, not just the ranked
subject.** Requested directly after seeing Track C's output on a multi-dog test photo:
`02_detection.py` now saves the full deduped/ranked dog list (not just the top-ranked
subject); `03_segmentation.py` segments every dog in a second pass, producing a
background-suppressed crop for each; `12_breed_classification.py` classifies every dog and
draws a name-and-confidence label above each box in `12_annotated.jpg`, instead of only the
subject. Stages 4-11 are untouched and still deep-dive on the single ranked subject only,
matching the real app's own "every dog boxed, inspect one at a time" UI-switcher pattern.
Non-subject dogs fall back to stage 1's frame-level `degraded` flag for their quality gate
rather than a per-dog version of stage 4's recheck (which was designed for one subject crop
at a time) - each such result says so explicitly. Verified on a single-dog photo (unchanged
result) and two different multi-dog photos the project owner provided (three dogs, then
five) - all dogs correctly boxed and labelled each time, including one live case where the
actual Border Collie in a five-dog photo was correctly identified at 94.4% confidence while
three genuinely mixed-looking dogs were honestly flagged "unable to identify" rather than
forced to a guess. Full 12-stage regression and `ruff check` both clean. **Committed** in a
second commit alongside the first - see `git log` for both; this entry does not need to be
re-read to know Track C is done, only to know what was decided along the way.

## 4. DECISIONS ALREADY MADE

These were settled during planning. **Do not re-litigate them without a reason** — but do change
them (and update this file) if reality contradicts them.

### 4.1 Confirmed by the project owner

| Question | Answer |
|---|---|
| Deployment target | **Local now, public later.** Runs on the owner's machine; architected so public hosting is a hosting/legal problem rather than a rewrite. |
| Breed classifier approach | **Fine-tune a pretrained backbone.** No requirement to train from scratch. |
| Veterinary clinic lookup | **OpenStreetMap / Overpass / Nominatim.** Free, keyless, no billing dependency. |
| Image & conversation data | **Ephemeral.** Deleted at session end. No history, no retraining corpus. |
| Interface look | **Light mode primary**, dark mode supported. Simple and clean. Flow: upload → preview → confirm → result. See `UI_SPEC.md`. |

### 4.2 Chosen as defaults (changeable on request)

- **120 breeds** (Stanford Dogs). Expansion to ~130 via Tsinghua Dogs is optional, not committed.
- **Python 3.12** virtual environment. *(Changed in Part 1 from the planned 3.11: the 3.11 on
  this machine is the sandboxed Microsoft Store build, which breaks virtualenvs and native
  package installs. 3.12 is a normal installation with full PyTorch support.)*
- **Frontend:** Vite + React + TypeScript. **Plain CSS with custom-property tokens, not
  Tailwind** (see §8, Part 1 deviation 2). No component library in v1.
- **Backend:** FastAPI + Pydantic v2, CV pipeline running in-process behind an async job queue.
- **Database:** SQLite via SQLAlchemy 2.0 + Alembic, written for a clean Postgres migration.
- **LLM:** `qwen2.5:7b-instruct-q4_K_M` via Ollama, subject to a bake-off in Part 8.
- **Detector:** RT-DETR (Apache-2.0), *not* Ultralytics YOLO — see §4.4.
- **Segmentation:** SAM 2.1 tiny/small (Apache-2.0).
- **Classifier:** ConvNeXt-Tiny or EfficientNetV2-S fine-tuned; DINOv2 ViT-S/14 linear probe as the baseline every experiment must beat.
- **English only.** No internationalization designed in.
- **No authentication, no user accounts.** Anonymous sessions with opaque IDs.

### 4.3 Provisional — decisions deferred to a measurement

- **Depth estimation is GATED.** Roadmap §5.4 explains why it probably does not help breed identification. Part 4 runs an explicit go/no-go experiment; it ships into the classifier only on a ≥1.0pp top-1 gain. A documented negative result is an acceptable outcome. **Record the result in the roadmap when it is known.**
- **Pose model** is decided by a bake-off in Part 4: SuperAnimal-Quadruped (DeepLabCut) vs ViTPose+AP-10K (MMPose).
- **LLM vs rule-engine verification.** A deterministic rule engine is built as the fallback in Part 8. If it matches the LLM on the eval harness, prefer it.

### 4.4 Constraints that must not be forgotten

- **6 GB VRAM is the dominant constraint.** A 7B Q4 LLM (~5.2–5.6 GB) and the CV stack (~2.5–3.5 GB) cannot coexist in VRAM. The design uses a phase-exclusive GPU lease: CV runs, releases, *then* Ollama is invoked. Four fallbacks are documented in roadmap §3.1.
- **Measured in Part 1: only 5,602 MB is usable** of the 6,144 MB on the card. A 7B Q4 model at the high estimate (5,600 MB) is right at that line. Expect fallback F1 (a 3B model) or F2 (LLM on CPU) to be needed in Part 8. Verify with a real `ollama run` before committing to the 7B.
- **This GPU oversubscribes silently.** Windows WDDM lets CUDA spill past dedicated VRAM into shared system memory over PCIe. An oversized model does **not** raise `OutOfMemoryError` — it loads, runs, and is dramatically slower. During the Part 1 benchmark torch claimed to hold 12,928 MB on a 6,144 MB card. **Never size a model by "it didn't crash"** — check `nvidia-smi` device usage, surfaced on `/health`. Treat sudden latency regressions as a suspected spill first.
- **`huggingface_hub` revalidates cached weights against the Hub on every load**, over that
  same intercepted TLS connection, and intermittently stalls the whole test suite for
  minutes with no output. `HF_HUB_OFFLINE=1` makes the suite deterministic once weights are
  cached: **382 tests in 52 s**, versus a multi-minute hang. Found in Part 4.
- **Norton Antivirus intercepts TLS on this machine.** pip, npm and `huggingface_hub` ship their own certificate lists that lack Norton's root and fail with `CERTIFICATE_VERIFY_FAILED`. `scripts/setup_certs.ps1` exports the Windows trust store to `certs/ca-bundle.pem`; `dev.ps1` and `check.ps1` set the environment variables. **This will bite again in Parts 3, 5 and 6 when models and datasets download** — set `SSL_CERT_FILE` and `NODE_EXTRA_CA_CERTS` in any new shell.
- **Ultralytics YOLO is AGPL-3.0.** Hosting it publicly would oblige releasing this application's full source or buying an enterprise licence. The Apache-licensed path (RT-DETR + SAM 2.1 + Depth Anything V2 **Small**, not Large) is the default for exactly this reason.
- **Stanford Dogs is research/non-commercial only.** Fine for a personal or academic project; a commercial deployment needs different data.
- **Never copy AKC/FCI breed standard text** into the breed database. Store structured factual attributes authored in your own words — facts are not copyrightable, prose is.
- **Triage urgency is decided by deterministic code, not the LLM.** A hard-coded red-flag rule engine sets a floor the LLM may escalate above but never below. Roadmap §5.5.
- **Most real dogs are mixed breed; every public dataset is purebred-only.** The system is designed to say "unsure" rather than confidently pick the nearest purebred. Roadmap §5.1.

### 4.5 Three test suites that may never be deleted or skipped

1. **`test_llm_never_receives_image`** — enforces the core architectural principle.
2. **The red-flag triage safety suite** — 100% detection required; a single miss blocks Part 9.
3. **The vocabulary reconciliation test** — keeps Part 4's feature extractor and Part 7's breed database speaking the same language.

Each protects an invariant the system's correctness or safety depends on, and each is the kind of
thing that gets quietly disabled during a rushed refactor.

---

## 5. HARDWARE (measured, not assumed)

| Component | Specification |
|---|---|
| CPU | Intel Core i7-11800H, 8 cores / 16 threads |
| GPU | NVIDIA GeForce RTX 3060 **Laptop** — **6144 MiB VRAM**, driver 610.62 |
| RAM | 15.7 GB |
| Storage | `E:` 147 GB free (project drive), `C:` 158 GB free |
| OS | Windows 11 Home Single Language, 10.0.26200 |
| **Usable VRAM (measured)** | **5,602 MB** before spilling into system RAM |
| Installed | Python 3.13 / 3.12 / 3.11(Store), Node 24.14, Git 2.54 |
| Project env | Python 3.12 venv at `backend/.venv`, **PyTorch 2.13.0+cu126** |
| **Not installed** | **Docker** (needed in Part 11), conda |
| **Correction, 2026-09-09** | Ollama **is** installed (`0.33.3`) — the line above was stale. Not running as a background service by default; `ollama list`/`ollama serve` starts it. Only `qwen2.5:0.5b` and `nomic-embed-text` are pulled — not the target `qwen2.5:7b-instruct-q4_K_M` (§4.2). GPU idle at 461 MB / 6144 MB when checked. |

Full measured detail in `HARDWARE_BASELINE.md`. Regenerate it after any driver or PyTorch
upgrade:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\vram_benchmark.py
```

---

## 6. THE STANDARD WORKFLOW FOR EVERY PART

This is the process used for Part 1. **Follow it for every part.** It exists because the
project's own philosophy requires each part to be independently verifiable, and because a
half-finished part with no record of where it stopped is the worst possible state to inherit.

### Phase 1 — Orient (before writing anything)

1. Read this file, then the part's section in `PROJECT_ROADMAP.md`, then `UI_SPEC.md` if the
   work touches the interface.
2. **Confirm the previous part's completion criteria are all ticked.** If they are not, finish
   those first — parts are ordered by dependency for a reason.
3. **Check the environment before planning around it.** Verify what is actually installed and
   what versions, rather than assuming. Part 1 found Python 3.11 present but unusable (Store
   build) this way, before it could waste an hour.

### Phase 2 — Plan and ask

4. **State the plan up front**, as a table of concrete deliverables, before building. The user
   should be able to object before the work happens rather than after.
5. **Ask questions when a decision would materially change the work** — a different answer
   producing meaningfully different code. Do not ask about choices with an obvious default;
   pick one, state it, and record it in §4.2. Do not ask for the sake of asking.
6. **Name anything the user must do themselves**, up front. Never install system software,
   change security settings, or touch anything outside the project folder without asking.

### Phase 3 — Build

7. Work in dependency order. Start long downloads in the background and write code while they
   run.
8. **Diagnose failures properly; never paper over them.** When pip failed on certificates in
   Part 1, the fix was to identify Norton's TLS interception and add the real root — not
   `--trusted-host`. A workaround that disables a safety mechanism is not a fix, and it will
   be inherited by everyone who reads the repo later.
9. **Measure rather than assume**, wherever a number drives a decision. The VRAM benchmark
   replaced an estimate with 5,602 MB and changed the plan for Part 8.
10. Write tests alongside the code, not afterwards. Anything enforcing an invariant gets
    `@pytest.mark.protected` and a comment saying why it must never be deleted.

### Phase 4 — Verify

11. `scripts\check.ps1` must be fully green: tests, protected tests, lint, types, schema
    freshness, frontend typecheck and build.
12. **Actually run the thing.** Green tests are not proof the application works — start the
    stack and exercise the real path in a browser.
13. If something is incomplete or was cut, say so explicitly. Never report a part complete
    when it is not.

### Phase 5 — Record (the part is not finished until this is done)

14. Update this file: part status in §2.1, the next step in §3, a session-log row in §7, and
    any deviation in §8.
15. **Tick the completion criteria in `PROJECT_ROADMAP.md`**, with a short note of the evidence.
16. Record **findings that affect later parts** in the roadmap, under that part. Surprises —
    including negative results, like a technique that did not help — are deliverables. The
    depth gate in Part 4 is explicitly allowed to conclude "cut it".
17. If reality contradicted the plan, **edit the roadmap.** A roadmap that silently diverges
    from the code is worse than none.
18. Commit, with a message that explains the reasoning and lists deviations.
19. Report back with **explicit steps the user can run to verify the part themselves.**

### The test this all serves

**Someone opening this folder cold, with no chat history, must be able to tell exactly where
the project stands and what to do next.** If that is not true, the part is not finished.

---

## 7. SESSION LOG

| Date | What happened |
|---|---|
| 2026-09-16 | **Part 10's vet-clinic finder was actually broken on every request - found and fixed.** Reported directly by the project owner ("why doesn't this work ever") after seeing the "couldn't reach the map service" error in the app. The real server's log named the cause precisely: `CERTIFICATE_VERIFY_FAILED` on every Overpass call. Traced to `app/vet/osm_provider.py`'s `httpx` client not honouring `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` the way `requests` does - contradicting a 2026-09-10 note that assumed the running server was unaffected. Confirmed directly that even passing the Norton-merged CA bundle to `httpx` explicitly still fails, because the real problem is AIA chain-building, not a missing certificate - the same root cause already documented for `huggingface_hub`'s `httpx` switch, now found in a second, unrelated code path. **Fixed with `truststore`** (defers TLS verification to the OS's own APIs), added as a real dependency and wired into the one outbound-HTTPS call site in the backend. Verified three ways: a direct reproduction against the real Overpass/Nominatim endpoints, the full `vet` test suite (58 passed) plus `ruff`/`mypy` clean, and the real running server restarted with the fix returning 200 OK with real clinic data where it previously 503'd every time. See `PROJECT_STATE.md` §3.6's 2026-09-16 update and `PROJECT_ROADMAP.md` Part 10's matching progress entry, plus a new `CLAUDE.md` environment-trap bullet so this isn't rediscovered from scratch next time. |
| 2026-09-16 | **Part 9 illness-coverage expansion: 29 new conditions (95 total), 13 new symptoms (41 total), built and verified but not committed.** Asked for directly ("make even more advancements" in illness identification, questions, and coverage), scoped with the project owner before building since this is the highest-risk part of the project: confirmed all three of more conditions/more symptoms/smarter matching, with a hard boundary - nothing new may introduce a red flag, everything stays informational. Closed a complete gap (no eye condition could ever surface - nothing named an eye symptom at all) plus urinary, GI, musculoskeletal, cardiovascular, and reproductive gaps, same real-source/own-words sourcing discipline as every prior pass. Deliberately did not re-add canine cognitive dysfunction, already rejected 2026-09-10 for good reason - added a test guarding that decision. Left the specificity-weighted matching algorithm untouched (a plausible tweak was considered and rejected as unmeasured); added 6 new golden tests proving the new content is reachable by the existing algorithm instead. Tried raising `MAX_EXPLANATIONS` 3→4, reverted after a **live check against the real `qwen2.5:3b` model and real `nomic-embed-text` embeddings** caught a weak semantic-similarity match in the 4th slot - re-checking at 3 showed the same underlying imprecision was pre-existing, not caused by the change, but reverted anyway since there was no proven benefit. Full regression clean (678 passed) both after content and after the revert; 43-scenario protected safety suite untouched throughout. Also verified live through the actual browser UI at `/triage`, after starting both dev servers and Ollama on request: described an eye symptom in free text, watched it get extracted and correctly surface Conjunctivitis/Dry Eye/Glaucoma as possible explanations, framed as possibilities not a diagnosis. See `PROJECT_STATE.md` §3.7's eighth pass and `PROJECT_ROADMAP.md` Part 9's matching entry for full detail. **Not committed as of this entry.** |
| 2026-09-16 | **Track C follow-up: every dog in a photo now gets identified, not just the ranked subject - built, verified, committed.** Requested after the project owner tested Track C's output against two of their own multi-dog photos (three dogs, then five). `02_detection.py`, `03_segmentation.py`, and `12_breed_classification.py` extended so stage 12 classifies and labels every deduped dog, while stages 4-11 stay untouched and keep deep-diving on the single ranked subject only. Verified on a single-dog photo (unchanged result) and both multi-dog photos, live in the running app after starting both dev servers - all dogs correctly boxed and labelled, including the real Border Collie in the five-dog photo correctly identified at 94.4% while three genuinely mixed-looking dogs were honestly flagged "unable to identify." Full regression and `ruff check` clean. See `PROJECT_STATE.md` §3.9's follow-up entry and `PROJECT_ROADMAP.md`'s matching addendum. |
| 2026-09-14 | **Track C built: all 12 numbered scripts, verified end-to-end, committed.** Same day as the planning entry below, on the project owner's explicit go-ahead ("make it fully according to plan no skipping nothing... make sure its perfect as planned. ask if any doubts before u start"). One clarifying question asked first (git commit policy - answered: commit when done). Investigated the real source (`app/cv/*.py`, `app/pipeline/stages/*.py`) via a research pass to extract exact formulas, thresholds, model IDs and checkpoint structure before writing anything, rather than guessing at the algorithms. Built `_common.py`/`_quality.py`/`_pose_constants.py` (shared IO/drawing/metrics/keypoint-layout helpers - no pipeline *logic* in any of the three) plus the 12 numbered scripts, then ran every one of them for real, in order, from a clean `outputs/` directory, against the real copied weights (RT-DETR r50vd, SAM 2.1 tiny, ViTPose+ base, the Part 6 ConvNeXt-Tiny checkpoint, plus Depth Anything V2 Small for the bonus stage), on a real sample photo (`fixtures/real/coco/images/000000017029.jpg`, chosen deliberately - a jumping dog whose frontal/mid-air pose correctly fails the view/posture gate, so the demo shows real gating behaviour rather than a cherry-picked clean run). Zero script failures on the first fully-clean run; `ruff check` clean across the folder. Two small deviations from the plan's letter, both disclosed: a fifth weights folder for real depth inference (the plan's folder tree listed four, but stage 11's own breakdown already called it a real script); and illustrative (not re-extracted) values for stage 8's 14-colour CIELAB vocabulary and stage 12's FCI-group mapping, both documented in-script. `README.md` and `research.md` (7 research-idea entries) written. `ivp_showcase/weights/*` gitignored, mirroring the existing `fixtures/real/*` pattern - never commit model weights. Full detail in `PROJECT_STATE.md` §3.9 and `PROJECT_ROADMAP.md`'s "TRACK C" section (status updated, "Approval" section now records the verification). |
| 2026-09-14 | **Track C planned: a standalone `ivp_showcase/` folder, agreed in full but not started.** The project owner wants to demonstrate Track A's image-processing pipeline one stage at a time, as individually runnable numbered scripts, to show the system was genuinely built rather than assembled from a pre-made one - and to back a course/research deliverable. Reached the plan through two rounds of clarifying questions rather than assuming: (1) confirmed no script may import from `backend/` - every script is fully self-contained, with logic written directly in it; (2) confirmed all 12 built stages should be shown, including Depth Estimation (built but disabled in the live app); (3) clarified that "separate environment" in the project owner's own words meant *models*, not Python packages - resolved as: the four stages needing a trained neural network (detection, segmentation, pose, breed classification) reuse the exact same pretrained/fine-tuned weights via a **local copy physically inside the folder** (never re-downloaded or re-trained) loaded by fresh, self-written code using `transformers`/`timm` directly, never through this project's own wrapper classes; the other eight stages (already hand-written logic in the real pipeline - quality metrics, view/posture, morphometrics, colour clustering, coat pattern, ear/tail contour, calibration, OOD scoring, the decision rule, the mixed-breed heuristic) get that logic rewritten standalone in the script; (4) confirmed the Python *environment* (packages, not code or weights) can reuse `backend/.venv`. Files are numbered `01_` through `12_` so run order matches filesystem order, ending in an annotated image with the identified breed. `research.md` will be a brainstorm menu of IVP research-idea options, not a finished paper. Gave an estimate of ~4-6 hours of active work when asked. **The project owner said the plan works but twice said explicitly not to start building yet** - asked instead for the full plan to be saved into `PROJECT_STATE.md` (§3.9) and `PROJECT_ROADMAP.md` (new "TRACK C" section, after Part 11) so a future session needs no re-explanation. No `ivp_showcase/` files exist as of this entry. |
| 2026-09-14 | **Part 6 fully complete - task 10 (optional fusion experiment) finished, closing out the part.** Ran `extract_part4_features.py` over the full dataset (14,049 train + 3,059 val feature vectors, 2.65 hours on an idle GPU). **A real bug found and fixed before trusting the result**: the first `train_breed_fusion.py` run scored a catastrophic 8.0% val top-1 - traced to a line that unconditionally stripped a `"backbone."` prefix off every state-dict key when loading the base checkpoint's weights into the fusion model, except the base checkpoint's keys (a plain `timm` model) never had that prefix, so the strip mangled almost every parameter name into garbage and silently trained from a near-random backbone. Fixed by keeping only keys whose shape matches the target submodule's own parameters (the same generic technique `train_breed_finetune.py` already uses for head detection), plus a new assertion that backbone loading leaves zero missing/unexpected keys so this can't recur silently - a first fix attempt still hard-coded `("head.", "classifier.")` as the drop list and over-dropped ConvNeXt's `head.norm.*` (feature normalization, not the classifier), caught immediately by that same assertion. A 1-epoch sanity check (85.3%, sane) confirmed the fix before the full 8-epoch run. **Real result: fusion 86.66% val top-1 vs. the non-fusion checkpoint's 86.79% on identical rows (-0.13pp) - fusion did not help**, noise for a 3,059-row val set and exactly what the roadmap predicted. `MODEL_CARD.md` regenerated with the real number. Also stopped and cleanly resumed this same job across two separate sessions - the extraction script does no incremental checkpointing (only writes at the end of each split's loop), so pausing mid-run for the night meant re-running from scratch the next time, an acceptable cost for a non-blocking, optional experiment. See `PROJECT_ROADMAP.md` Part 6's task 10 entry for full detail. |
| 2026-09-14 | **Part 6 (breed classifier) core-complete - tasks 3, 4, 11, 12 done, closing out everything but the optional fusion experiment.** EfficientNetV2-S (task 3, generalised `train_breed_finetune.py` to any `timm` arch/resolution first) scored 78.6% val top-1 - 8.2pp worse than the incumbent ConvNeXt-Tiny, not adopted. Progressive resizing to 320px (task 4, continued from the converged 224px checkpoint) plateaued at 86.3% - 0.5pp *below* 224px, within a 3,059-image val set's own noise floor, while costing noticeably more VRAM (4,552 MB vs 2,430 MB peak); not adopted either - an honest negative result, same category as the depth gate. The 2026-09-12 ConvNeXt-Tiny checkpoint remains the final model. **Test set touched exactly once**, now that candidate selection was fully settled on val: **86.8% top-1, macro-F1 0.8645, ECE 0.0286, OOD AUROC 0.9818** (n=3005) - tracks val closely, no sign of indirect tuning. Built `app/cv/breed_classifier.py` and `app/pipeline/stages/breed.py` (task 12) - **breed identification is now visible end-to-end in the running app for the first time**, reading the same background-suppressed crop the checkpoint trained on; a new shared `app/cv/energy.py` stops the live classifier and the training-time harness from silently diverging on OOD scoring. Frontend: new `BreedResult.tsx` per UI_SPEC.md §5.5's "closest match" copy rules. Measured on the full real pipeline: **~0.80s median latency, ~950 MB resident VRAM, clean release to ~73 MB** - both inside the roadmap's own targets. `MODEL_CARD.md` (task 11) generated from the measured reports by new `backend/scripts/generate_model_card.py`, same convention as `DATASET_CARD.md`. **Task 10 (optional fusion experiment) left running in the background, deliberately non-blocking** - early measurement confirms Part 4's known view/posture gating means the fused vector carries mostly colour/coat signal, not proportions, on real-feeling photos too; result to be appended to `MODEL_CARD.md` when it lands, never wired into the live pipeline regardless of outcome (see the section's own reasoning). **Two completion criteria confirmed open with the project owner rather than blocking further work**: the 14-image OOD set, and the not-yet-gathered ~200-photo real-world set. **671 tests** (up from 664), `ruff`/`mypy`/schema-check/frontend `tsc`/`vite build` all clean. See `PROJECT_STATE.md` §3.8 (continued) and `PROJECT_ROADMAP.md` Part 6's 2026-09-14 entry. |
| 2026-09-12 | **Part 6 (breed classifier) started - 7 of 12 tasks done in one session.** Baseline first, per the roadmap's own instruction: a frozen DINOv2 ViT-S/14 linear probe (task 1) scored 83.9% val top-1, harness-verified - the number everything else had to beat. Fine-tuned ConvNeXt-Tiny (task 2, two-stage schedule per tasks 5/6) beat it at **86.8% val top-1**, measured with a 1-epoch timing trial first (95s/255s per epoch, 441/2430 MB VRAM) before committing to the ~46-minute full run. Calibrated it (task 6, temperature scaling): **ECE 0.128 → 0.023**, comfortably under the 0.05 target, at `T=0.72` (the model was underconfident, not overconfident - plausibly from label smoothing). Wired real energy-based open-set rejection (task 7, replacing the `n/a` placeholder): **OOD AUROC 0.986**; swept every threshold against the Part 5 OOD set and picked the one that catches all 14 known OOD examples at a 3.7% false-reject cost on real dogs. Built and unit-tested the `decision` rule and mixed-breed heuristic (tasks 8-9) as `app/cv/breed_decision.py` - the first piece of actual Part 6 *app* code, not a training script; the mixed-breed heuristic is generic over an injectable FCI-group mapping since authoring the real 120-breed mapping accurately is Part 7's job, not something to guess here. **Two real bugs found and fixed along the way**: a new SSL/`httpx` environment trap where none of `SSL_CERT_FILE`, a patched `certifi` bundle, or anything else Python-side could get `huggingface_hub`'s downloader past Norton's TLS interception - only downloading via PowerShell (which uses Windows' own trust store) worked, now `backend/scripts/_hf_weights.py`, reused by every Part 6 script, and documented in `CLAUDE.md` since it will recur for EfficientNetV2-S too; and non-determinism in the baseline training loop (no random seed - fixed, confirmed deterministic by running twice). Also corrected a stale fact: the OOD set is actually 14 images, not the "8" this file previously claimed. **Not yet started**: EfficientNetV2-S comparison (task 3), 320px progressive resizing (task 4), the optional Part 4 fusion experiment (task 10), `MODEL_CARD.md` (task 11), and `PipelineStage` integration (task 12) - the last of these is what actually makes breed ID appear in the running app; nothing from this session is wired in yet. **664 tests** (up from 652), `ruff`/`mypy` clean. See `PROJECT_STATE.md` §3.8 and `PROJECT_ROADMAP.md` Part 6's progress entries. |
| 2026-09-10 | **Part 9: infectious/zoonotic disease coverage, starting with rabies** (seventh pass). The project owner noticed rabies never surfaced from the knowledge base - traced to an ontology gap, not a knowledge-base gap: nothing named a bite exposure, a behavior change, or hypersalivation, so no query could ever match a condition built around them. Added four new symptoms to `app/triage/ontology.py` (`unusual_behavior_or_aggression`, `hypersalivation_or_difficulty_swallowing`, `bloody_stool_or_vomit`, `possible_bite_or_scratch_from_unknown_animal`), with severity weights chosen so blood in vomit/stool and a bite from an unknown-vaccination animal both floor urgency at `URGENT_24H` alone - a third documented judgement call: the bite symptom is high-severity but deliberately not a new red-flag category, so the protected red-flag engine and its 43-scenario harness needed zero changes. Added five conditions to `app/triage/conditions.py`: rabies, canine parvovirus, canine distemper, leptospirosis, and acute hemorrhagic diarrhea syndrome (parvo's main mimic). Verified live with the exact reported scenario (a stray-dog bite plus new aggression and drooling): urgency correctly floored at "Urgent - within 24 hours" and the top explanation was "Rabies exposure." Also fixed a pre-existing frontend bug found along the way - `ConversationStep` had no `key` prop, so a free-text note typed for one question silently carried over and got resubmitted on every question after it. **652 tests**, `ruff`/`mypy`/frontend `tsc`/`vite build`/`oxlint` all clean. See `PROJECT_STATE.md` §3.7 and `PROJECT_ROADMAP.md` Part 9's seventh-pass entry. |
| 2026-09-10 | **Part 9 revisited again: free text prioritized, match ranking weighted by specificity, a real open-ended turn added** (sixth pass). Three usability complaints from the project owner actually using the built feature, each traced to a real cause: (1) free text barely mattered because semantic retrieval only ran when checkbox-derived exact matches hadn't already filled every explanation slot, which was almost always - fixed by trying semantic matches first and letting exact matches only backfill. (2) The same few generic conditions dominated because `matching_conditions` ranked by raw overlap count and a handful of GI/general conditions are tagged with the most common symptoms - fixed by weighting each shared symptom by `1 / (conditions referencing it)`, so a rare, distinctive symptom now outweighs a common one. (3) The conversation felt like a checklist because the LLM-adaptive layer only ever reordered the same ten fixed yes/no questions - rather than expand the protected ontology the 43-scenario safety harness depends on, added a one-time open-ended turn right after the emergency screen that runs the owner's own description through the existing free-text extraction before any fixed question is asked, so the fixed questions that follow only cover what wasn't already said. New `Question.kind = "open_text"`, `POST /triage/sessions/{id}/describe`, and a matching `DescribeStep` on the frontend. Nothing about the emergency screen, red-flag engine, or `TriageSession.pending_question`'s fixed-order contract changed. Verified live against the real `qwen2.5:3b` model and `nomic-embed-text`: a free-text description correctly pre-filled three symptoms in one pass, the conversation moved straight to genuinely unasked questions, and the final explanations were distinct and specific to what was described. **646 tests**, `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See `PROJECT_STATE.md` §3.7 and `PROJECT_ROADMAP.md` Part 9's sixth-pass entry. |
| 2026-09-10 | **Part 9 knowledge base expanded to 62 conditions; real semantic retrieval added** (fifth pass, same day as the fourth). Two separate asks handled separately: broader coverage, and a genuine deep-learning component in retrieval. Researched and added 16 more conditions (pyometra, Addison's disease, hypothyroidism, cruciate ligament injury, IVDD, ear infection, mange, ringworm, onion/garlic toxicity, eclampsia, Lyme disease, heartworm, laryngeal paralysis, lymphoma, NSAID toxicity, marijuana toxicity) - 62 total - same real-source/own-words discipline as before; deliberately did **not** add canine cognitive dysfunction, since forcing it onto the only plausible ontology symptom (defined around *sudden* onset) would have been misleading rather than useful. New `app/triage/embeddings.py` uses `nomic-embed-text` (a real embedding neural network, confirmed already pulled locally) for semantic similarity search over the knowledge base, via a new `OllamaClient.embed()` method routed through the same image-isolation guard as every other call; condition embeddings are cached once per process. Wired additively into `app.triage.assessment` - semantic matches only ever fill remaining slots after exact-ID matches, never replace them, and any failure (service down, or a client without `.embed`) degrades silently to exact-match-only. Verified live: matching a condition's own text ranks it first; realistic free text produced correct matches in 3 of 4 tried (ear infection, lymphoma, kidney/diabetes/Cushing's), with one harder case (postpartum shaking) less precise - an honest, expected property of embedding similarity, not a defect, and safety-neutral since this path is purely additive. **638 tests**, `ruff`/`mypy` clean. See `PROJECT_STATE.md` §3.7 and `PROJECT_ROADMAP.md` Part 9's fifth-pass entry. |
| 2026-09-10 | **Part 9 revisited: explanations grounded in a real veterinary knowledge base** (fourth pass). Prompted by a live example - a seizure scenario's "possible explanations" came back as generic guesses ("Hormonal Fluctuation," "Heat Stroke") because the LLM was reasoning from unaided recall. Considered and rejected fine-tuning (no training data exists for this, and a more-confident model isn't a more-correct one). Built `app/triage/conditions.py` instead: 46 canine conditions, covering all 24 ontology symptoms, written in this project's own words from real veterinary sources (VCA, Merck/MSD Veterinary Manual, Cornell, ACVS, AKC, PetMD) - facts, never copied prose. `app/triage/assessment.py` now grounds the LLM's explanations in matched conditions instead of letting it invent them, and - the structurally important part - **falls back to the knowledge base's own text with no LLM call at all** when Ollama is unavailable or misbehaves, where it previously fell back to nothing. Verified live both ways: the same seizure scenario now returns idiopathic epilepsy / toxin exposure / structural brain disease from the real model, and identically from the deterministic fallback with Ollama simulated down. Urgency and red-flag detection are completely untouched. **627 tests**, `ruff`/`mypy` clean. See `PROJECT_STATE.md` §3.7 and `PROJECT_ROADMAP.md` Part 9's fourth-pass entry. |
| 2026-09-10 | **Part 10 (vet location services) completed** - all 10 tasks. `app/vet/`: `OSMLocationProvider` (Nominatim geocoding, Overpass POI search with a progressive 5/15/50 km radius ladder and retry/backoff on 429/502/503/504), a hand-written safe-subset `opening_hours` parser (returns unknown rather than a guess on anything it can't confidently parse), a minimum-interval rate limiter, a real Alembic-migrated SQLite cache (`5fdd28feb7ee`, not `create_all()`), emergency-first/distance/completeness ranking, and haversine + coordinate-rounding privacy helpers. `app/api/vet.py` exposes `POST /vet/geocode` and `POST /vet/clinics` - both POST so coordinates never sit in a URL. Frontend: consent-gated geolocation (only ever requested from a real click) with a manual-address fallback, a clinic list, and a `VetFinder` section added directly to the triage result screen so the task-10 "emergency shortcut" is satisfied by construction rather than a separate page. **Two real bugs found by running this against the live services**: Overpass's public instance 406s a request with no `Accept` header (httpx sends none by default - fixed and regression-tested), and the shared public instance started rate-limiting under this session's own repeated live testing partway through (self-inflicted, not a code defect - the existing retry/backoff and graceful 503 handled it correctly, observed live). **Closes the Mumbai OSM-coverage question flagged open since §3.4**: real clinics were found around South Mumbai, live. One disclosed gap: the "use my location" button's real geolocation permission flow could not be observed by this session's browser automation, only its shared downstream logic via the manual-address path, which was exercised live end to end. **614 tests**, `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See `PROJECT_STATE.md` §3.6 and `PROJECT_ROADMAP.md` Part 10. |
| 2026-09-09 | **Part 9's free-text handling built** (third pass, same day): a new `app/triage/text_extraction.py` maps an owner's own words onto the real symptom ontology, validated the same way task 4's selector validates its choice, merged in monotonically via new `TriageSession.add_extracted_answers` so a red flag named only in free text now reaches `EMERGENCY_NOW` exactly like a ticked box - without opening any new path around the deterministic engine. Wired into a new note field on the emergency screen and into every per-question free-text answer; `question_selector` and `assessment` prompts both now see accumulated notes as context. **Measured, not assumed, that `qwen2.5:0.5b` was unreliable at this specific task** - two clear symptoms missed, and 8+ hallucinated positives (including red flags) on a sentence describing no symptoms at all - and switched to **`qwen2.5:3b-instruct-q4_K_M`** (~1.9 GB) after confirming with the project owner per their own "install a better model only if needed" condition; the same test sentences came back correct on 3B. Verified live: a note alone with zero boxes ticked produced a correct `EMERGENCY_NOW` result with plausible explanations, and a per-question note about an unrelated symptom caused the next question to skip it rather than re-ask. **554 tests**, `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See `PROJECT_STATE.md` §3.5 and `PROJECT_ROADMAP.md` Part 9. |
| 2026-09-09 | **Part 9 completed** (second pass, same day as the deterministic core below): LLM-driven question selection (`app/triage/question_selector.py`) and explanation generation (`app/triage/assessment.py`), both on `qwen2.5:0.5b` via a new `settings.triage_llm_model` (a project-owner decision, not assumed - the 7B target was never pulled and is a tight VRAM fit); an in-memory conversation service and REST API (`app/services/triage_service.py`, `app/api/triage.py`) using FastAPI dependency injection specifically so tests can stub the LLM; and a standalone frontend at `/triage` (`TriagePage.tsx`, `useTriage.ts`, `UrgencyBadge.tsx`) reachable from a new header nav link, implementing `UI_SPEC.md` §5.7's chat layout and §3.3's exact urgency copy. `app/triage/mock_verification.py` moved from `tests/fixtures/` to `app/triage/` since the demo API needs it at runtime. **Verified end-to-end in a real browser against the real running model**: the emergency path (immediate "Emergency — go now" banner on a ticked red flag) and the full benign path through seven adaptive LLM-selected questions to a result with LLM-generated, breed-context-aware "Possible: …" explanations - zero fallback-path log lines across the run, meaning the small model produced valid, in-schema, in-range output every time it was asked. Every automated test still injects a stub client (`tests/test_triage_ollama_live.py`, marked `@pytest.mark.ollama`, is the one exception and passed against the live server). **533 tests**, `ruff`/`mypy`/frontend `tsc`/`vite build` all clean. See `PROJECT_STATE.md` §3.5 (this file) and `PROJECT_ROADMAP.md` Part 9 for full detail. |
| 2026-09-09 | **Part 9's deterministic safety core built** (symptom ontology, red-flag rule engine, urgency floor with `escalate_only`, output filter, breed-context gate, conversation state machine, and a 43-scenario protected safety harness) - a deliberate two-pass scope decision, confirmed with the project owner up front, deferring tasks 4/7 (LLM-driven question selection and assessment generation) and task 11 (frontend) to a follow-up pass. Resolved Part 9's dependency on Part 8's `VerificationResult`, which doesn't exist yet (Part 8 is sequenced last in Track B), by extending the mock-Evidence-Packet precedent: `app/schemas/verification.py` hand-authors Part 8's documented output shape and `tests/fixtures/mock_verification.py` supplies three mock instances. Two rule-engine judgement calls made without a veterinarian's review, flagged for that review before public exposure: bloat/GDV fires only on distension *and* unproductive retching together (either alone still raises the floor via severity weighting, just not to `EMERGENCY_NOW`), and protracted vomiting is a red flag only in puppies. **Also found while orienting: PROJECT_STATE.md's hardware table was stale** - Ollama is actually installed (`0.33.3`) on this machine, just not running as a background service, and holds only `qwen2.5:0.5b` - the target `qwen2.5:7b-instruct-q4_K_M` has never been pulled. **501 tests passing** (up from 387), `ruff`/`mypy` clean. See `PROJECT_STATE.md` §3.5 and `PROJECT_ROADMAP.md` Part 9. |
| 2026-09-09 | **Track A / Track B split adopted for the remaining work.** Parts 1-7 named Track A (identification, ends at an Evidence Packet); Parts 8-10 named Track B (LLM verification, symptom conversation, urgency, vet lookup — consumes an Evidence Packet only); Part 11 remains the join. Track B starts now, in parallel with Track A's remaining work (Part 6, Part 7), against hand-authored mock Evidence Packets rather than waiting on the real classifier — mirrors the Part 4 deferral precedent. Confirmed alongside it: Part 9's conversation is **hybrid** (fixed safety-critical questions every time, then LLM-adaptive follow-ups); Part 10's location input is **GPS first, manual entry fallback** (already the roadmap default); target region for clinic lookup is **Mumbai**, chosen deliberately — OSM coverage there is not yet spot-checked. See `PROJECT_STATE.md` §3.4 and the dependency-graph section of `PROJECT_ROADMAP.md`. Build order within Track B also settled: **Part 9 first, Part 10 alongside/after it, Part 8 last** — Part 8 isn't blocked, just lower-value before Track A has a real classifier to verify. No Track B code written yet. |
| 2026-09-08/09 | **Part 5: breed dataset and evaluation harness built.** Stanford Dogs downloaded (120 breeds, 20,580 raw images), canonical breed taxonomy built from the WordNet folder names, deduplicated, frozen 70/15/15 stratified splits committed to `fixtures/part5/`, `DATASET_CARD.md` generated (not hand-typed) from the measured numbers. All preprocessed through the real Part 3 detector -> segmenter -> `crops.background_suppressed()` path at the same crop margin the live pipeline uses — 20,113 of 20,360 images kept (98.8%), skips are "no dog detected"/"unusable mask" at a sane rate. Visually spot-checked across breeds, splits, head-shot and full-body crops: clean. **Two real bugs found by actually running this, both fixed same session:** (1) the near-duplicate dedup pass was scoped per-breed for cost reasons and missed *cross-breed* label noise — the identical photograph filed under both `Japanese_spaniel` and `Blenheim_spaniel` in the source dataset — caught by `tests/test_part5_dataset.py` failing on first run; fixed with a global exact-hash pass before the per-breed near-duplicate pass, 46 such photographs found, 92 copies dropped entirely rather than guessing which label was right. (2) The OOD AUROC computation read **1.0000** for a baseline with zero actual discriminative signal (`majority`, which gives every image the identical prediction regardless of content) — plain `argsort`-based ranking doesn't average tied ranks, manufacturing separation that wasn't there; fixed with `scipy.stats.rankdata(method="average")`, now correctly reads 0.5000. Found only because the harness was actually run against both roadmap-mandated trivial baselines before trusting it. **387 tests, all green.** Two data gaps remain, both owner-dependent and neither blocking Part 6: the OOD/rejection set is thin (8 images, reused from Part 3's fixtures), and the ~200-photo real-world hand-collected set doesn't exist yet. See `PROJECT_STATE.md` §3.1 and `PROJECT_ROADMAP.md` Part 5. |
| 2026-09-05 | **Part 4's ground truth gathered, diagnosed, and the part deferred.** 45 COCO fixture images hand-annotated via `annotate_part4.py`. Found mid-annotation: the fixture set is Part 3's detector-precision set, not a Part 4 set — it deliberately mixes in 14 non-dog distractors (cat, bear, person, house...) and 7 ambiguous multi-dog scenes the tool had no way to disambiguate. Fixed both `annotate_part4.py` and `evaluate_part4.py` to filter against `fixtures/real/labels.json`'s existing `expect_dog`/`dog_count` fields, leaving 24 clean, unambiguous labels. Scored: **view 14.3%, posture 25.0%, colour 83.3%** — all below the 85% gate; `ear_shape`/`tail_carriage` 0% (mechanical consequence of the view gate, not a separate bug). A follow-up diagnostic measured three independent geometric signals (keypoint lateral spread, detection-box aspect ratio, mask eccentricity via image moments) against the same labels — **all three overlap heavily across true view classes**, ruling out threshold recalibration as the fix; the dominant driver is posture, not view, which no single 2D shape signal tried so far separates from it. With only 1-3 labelled examples per view x posture cell, further tuning against this set would overfit rather than calibrate. **Decision: defer Part 4** rather than rework blind — breed identification (Part 6) reads pixels directly and does not depend on Part 4's output, so nothing downstream is blocked; the system already degrades gracefully to a classifier-only result. Resume trigger recorded as Part 6 task 10 (the fusion experiment). See `PROJECT_ROADMAP.md` Part 4 for full diagnostic numbers, `PROJECT_STATE.md` §3.2 for the resume plan. |
| 2026-09-03 | **Part 4 code-complete; three accuracy criteria deliberately left unticked.** Pose, view/posture gating, six morphometrics, asymmetry, colour, pattern, coat, ear and tail, the gated depth stage, the Part 6 feature vector, and the frontend skeleton overlay and feature panel. **The bake-off was decided by measurement, and it excluded both roadmap candidates:** MMPose cannot be installed here (`mmcv` has no wheel; its source build dies on `pkg_resources`), and DeepLabCut resolves only by downgrading numpy 2.5.2 to 1.26.4, which would break the working Part 1-3 stack. ViTPose+ AP-10K runs on the `transformers` already installed - the model the roadmap named, a different runtime. **Four real bugs found and fixed**, three of them by tests and one only by running the real models: the mask artifact is uint8 0/255, so every Part 4 consumer was doing integer fancy-indexing instead of selecting pixels (silently wrong, not an error - fixed at one conversion point, `masks.as_bool`); grey-world white balance turned a white dog magenta on grass, so the illuminant is now estimated from low-saturation pixels only; k-means split a solid black coat into three clusters that all named "black", which made the packet read as a three-coloured dog and made the pattern classifier call it **brindle** - clusters now merge by vocabulary term; and `pattern` was matching filtered region positions against raw cluster ids. Also found: `transformers`, `timm` and `scipy` were never declared in `pyproject.toml`, so a fresh `setup.ps1` produced a venv that could not import the Part 3 detector. **And the one that only running the real models on real photographs could find: `vitpose-plus-small`'s AP-10K expert is broken** - it put 1 of 17 landmarks inside the dog and collapsed neck onto tail_base, giving a body span of 1-6 px, which made 20 of 31 real dogs classify as "lying". Every landmark carried 0.85-1.00 confidence and VRAM released cleanly; nothing in any log looked wrong. `vitpose-plus-base` fixes it (478 MB, 26 ms). **380 tests, all green.** |
| 2026-08-29 | **Scan effect on the analysing screen.** A sweeping accent line with corner brackets over the held photo, plus a 900 ms minimum dwell - with the models warm a run finishes in ~0.25 s, so the screen flashed past faster than it could be read and the analysis was invisible to the user. The sweep is decorative; the stage list remains the only thing that reports real progress. |
| 2026-08-29 | **Ambient visuals, revised.** The click spark became a paw print that holds for half a second and fades, drawn in the accent at low alpha so it reads as a mark left behind rather than a second cursor. The wave field was painting *over* the cards: it had been rendered inside `.container`, which carries `z-index: 1`, so it joined that stacking context and covered every static element in it. Moved into a body-level node owned by `AmbientProvider`, portalled into by the screen that wants it. Wave hues shifted toward cyan so the decoration shares the palette with the teal accent. |
| 2026-08-29 | **Ambient visuals, at the owner's request, before Part 4.** A pale blue wave field on the upload screen, a click spark app-wide, and a paw cursor. Written in-house rather than pulled from React Bits: the project ships no component library, and the original wave effect is a continuous WebGL shader that would compete with detection and segmentation for the same 6 GB card. Everything is tokenised for both themes and honours `prefers-reduced-motion`. `UI_SPEC.md` §5.8 records the reasoning. |
| 2026-08-29 | **Part 3 follow-up 2: two concurrency defects, found by auditing rather than by hitting them.** Pressing "Delete this photo" while the analysis was still running left `overlay.png` on disk - the segmentation stage wrote it *after* the deletion, and that write created its own directory. Reproduced 7 times out of 7 at every delay tried; now 0 of 8. And two quick subject switches let the first run close the second run's progress stream, so the client was told "finished", read back `state: "running"`, and showed an error for a healthy analysis. Fixed with a per-run token on the backend and by treating `running` as "not finished" on the frontend. A third, smaller one found in the same pass: switching subject re-derived the image dimensions from the working copy, which has already had its EXIF rotation applied, so a 1200x800 photo started reporting 800x1200. **348 tests.** |
| 2026-08-29 | **Part 3 follow-up: four defects found by the owner driving the real UI.** A photo of an anime character produced `Request to /analysis failed.` - reproduced as a Vite-proxy 502 with an empty body, i.e. the backend was not running, which the frontend had no copy for. Fixed on both sides: every backend failure now leaves as `{detail:{code,message}}` (FastAPI's list-shaped validation errors, Starlette's string 404s and unhandled exceptions all get handlers), and the frontend chooses copy from the status when it cannot parse a body - a 502 now says the analysis service is not responding. Three more found while reproducing it: animated WebP and APNG were accepted and silently analysed as their first frame (only GIF was refused, at the magic-byte stage); a flat-shaded drawing was rejected as "out of focus - hold the dog still", so the detector's evidence now settles a deferred quality complaint; and a picture whose most confident object is a person now says so. |
| 2026-08-29 | **Part 3 complete.** RT-DETR detection, dog discrimination and SAM 2.1 segmentation, plus the subject-region quality re-check and the box/mask overlay in the UI. Fixtures built from COCO val2017 (45 images, ground-truth polygon masks) rather than hand-collected, so mask IoU is measured against real annotations. **Precision 1.000, recall 1.000, mean IoU 0.870, no VRAM growth over 50 runs.** Four findings changed the design: the detector checkpoint and threshold were *chosen by measurement* over four configurations, not assumed; RT-DETR emits near-duplicate boxes and needed deduplication before `dog_count` was trustworthy; the Part 2 frame-level gate falsely rejected a sharp dog against a dark room, which produced the deferred-rejection rule; and the whole CV stack measures ~361 MB, an order of magnitude under budget. |
| 2026-08-28 | Project analysed. Hardware profiled. Four scoping questions answered (deployment, classifier approach, clinic lookup, data retention). `PROJECT_ROADMAP.md` created — 11 parts. Depth estimation evaluated and gated rather than assumed in. Apache-licensing path chosen over AGPL. Deterministic triage safety floor designed. No code written. |
| 2026-08-28 | `UI_SPEC.md` created: light-primary theming with dark support, upload → preview → confirm → result flow, palette, screen specs, binding copy rules. `PROJECT_STATE.md` (this file) created as the cold-start entry point. |
| 2026-08-28 | **Part 2 complete.** Upload validation (magic bytes, decode bomb, HEIC), normalisation (EXIF orientation, GPS stripping), quality metrics, calibrated thresholds, ephemeral session store with TTL sweeper, background pipeline with SSE progress, and the full upload → preview → confirm → result/rejected UI. 290 tests. **Three bugs found and fixed**, two by calibration and one only by driving the real UI: mean gradient metrics conflated low contrast *and* low texture with blur (replaced by `edge_sharpness`, a percentile measure); a warning fired on every sharp photo; and rejection guidance led with a symptom rather than the cause. Calibration 97.7%, zero false rejects. Verified in a browser end to end. |
| 2026-08-28 | **Part 1 complete.** Repo, Python 3.12 venv, PyTorch CUDA verified on the 3060. Evidence Packet schema + JSON Schema export + generated TS types. `PipelineStage`, `PipelineContext`, `ModelManager` with GPU lease. FastAPI skeleton. Ollama client + image guard. SQLite/Alembic baseline. React UI with theme toggle and system status. 64 tests passing; `check.ps1` all green. **Three deviations recorded** (§8). Two significant environment findings: Norton TLS interception, and silent VRAM oversubscription (§4.4). |

---

## 8. DEVIATIONS FROM THE ROADMAP

Recorded as they happen, per §6. None of these change the architecture.

### Cross-cutting — Track A / Track B execution order

1. **Adopted 2026-09-09: Parts 8-10 (Track B) are being developed in parallel with Track A's
   remaining work (Part 6, Part 7), against hand-authored mock Evidence Packets**, rather
   than waiting for the strict P6→P7→P8→P9 dependency chain in the roadmap's dependency
   graph. Possible because Track B only depends on the Evidence Packet's schema (frozen
   since Part 1), not on which part produced a given packet — the same reasoning that let
   Part 4 be deferred without blocking Part 5/6. Real Track A output replaces the mock
   packets at Part 11, the documented join point. See §3.4 for the full reasoning and the
   decisions made alongside it (Part 9's hybrid conversation style, Part 10's GPS-first
   location strategy, Mumbai as the target region).

### Part 4

1. **The pose bake-off excluded both named candidates, on a criterion the roadmap listed.**
   SuperAnimal-Quadruped (DeepLabCut) and ViTPose+AP-10K (MMPose) were both attempted with
   `pip install --dry-run`. MMPose cannot be installed on this machine at all; DeepLabCut
   installs only by downgrading numpy below what torch 2.13 and OpenCV 5 need. Installation
   friction on Windows was one of the six scored criteria, so this is the bake-off working,
   not a shortcut past it. The chosen model is the architecture the roadmap named, run
   through `transformers` instead of MMPose. Full write-up in `docs/pose_bakeoff.md`.

2. **The §5.4 depth gate was only half-answerable in Part 4, and the roadmap has been
   corrected.** Its second test - "improves classifier top-1 by ≥1.0pp" - needs a trained
   classifier and a validation split, neither of which exists before Part 6. That half is
   now explicitly deferred to Part 6 task 10. The trust-signal half is answerable now and
   `backend/scripts/depth_experiment.py` answers it. Depth ships **built, wired and
   disabled**, because off is the safe default for an unproven feature in a 6 GB budget.

3. **Three accuracy criteria are unticked because the ground truth does not exist.** Nothing
   in this repository records what colour the dog in a given photograph is, so view, posture
   and colour accuracy cannot be computed. Rather than self-label and quote a number that
   grades the code against its own output, Part 4 ships the tooling to fix it properly
   (`annotate_part4.py`, `evaluate_part4.py`) and says plainly that the criteria are unmet.
   The affected thresholds are listed as uncalibrated in `docs/part4_features.md`.

4. **`pytest-timeout` added as a dev dependency, and three runtime dependencies declared
   that never were.** `transformers`, `huggingface-hub`, `timm` and `scipy` were installed
   by hand during Part 3 but absent from `pyproject.toml`, so a fresh `setup.ps1` built a
   venv that could not import the detector. Found while adding Part 4's own dependencies.

5. **Part 4 formally deferred, 2026-09-05, after ground truth showed the view/posture
   classifier needs a rework rather than a re-tune.** Real annotation (45 images) plus a
   three-signal diagnostic (§7 session log, same date) confirmed the geometric heuristic
   doesn't separate view classes on real photos — not a threshold problem. Rather than
   rework blind against a 24-sample set (1–3 examples per view × posture cell — too thin to
   fit anything without overfitting), Part 4 is left code-complete with its four criteria
   open, and execution moves to Part 5. This is sanctioned by the roadmap's own risk
   register ("Scope creep, especially in Part 4" — High — mitigation: "degrades gracefully
   to a classifier-only result") and doesn't block anything: Part 6's classifier reads
   pixels directly and never consumes Part 4's output except as optional fusion input.
   Resume trigger: Part 6, task 10. `annotate_part4.py` and `evaluate_part4.py` were also
   fixed in this session to filter Part 3's detector-fixture distractors and ambiguous
   multi-dog images via `fixtures/real/labels.json` — a real, permanent tooling fix, kept
   regardless of when Part 4 resumes.

### Part 1

1. **Python 3.12 instead of 3.11.** The installed 3.11 is the Microsoft Store build, which is
   sandboxed and unreliable for virtualenvs and native packages. 3.12 is a normal installation
   with full PyTorch support. `PROJECT_ROADMAP.md` §3.2 is superseded on this point.
2. **Tailwind not installed.** `UI_SPEC.md` §8 assumed Tailwind as the utility layer. Part 1
   uses plain CSS with custom properties instead — the token system in `theme.css` is the
   source of truth either way, the Part 1 surface (header, card, button, drop zone) did not
   justify the dependency, and adding Tailwind later is non-breaking because it would read
   from the same tokens. Revisit if component CSS starts to sprawl in Parts 5–9.
3. **A CA bundle step was added to setup.** Not in the roadmap; forced by Norton's TLS
   interception (§4.4). `scripts/setup_certs.ps1` is now part of first-run setup.

**Not a deviation, but worth flagging for Part 8:** the measured 5,602 MB usable VRAM makes the
planned 7B model a very tight fit. The roadmap already documents fallbacks F1–F4; expect to
need one.

### Part 2

1. **Sharpness is judged by `edge_sharpness`** — the 99th-percentile gradient magnitude,
   normalised by contrast — not the Laplacian variance the roadmap implied. Two rounds of
   evidence forced this. First, calibration showed the raw Laplacian conflates "low
   contrast" with "out of focus". Then driving the finished UI showed the *mean-based*
   measures conflate "low texture" with "out of focus" too: a flat-shaded but perfectly
   sharp image was rejected, while all 40 fixtures passed, because every generated fixture
   carried heavy fine grain. The percentile measure asks "is there any genuinely sharp edge
   here" instead of "how much texture is there", which survives plain backgrounds.
   **This matters directly for real dogs** — a smooth-coated dog against a plain wall is
   exactly that shape, and the roadmap had already predicted it as a failure mode.
2. **The resolution reject floor is 160 px, not the 224 px the roadmap suggested.** A 260×195
   photo still carries identifiable detail, and a false reject is the expensive error.
3. **No real photographs were available**, so the fixture set is synthetic (58 generated
   images) and **the thresholds are provisional**. *Partly settled in Part 3* — see Part 3
   deviation 3 below. They remain provisional for the reject side, because all 45 real
   photographs are usable ones and so only constrain false rejects.
4. **The advertised stage list reports only stages that exist** (currently just `quality`),
   rather than the full five from `UI_SPEC.md` §5.4. Promising a "Identifying breed" step the
   backend cannot run would be a lie to the user. The list grows as Parts 3–6 land.

### Part 3

1. **RT-DETR `r50vd`, not `r18vd`, and a 0.42 threshold, not 0.35.** All four combinations
   were measured on the fixture set before choosing (`app/config.py`, and
   `docs/part3_measurements.md`). The smaller checkpoint missed dogs that were heavily
   occluded or in an unusual pose — the expensive error — and the larger one cost nothing
   measurable in latency at this threshold.
2. **RT-DETR needs deduplication after all.** It is end-to-end and needs no NMS, but it
   still emits near-identical boxes for a prominent subject: one fixture photo of a single
   dog produced two boxes at IoU 0.96 and reported `dog_count` 2. Merged at IoU 0.75.
3. **Frame-level quality rejections are now provisional.** A fixture photograph of a sharp,
   well-lit dachshund in a dark room was rejected as "out of focus and too dark" — the
   frame metrics were measuring the background. Sharpness, exposure and contrast rejections
   above a hard floor no longer end the run; the pipeline looks for the dog and re-decides
   on the dog crop. **This is a change to Part 2 behaviour**, made in Part 3 because Part 3
   is what supplies the subject to measure. Resolution rejections are unaffected.
4. **Fixtures come from COCO val2017, not from hand-collected photos.** COCO ships
   ground-truth polygon masks, so the IoU target is measured against real annotations
   rather than hand-drawn ones, and `backend/scripts/fetch_detection_fixtures.py` makes the
   set reproducible on any machine. Hand-collected photos are still needed for the cases
   COCO has no class for; they merge into the same manifest.
5. **The Evidence Packet gained `dog_boxes` and `subject_index`.** The roadmap called for a
   UI affordance to pick a different dog, which needs the candidates in the packet. Boxes
   are normalised fractions of the analysis image — recorded here because every later part
   that reads a box depends on it.

**Worth flagging for Parts 4, 6 and 8:** the CV stack measures **~361 MB** resident, not the
2.5–3.5 GB the roadmap budgeted. There is far more room for pose, depth and the classifier
than planned — but this card oversubscribes silently, so measure rather than assume (§4.4).

### Part 3 - follow-up fixes (same day, after the owner drove the real UI)

6. **Every error response carries user-facing copy.** `{"detail": {"code", "message"}}` is
   now the shape of every failure, enforced by handlers in `app/main.py` for the three
   cases FastAPI and Starlette author themselves: validation errors (a list of field
   errors), their own `HTTPException`s (a bare string), and unhandled exceptions. Before
   this, any of them reached the browser without a `message` and the frontend printed
   `Request to /analysis failed.` - generic copy, which `UI_SPEC.md` §7 forbids. **Later
   parts must keep this shape.**
7. **The frontend chooses copy from the status when it cannot parse a body.** The specific
   case that produced the bug report: the Vite dev proxy answers 502 with an empty body
   when the backend is not running, which is completely diagnosable and now says so.
8. **Animation is detected from the file, not the container.** Animated WebP and APNG were
   accepted and analysed as their first frame; only GIF was refused. Now `normalise`
   rejects anything Pillow reports as animated.
9. **The detector's evidence overrides a deferred quality complaint.** If the detector
   recognised any object at all, the photo is legible and the frame gate's "out of focus"
   was wrong - the honest answer is that there is no dog in it. This is the flat-shaded
   image case (drawings, cartoons, screenshots), the same texture-density failure mode
   Part 2 documented, which the deviation-3 hard floor reintroduced at the bottom of the
   range.

10. **Only `session_store.save` may create a session directory.** Derived writes - the
    overlay, and whatever later parts add - write only if the directory still exists. The
    pipeline runs in the background, so a user can press delete while it works, and a
    derived write that created its own directory put a photo of their dog back on disk
    moments after the deletion returned 204. It would have been swept by the TTL
    eventually, which is not what the button promises.
11. **The original upload's dimensions are carried across a re-run**, not re-derived. The
    working copy has had its EXIF rotation applied, so measuring it reported a swapped
    resolution after a subject switch - a number on screen that changed for no reason the
    user could see.
12. **Runs have identity.** `AnalysisService` keeps a token for the newest run per
    analysis; a superseded or deleted run publishes nothing, closes no stream and stores
    no result. Two runs share an id whenever the user switches subject, and without this
    the first to finish ended the second's progress stream. The frontend also stopped
    treating `state: "running"` as an outcome - it is not one, and mapping it to "error"
    put a failure screen in front of a healthy analysis.

**Checked and found not to be a problem:** `dev.ps1` runs uvicorn with `--reload`, and
Part 3 added a model cache under `backend/.cache`. The reloader watches `*.py` only, so a
model download does not restart the server mid-request.

### Part 9

1. **Built in two passes rather than one, decided with the project owner before writing any
   code.** The roadmap's 12 tasks were split into a deterministic safety core (tasks 1, 2,
   3, 5, 6, 8, 9, 12 - no LLM call anywhere) built now, and an LLM-adaptive layer plus
   frontend (tasks 4, 7, 11) deferred to a follow-up pass. Rationale: this is the
   highest-risk part in the project - a missed emergency is real-world harm - so the floor
   should be proven solid in isolation before anything adaptive sits on top of it.
2. **Extended the mock-Evidence-Packet precedent (§3.4) to a mock `VerificationResult`.**
   Part 9's own roadmap text lists Part 8's verification result as a dependency, but Part 8
   is sequenced last within Track B and doesn't exist. `app/schemas/verification.py`
   hand-authors Part 8's documented output shape early so task 9's breed-context gate has
   something real to test against; replaced by Part 8's real output at Part 11.
3. **Two red-flag rules require a symptom combination rather than firing on either sign
   alone**, judgement calls made without veterinary review - flagged per the roadmap's own
   recommendation to get one before public exposure. Full reasoning in
   `PROJECT_ROADMAP.md` Part 9 and in `app.triage.red_flags`'s module docstring:
   - Bloat/GDV requires distension **and** unproductive retching together.
   - Protracted vomiting is a red flag only when the dog is a puppy.
4. **PROJECT_STATE.md's own hardware table was stale and is now corrected (§5).** It said
   Ollama was not installed; it is (`0.33.3`), just not running as a background service, and
   holds no model larger than `qwen2.5:0.5b`. A reminder that this file needs the same
   "measure rather than assume" discipline it asks of the code.
5. **The LLM layer runs on `qwen2.5:3b-instruct-q4_K_M`, not the project's documented 7B
   default** - started on `qwen2.5:0.5b` (asked of the project owner, since pulling the 7B
   is a ~4.7 GB download and a tight VRAM fit), then measurably upgraded to 3B (~1.9 GB)
   mid-session once 0.5B proved unreliable at free-text extraction specifically - see item
   9 below. A new `settings.triage_llm_model` keeps this choice separate from
   `settings.ollama_model` (Part 8's own setting, left at the 7B default) so it can't
   quietly become Part 8's decision. Revisit once Part 8's own model bake-off happens.
6. **`app/api/triage.py` uses FastAPI's `Depends` injection for its service**, unlike
   `app.api.analysis`'s direct module-level singleton import. Deliberate: it is the only way
   to let tests substitute a deterministic selector and a stub Ollama client without needing
   a live Ollama server, and every other endpoint's dependencies (the CV models) are already
   stubbed a different way (the autouse `ModelManager.get` patch in `tests/conftest.py`),
   which doesn't apply here since there is no `ModelManager` involvement for an LLM call.
7. **`app/triage/mock_verification.py` moved from `tests/fixtures/` to `app/triage/`** partway
   through the session, once the triage demo API needed the same mock `VerificationResult`s
   at runtime (for its mock-breed-result dropdown) and not only in tests.
8. **The triage conversation is a standalone page (`/triage`), not appended to the results
   screen** the way `UI_SPEC.md` §5.5 eventually describes - Track A's results screen has
   nothing real to attach it to yet (Parts 6/7 aren't built). `UI_SPEC.md` §5.1 was updated
   to record this as provisional, reachable via a new header nav link that should retire once
   Part 11 joins the tracks for real.
9. **`qwen2.5:0.5b` was measured, not assumed, to be unreliable at free-text symptom
   extraction** (`app/triage/text_extraction.py`, task 5) - a harder task than question
   selection or explanation generation, since it scores free text against all ~23 ontology
   candidates rather than a short list. Five test sentences before any code decision was
   made: two unambiguous symptoms went undetected, and two sentences - including one
   describing no symptoms - produced 8+ hallucinated positives, several of them red flags.
   That is not safe over-triage, it is a broken feature: every note would read as an
   emergency regardless of content. Switched to `qwen2.5:3b-instruct-q4_K_M`, which got all
   five right, after presenting the measurement to the project owner per their own "install
   a better model only if needed" condition.
10. **Free text can now raise urgency, by design, through one narrow and fully audited
    path.** `TriageSession.add_extracted_answers` merges LLM-extracted symptom mentions
    monotonically - can add a fact or confirm a positive, can never downgrade one already
    confirmed. A red flag named only in a note reaches `EMERGENCY_NOW` exactly as if it had
    been ticked, because it becomes an ordinary `TriageAnswer` before
    `app.triage.red_flags` ever runs - there is no second, LLM-influenced path to a verdict.
    Extraction results are still validated against the real ontology ID list before being
    trusted, the same guardrail every other LLM call in this part uses.
11. **Fine-tuning was considered and rejected for improving explanation quality, in favour
    of retrieval.** No training dataset for "dog symptoms to conditions" exists - it would
    need building from scratch - and a fine-tuned model that sounds more confident isn't
    the same as one that's more correct, which cuts against this project's own safety
    design (structural guarantees over hoping the model got smarter). A curated knowledge
    base the LLM (and a deterministic fallback) can reference every time was judged more
    reliable than baking facts into weights it could still blur or forget.
12. **The knowledge base content itself follows the breed-database copyright rule.** 46
    conditions in `app/triage/conditions.py`, each written in this project's own words from
    real veterinary sources - facts gathered, never prose copied - matching CLAUDE.md's
    existing rule for AKC/FCI breed standards, extended here to veterinary reference
    content.
13. **A no-LLM-needed deterministic fallback was added to `app.triage.assessment`, not just
    better grounding for the LLM path.** When Ollama is unavailable or returns something
    unusable, explanations now come directly from the matched knowledge-base entries
    (still passed through the output filter) instead of an empty list. This changes what
    "the system must never depend on the LLM behaving" (Part 8 task 6's guardrail
    philosophy) actually delivers when it's tested: not just an empty-but-safe result, but
    a populated, still-safe one.
14. **The knowledge base grew to 62 conditions, but one researched condition (canine
    cognitive dysfunction) was deliberately left out.** It's a gradual, insidious
    condition, and the only ontology symptom it could plausibly attach to
    (`sudden_neurological_signs`) is defined around *sudden* onset - forcing the mapping
    would have been misleading grounding dressed up as coverage.
15. **Semantic retrieval (`app/triage/embeddings.py`, `nomic-embed-text`) was measured for
    real-world precision before being trusted, not assumed to work because the mechanism
    is sound.** 3 of 4 realistic free-text queries matched correctly; one harder case
    (postpartum shaking) matched a plausible-but-wrong condition. Accepted as an honest
    property of embedding similarity on a general-purpose small model, specifically
    because this path is additive-only - it can never remove or downgrade an exact-ID
    match, only supplement it, so an imprecise semantic match costs nothing safety-wise.

### Part 10

1. **A hand-written safe-subset `opening_hours` parser instead of a third-party library.**
   Task 4 suggested "a dedicated parser library," but the real OSM spec (holidays,
   sunrise/sunset, week numbers, free-form comments) is large enough that no library fully
   covers it either - a half-correct implementation would be worse than an honest
   "unknown." Covers the common real-world subset; anything else returns `None`.
2. **A minimum-interval rate limiter, not a full token bucket.** This application is
   single-process and single-user, so there is never more than one caller to arbitrate
   between - a bucket's burst allowance would only ever let this process itself briefly
   exceed the policy it exists to respect.
3. **`find_clinics` is `POST`, not `GET`**, despite being a read-only lookup - task 8's
   privacy requirement says coordinates must never sit in a URL beyond the one Overpass
   call that needs them, which a `GET ?lat=&lon=` would violate via this application's own
   access logs and browser history.
4. **The clinic/geocode cache uses a real Alembic migration** (`5fdd28feb7ee`), the
   project's first ORM-backed table since Part 1's empty baseline. Added a `db_session`
   test fixture (`tests/conftest.py`) using `Base.metadata.create_all()` against a
   throwaway in-memory database for tests - a deliberately different mechanism from
   production's Alembic-only rule (CLAUDE.md), justified because a disposable per-test
   schema needs only the current table shape, not migration history. Part 7 will want the
   same fixture for its own tables.
5. **Directions link out to Google Maps** (`google.com/maps/search/?api=1&query=...`), not
   OSM's own site. This is a plain URL, not an API call - no key, no billing, none of
   Ultralytics-YOLO's licensing concern - chosen because it hands off better to a phone's
   native maps app for actual turn-by-turn directions, which OSM's own web view doesn't do
   as well.
6. **Two real bugs found only by running this against the live public services**, not
   caught by the mocked test suite (which necessarily can't validate against a real
   server's own quirks):
   - Overpass's public instance returns `406 Not Acceptable` for a request with no
     `Accept` header - httpx sends none by default. Fixed by setting `Accept: */*`
     explicitly on the client.
   - The same shared public instance began rate-limiting (inconsistently, as either `406`
     or `429`) partway through this session's own repeated live verification - self-caused
     by testing volume in a short window, not a defect. The existing retry/backoff and
     graceful 503 handled it exactly as designed, observed live in the browser. Recorded
     as a lesson: don't manually hammer the live instance during development.
