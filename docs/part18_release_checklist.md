# Part 18 — Final release checklist

## Release identity

- Product: Furever shared street-dog care registry
- Release candidate: `rc-1`
- Date: 2026-10-31
- Scope: Parts 1–17 working-tree implementation and documented demo package
- Data policy: synthetic demo profiles only; no real personal data is included

## Required checks

- [ ] Run `.\scripts\check.ps1` and record the result.
- [ ] Run `.\scripts\rehearse.ps1` on a clean database.
- [ ] Run the eight-step integrated scenario in `docs/part14_end_to_end.md`.
- [ ] Run the competition demonstration in `docs/part18_final_demo_script.md`.
- [ ] Confirm the browser/mobile accessibility checklist in `docs/part17_accessibility_checklist.md`.
- [ ] Confirm no source photo, image bytes, path, or base64 is sent to the LLM.
- [ ] Confirm the assistant uses cautious observation language and never diagnoses,
      prescribes, or gives dosage instructions.
- [ ] Confirm urgent red flags cannot be downgraded by model output.
- [ ] Confirm precise location is consent-gated and public output is approximate.
- [ ] Confirm synthetic fixtures are labelled and no field-performance claim is made.
- [ ] Review `KNOWN_LIMITATIONS.md` and `docs/part16_safety_signoff.md`.
- [ ] Review dependency and license notices before external distribution.

## Verification record

This file is intentionally a release checklist rather than a fabricated sign-off. Each
unchecked item must be completed on the target demonstration machine and dated by the
reviewer. Hardware-dependent latency, external photographer replay, and veterinary/rescue
wording review remain open until those checks are actually performed.

| Check | Result | Evidence/date | Reviewer |
|---|---|---|---|
| Automated regression | Pending target-machine run | — | — |
| Clean install rehearsal | Pending target-machine run | — | — |
| End-to-end scenario | Pending target-machine run | — | — |
| Accessibility/mobile pass | Pending target-machine run | — | — |
| Safety/privacy review | Internal artifacts present; final review pending | `docs/part16_safety_signoff.md` | — |
| License review | Pending final dependency export | — | — |

## Release decision

Do not publish or claim field accuracy until every required check has a dated result. A
release candidate may be demonstrated locally with the limitations above clearly stated.

