# Furever Street-Dog Care Registry — Product Contract

**Status:** Phase 1, Part 1 baseline. This contract defines the intended product for the 18-part plan.

## Product brief

Furever is a shared, permission-aware care registry for street dogs. People photograph a dog, review likely matches or register a new dog, and build a care history from sightings and records. Computer vision provides supporting observations; it does not establish identity. AI health support is cautious decision support, not diagnosis. People confirm identity and qualified professionals confirm veterinary records. Serious or uncertain concerns are escalated to a veterinarian or rescue organization.

A registry profile represents a **dog identity**, not a human login. A dog may be registered without a contributor account. A contributor is a person who submits information about one or more dogs.

## Domain glossary

| Term | Meaning |
|---|---|
| Registry dog | Shared record for one believed street-dog identity, independent of a person's login. |
| Contributor | Person, or permitted anonymous submitter, who contributes a sighting or observation. |
| Sighting | Time-and-place report that a dog was observed; it may include a photo and notes. |
| Observation | Reported or machine-produced fact with its source and confidence where applicable. |
| Medical record | Care-related record with provenance, timestamp, and verification status. |
| AI assessment | Machine-generated decision-support result, explicitly unconfirmed and not a diagnosis. |
| Veterinarian-confirmed record | Veterinary care information attributed to a veterinary source, with verification state. |
| Rescue organization | Organization authorized to coordinate care and receive relevant escalations. |

## Existing features: disposition

| Existing area | Decision |
|---|---|
| Dog detection, segmentation, quality, pose, appearance, and breed classifier | Retain. Attach results to sightings/candidate registry dogs; breed is supporting metadata, never identity. |
| Current `dogs` profile and login | Adapt. Separate human contributor identity from registry dog identity; plan migration before changing record ownership. |
| Visits, medications, assessments, scans, OCR | Retain and adapt to registry identities with provenance, timestamps, verification state, and audit history. AI assessments remain distinct from veterinary records. |
| Symptom triage, red-flag logic, vet lookup | Retain with existing safety boundaries; connect to a dog only in explicit, confirmed context. |
| Breed as identity / automatic profile merge | Retire. A match is advisory and cannot silently merge records. |
| Private-pet-first framing | Retire in favor of a shared street-dog care passport. |

## Access boundaries

These are product boundaries; authorization implementation and tests are later work.

| Role | Boundary |
|---|---|
| Public viewer | Sees fields explicitly designated public. Precise location and contributor details are private by default. |
| Contributor | Submits sightings/observations and sees own submission status. Contribution grants no ownership or right to alter verified records. |
| Volunteer | Reviews assigned sightings, candidate matches, and coordination details needed for assigned work. |
| Veterinarian | Adds or confirms veterinary records when authority is established; changes remain attributable and auditable. |
| Administrator | Manages accounts, moderation, access, and corrections through attributable, audited actions. |
| Rescue organization | Coordinates assigned cases and receives necessary escalations under an explicit grant. |

Anonymous sighting submissions may be supported, subject to abuse controls. Anonymous submitters receive no privileged record access.

## Data ownership and provenance

- The registry dog is the shared subject; no contributor owns that identity by creating it.
- The submitter remains the source of their report. Contributions record source, time, and verification state.
- A sighting or AI result never becomes a verified medical fact automatically.
- Only an authorized veterinary workflow can mark a veterinary record as confirmed; corrections preserve prior values in an audit trail.
- Candidate matches require human confirmation. Rejections and conflicts remain reviewable.
- Location is minimized and shown at reduced precision by default; precise location requires an explicit need and permission.
- Access, retention, correction, and deletion rules must preserve safety and audit needs and be defined before deployment.

## Safety and initial threat model

### Invariants

1. The LLM receives validated structured observations only: no raw images, paths, bytes, base64, or direct image access.
2. AI is decision support, not diagnosis; it must not prescribe medication, provide dosage instructions, or replace a veterinarian.
3. Deterministic red-flag logic sets the minimum urgency; an LLM cannot downgrade it. Serious or uncertain cases are escalated to qualified professionals.
4. Visual-health outputs describe visible signs and uncertainty, not definitive disease.
5. Unknown, uncertain, and new-dog outcomes are valid; identity matches remain advisory until human confirmation.

| Threat | Initial control / follow-up |
|---|---|
| False match or malicious merge | No silent merge; show evidence and alternatives, require confirmation, audit merge/split (Parts 4–5). |
| False medical history | Preserve provenance and verification; separate AI assessments from veterinary records; restrict confirmation privileges. |
| Precise-location exposure | Coarsen public locations, gate precise access, minimize retention, audit privileged access. |
| Spam or misleading submissions | Rate limits, reporting, moderation, duplicate review, attributable admin actions (Part 13). |
| Account takeover or cross-role access | Separate human and dog identities; enforce server-side record authorization; test role matrix (Parts 2, 13). |
| Unsafe AI answer | Keep safety floor, image isolation, output filtering, uncertainty, and protected safety tests. |
| Photo/document leakage | Validate uploads, restrict storage access, minimize retention, avoid exposing file paths/metadata. |

## Architecture contract

```mermaid
flowchart LR
  Person[Contributor / volunteer / veterinarian / rescue] --> UI[React mobile-first UI]
  UI --> API[FastAPI API and authorization]
  API --> Registry[(Registry dogs, aliases, sightings)]
  API --> Records[(Care records and provenance)]
  UI --> Ingest[Photo ingestion and consent]
  Ingest --> CV[CV: detect, segment, describe, match]
  CV --> Evidence[Validated structured observations]
  Evidence --> API
  Evidence --> Reasoning[Rules and text-only LLM]
  Reasoning --> API
  API --> Escalation[Vet / rescue referral]
```

Registry identity, contributor identity, and care records are separate concepts. CV processes pixels; the reasoning layer receives only validated structured observations. Part 2 defines concrete entities and authorization; later refinements must be recorded.

## Vertical-slice acceptance contract: photo → match/register → profile

1. A person submits a dog photo with clear consent and location handling.
2. The system returns photo observations and ranked candidate registry dogs, or “no confident match / new dog.” Breed is not identity evidence.
3. The person can confirm a candidate, reject candidates, or register a new registry dog. No automatic merge occurs.
4. The profile records the sighting with source, timestamp, verification state, and privacy-appropriate location.
5. A different contributor sees only public fields; precise location and contributor details remain restricted.
6. AI and veterinary information is labeled by source and verification status; no output claims diagnosis.

This is an acceptance contract for later implementation, not a claim the flow is already built.
