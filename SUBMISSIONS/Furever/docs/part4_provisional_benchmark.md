# Part 4 provisional re-identification benchmark

Generated from the public DogFaceNet 224-resized dataset, downloaded from Zenodo record
`10.5281/zenodo.12578449`. The dataset provides identity folders and multiple images per
identity, but it does not provide photographer metadata; this is therefore a **single-source
provisional** benchmark, not the final multi-photographer gate.

Manifest: 100 known identities with one reference and one query each, plus 20 held-out
identities as `dog_id: null` new-dog queries (220 manifest rows, 120 queries).

Command:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\benchmark_registry_matching.py `
  part4_dogfacenet_manifest.jsonl --root reference --allow-single-source --sweep `
  --out part4_dogfacenet_results.json
```

## Measured results

| Metric | Result |
|---|---:|
| Rank-1 accuracy | 0.890 |
| Rank-5 accuracy | 0.990 |
| False matches at `0.72 / 0.06` | 1 |
| Known-query abstention rate at `0.72 / 0.06` | 0.500 |
| New-dog rejection rate | 1.000 (20/20) |
| Mean query latency | 21.91 ms |
| P95 query latency | 26.072 ms |

The threshold sweep found zero false matches at threshold `0.85`, with rank-1 `0.890`,
rank-5 `0.990`, new-dog rejection `1.000`, and known-query abstention `0.900`. That
trade-off is too abstention-heavy to promote as the production threshold without the
required multi-photographer evaluation.

## Decision

Keep the production threshold at `0.72` and margin `0.06` until a labeled multi-source
manifest is available. Do not present these provisional figures as field accuracy.
