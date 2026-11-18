# Furever — credits and disclosures

Review this sheet before external distribution. It is intentionally conservative: exact
resolved dependency licenses should be exported from the final environment rather than
inferred from broad version ranges.

## Software and frameworks

- Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic, HTTPX, Structlog, Pillow,
  NumPy, OpenCV, SciPy, scikit-image, scikit-learn, Transformers, Hugging Face Hub, timm,
  RapidOCR, ONNX Runtime, pytest, Ruff, and mypy. See `backend/pyproject.toml`.
- React, React DOM, React Router, TypeScript, Vite, `@vitejs/plugin-react`, JSON Schema to
  TypeScript, and oxlint. See `frontend/package.json` and `frontend/package-lock.json`.
- Ollama is optional local infrastructure for the bounded assistant path; the model is not
  included in this package.

## Data and model provenance

- The repository documents public dataset sources and reproduction instructions in
  `docs/SHARED_DATASETS.md`.
- Mendeley canine skin data is documented as a raw re-annotation candidate only; source disease
  labels are not used as visible-sign model targets.
- DogFaceNet/Sibetan and optional YT-BB-Dog resources are documented for identity benchmarking.
- Stanford Dogs is documented for the breed-data pipeline.
- Local CV model weights, downloaded archives, datasets, caches, private queues, and private
  photos are not included in this submission copy.

## AI assistance disclosure

The project used AI-assisted development and review. The final Devpost page should name the
tools used by the team and describe how humans reviewed, tested, and accepted the generated
code or text. Do not claim that AI assistance authored the project independently.

Suggested disclosure to verify:

> We used AI coding assistance for implementation support, debugging, documentation drafts,
> and test planning. Team members reviewed the changes, made product and safety decisions,
> ran verification, and remain responsible for the submitted work.

## Pre-existing work disclosure

Complete this with the team's truthful account of what existed before October 16, 2026 and
what was built during LaunchPad Hacks. The Devpost rules require this distinction. The current
Git history is evidence for review, not a substitute for the team's statement.

## Privacy and safety disclosure

- Do not upload real owner contact details, exact locations, credentials, private pet photos,
  local databases, or runtime logs to Devpost.
- Use synthetic/demo profiles and approved local fixtures for the public demo.
- Furever provides observation-only decision support and does not diagnose, prescribe, provide
  dosage instructions, or replace veterinary care.
- Street-dog matching and lost/found similarity are advisory and require human confirmation.

