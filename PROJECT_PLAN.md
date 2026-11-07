# Furever — 8-part hackathon showcase plan

This is the new sequential build plan for the hackathon. Work starts at Part 1 and proceeds
through Part 8; completing Part 8 produces the final showcase app. Existing code from the
previous roadmap is baseline material to audit and reuse, not automatic completion of this
new plan. Read it together with `PROJECT_STATE.md`. The old 24-part roadmap is archival only.

## Product promise

Furever turns a street-dog photo into a shared, reviewable care passport. A person can find
or register a dog, see its history and provenance, record cautious visible observations, and
get a safe next action. Identity matching is advisory. Health output is observation-only.
The assistant never diagnoses, prescribes, gives dosage instructions, or receives raw images.

## Non-negotiable safety rules

- Never send image bytes, image paths, source URLs, or base64 to the LLM.
- Never convert disease labels into visible-sign labels or claim an unmeasured health metric.
- Use “visible observation,” “possible concern,” and “uncertain” language; never present a
  diagnosis as fact.
- Never prescribe medication or dosage.
- Deterministic red flags cannot be downgraded by model output.
- Identity matching remains advisory until human confirmation; false/uncertain matches abstain.
- “New dog,” “not a dog,” and “not enough evidence” are valid safe outcomes.
- Precise location is opt-in and public location is approximate.
- Use only synthetic/demo data for the hackathon presentation.

## Active final-showcase checklist

Every part below is a sequential gate. Do not move to the next part until the current part's
implementation, acceptance criteria, and verification are complete. Part 8 is the final
handoff after Parts 1–7 are complete.

### Part 1 — Environment and synthetic demo foundation

Goal: another AI or teammate can pull the repository and understand exactly how to run the
demo without private data or ignored model/data binaries.

- [x] Read `AGENTS.md`, `PROJECT_PLAN.md`, and `PROJECT_STATE.md`.
- [x] Confirm the repository, backend virtual environment, frontend dependencies, and
      synthetic profile file are present.
- [x] Keep large archives, photos, queues, and model weights out of Git.
- [x] Keep `evaluation/part17_demo_profiles.json` as the demo data source.

Acceptance: a fresh teammate knows what is safe to show and which commands verify the repo.

### Part 2 — Capture, preview, privacy, and duplicate-safe registration

Goal: a presenter can upload one dog photo and show exactly what will be saved before saving.

- [x] Photo validation, normalization, downscaling, and metadata-free storage work.
- [x] Preview shows the selected photo, dog-detection confidence, location choice, and the
      observation-only health boundary.
- [x] Final save requires explicit confirmation.
- [x] Exact canonical duplicates, including altered-EXIF repeats, cannot create a new passport.
- [x] An explicitly selected existing dog can receive the same photo as a follow-up sighting.
- [x] Errors are actionable: retry, choose another photo, or use an existing passport.

Acceptance: the demo can show preview → confirm → passport, and repeat-photo safety.

### Part 3 — Identity matching and safe decisions

Goal: the presenter can show same-dog continuity without pretending automatic identity is fact.

- [x] Candidate ranking, descriptor-version checks, threshold, and margin are enforced.
- [x] New/existing dog decisions are visible.
- [x] Human confirmation, rejection, conflict holding, merge/split audit, and correction paths
      remain available.
- [x] Same-dog follow-up resolves to the existing passport; different dog and non-dog cases
      abstain or reject instead of silently merging.
- [x] Identity benchmark/calibration reports remain conservative and clearly provisional.

Acceptance: the presenter can show match, uncertain/new dog, and non-dog outcomes.

### Part 4 — Passport, timeline, provenance, and follow-up history

Goal: the passport makes “what changed?” understandable.

- [x] Durable reference photos and sightings survive restart.
- [x] Timeline combines sightings, visible observations, care events, and veterinary history
      in chronological order.
- [x] Provenance filters distinguish community, AI observation, and veterinary records.
- [x] Observation status shows confirmed, disputed, resolved, monitoring, and escalation state.
- [x] Repeated observations compare previous/current evidence photos and confidence changes.
- [x] Approximate location and verification status remain visible without exposing precise GPS.

Acceptance: an unfamiliar presenter can open a passport and explain history, source, status,
and next action without presenting an unverified report as fact.

### Part 5 — Observation-only health language and escalation

Goal: serious concerns produce a safe action, never a diagnosis.

- [x] Health predictor abstains without an approved observation-only checkpoint.
- [x] Structured visible-sign taxonomy and evidence packets preserve quality, uncertainty,
      provenance, and review state.
- [x] Assistant receives structured observations only, never the image.
- [x] Diagnosis, prescription, dosage, and unsafe-delay language are blocked.
- [x] Deterministic red flags force urgent vet/rescue guidance and cannot be downgraded.
- [x] Demo wording clearly says possible concern / visible observation / not a diagnosis.

Acceptance: the presenter can show a cautious observation and serious-case escalation safely.

### Part 6 — Showcase UX and accessibility basics

Goal: the core journey is understandable and usable during judging.

- [x] Registry, identify, register, passport, timeline, and care-assistant routes are wired.
- [x] Retired private-pet routes redirect safely.
- [x] Loading, error, empty, retry, and success states are visible and actionable.
- [x] Keyboard focus, skip link, labels, live regions, and visible focus styles exist.
- [x] Narrow layouts stack controls without horizontal scrolling.
- [x] Run one local browser smoke through the showcase journey before presenting.

Acceptance: the local demo works at normal desktop size and a narrow viewport; the presenter
can recover from an error without restarting the app.

### Part 7 — Automated verification and bug gate

Goal: no known repository bug blocks the demo.

- [x] Protected safety suite passes.
- [x] Focused registry, timeline, duplicate, benchmark, and pilot-contract tests pass.
- [x] Ruff and mypy pass.
- [x] Evidence schema freshness passes.
- [x] Quality calibration passes without false rejects.
- [x] Clean Alembic migration and frontend production build pass.
- [x] `git diff --check` and Git state review pass.
- [x] Current full audit found no new repository failure; fix and rerun any affected gate if
      the final local rehearsal exposes a regression.

Required commands:

```powershell
backend\.venv\Scripts\python.exe -m pytest -m protected `
  --ignore backend/tests/test_triage_ollama_live.py `
  --ignore backend/tests/test_vet_live.py -q
backend\.venv\Scripts\python.exe -m pytest `
  backend/tests/test_registry_matching.py `
  backend/tests/test_registry_health_observations.py `
  backend/tests/test_part22_pilot.py `
  backend/tests/test_registry_models.py `
  backend/tests/test_benchmark_registry_matching.py -q
Push-Location frontend; npm run typecheck; npm run lint; npm run build; Pop-Location
.\scripts\rehearse.ps1
git diff --check
git status --short
```

Acceptance: all required deterministic commands pass; the known full unprotected Windows
TestClient/async hang is documented and is not treated as a fabricated pass.

### Part 8 — Final showcase rehearsal and handoff

Goal: after this part, the project is ready to showcase at the hackathon.

- [x] Start the local backend/frontend using the repository setup instructions.
- [ ] Rehearse the timed flow in `docs/part18_final_demo_script.md`:
      registry → identify/register → preview/confirm → passport → timeline → health wording
      → assistant → serious escalation → same-dog follow-up → different-dog abstention.
- [ ] Use only the synthetic profiles and approved local fixtures.
- [x] Confirm no secrets, real personal data, precise coordinates, private paths, or raw
      images are shown on screen.
- [x] State the three judging limitations: health is observation-only, field performance is
      unmeasured, and the demo uses synthetic data.
- [ ] Confirm the working tree is clean and the final commit is pushed for the other PC.
- [x] Record the rehearsal date/result in `PROJECT_STATE.md`.

Acceptance: an unfamiliar judge can follow the story in one sitting, see safe match/register
behavior, inspect care history, understand health limits, and see escalation. The repository
gate is complete; final Part 8 sign-off still requires the presenter to supply an approved
local dog-photo fixture and run the timed upload flow on the target PC. Once that gate is
checked, stop feature work for the hackathon and present the project.

## Inherited capabilities already included

The completed foundation includes: registry data model and legacy bridge; durable privacy-clean
media; dog detection and non-dog/multiple-dog rejection; descriptor-based matching and
calibration; human confirmation and audited conflict correction; registry search and passport;
sightings and approximate-location consent; visible-health taxonomy/evidence schema; safe
assistant and escalation; governance, moderation, privacy, rate limits, backups, recovery,
deployment rehearsal; timeline and provenance UI; anonymized pilot scorer; timed demo, judge
FAQ, architecture, safety one-pager, technical appendix, known limitations, and synthetic demo
profiles.

## Explicitly out of hackathon scope

Real multi-photographer field replay, veterinarian/rescue wording approval, target-device lab
accessibility certification, formal legal license approval, production deployment, uptime or
hardware claims, and a trained health checkpoint remain post-hackathon work. They must not
block a clearly labelled synthetic local demo or be represented as completed evidence.
