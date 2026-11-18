# Furever — LaunchPad Hacks submission checklist

Audit date: 2026-11-18  
Hackathon: [LaunchPad Hacks](https://launchpad-hacks.devpost.com/)  
Submission deadline shown by Devpost: December 4, 2026 at 5:00 PM EST  

This folder is a source submission copy. Screenshots and videos are intentionally not
included, as requested. Replace the bracketed account/team fields before submitting.

## Devpost requirements

| Requirement | Status | What remains |
|---|---|---|
| Project name and short pitch | Prepared | Review the draft in `DEVPOST_DRAFT.md`. |
| Team members and eligibility | User action | Add the real team members and confirm every member is an eligible student above the legal age of majority. |
| Problem, users, solution, technology | Prepared | Copy the corresponding sections from `DEVPOST_DRAFT.md`. |
| Challenges and what was learned | Prepared as a draft | Personalize the bracketed contribution/learning notes. |
| Working demo or downloadable build | Needs final packaging | Run the setup and launcher rehearsal on the presentation machine, then upload the verified build or provide a demo link. |
| Setup instructions | Prepared | `README.md` and `SETUP.md` are included. |
| Screenshots | Intentionally not included | Add them later. |
| Demo video/walkthrough | Intentionally not included | Add it later if desired; a short video is encouraged by Devpost. |
| Source-code link | Prepared | Repository: `https://github.com/vaishnavirajendra20/Furever` |
| Third-party credits and AI disclosure | Prepared | Review `CREDITS_AND_DISCLOSURES.md`; confirm exact resolved-package notices before external release. |
| Hackathon versus pre-existing work | Requires confirmation | Use the repository history and complete the event-period contribution statement in `DEVPOST_DRAFT.md`. |
| Privacy check | Prepared for this copy | Runtime databases, private media, uploads, model weights, datasets, caches, and credentials were excluded. |

## What is included in this copy

- Current backend and frontend source, including the latest working-tree Pet Dog changes.
- Alembic migrations, tests, setup scripts, launcher source, architecture, safety, and
  limitation documents.
- `README.md`, `SETUP.md`, and `docs/COLD_START_PLAN.md` for a new machine or AI agent.
- The Devpost draft, credits/disclosure sheet, and upload manifest in this folder.

## Intentionally excluded

- `.git` history and GitHub metadata.
- Python virtual environment, Node modules, generated `dist`, launcher binaries, and caches.
- SQLite databases and runtime logs.
- `data/`, `models/`, `reference/`, `uploads/`, `documents/`, registry/private media, and
  downloaded model weights.
- Screenshots and videos.

## Final user actions before pressing Submit

1. Confirm the team, student eligibility, and the exact work completed during the event.
2. Run `scripts\setup.ps1` on the target Windows machine and then `scripts\check.ps1`.
3. Run `scripts\rehearse.ps1` on a clean temporary database.
4. Rehearse the core demo with synthetic data only: registry identification, uncertain
   match/abstention, passport/timeline, observation-only assistant wording, and escalation.
5. Verify the judging demo link/build remains accessible through November 25.
6. Add screenshots and, if desired, a 2–3 minute walkthrough video.
7. Review exact dependency/model/dataset licenses and publish the final source/build link.

## Safety statement for the submission

Furever is an observation-only decision-support prototype. It does not diagnose disease,
prescribe treatment, provide dosage instructions, silently merge identities, reveal private
owner details, or claim field accuracy that has not been measured. The public presentation
must use synthetic/demo data and explain these limitations.

