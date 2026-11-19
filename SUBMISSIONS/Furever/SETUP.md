# SETUP — Furever hackathon showcase

For automatic setup and launch, run `powershell -NoProfile -ExecutionPolicy Bypass -File
.\START-HERE.ps1` from this folder. Missing prerequisites are installed using winget.
The custom `models/breed_classifier/convnext_tiny_finetuned.pt` must be transferred separately
from the original workstation; it is not downloaded automatically. The later legacy comment
about all CV weights downloading automatically does not apply to this custom checkpoint.

This file documents installation, configuration, model setup, and instructions for running
the project.

The inherited computer-vision application already has a full setup guide in `README.md`
(requirements, local services, GPU baseline, and troubleshooting). This file extends it
with configuration details. Read `AGENTS.md`, `PROJECT_STATE.md`, `PROJECT_PLAN.md`, and
`docs/COLD_START_PLAN.md` before making changes.

## 1. Prerequisites

| Requirement | Version / notes |
|---|---|
| OS | Windows 11 |
| Python | **3.12** (not 3.13, not the Microsoft Store 3.11) |
| Node | 20+ |
| GPU | NVIDIA + CUDA (developed on an RTX 3060 Laptop, 6 GB) |
| Ollama | for triage conversation + OCR interpretation (see §5) |

## 2. One-time setup

```powershell
.\scripts\setup.ps1      # environment, dependencies, database migrations
.\scripts\setup_certs.ps1  # if pip/npm/model downloads fail with CERTIFICATE_VERIFY_FAILED (Norton TLS)
```

`setup.ps1` creates the backend virtual environment (`backend/.venv`, Python 3.12), installs
the Python and Node dependencies, and applies the Alembic migrations. Model weights are
downloaded lazily into `backend/.cache/` on first use (gitignored).

## 3. Configuration

Configuration lives in `backend/app/config.py` (`Settings`), populated from environment
variables with the `IVP_` prefix (or a `.env` file at the repo root). Defaults target local
single-user development.

Parts 2 and 3 add these settings — set them in `.env` for any non-development use:

| Setting | Purpose |
|---|---|
| `IVP_AUTH_TOKEN_SECRET` | signs the bearer tokens issued at dog login (Task 2.1). The committed default (`dev-insecure-secret-change-me`) is for development only — a real deployment **must** set a secret, or tokens are forgeable. |
| `IVP_DATABASE_URL` | defaults to `sqlite:///<repo>/ivp.db`. |
| `documents_dir` | durable storage for preserved veterinary visit documents (Task 2.3) — never swept, unlike `uploads/`. |
| `IVP_REGISTRY_MEDIA_DIR` | durable registry reference/evidence photos — keep this on persistent storage and separate from `IVP_DATA_DIR`. |
| `IVP_REGISTRY_MEDIA_ORPHAN_TTL_SECONDS` | age before an unreferenced durable registry photo may be removed by the repair/cleanup command (default: 86400). |
| `IVP_PRIVATE_PET_MEDIA_DIR` | durable private-pet photo root; keep it separate from public registry media and ephemeral uploads. |
| `IVP_TRIAGE_LLM_MODEL` | `qwen2.5:3b-instruct-q4_K_M` — the optional local model used by the symptom conversation. |
| `IVP_EMBEDDING_MODEL` | `nomic-embed-text` — semantic retrieval over the condition knowledge base. |
| `breed_checkpoint_path` | `models/breed_classifier/convnext_tiny_finetuned.pt` — the trained classifier checkpoint. |

## 4. Database migrations

Migrations run through Alembic (never `create_all()`). The inherited care tables — dogs,
visits, visit documents, medications, assessments, extractions, scans, and veterinarian
reviews/outcomes — are all applied by:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## 5. Model setup

```powershell
# CV weights (RT-DETR, SAM 2.1, ViTPose+, ConvNeXt-Tiny) download automatically on first use,
# into backend/.cache/. Set SSL_CERT_FILE first (see §2) or the download fails.

# Local LLM (Parts 2/3 triage + OCR interpretation):
ollama pull qwen2.5:3b-instruct-q4_K_M   # question selection, explanations, extraction
ollama pull nomic-embed-text             # semantic search over the knowledge base
```

The OCR component uses RapidOCR (PaddleOCR PP-OCR on ONNX Runtime) — installed as a Python
dependency by `setup.ps1`; its models are bundled/auto-fetched by the library.

## 6. Running

```powershell
.\scripts\dev.ps1      # backend (8000) + frontend (5173) + Ollama (if installed)
```

Open **http://localhost:5173**. The System status panel shows whether each dependency is
working. The first photo is slower than the rest (CV models loading onto the GPU).

To verify everything at once:

```powershell
.\scripts\check.ps1
```

## 7. Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest                # everything (~640 tests)
.\.venv\Scripts\python.exe -m pytest -m protected   # the invariant safety suites (never skipped)
.\.venv\Scripts\python.exe -m pytest -m "not gpu and not network"  # skip real models + live APIs
```

See `TEST_REPORT.md` for what was actually verified where. On a machine without the full
stack (no venv/weights/Ollama), the self-contained logic tests run with
`pytest tests/ --noconftest --continue-on-collection-errors`; the CV/LLM/OCR tests then
report collection errors for the missing dependencies rather than running.

## 8. Troubleshooting

See `README.md` "Troubleshooting" for the common issues (Norton `CERTIFICATE_VERIFY_FAILED`,
analysis service not responding, Vite port collision, VRAM spill slow inference).
