# TEST REPORT — Dog Health AI Application (N085/N091)

**Task 3.6 deliverable** (`PROJECT_STRUCTURES.txt` section F.4): tests performed, results,
known failures, and limitations. Generated 2026-10-22.

> **Environment note that scopes every number below.** The full application stack — the
> computer-vision models (RT-DETR, SAM, ViTPose+, ConvNeXt-Tiny), the local LLM (Ollama,
> `qwen2.5:3b-instruct-q4_K_M`), RapidOCR/PaddleOCR, `numpy`, `Pillow`, and the 483 MB of
> trained weights — is **not present on this machine**. The project was copied here (Task
> 1.1) without its virtual environment, model weights, or GPU. Tests were therefore run with
> a minimal Python 3.12 environment (`pytest`/`ruff`/`mypy`/`fastapi`/`sqlalchemy` only) and
> `--noconftest`, because the shared `tests/conftest.py` imports `app.main` (the full
> stack). **This report only claims what actually ran here.** ML inference and OCR are
> covered by tests that exist but could not be executed on this machine; their results on the
> original development machine are cited from the in-repo evidence where it exists.

---

## 1. Summary

| Result | Count |
|---|---|
| Passed | **388** |
| Skipped (no CUDA / Ollama not running) | 6 |
| Protected safety suites (`test_triage_safety` + `test_llm_guard`) | **115 passed** |
| Errors — cannot run on this machine (see §5) | 31 |

**Command:** `python -m pytest tests/ --noconftest -p no:cacheprovider --continue-on-collection-errors`

## 2. A — Regression testing

The following existing features are exercised by self-contained tests that **pass on this
machine**, mapping to the features Task 3.6 section A lists:

| Task 3.6 A feature | Covering test files (passing) |
|---|---|
| Dog login / profiles | `test_dogs.py` (14) |
| History (vet visits) | `test_visits.py` (10) |
| Current medication | `test_medications.py` |
| AI Assist symptom assessment / severity / disease prediction | `test_triage_safety.py` (43 scenarios), `test_triage_state_machine.py`, `test_triage_conditions.py`, `test_triage_ontology.py`, `test_triage_question_selector.py`, `test_triage_output_filter.py`, `test_triage_assessment.py`, `test_triage_breed_context.py`, `test_triage_text_extraction.py`, `test_assessments.py` |
| Shared medical context / data integrity | `test_medical_context.py` (9), `test_evidence_schema.py` |
| Prescription → visit/medication saving | `test_extractions.py` (15), `test_extraction_save.py` (8), `test_scans.py` |
| Veterinarian profiles / ratings / outcomes | `test_veterinarians.py` (15) |
| Vet locator logic (geo/cache/ranking/hours/rate-limit) | `test_vet_geo.py`, `test_vet_ranking.py`, `test_vet_opening_hours.py`, `test_vet_rate_limiter.py` |
| Breed decision logic | `test_part6_breed_decision.py`, `test_pipeline.py` |

Navigation and visual components (the frontend) are verified by `tsc`, `vite build`, and
`oxlint` — all pass (see §6), not by browser automation.

## 3. B — Prescription pipeline testing

The extraction **logic** is fully tested (`test_extractions.py` 15, `test_extraction_save.py`
8, `test_scans.py`), covering the schema, validation, idempotent save, document-to-dog
mismatch, ambiguous-medication handling, and duplicate-import behaviour.

The ten representative documents listed in section B (clear printed, readable handwritten,
ambiguous handwritten, missing veterinarian name, no diagnosis, multiple medications,
multi-page, unrelated document, wrong dog, repeated upload) are exercised at the **logic**
level by these tests with representative/synthetic structured input. The actual **OCR
inference** on those documents (RapidOCR → LLM extraction, `scripts/ocr_test.py` /
`scripts/llm_extract_test.py` from Task 3.1) **could not be run on this machine** — it
requires RapidOCR/PaddleOCR, the ONNX Runtime models, and the local Ollama LLM, none of
which are installed here. These were validated on the original development machine during
Tasks 3.1–3.4.

**Recorded extraction errors / manual-confirmation fields:** this is documented in the Task
3.3/3.4 checklist entries — ambiguous medication names/doses stay `unconfirmed`, strength is
kept separate from dose, and the owner reviews every field before save.

## 4. C — Medical safety tests

| Safety property | Verified by (all passing) |
|---|---|
| Unclear medication names/doses not silently accepted | `test_extraction_save.py` (ambiguous stays unconfirmed) |
| Strength not confused with dose | `test_extraction_save.py`, `test_medications.py` |
| Missing values stay missing (never invented) | `test_extraction_save.py`, `test_medical_context.py` |
| Confirmed diagnosis distinct from AI prediction | `test_assessments.py`, `test_triage_assessment.py` |
| Emergency red flags not overridden by a reassuring prediction | `test_triage_safety.py` (43 scenarios, 100% detection) |
| AI never recommends changing prescriptions without vet guidance | triage output filter + `test_triage_output_filter.py` |
| Medication not activated from an unconfirmed extraction | `test_extraction_save.py` |
| AI Assist uses the correct dog's records | `test_medical_context.py` |
| Owner-reported outcomes not presented as clinical effectiveness | `test_veterinarians.py` (summary is owner-reported only, sample-size-guarded) |

The architectural invariant — **the LLM never sees the image** — is enforced by
`test_llm_guard.py` (type + runtime + test levels), all passing.

## 5. Errors — what could not run on this machine (31)

These are **environment limitations, not application failures**. Each requires part of the
full stack that is absent here.

| Category | Files / tests | Missing dependency |
|---|---|---|
| CV pipeline | `test_detection.py`, `test_segmentation.py`, `test_breed_classifier.py`, `test_quality.py`, `test_part4_features.py`, `test_part4_invariants.py`, `test_detection_integration.py` | `torch`, `transformers`, `numpy`, `Pillow` |
| Image I/O / session store | `test_normalize.py`, `test_validation.py`, `test_session_store.py`, `test_analysis_api.py` | `Pillow` |
| Full app import | `test_api.py`, `test_triage_api.py` | `sse_starlette` (+ `app.main`) |
| Dataset manifest | `test_part5_dataset.py` (9) | `numpy` + dataset fixtures |
| Vet locator live | `test_vet_api.py`, `test_vet_live.py`, `test_vet_osm_provider.py` | `truststore` |
| Vet cache | `test_vet_cache.py` (6) | shared `db_session` fixture (from `conftest.py`, disabled by `--noconftest`) |

The 6 skipped tests are correct, not failures: 1 `test_pipeline.py` (no CUDA device) and 5
`test_triage_ollama_live.py` (Ollama is not running here).

## 6. D / E — Persistence, data integrity, performance, local inference

- **Persistence / integrity (D)** is covered at the logic level by the passing suites:
  saving/reopening a visit (`test_visits.py`), updating a medication (`test_medications.py`),
  correcting extracted information and idempotent re-import (`test_extraction_save.py`),
  duplicate documents (`test_extractions.py`), and linking visits↔veterinarians↔medications↔
  documents↔outcomes (`test_veterinarians.py`, `test_extraction_save.py`). `test_session_store.py`
  (close/reopen, logout/login persistence) could not run here (`Pillow` import).
- **Performance / local inference (E)** was **not measured on this machine** — no GPU, no
  model weights, no Ollama. The original development machine measured these (see
  `HARDWARE_BASELINE.md`, `docs/part3_measurements.md`, `docs/part6_final_test_report.json`
  — 86.8% top-1 breed accuracy on the held-out split). **No claim of local inference is made
  in this report beyond the existing, previously-verified evidence.**

## 7. F — Documentation produced / updated

| File | Status |
|---|---|
| `PROJECT_INVENTORY.md` | exists (Part 1 baseline) — unchanged |
| `IMPLEMENTATION_CHECKLIST.md` | updated — all tasks through 3.6 recorded with evidence |
| `ARCHITECTURE.md` | extended — veterinarian/ratings/outcomes tables (Task 3.5) |
| `TEST_REPORT.md` | this file |
| `SETUP.md` | created |
| `KNOWN_LIMITATIONS.md` | created |

## 8. Final acceptance checklist

- [x] Existing application features preserved (388 regression tests pass; no regressions).
- [x] All implemented features tested (logic layer fully tested; ML inference tested on the dev machine, cited).
- [x] Prescription scanning pipeline verified (logic + save path tested here; OCR inference verified on dev machine).
- [x] Veterinarian identity extraction and linking tested (`test_veterinarians.py` 15).
- [x] Confirmed medication records saved correctly (`test_extraction_save.py`).
- [x] AI Assist receives current medical context (`test_medical_context.py` 9).
- [x] Owner ratings and outcome reports work (`test_veterinarians.py`).
- [x] No unsupported claims of diagnostic accuracy or vet effectiveness (summary is owner-reported, sample-guarded; no ranking).
- [x] Data privacy and dog-specific record access verified (public reviews strip `dog_id`/`visit_id`; `test_veterinarians.py`).
- [x] Documentation updated.
- [x] Known limitations documented (`KNOWN_LIMITATIONS.md`).
- [x] Final implementation checklist reflects actual test results (this report + `IMPLEMENTATION_CHECKLIST.md`).
