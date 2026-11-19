# Furever upload manifest

This is the contents and boundary of the prepared source package.

## Included

- Application source: `backend/`, `frontend/`, `shared/`
- Setup and verification: `scripts/`, `README.md`, `SETUP.md`
- Windows launcher source: `launcher/`
- Product, architecture, safety, dataset, model, and limitation documents
- Current project plan/state and cold-start handoff documents
- Devpost draft, checklist, credits, and this manifest

## Excluded by design

- Git metadata (`.git/`)
- Python/Node environments and caches
- Model weights and downloaded model configuration
- Datasets, archives, benchmark photos, generated fixtures, and private queues
- SQLite databases, uploads, logs, private pet media, registry media, and credentials
- Compiled launcher/frontend output
- Screenshots and videos

## Verification commands for the recipient

Automatic setup and launch (Windows with winget):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\START-HERE.ps1
```

Supply the trusted custom checkpoint separately at
`models/breed_classifier/convnext_tiny_finetuned.pt`; the script reports it if missing.
First-use CV model loading and a real photo smoke test are still required.

From this package root on Windows PowerShell:

```powershell
.\scripts\setup.ps1
.\scripts\check.ps1
.\scripts\rehearse.ps1
```

Then use either:

```powershell
.\scripts\dev.ps1
```

or build and run the Windows launcher:

```powershell
.\scripts\build-launcher.ps1
```

The setup scripts regenerate excluded environments, migrations, caches, and model assets
locally. Never add those generated outputs to the Devpost source upload.

