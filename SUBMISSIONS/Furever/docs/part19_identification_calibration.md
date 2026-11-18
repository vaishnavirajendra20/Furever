# Part 19 — identification benchmark and calibration

## Repository deliverables

The reproducible runner is `backend/scripts/benchmark_registry_matching.py`. Its JSONL
contract is documented by `evaluation/part19_manifest.schema.json`. It requires explicit
identity labels, reference/query splits, and provenance (`photographer` or
`capture_source`). A normal run requires at least two provenance sources; use
`--allow-single-source` only for a clearly labelled provisional run.

The calibration report generator is
`backend/scripts/calibrate_identification_thresholds.py`. Given a benchmark JSON report it
produces score bins, empirical correctness, and a descriptive Brier score. It never changes
the production policy automatically.

## Safety policy

Production matching remains `MATCH_THRESHOLD = 0.72` and `MATCH_MARGIN = 0.06` in
`backend/app/registry/matching.py`. A query below either boundary abstains. A false match is
an identity-safety failure, not an acceptable accuracy trade-off. Threshold changes require
the benchmark replay, calibration report, and protected matching tests.

## Error taxonomy

Part 19 uses the shared taxonomy in `docs/part16_error_taxonomy.md`: `ID-FM` (false
merge), `ID-FN` (false negative), `ID-ND` (non-dog accepted), and `ID-AMB` (ambiguous
candidate presented without confirmation). `ID-FM`, `ID-ND`, and `ID-AMB` are identity
safety failures; the required response is hold/abstain and human review, never an automatic
identity attachment.

## Evidence boundary

The existing DogFaceNet and Sibetan evidence is respectively single-source provisional and
multi-capture-source. Neither is an approved multi-photographer field evaluation. Therefore
this repository records the runner and calibration machinery without inventing a field
metric or promoting a new threshold. Part 22 remains the point for the approved field replay.

## Reproduction

```powershell
backend\.venv\Scripts\python.exe backend\scripts\benchmark_registry_matching.py `
  <manifest.jsonl> --root <dataset-root> --sweep --out <benchmark.json>
backend\.venv\Scripts\python.exe backend\scripts\calibrate_identification_thresholds.py `
  <benchmark.json> --out <calibration.json> --markdown <calibration.md>
```
