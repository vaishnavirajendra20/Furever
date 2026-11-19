# Furever — Shared Street-Dog Care Registry

## One-command setup on a new Windows PC

Open PowerShell in this extracted folder and run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\START-HERE.ps1
```

The script installs missing Python 3.12, Node and Ollama through winget, installs project
dependencies, migrates the database, builds the frontend, pulls the assistant models, starts
services and opens the website. Internet access, download time and Windows installation
approvals may be required. It stops on failed native commands. It does not run the full test
suite against the application database.

The custom trained checkpoint does **not** download automatically. Transfer the trusted
original `convnext_tiny_finetuned.pt` to `models/breed_classifier/` inside this folder.
Alternatively pass `-ModelSource 'C:\path\convnext_tiny_finetuned.pt'` to the script.
Without it, the website can start but public photo identification and breed analysis are not
ready. Other pretrained CV components may download on first use. A photo smoke test is still
required to verify this PC's inference hardware. See `SETUP.md` for detailed configuration.

Upload a street-dog photo, find or register a reviewable identity, preserve shared care
history, record cautious visible observations, and escalate serious cases to professional
support.

**This is decision support, not a diagnosis, and not a substitute for a veterinarian.**

> **New to this project?** Read `PROJECT_STATE.md` first. It says what is built, what is
> decided, and what the next step is.

---

## Status

**Implementation status:** The repository is now following a new sequential 10-part plan
for private owner accounts, multiple private dog profiles, the shared street-dog registry,
camera capture, lost/found workflows, and the observation-only assistant. The prior
eight-part hackathon showcase is archival baseline evidence. `PROJECT_PLAN.md`,
`PROJECT_STATE.md`, and `docs/COLD_START_PLAN.md` are authoritative for future work.

You can already use the shared registry flow: open the Community Registry, identify a
street dog, register a sighting, open a care passport, view provenance-labelled history,
and ask the passport-aware care assistant. The assistant is safety-oriented decision
support, not a diagnosis or prescription service. Retired private-dog routes redirect to
the registry.

Measured on 45 labelled COCO photographs: dog/not-dog precision 1.000, recall 1.000, mean
mask IoU 0.870, ~0.25 s per photo. See `docs/part3_measurements.md`.

See `PROJECT_PLAN.md` and `PROJECT_STATE.md` for the full plan and current progress.

### Hackathon cold start

The committed demo input is metadata-only: `evaluation/part17_demo_profiles.json`. It does
not contain private photos, model weights, or downloaded datasets. On a fresh Windows
checkout:

```powershell
.\scripts\setup.ps1       # one-time environment, dependencies, and migrations
.\scripts\dev.ps1         # start the local backend and frontend
.\scripts\check.ps1       # run the repository verification gate
```

Open `http://localhost:5173` and use only approved synthetic/local fixtures during a
presentation. Never commit `data/`, `models/`, `uploads/`, `documents/`, or model/cache
artifacts; these paths are intentionally ignored and must be regenerated locally.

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
| Ollama | Optional for the passport-aware care assistant (Part 11); deterministic fallback remains available. `winget install Ollama.Ollama` |

## Ollama

Required for the triage conversation to do more than fall back to its deterministic-only
behaviour. `/health` reports its status.

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b-instruct-q4_K_M   # Part 11: question selection and explanations
ollama pull nomic-embed-text              # Part 11: semantic search over care guidance
```

**Not** `qwen2.5:7b-instruct-q4_K_M` unless the target hardware supports it. The 3B model
is the documented local choice because the smaller 0.5B model missed clear free-text
symptoms and hallucinated red flags in earlier testing. The deterministic fallback remains
the safe path when Ollama is unavailable. See `PROJECT_STATE.md`.

Note from the Part 1 GPU benchmark: a 7B Q4 model needs ~5.2-5.6 GB and only ~5.6 GB is
usable on this card - it fits, barely, and only when no CV model is loaded. The two models
above together are under 2.5 GB and comfortable. See `HARDWARE_BASELINE.md`.

---

## Layout

| Path | What |
|---|---|
| `backend/app/cv/`, `pipeline/` | Detection, segmentation, descriptors, quality gates, and evidence generation |
| `backend/app/triage/`, `vet/` | Symptom ontology, red-flag rules, safe conversation, veterinary guidance, and clinic lookup |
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
| `PROJECT_PLAN.md` | The authoritative 10-part implementation plan |
| `docs/COLD_START_PLAN.md` | Cross-PC and new-AI resume instructions |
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
protected test - it must never be skipped or deleted. See `PROJECT_PLAN.md` and
`PROJECT_STATE.md` for the current part's safety boundary.

---

## One-click Windows launcher

Build the desktop launcher with the .NET 8 SDK:

```powershell
.\scripts\build-launcher.ps1
```

Then double-click `dist\Furever\Furever.exe`. It applies database migrations, starts
Ollama when installed, starts the FastAPI backend and Vite frontend, waits for readiness,
and opens Furever in the browser. Right-click the Furever tray icon to reopen the site,
open logs, or stop the stack cleanly. Keep the generated executable inside the project
folder (or its `dist\Furever` folder) so it can locate `backend` and `frontend`.

Logs are written to `%LOCALAPPDATA%\Furever`.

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
