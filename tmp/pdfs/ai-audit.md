# Furever backend AI architecture, data, and model audit

Audit date: 2026-11-18. Workspace: `E:\Furever`. Scope: backend AI/CV pipeline, identity matching, health screening, triage, LLM integration, imaging, configuration, model lifecycle, training/preparation/evaluation scripts, evidence contracts, and supporting persistence. `SUBMISSIONS` was excluded from content inspection.

This report describes the current working tree, including pre-existing uncommitted changes. Repository instructions and `PROJECT_STATE.md` were read before the implementation audit. The user subsequently authorized this documentation-only output. No application source, dataset, checkpoint, database, or project ledger was edited by this audit.

## 1. Executive assessment

Furever implements a local FastAPI application with several distinct AI-related workflows. The photo-analysis service runs a modular CV sequence and returns structured evidence. Public registry matching uses dog detection followed by features extracted from the locally trained breed classifier. Private pet photo checks use a related embedding helper with different validation and fallback behavior. Conversational triage combines deterministic urgency rules, a fixed symptom ontology, optional local language-model calls, and a curated condition reference. Document scanning uses local OCR followed by text extraction and owner review.

The strongest architectural boundaries are explicit missingness, typed observation records, text-only outbound LLM payload checks, advisory registry matches, and an inactive health predictor. The important qualification is that several comments and historical documents describe stronger integration than the current runtime enforces. In particular, GPU phase exclusivity is implemented but unused by application request paths; breed verification is still represented by mock results; generated triage questions are not passed through the output filter; and public health-observation creation does not prove that an observation came from the abstaining screening stage.

The project state declares Parts 1–10 complete **at the local-prototype boundary**, while production deployment, representative field performance, professional review, and device certification remain deferred. That is a ledger statement, not evidence that every current route is correct. The audit found reproducible defects and gaps below. Historical test counts and benchmark figures are attributed to their repository records and were not rerun as model-performance measurements here. [State ledger](E:/Furever/PROJECT_STATE.md:7), [plan and deferred gates](E:/Furever/PROJECT_PLAN.md), [pipeline construction](E:/Furever/backend/app/services/analysis_service.py:63).

## 2. Findings requiring attention

### F1 — GPU exclusivity and per-analysis release are not wired into requests

**High operational impact; confirmed by source tracing.** `ModelManager.gpu_lease()` uses an asynchronous lock and releases registered models on exit. However, the analysis service calls the runner directly through `asyncio.to_thread`; neither that path nor the Ollama client acquires the lease. The service clears image artifacts, but does not call the runner's release method or `model_manager.release_all()` after a job. Application shutdown does release manager-owned models.

Registry matching additionally holds a detector and encoder in module globals, outside the manager. Those objects are not released by the manager's shutdown cleanup. The registry's loading locks protect initialization, not a common CV/LLM execution lease. Consequently, comments promising queued phase exclusivity and CV eviction before LLM generation are not runtime guarantees. Concurrent analysis jobs and Ollama may contend for memory, and registry models can remain resident independently. This is a source-based concurrency/memory risk; no load or VRAM stress run was performed. [Lease implementation](E:/Furever/backend/app/pipeline/model_manager.py:184), [actual analysis execution and cleanup](E:/Furever/backend/app/services/analysis_service.py:238), [registry model globals](E:/Furever/backend/app/registry/matching.py:55), [shutdown](E:/Furever/backend/app/main.py:78).

### F2 — Open-ended history intake excludes emergency symptoms

**High safety impact; candidate-set exclusion confirmed in memory.** `/triage/.../describe` claims that a red flag mentioned in its text is handled like a checkbox. In practice, `record_open_text()` passes only `remaining_history_ids()` to extraction. This list contains benign history questions, excluding the emergency-screen IDs. After a user submits an empty emergency screen, a later description of collapse is therefore not eligible for extraction on this turn. Other single-answer free-text turns use the full ontology, but that does not repair the open-ended turn itself.

Separately, `vomiting_repeated` exists in the ontology and the puppy emergency rule, but belongs to neither `RED_FLAG_SCREEN_ORDER` nor `BENIGN_HISTORY_ORDER`. It has no normal fixed question and is omitted by the same describe candidate list. It can enter through full-ontology extraction or direct answer submission. This makes the documented puppy safeguard less accessible than the rule alone suggests. [Describe request claim](E:/Furever/backend/app/api/triage.py:92), [actual extraction candidates](E:/Furever/backend/app/services/triage_service.py:149), [history selection](E:/Furever/backend/app/triage/state_machine.py:161), [repeated-vomiting placement](E:/Furever/backend/app/triage/ontology.py:147), [presentation orders](E:/Furever/backend/app/triage/ontology.py:417).

### F3 — Generated question wording bypasses output filtering

**High safety impact; reproduced with an in-memory stub.** The question-selector module says the LLM never invents phrasing, but accepts a nonempty `phrasing` string and passes it to `session.question_for()`, which uses it directly as the user-facing prompt. The returned symptom ID is checked; the wording is not. A stub response containing a valid `diarrhea` ID and the wording “Give ibuprofen and wait a week.” was accepted unchanged. This was a deliberate local adversarial probe, not an observed real-model response.

Explanation filtering therefore does not cover all LLM-generated user-facing language. The prompt says urgency cannot change, but unsafe instructions can still appear in a question without changing the structured urgency value. [Selector response handling](E:/Furever/backend/app/triage/question_selector.py:105), [context-aware equivalent](E:/Furever/backend/app/triage/question_selector.py:134), [wording override](E:/Furever/backend/app/triage/state_machine.py:166).

### F4 — Emergency responses can wait for optional LLM work

**High latency/safety concern; source-derived, not timed against Ollama.** `record_screen()` awaits extraction of any supplied note before recording the structured emergency checklist. Once complete, `_maybe_finish()` awaits explanation generation before returning the result. Explanation generation can first initialize semantic embeddings for the condition reference. Thus even an explicitly checked emergency can wait behind optional model work. The configured per-request Ollama timeout is 120 seconds; multiple sequential model calls are possible, so it is not a bound on an entire triage turn. [Screen order](E:/Furever/backend/app/services/triage_service.py:100), [completion](E:/Furever/backend/app/services/triage_service.py:178), [assessment retrieval](E:/Furever/backend/app/triage/assessment.py:105), [embedding initialization](E:/Furever/backend/app/triage/embeddings.py:48), [timeout setting](E:/Furever/backend/app/config.py:161).

### F5 — Single health-observation creation raises a duplicate-keyword error

**High functional impact; reproduced without a database write.** The single-create payload subclasses `HealthObservation` and adds `photo_id`, `sighting_id`, `observed_at`, and `model_version`. The route passes that entire payload as `observation`. The repository dumps every payload field and expands the result into `RegistryHealthObservation(...)` while also supplying the same metadata explicitly. A stubbed repository call raised `TypeError: ... got multiple values for keyword argument 'photo_id'`. The route only catches `ValueError`, so the normal single-create path can become a server error. The batch contract uses plain `HealthObservation` items and does not have this same duplicate-field construction problem. [Payload inheritance](E:/Furever/backend/app/registry/schemas.py:18), [single route](E:/Furever/backend/app/api/registry.py:678), [constructor](E:/Furever/backend/app/registry/repository.py:320), [batch contract](E:/Furever/backend/app/registry/schemas.py:27).

### F6 — Health model abstention does not authenticate externally supplied observations

**High provenance concern.** The shipped screening stage correctly abstains. Nevertheless, the single and batch registry health-create endpoints accept caller-supplied observations without an authentication dependency or a server-side link to an approved analysis result. Repository guards verify dog/photo/sighting consistency, but do not establish model execution or approval. Stored observations default to source `ai_health_screening` and status `unconfirmed`; the caller can supply a model-version string. Once the single-route defect is addressed, that route shares the provenance issue already present in batch creation.

The honest distinction is: the **built-in predictor** produces no health findings, while the **observation persistence API** can accept claims submitted by a caller. Approval of a future model is not enforced at this latter boundary. [Stage approval gate](E:/Furever/backend/app/pipeline/stages/health_screening.py:45), [public create endpoints](E:/Furever/backend/app/api/registry.py:678), [evidence association checks](E:/Furever/backend/app/registry/repository.py:307), [default source](E:/Furever/backend/app/registry/models.py:228).

### F7 — Health and triage language checks are partial safeguards

**Medium/high safety limitation; selected gaps reproduced.** `HealthObservation` checks prohibited wording in `evidence_note` and `possible_explanations`, but not `location`. A health observation with `location='diagnosed with cancer'` was accepted in memory. The observation type also permits a present sign with arbitrarily low nonnegative confidence, or no confidence; the future stage does not itself apply `HealthThresholds.decide()`.

Triage's output filter blocks a listed drug name only when a dosage pattern also occurs. `check_output('Give ibuprofen', red_flag_active=True)` returned no violations. Its drug list and diagnosis/delay patterns are finite regular expressions; they are not semantic proof of safe advice. Generated explanation labels are not checked for membership in retrieved conditions, either. `certainty='possible'` constrains metadata, not all possible meanings of the label and supporting text. [Health validators](E:/Furever/backend/app/schemas/evidence.py:375), [future threshold helper](E:/Furever/backend/app/cv/health_screening.py:35), [triage filter](E:/Furever/backend/app/triage/output_filter.py:71), [explanation acceptance](E:/Furever/backend/app/triage/assessment.py:199).

### F8 — Mixed private/public triage context is not mutually exclusive

**High isolation concern; source-derived, not exercised through HTTP.** A create-session request may include both a private pet ID and a registry dog ID. Creation gathers private medical context, then adds registry context without rejecting the combination. Completion persists to the registry first whenever `registry_dog_id` is present, including notes and explanations. Conversation access remains privately authorized, but persistence targets the public domain. The public passport currently exposes assistant-check summaries rather than the full saved private notes; the concern is cross-domain storage and possible private-context influence on public summaries, not a claim that every private field is presently displayed publicly.

Lost/found context can likewise overwrite `registry_context` while leaving underlying private or registry identifiers set. These combinations need an explicit domain policy. [Request fields](E:/Furever/backend/app/api/triage.py:53), [context assembly](E:/Furever/backend/app/api/triage.py:297), [registry/lost/found overrides](E:/Furever/backend/app/api/triage.py:319), [persistence precedence](E:/Furever/backend/app/api/triage.py:169), [public summaries](E:/Furever/backend/app/api/registry.py:436).

### F9 — Private photo identity checks are weaker than public registry matching

The private path embeds the whole decoded photo; it does not call the dog detector or the public crop/quality validation. `embedding()` silently falls back to a 1,024-value RGB/edge descriptor when the neural runtime is unavailable. It then applies the same numeric 0.72 threshold used for the neural registry descriptor, without a separate calibration or stored descriptor version. Existing vectors from a different dimension score zero and can trigger misleading “substantially different” wording. Same-dimension model replacements are also not version-isolated.

The backend upload route stores a photo with `needs_confirmation` even when `identity_confirmed=False`; it records the flag but does not enforce the confirmation pause. The current client may provide that interaction, but it is not a backend invariant. [Private comparison](E:/Furever/backend/app/api/owners.py:149), [fallback helper](E:/Furever/backend/app/registry/matching.py:180), [upload acceptance](E:/Furever/backend/app/api/owners.py:424), [private photo fields](E:/Furever/backend/app/accounts/models.py:79).

### F10 — Private AI analysis persistence trusts client-provided packets

Private photo upload itself does not submit a CV job. A separate PATCH accepts `analysis_id`, state, and an unrestricted dictionary packet from the authorized client, then copies its top breed and decision into AI-labelled fields. It does not resolve that ID through `AnalysisService`, validate the dictionary as `EvidencePacket`, or verify that it analyzed this photo. Thus automatic analysis is a client-orchestrated workflow, and stored AI provenance is not server-attested. Owner-confirmed breed is separately stored, which is a useful distinction. [Analysis update contract](E:/Furever/backend/app/accounts/schemas.py:106), [persistence route](E:/Furever/backend/app/api/owners.py:477).

### F11 — Quality recovery leaves a stale usability flag

**Reproduced in memory.** A provisional frame rejection writes `image_quality.usable=False` and defers the decision. If the crop is acceptable, subject quality clears the pending reason and continues, but never restores `usable=True`. A probe confirmed `pending` cleared, `aborted=False`, and `usable=False` together. The resulting packet can contradict a completed analysis and force later health abstention. `degraded` is also accumulated with OR rather than fully recomputed, although issues are replaced. [Initial packet flag](E:/Furever/backend/app/pipeline/stages/quality.py:47), [deferral](E:/Furever/backend/app/pipeline/stages/quality.py:71), [subject update](E:/Furever/backend/app/pipeline/stages/subject_quality.py:64), [pending cleanup](E:/Furever/backend/app/pipeline/stages/subject_quality.py:119).

### F12 — Analysis identifiers and lifecycle have gaps

`PipelineContext.analysis_id` and its default `EvidencePacket.analysis_id` are generated independently. The service supplies the former but does not overwrite the latter; an in-memory construction confirmed they differ. Polling/log correlation IDs can therefore disagree with the packet ID. Jobs and progress queues have no TTL cleanup tied to the image sweeper. Triage conversations explicitly have no sweeper. Process restart loses these in-memory records, while completed private/public assistant checks can remain in the database. [Independent defaults](E:/Furever/backend/app/pipeline/context.py:38), [service construction](E:/Furever/backend/app/services/analysis_service.py:152), [job dictionaries](E:/Furever/backend/app/services/analysis_service.py:96), [conversation store](E:/Furever/backend/app/services/triage_service.py:1).

### F13 — Progress is a shared consumable queue, not true fan-out

The channel keeps one `asyncio.Queue` per analysis. Multiple subscribers consume from that same queue rather than each receiving every event. A completion sentinel can be consumed by only one listener; others can wait until timeout. The SSE route also emits an event named `complete` after 60 seconds without an event even if the job remains `running`. Polling must remain authoritative. [Queue implementation](E:/Furever/backend/app/pipeline/progress.py:33), [SSE timeout and final event](E:/Furever/backend/app/api/analysis.py:164).

### F14 — Historical benchmarks do not fully reproduce public inference

The registry benchmark invokes `embedding()` directly on manifest images, without public dog preparation, and can silently use the classical fallback while reporting the fixed neural encoder version. It measures descriptor retrieval, not the full validation/detection/crop/API path. The manifest loader checks provenance-source counts globally; it does not enforce independent photographers for each identity pair or hash-based duplicate isolation. Its `known_rejection_rate` counts rejected known queries only when the correct identity occurs in the top five, excluding some retrieval failures from the numerator. [Benchmark embedding path](E:/Furever/backend/scripts/benchmark_registry_matching.py:83), [metric definitions](E:/Furever/backend/scripts/benchmark_registry_matching.py:118), [manifest checks](E:/Furever/backend/scripts/benchmark_registry_matching.py:41).

### F15 — Current media ignore rules do not support every ledger claim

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
4. The exact stage order is quality → detection → segmentation → subject quality → pose → appearance → breed → health screening → depth.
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

Private assistant context is assembled from the authorized selected pet and optional legacy bridge. It includes profile/allergy details, separately owner-confirmed breed, up to five veterinary entries, five care events, five mood observations, three prior AI checks, and active/date-valid legacy medications. Visits up to 90 days are recent, 91–730 historical, older omitted; future dates are marked unverified and missing dates historical. The medication query is not globally count-capped, although question selection uses only five medication entries. Context is a snapshot taken at session creation. Individual text fields are often bounded, but there is no universal overall prompt token cap. [Context builder](E:/Furever/backend/app/assessments/context.py:42), [private context](E:/Furever/backend/app/assessments/context.py:152), [temporal policy](E:/Furever/backend/app/assessments/context.py:294).

Registry triage includes up to 12 stored observation records; they are descriptive context, not automatically fed into the structured urgency engine. The lost/found session branches collect markings/report data, but `_render_registry_context()` only renders an `observations` list; the current explanation prompt therefore does not render those lost/found dictionaries as intended. [Registry context collection](E:/Furever/backend/app/api/triage.py:319), [renderer](E:/Furever/backend/app/triage/assessment.py:409).

Real CV breed verification is not integrated: `VerificationResult` describes a future verifier, and triage accepts caller-selected mock Labrador/Beagle/mixed verdicts with a two-breed mock predisposition mapping. Neither `breed_reference` nor `feature_agreement` has an application producer in the audited code. These are reserved contract fields, not an operating independent verification agent. [Verification stand-in](E:/Furever/backend/app/schemas/verification.py:1), [runtime mocks](E:/Furever/backend/app/triage/mock_verification.py:42), [session mock selection](E:/Furever/backend/app/api/triage.py:284).

### Outbound text-only boundary

`OllamaClient` checks the assembled payload before generation and embedding requests. The guard rejects binary values, multimodal image keys, image data URIs, long base64-like runs and image-file paths; known vision-model tag substrings are also rejected for generation. Local probes confirmed image-path, binary and multimodal-key blocking. This is a valuable defense, but not a proof that arbitrary free text is free of private information or prompt injection. The client accepts text rather than an `EvidencePacket` type, model detection is a name heuristic, and a configurable base URL means localhost is a default rather than a transport-enforced invariant. Guard exceptions are intentionally not caught as ordinary unavailable-service fallbacks in most callers. [Client](E:/Furever/backend/app/llm/client.py:69), [guard](E:/Furever/backend/app/llm/guard.py:97).

### OCR and structured document workflow

Authenticated legacy-dog scans accept up to 20 page images, check per-page type/size, perform dog-scoped duplicate hashing, run RapidOCR locally, and preserve original pages. OCR tries original and contrast-enhanced/enlarged variants, selecting a readable result by mean confidence and text length. Recognition confidence is not a clinical field-accuracy guarantee. PDF is not a native input to this endpoint. [Scan API](E:/Furever/backend/app/api/scans.py), [OCR variants](E:/Furever/backend/app/scans/ocr.py:54).

The 3B model then extracts veterinarian/clinic/patient/visit/medication fields with nullability and uncertainty. Successful results receive conservative exact medication-name aliases and deterministic labeled-field fills; those fills do not run after the early malformed-response return. Patient-name/breed checks use equality or substring matching, so they are a convenience warning rather than robust patient identification. Owner confirmation persists visits/documents/medications and is idempotent. Legacy confirmation labels the visit `verified` because the owner checked the document, which must not be confused with independently verified veterinarian authorship. Medication activation requires a name, dose amount and frequency; other missing instructions can remain absent. [Extractor](E:/Furever/backend/app/extractions/extractor.py:146), [deterministic fills](E:/Furever/backend/app/extractions/extractor.py:259), [mismatch heuristic](E:/Furever/backend/app/extractions/extractor.py:340), [save policy](E:/Furever/backend/app/extractions/save.py:1), [confirmation API](E:/Furever/backend/app/api/extractions.py).

## 8. Data acquisition, preparation, training, and evaluation

### Breed dataset and training lifecycle

1. `fetch_breed_dataset.py` downloads Stanford Dogs, builds a 120-breed taxonomy, computes perceptual hashes, drops cross-breed exact-hash conflicts, groups within-breed hashes at Hamming distance ≤6, retains representatives, and writes deterministic per-breed train/validation/test manifests with target 70/15/15 allocation.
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
- “Test touched once” is a historical process claim in the model card, not an execution restriction; the harness allows repeated explicit test runs.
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

Before stronger claims, the most consequential work is to close F1–F8, enforce server-side provenance for photo/health results, align the three identity pathways, restore frozen dataset/artifact manifests, and obtain representative independently reviewed evaluations. Keep the built-in health predictor abstaining until observation-only annotation, privacy/provenance review, subject-group splits, reviewer agreement, calibration and model approval actually exist. A file, script, type or historical “complete” entry cannot substitute for that evidence.
