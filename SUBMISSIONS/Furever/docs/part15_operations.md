# Part 15 operations baseline

Part 15 now exposes a lightweight local baseline without pretending that one developer
machine is a production capacity test.

- `GET /metrics` reports request count, error count, sample count, and p95 latency.
- `scripts/benchmark.ps1` performs repeated health requests and prints min/max/p95.
- Read-only GET requests retry once on a transient gateway failure. New sighting photos
  are stored in a browser-local IndexedDB queue while offline and retry when connectivity
  returns; the UI clearly labels them queued rather than saved. If browser storage is
  unavailable, the user is told to keep the photo and retry manually.
- Registry and sighting photos are downscaled in the browser to a 2048 px long edge when
  worthwhile, while the original file remains available in the file picker if optimisation
  is unsupported.
- `/health` continues to return HTTP 200 when optional services are unavailable; callers
  must inspect each dependency's `ok` field.
- The backend keeps model work behind the existing model manager, which releases models
  during shutdown rather than silently accumulating GPU allocations.
- SQLite backups use the SQLite backup API rather than copying a live database file:

```powershell
./scripts/backup.ps1
./scripts/restore.ps1 -Snapshot backups\ivp-YYYYMMDD-HHMMSS.db -ConfirmRestore
```

The restore command requires an explicit confirmation switch. The deployment rehearsal
also runs a clean Alembic upgrade, the integration-contract smoke check, and a health
probe before the frontend build is considered ready.

For a consistent registry recovery snapshot containing both database records and durable
reference media, use `backend/scripts/registry_snapshot.py`:

```powershell
python backend/scripts/registry_snapshot.py inspect --database backend/ivp.db --media-root data/registry-media
python backend/scripts/registry_snapshot.py backup --database backend/ivp.db --media-root data/registry-media --output backups/registry-snapshot
python backend/scripts/registry_snapshot.py restore --snapshot backups/registry-snapshot --database backend/ivp.db --media-root data/registry-media --confirm-restore
```

The inspect command reports missing media, unreferenced orphan files, and checksum
mismatches. Backup refuses to produce a snapshot with missing or corrupted referenced
media. Restore validates the manifest before replacing either target.

## Performance budget

These are demo acceptance budgets, not fabricated production capacity claims:

| Operation | Warm target | Honest fallback |
|---|---:|---|
| health/integration endpoint | p95 ≤ 500 ms | show service-unavailable guidance |
| registry profile/care summary | p95 ≤ 1 s | keep the passport shell and retry |
| photo matching | p95 ≤ 15 s | show model-unavailable/try-again state |
| chatbot turn | p95 ≤ 8 s | use deterministic triage fallback |

Photo matching and chatbot measurements depend on the local GPU and Ollama availability;
the benchmark script reports only what it actually measures and does not invent those
figures.

Run the baseline with the backend running:

```powershell
./scripts/benchmark.ps1 -Requests 20
Invoke-RestMethod http://127.0.0.1:8000/metrics
```

