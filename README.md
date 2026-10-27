# AI-Assisted Dog Identification & Veterinary Support

Upload a photo of a dog and get a breed identification from a computer-vision pipeline, an
independent verification from a locally-run LLM, an adaptive conversation about the dog's
condition, a risk assessment, and nearby veterinary clinics when professional care may be
needed.

**This is decision support, not a diagnosis, and not a substitute for a veterinarian.**

> **New to this project?** Read `PROJECT_STATE.md` first. It says what is built, what is
> decided, and what the next step is.

---

## Status

**Track A (identification, Parts 1-7): Parts 1-3 complete, Part 4 deferred (code-complete,
see `PROJECT_STATE.md` §3.2), Part 5's breed dataset and evaluation harness built. Part 6
(train the breed classifier) is next - no breed identification yet.**

**Track B (understanding & vet help, Parts 8-10), built in parallel against mock Evidence
Packets ahead of Track A finishing: Part 9 (conversational triage) and Part 10 (vet
location services) are both complete.** Only Part 8 (the LLM verification agent) remains in
Track B, deliberately sequenced last since it's more valuable once a real classifier exists
to verify against. The two tracks join for real in Part 11.

You can already: upload a photo and see the dog found, outlined, and shown back to you (or
told specifically what was there instead); and, independently, go through a full
LLM-adaptive symptom conversation at `/triage` - front-loaded emergency screening, free-text
understanding grounded in a 60+ condition veterinary knowledge base (exact-match plus real
semantic search via local embeddings), and nearby-vet lookup - built and tested against a
choice of mock breed results until Track A's classifier is ready to plug in for real.

Measured on 45 labelled COCO photographs: dog/not-dog precision 1.000, recall 1.000, mean
mask IoU 0.870, ~0.25 s per photo. See `docs/part3_measurements.md`.

See `PROJECT_ROADMAP.md` for the full plan and `PROJECT_STATE.md` for current progress -
it is updated far more often than this file and is the authoritative source of truth.

---

## Quick start

```powershell
.\scripts\setup.ps1     # one time - environment, dependencies, migrations, GPU baseline
.\scripts\dev.ps1       # start backend + frontend (+ Ollama if installed)
```

Then open **http://localhost:5173**. The System status panel shows whether each dependency
is working.

**The first photo takes several seconds longer than the rest** - that is RT-DETR and
SAM 2.1 loading onto the GPU, and on a fresh clone also downloading (~250 MB, into
`backend/.cache/`, gitignored). Set `SSL_CERT_FILE` first or the download fails; see
Troubleshooting.

To verify everything at once:

```powershell
.\scripts\check.ps1
```

---

## Requirements

| | |
|---|---|
| OS | Windows 11 |
| Python | **3.12** (not 3.13, not the Microsoft Store 3.11 - see `docs/ARCHITECTURE.md` section 7) |
| Node | 20+ |
| GPU | NVIDIA with CUDA. Developed against an RTX 3060 Laptop, 6 GB |
| Ollama | Needed for the `/triage` conversation (Part 9) and, eventually, Part 8. `winget install Ollama.Ollama` |

## Ollama

Required for the triage conversation to do more than fall back to its deterministic-only
behaviour. `/health` reports its status.

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b-instruct-q4_K_M   # Part 9: question selection, explanations, extraction
ollama pull nomic-embed-text              # Part 9: semantic search over the condition knowledge base
```

**Not** `qwen2.5:7b-instruct-q4_K_M` for Part 9 - that's the documented target for Part 8's
future verification agent (`settings.ollama_model`), a separate, larger model
(`settings.triage_llm_model` is the one Part 9 actually uses). `qwen2.5:0.5b` was tried
first for Part 9 and measurably failed at free-text symptom extraction (missed clear
symptoms, hallucinated red flags on text describing none at all) - 3B is the smallest model
that measured reliably. See `PROJECT_STATE.md` §3.5.

Note from the Part 1 GPU benchmark: a 7B Q4 model needs ~5.2-5.6 GB and only ~5.6 GB is
usable on this card - it fits, barely, and only when no CV model is loaded. The two models
above together are under 2.5 GB and comfortable. See `HARDWARE_BASELINE.md`.

---

## Layout

| Path | What |
|---|---|
| `backend/app/cv/`, `pipeline/` | The CV domain (Track A): detection, segmentation, pose, appearance |
| `backend/app/triage/`, `vet/` | The reasoning domain (Track B): symptom ontology, red-flag rules, the LLM-adaptive conversation, the veterinary knowledge base + semantic retrieval, and vet clinic lookup |
| `backend/app/llm/` | Ollama client + the image-isolation guard - the one hard boundary between the two domains above |
| `backend/app/schemas/` | The Evidence Packet, triage, and vet-location contracts |
| `frontend/` | React + TypeScript + Vite UI |
| `shared/` | Generated JSON Schema - the cross-language contract |
| `scripts/` | setup, dev, check, certificates |
| `docs/` | Architecture notes |

## Key documents

| File | Purpose |
|---|---|
| `PROJECT_STATE.md` | **Start here.** Status, decisions, next step |
| `PROJECT_ROADMAP.md` | The 11-part development plan |
| `UI_SPEC.md` | Interface design and binding copy rules |
| `docs/ARCHITECTURE.md` | How the code is organised and why |
| `HARDWARE_BASELINE.md` | Measured GPU limits |
| `docs/quality_calibration.md` | Quality threshold confusion matrix (generated) |

---

## The one rule that matters

**The LLM never sees the image.** Breed identification comes from the computer-vision
pipeline; the LLM receives a structured Evidence Packet and verifies, reasons and
converses over it. This keeps every claim attributable to a named measurement, keeps
confidence calibrated, and lets the classifier be swapped without re-prompting anything.

It is enforced at type, runtime and test level. `backend/tests/test_llm_guard.py` is a
protected test - it must never be skipped or deleted. See `PROJECT_ROADMAP.md` section 1.1.

---

## Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest                          # everything (~640 tests)
.\.venv\Scripts\python.exe -m pytest -m protected             # invariant tests only
.\.venv\Scripts\python.exe -m pytest -m "not gpu and not network"  # skip real models + live external APIs
.\.venv\Scripts\python.exe -m pytest -m ollama                # the handful that call a real running Ollama
```

The CV models are **stubbed by default in every test** (`tests/conftest.py`), so the suite
never downloads weights or touches the GPU as a side effect. A test that wants the real
models opts out with `@pytest.mark.real_models` - see `tests/test_detection_integration.py`.

Test fixtures are generated, not committed as binaries:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\generate_fixtures.py
backend\.venv\Scripts\python.exe backend\scripts\calibrate_thresholds.py
```

The calibration script scores the quality thresholds against hand-labelled fixtures and
writes `docs/quality_calibration.md`. It exits non-zero on a false reject, or on a warning
emitted for a photo with nothing wrong with it.

**Quality thresholds are calibrated on synthetic images and remain provisional.** The 45
real photographs now in `fixtures/real/` are all *usable* ones, so they constrain false
rejects only. Add flawed real photos and re-run with `--real` to constrain the other side.

### Part 3: detection fixtures and measurement

```powershell
backend\.venv\Scripts\python.exe backend\scripts\fetch_detection_fixtures.py   # 45 COCO images + masks
backend\.venv\Scripts\python.exe backend\scripts\evaluate_detection.py         # writes docs/part3_measurements.md
backend\.venv\Scripts\python.exe backend\scripts\evaluate_detection.py --soak 50   # VRAM leak check
```

Re-run `evaluate_detection.py` after changing any detection or mask threshold. Thresholds
in this project are calibrated against measurements, never intuition.

## Troubleshooting

**`CERTIFICATE_VERIFY_FAILED` from pip, npm, or a model download.** Norton intercepts TLS
on this machine. Run `.\scripts\setup_certs.ps1`, then in the current shell:

```powershell
$env:SSL_CERT_FILE = "E:\IVP\certs\ca-bundle.pem"
$env:NODE_EXTRA_CA_CERTS = "E:\IVP\certs\ca-bundle.pem"
```

**"The analysis service is not responding" in the UI.** The backend is not running, is
still starting, or died. Check its window, then `.\scripts\dev.ps1`. (The Vite dev proxy
answers with a 502 in that situation, which the frontend translates into that sentence.)

**Vite starts on 5174 or 5175 instead of 5173.** An older dev server is still holding the
port. Close it, or `Get-NetTCPConnection -State Listen -LocalPort 5173` to find the owner.

**Inference is inexplicably slow.** Suspect a VRAM spill before anything else - this GPU
oversubscribes into system RAM instead of failing. Check `nvidia-smi`, and see
`docs/ARCHITECTURE.md` section 4.
