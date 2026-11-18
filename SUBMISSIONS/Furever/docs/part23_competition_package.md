# Part 23 — competition package

The repository contains the complete presenter package for a short, safe demo:

- `docs/part18_final_demo_script.md` — timed six-to-eight-minute walkthrough.
- `docs/part17_demo_script.md` — compressed three-minute version.
- `docs/part17_judge_faq.md` — identity, health, privacy, and limitation answers.
- `docs/part17_safety_one_pager.md` — observation-only health and escalation boundary.
- `docs/part17_architecture.mmd` and `docs/part18_technical_appendix.md` — architecture and
  implementation detail.
- `docs/part18_submission_description.md` — competition-facing product description.
- `evaluation/part17_demo_profiles.json` — synthetic demo profile metadata only.
- `docs/part16_known_limitations.md`, `docs/part19_identification_calibration.md`, and
  `docs/part22_field_pilot.md` — limitations and evidence boundaries.

## Presenter safety rules

Use only the synthetic profiles and approved local fixtures. Say “visible observation” or
“possible concern,” never “diagnosis.” Present abstention, uncertain identity, and a rejected
non-dog as valid safety outcomes. Do not show private paths, coordinates, source images, or
unmeasured accuracy. The demo must end by stating that field performance and professional
wording review are still pending.

## License review boundary

The backend declares dependencies in `backend/pyproject.toml`; the frontend locks them in
`frontend/package-lock.json`. The project intentionally uses RT-DETR/Transformers rather than
an AGPL detector, and the source tree records model/data provenance in the relevant cards.
Before external distribution, a reviewer must export the resolved package license notices
from the exact environment and attach them to the release candidate. No dependency license
claim is inferred from an unpinned version range.
