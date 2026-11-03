# Baseline release checklist — final validation deferred to Part 24

This checklist records the previous 18-part baseline gate. It is not the final release
sign-off anymore: the merged roadmap in `PROJECT_PLAN.md` has 4 phases and 24 parts, and
the complete human validation must run after Part 24. Keep these results as baseline
evidence, then rerun or extend them against the improved implementation.

## Release identity

- Product: Furever shared street-dog care registry
- Release candidate: `rc-1`
- Date: 2026-10-31
- Scope: Previous Parts 1–18 baseline implementation and documented demo package
- Data policy: synthetic demo profiles only; no real personal data is included

## Required checks

- [ ] Complete the merged improvement roadmap Parts 2–24, recording each result in
      `PROJECT_STATE.md` before final sign-off.

- [x] Run `.\scripts\check.ps1` and record the result: **826 passed, 9 skipped, 11 deselected**;
      protected suite **126 passed**; lint, types, schema, and frontend build passed.
- [x] Re-run the reliability gate after the merged roadmap changes: protected suite **126
      passed**, Ruff/mypy/schema/frontend checks passed, and clean migration/frontend
      rehearsal passed. The full unprotected pytest command hangs during Windows
      TestClient/async setup before reporting results; this exception is recorded in
      `PROJECT_STATE.md` and no live-service or hardware claim is made.
- [x] Run `.\scripts\rehearse.ps1` on a clean database: **passed** through migration head
      `a6b7c8d9e0f1` and frontend production build.
- [x] Verify the eight-step integrated contract in `docs/part14_end_to_end.md`: **passed**;
      temporary backend smoke check reported all **8 steps**.
- [ ] Run the competition demonstration in `docs/part18_final_demo_script.md` with the
      presenter’s approved synthetic photos and demo profiles.
- [ ] Complete the target-browser/mobile accessibility checklist in
      `docs/part17_accessibility_checklist.md`. Local browser smoke passed for registry,
      identify, register, keyboard focus, labels, and existing-dog controls; 200% zoom,
      screen-reader, and phone-viewport checks still require the target browser.
- [x] Confirm no source photo, image bytes, path, or base64 is sent to the LLM: protected
      guard tests passed.
- [x] Confirm the assistant uses cautious observation language and never diagnoses,
      prescribes, or gives dosage instructions.
- [x] Confirm urgent red flags cannot be downgraded by model output: protected safety suite
      passed.
- [x] Confirm precise location is consent-gated and public output is approximate: registry
      privacy tests and browser controls passed.
- [x] Confirm synthetic fixtures are labelled and no field-performance claim is made.
- [x] Review `KNOWN_LIMITATIONS.md` and `docs/part16_safety_signoff.md`.
- [ ] Review dependency and license notices before external distribution.

## Verification record

This file is intentionally a release checklist rather than a fabricated sign-off. Each
unchecked item must be completed on the target demonstration machine and dated by the
reviewer. Hardware-dependent latency, external photographer replay, and veterinary/rescue
wording review remain open until those checks are actually performed.

| Check | Result | Evidence/date | Reviewer |
|---|---|---|---|
| Automated regression | Pass: 826 passed, 9 skipped, 11 deselected; protected 126 passed | 2026-10-31, `scripts/check.ps1` | Codex |
| Clean install rehearsal | Pass: clean Alembic upgrade and frontend build | 2026-10-31, `scripts/rehearse.ps1` | Codex |
| End-to-end scenario | Pass: 8-step integration contract smoke check | 2026-10-31, `scripts/seed_demo.ps1` | Codex |
| Accessibility/mobile pass | Browser AX smoke pass; target zoom/screen-reader/phone pass pending | 2026-10-31, local preview | Target reviewer |
| Safety/privacy review | Automated controls pass; external wording review remains open | 2026-10-31, `docs/part16_safety_signoff.md` | Target reviewer |
| License review | Pending final dependency export | — | — |

## Release decision

Do not publish or claim field accuracy until Parts 2–24 are complete and the remaining
target-browser, reviewer, pilot, safety, and license checks have dated results. The
baseline is suitable for local development/demo work only, with its limitations clearly
stated.

