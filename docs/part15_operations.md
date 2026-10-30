# Part 15 operations baseline

Part 15 now exposes a lightweight local baseline without pretending that one developer
machine is a production capacity test.

- `GET /metrics` reports request count, error count, sample count, and p95 latency.
- `scripts/benchmark.ps1` performs repeated health requests and prints min/max/p95.
- `/health` continues to return HTTP 200 when optional services are unavailable; callers
  must inspect each dependency's `ok` field.
- The backend keeps model work behind the existing model manager, which releases models
  during shutdown rather than silently accumulating GPU allocations.

Run the baseline with the backend running:

```powershell
./scripts/benchmark.ps1 -Requests 20
Invoke-RestMethod http://127.0.0.1:8000/metrics
```

