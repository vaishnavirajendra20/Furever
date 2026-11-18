# Furever — Devpost draft

## Project name

Furever

## Short pitch

Furever helps communities maintain continuity of care for street dogs while giving owners
a private, multi-pet workspace for photos, timelines, veterinary records, reminders, and
observation-only AI care support.

## Problem

Street dogs are often photographed and helped by many different people, but their sightings,
care history, and possible health concerns are fragmented. At the same time, a household's
Pet Dogs need a private place for their own photos, medical context, reminders, veterinary
records, and questions without being exposed in a public registry.

## Intended users

- Community members finding, reporting, or following a street dog.
- Pet Dog owners managing several separate pet profiles.
- Invited caregivers and authorized veterinarians collaborating on one Pet Dog.
- Rescue or veterinary supporters who need cautious, provenance-labelled information.

## Solution

Furever separates the shared Community Registry from authenticated Pet Dogs. Community
members can identify a street dog, add sightings, follow a dog with a revocable passwordless
link, and report a found dog without creating an owner account. Owners use password-protected
accounts containing multiple isolated Pet Dog profiles.

Each Pet Dog can have a profile, birthday, replaceable primary photo, multiple private photos,
AI appearance/breed observations, a unified timeline, mood observations, reminders, veterinary
records, an owner-entered `Vet visit completed` summary, a compact `Dog missing` flow, and a
pet-scoped AI assistant. New Pet Dog photos are compared against that Pet Dog's own references;
substantially different images pause for user confirmation rather than being silently accepted
as the same dog.

The assistant receives structured, provenance-labelled observations and authorized records,
not raw image bytes, paths, URLs, or base64. It uses deterministic red-flag screening and
observation-only guidance. It does not diagnose, prescribe, give dosage instructions, or
replace a veterinarian.

## Core functionality demonstrated

1. Search the shared street-dog registry and identify a dog by text or photo.
2. Upload a clear photo with camera/file fallback and receive visible progress and abstention
   states when evidence is insufficient.
3. Review an advisory match, provenance-labelled passport, sightings, and timeline.
4. Create/sign into a Pet Dog account containing multiple independent Pet Dog profiles.
5. Add private Pet Dog photos, run AI observations, and review identity-consistency warnings.
6. Ask the selected Pet Dog's care assistant using bounded profile and recent care context.
7. Demonstrate the safe lost/found bridge: similarity is advisory and never transfers ownership
   or reveals private contact details.

## Technologies

- React, TypeScript, and Vite frontend.
- FastAPI, SQLAlchemy, Alembic, and SQLite local backend.
- Local computer-vision pipeline for dog validation, image quality, appearance evidence, and
  advisory retrieval.
- Optional local Ollama support for bounded question selection/explanation.
- PowerShell setup and verification scripts plus an optional Windows launcher.

## What was built during the hackathon

Complete this section with the team's truthful event-period contribution. The repository
history shows active work beginning after the hackathon opened, but Git history alone cannot
establish each participant's personal contribution.

Suggested wording to verify and edit:

> During LaunchPad Hacks we consolidated the community street-dog registry and the Pet Dogs
> portfolio into a working local prototype. We implemented profile-scoped private records,
> camera/file photo intake, advisory visual matching with explicit abstention, the unified pet
> timeline, veterinarian collaboration, recent-context assistant support, passwordless community
> tracking, lost/found safety boundaries, responsive UI states, and a reproducible Windows setup.

## Challenges

- Keeping public street-dog records separate from private owner and veterinary information.
- Making visual matching useful without turning an uncertain similarity score into an automatic
  identity or ownership decision.
- Providing helpful AI context while preventing raw images and unsafe medical claims from
  reaching the assistant.
- Designing a local-first demo that remains reproducible without committing model weights,
  downloaded datasets, private photos, or credentials.

## What we learned

Personalize this section before submission. The intended learning points are:

- Abstention and human confirmation are product features, not failures, for visual identity.
- Provenance and authorization must travel with every record in a care workflow.
- A bounded observation-only assistant is safer and easier to explain than an unrestricted
  medical chatbot.
- Reproducible setup instructions and clean data boundaries matter as much as the demo UI.

## Limitations

- This is a local prototype, not a production deployment or field-validated identity system.
- Health output is observation-only; no trained health checkpoint or disease diagnosis is claimed.
- Target-device screen-reader, 200% zoom, and phone-lab certification remain presentation gates.
- Real multi-photographer field replay and professional wording review remain future work.
- The local demo requires Windows setup, model preparation, and optionally an NVIDIA GPU/Ollama.

## Demo and source

- Demo/build link: `[ADD VERIFIED DEMO URL OR DOWNLOAD LINK]`
- Source: `https://github.com/vaishnavirajendra20/Furever`
- Setup: `README.md` and `SETUP.md` in the source package.
- Credits/disclosures: `CREDITS_AND_DISCLOSURES.md`.

