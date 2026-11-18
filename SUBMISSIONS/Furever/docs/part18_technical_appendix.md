# Part 18 — Technical appendix

## Runtime

- Backend: FastAPI, SQLAlchemy, Alembic, SQLite for local demonstration
- Frontend: React, TypeScript, Vite
- Vision: dog detection and crop validation plus advisory appearance retrieval
- Assistant: structured observation contract with deterministic safety filters and optional
  local Ollama support
- Operations: PowerShell setup, backup/restore, clean migration rehearsal, and bounded
  request metrics

## Data flow

`photo → quality/dog validation → advisory candidates → human confirmation → registry dog →
sighting/care event → structured observation → safe assistant/escalation`

Images stay in the vision boundary. The assistant receives validated fields such as visible
sign, confidence, image quality, urgency, provenance, and approximate location only.

## Safety and privacy controls

- identity matches can abstain and require confirmation;
- unknown, new-dog, and insufficient-evidence outcomes are preserved;
- red-flag urgency cannot be downgraded;
- diagnosis, prescription, and dosage language is rejected;
- precise location requires consent and public output is rounded;
- audit and provenance records are append-only where required;
- synthetic demo data is separate from field claims.

## Reproducibility

Read `PROJECT_STATE.md`, run `.\scripts\setup.ps1`, then `.\scripts\check.ps1` and
`.\scripts\rehearse.ps1`. The target machine must record any environmental exception in
the release checklist rather than silently omitting a failed check.

