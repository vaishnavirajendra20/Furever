# KNOWN LIMITATIONS — Dog Health AI Application (N085/N091)

**Task 3.6 deliverable** (`PROJECT_STRUCTURES.txt` section F.6): unsupported OCR cases, model
limitations, unresolved issues, and future improvements. Generated 2026-10-22.

This application is **decision support, not a diagnosis** and not a substitute for a
veterinarian. The limitations below are recorded so no capability is overstated.

## 1. Document scanning and OCR

- **Handwriting quality is the main ceiling.** Clearly printed and cleanly handwritten
  prescriptions extract reliably; ambiguous handwriting is flagged for owner review rather
  than auto-accepted. Critical medication fields that stay ambiguous are kept `unconfirmed`
  and are never activated as a verified prescription.
- **Multi-page documents** are preserved as one `VisitDocument` per page (Task 3.2 is
  image-only OCR); a single combined PDF is not produced.
- **Unsupported layouts.** Documents with no explicit diagnosis, or an unrelated document
  (not a prescription/vet record), are handled by leaving the absent fields missing and by
  the document-to-dog mismatch guard — but heavily non-standard or table-heavy layouts may
  extract poorly and require manual correction.
- **No fabricated data.** Unknown fields remain missing; they are never invented (Rule 5).

## 2. Local AI models

- **The LLM is the 3B model, not the 7B target.** `qwen2.5:3b-instruct-q4_K_M` is used for
  triage question selection, explanation and free-text symptom extraction. It is reliable on
  the tested sentences but a smaller model — free-text extraction is the weakest link and can
  miss an unambiguous symptom. The deterministic red-flag engine is the safety floor, not the
  LLM, so a miss there does not lower urgency below the deterministic floor.
- **The LLM never sees the image** (by design — `app/llm/guard.py`). This is a capability
  boundary, not a defect: all image claims come from the CV pipeline.
- **Breed classification** is calibrated with open-set rejection, but the out-of-distribution
  rejection set and the real-world photo set remain smaller than the project's own target
  (~200 real photos). The 86.8% top-1 figure is on the held-out test split, not an
  uncontrolled real-world claim.
- **Body-proportion / posture measurement (inherited Part 4) is deferred** — it is
  code-complete but does not yet measure reliably on real photos. It is not on the critical
  path because breed ID reads pixels directly.

## 3. Data model and records

- **Differential diagnoses are not written to the visit** — the visit model has no such
  field; they stay in the extraction's own JSON, correctly kept out of the confirmed
  `diagnosis`.
- **Verification statuses are manual flags**, not automated identity/KYC checks. A
  veterinarian's `identity_verification_status`/`clinic_verification_status` and a visit's
  `verification_status` record the owner's/operator's claim of provenance, not an independent
  verification.
- **Owner-reported outcomes are not clinical evidence.** The effectiveness summary is
  explicitly "owner-reported only", shows its sample sizes, and refuses to summarize below a
  minimum sample — it is never presented as proven effectiveness, and no ranking of
  veterinarians is produced.

## 4. Privacy and scope

- **Single-user, local-first.** Data lives in a local SQLite database and local files; there
  is no cloud sync or multi-owner sharing beyond the individual dog profiles.
- **Review anonymization is structural, not absolute.** Public reviews strip `dog_id` and
  `visit_id`, but a review is marked `from_recorded_visit`, which reveals that a visit was
  recorded for some dog — deliberately, to preserve provenance, but it is not full anonymity.
- **Vet clinic lookup requires network access** (OpenStreetMap Nominatim/Overpass) and is
  rate-limited to honour the providers' usage policies; it is not an offline feature.

## 5. Environment verification gap

- **This working copy does not include the full runtime** — the backend virtual environment,
  the trained model weights (483 MB), and the Ollama LLM are not present on the machine where
  the master-prompt tasks were completed. All **logic-layer** tests run and pass here (388
  tests); the **ML inference** (CV breed ID, OCR, LLM extraction/triage) is covered by tests
  that require that stack and were verified on the original development machine. See
  `TEST_REPORT.md` §1 and §5 for the exact split. Nothing in this project claims local
  inference that was not verified there.

## 6. Future improvements

- Expand the OOD/rejection set and gather the ~200-photo real-world breed set (the two
  completion criteria deliberately left open pending real photos).
- Revisit body-proportion/posture measurement with a rework rather than a re-tune (the Part 4
  decision).
- Unify the triage LLM and the (not-yet-built) verification agent on one model if a bake-off
  justifies it.
- Add automated identity verification for veterinarians if ever multi-owner/deployed.
- Consider a combined-PDF export for multi-page document scans.
