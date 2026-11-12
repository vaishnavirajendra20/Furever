# Identity and private-record migration contract

This document closes Part 1 of `PROJECT_PLAN.md`. It is the implementation contract for
moving from the legacy one-dog-per-login model to owner accounts with multiple private dog
profiles while preserving the separate shared street-dog registry.

## Target identities

```text
OwnerAccount
  credentials, account settings, membership/access
       |
       +-- PrivateDog (one owner, many profiles)
              |
              +-- private records, photos, assistant sessions, lost cases

RegistryDog
  public code, shared sightings, community evidence, aliases, followers
```

`PrivateDog` and `RegistryDog` are different identity types. A photo match, a lost report,
or a first-finder naming claim must never create an implicit ownership link between them.
Any future reviewed link must be explicit, audited, and permission-checked.

## Current legacy inventory

The current `dogs` row is both a credential identity and a private dog profile. The new
owner migration must account for these consumers before removing or repurposing it:

| Area | Current dependency | Part 2+ target |
|---|---|---|
| Authentication | `backend/app/api/dogs.py`, `dogs/security.py` | owner token plus selected private-dog context |
| Profile | `dogs/models.py`, `dogs/schemas.py` | `OwnerAccount` and `PrivateDog` |
| Assistant | `api/triage.py`, `services/triage_service.py`, `assessments/context.py` | selected `PrivateDog`; separate `RegistryDog` branch remains |
| Assessments | `assessments/models.py`, `api/assessments.py` | `private_dog_id` ownership scope |
| Medication | `medications/models.py`, `api/medications.py` | `private_dog_id` ownership scope |
| Visits | `visits/models.py`, `api/visits.py`, `visits/storage.py` | `private_dog_id` and private storage partition |
| Documents/scans | `scans/*`, `extractions/*`, related APIs/storage | `private_dog_id` ownership scope |
| Mood | `moods/models.py`, `api/moods.py` | `private_dog_id` ownership scope |
| Veterinarian records | `veterinarians/models.py`, `api/veterinarians.py` | `private_dog_id` ownership scope |
| Registry bridge | `registry/models.py`, `api/registry.py` | retain only as an explicit legacy compatibility link |

The inventory was generated from the current source with:

```powershell
rg -l 'ForeignKey\("dogs\.id"|\.dog_id|dog_id' backend/app
```

## Route ownership matrix

| Route family | Access now | Target access | Identity context |
|---|---|---|---|
| `/registry/*` search, report, passport | public for read/report; contributor auth for review | unchanged | `RegistryDog` |
| `/find-dog`, `/report` | public | unchanged | transient upload → `RegistryDog` |
| `/dogs/*` | legacy authenticated dog | compatibility only during migration | legacy `Dog` |
| `/my-dogs/*` | not yet implemented | owner authentication required | `OwnerAccount` + selected `PrivateDog` |
| `/private-dogs/*` | not yet implemented | owner/member authorization required | `PrivateDog` |
| `/lost/*` | not yet implemented | owner authentication for create/manage; public-safe read | `LostDogCase` → `PrivateDog` |
| `/found/*` | not yet implemented | public submission; limited follow-up | `FoundReport` and advisory candidates |
| `/triage/*` shared path | public when registry-scoped | public registry or owner/member private context | exactly one of `RegistryDog` / `PrivateDog` |
| `/visits`, `/medications`, `/scans`, `/assessments`, `/moods`, `/veterinarians` | legacy dog auth | owner/member plus selected private dog | `PrivateDog` |

Public street-dog reporting must not redirect to owner login. Private records must never be
resolved from a caller-supplied dog id without checking owner/member access and the selected
private-dog context.

## Migration sequence

1. Create `owner_accounts` and `private_dogs` with a nullable, unique `legacy_dog_id` bridge.
2. Backfill one owner and one private dog for every existing legacy `dogs` row. Copy only
   password hashes/salts and profile values; no plaintext credential exists to copy.
3. Add owner authentication and a private-dog selector while retaining legacy routes.
4. Add `private_dog_id` to each private record table and backfill it through the bridge.
5. Change private APIs and storage paths to enforce `OwnerAccount`/member → `PrivateDog`.
6. Verify parity and isolation, then deprecate legacy dog login after an explicit release
   decision. Do not drop the bridge in the same migration that introduces it.

Each step must have an Alembic migration and a focused rollback/rehearsal. A downgrade must
remove only the new bridge/tables and must not delete or rewrite legacy dog records.

The current local owner token is HMAC-signed and expires after seven days. Client logout
removes it locally; server-side revocation and password-reset delivery remain production
identity-provider work and must be completed before public deployment. Caregiver access is
an explicit `private_dog_members` row with a role and never requires sharing the owner's
password.

## Assistant and generated-contract boundary

The owner/private-dog migration changes authentication and persistence context, not the
Evidence Packet image boundary. `shared/evidence_packet.schema.json` and generated frontend
types remain unchanged until a later part intentionally changes the evidence contract. Any
new private assistant context must still pass structured fields through the existing LLM
guard; image bytes, paths, URLs, and base64 are forbidden.

## Expanded Pet Dogs Part 1 audit — 2026-11-12

The previous contract remains the compatibility baseline. The expanded plan adds a visible
Pet Dogs portfolio, owner-confirmed AI breed provenance, a unified pet timeline, mood history,
veterinary collaboration, reminders, a compact Dog missing entry point, and profile-bound
assistant context. These are target requirements for Parts 2-9; their presence in this
contract does not claim that implementation is complete.

### Current source inventory and target decision

The following inventory was reproduced from the current source with `rg` and is the Part 1
decision for every legacy dog-scoped consumer:

| Current consumer | Current identity | Target identity/owner | Required migration decision |
|---|---|---|---|
| `api/dogs.py`, `dogs/models.py`, `dogs/security.py` | legacy `Dog` is both login and pet | `OwnerAccount` → `PrivateDog` | keep compatibility routes during migration; new owner token selects an authorized PetDog |
| `assessments/models.py`, `api/assessments.py` | `Assessment.dog_id` → `dogs.id` | `PrivateAssistantCheck.private_dog_id` for new pet flow; legacy bridge for old rows | preserve legacy assessments, expose new pet checks by PetDog, never cross profiles |
| `medications/models.py`, `api/medications.py` | legacy dog-scoped medication | PetDog medication record | add/maintain PetDog ownership scope and provenance; do not expose publicly |
| `visits/models.py`, `api/visits.py`, `visits/storage.py` | legacy dog-scoped veterinary visits and files | PetDog veterinary records and private media | migrate record ownership and storage partition; separate owner-entered summary from vet-authored report |
| `scans/*`, `extractions/*`, related APIs | legacy dog-scoped documents and extracted data | PetDog documents/extractions | preserve bridge, migrate ownership, keep source/provenance and private storage |
| `moods/models.py`, `api/moods.py` | legacy dog-scoped mood entries | PetDog mood entries and chart data | migrate to PetDog scope; do not infer mood from photos or assistant output |
| `veterinarians/*`, `api/veterinarians.py` | legacy dog/vet records | authorized veterinarian ↔ PetDog collaboration | require explicit access; timeline labels source and verification |
| `api/triage.py`, `services/triage_service.py`, `assessments/context.py` | legacy dog or selected private context | exactly one of PetDog, RegistryDog, lost/found context, or anonymous | use owner token for PetDog; include bounded authorized records and recent vet rule; never send image bytes |
| `registry/*`, `api/registry.py` | shared registry identity plus legacy bridge | `RegistryDog` | retain as public/community domain; any legacy link is explicit and audited |
| `api/owners.py`, `frontend/src/pages/PrivateDogPage.tsx` | current internal `PrivateDog` implementation | visible `Pet Dog` portfolio | retain internal compatibility names only; update visible copy and add target fields/flows |
| `api/lost_found.py`, `LostDogCase` | owner case or public found report | PetDog-owned lost alert → advisory candidate | no ownership transfer, automatic merge, or private contact disclosure |

### Route and permission ownership matrix

| Route/UI family | Anonymous/public | Owner/caregiver | Veterinarian | Identity and visibility |
|---|---|---|---|---|
| `/registry`, `/registry/dogs/*`, `/report`, `/find-dog` | read/search/report/match as allowed | optional contributor actions | public/shared data only | `RegistryDog`; approximate locations and provenance |
| `/found-report` and public lost-alert reads | submit found evidence and safe follow-up | no private account required for submission | no automatic access | `FoundReport` and public-safe `LostDogCase` fields |
| `/owner-login`, `/my-dogs`, `/my-dogs/:dogId` | no access to pet records | owner token; invited caregivers by role | only if separately authorized | selected `PetDog`; private portfolio, photos, timeline, reminders, mood, lost case |
| Pet profile creation/edit and primary photo | no access | owner/member according to capability | no implicit edit | `OwnerAccount` → one `PetDog`; owner-confirmed fields are distinct from AI suggestions |
| Pet photo analysis | no access to private result | owner/member for selected pet | no implicit access | private analysis session; structured output only, no assistant image bytes |
| Pet Timeline and mood chart | no access | owner/member | authorized vet read as permitted | PetDog-scoped records with source, verification, and visibility labels |
| `Vet visit completed` and veterinary reports | no access | owner can enter a summary | authorized vet can add a report | PetDog veterinary record; original text retained; AI summary never becomes diagnosis |
| `/triage?privateDogId=*` | rejected without owner authorization | selected PetDog owner/member token | authorized vet may view saved history if policy allows | Pet assistant; bounded profile/history/recent vet context |
| `/triage` registry/lost/found modes | allowed within context | optional where applicable | public-safe context only | `RegistryDog`, `LostDogCase`, `FoundReport`, or anonymous; no ownership decision |
| `/owners/private-dogs/*/lost-cases` | no create/manage; public-safe alert read only | owner controls create/update/recover | no implicit control | `LostDogCase` tied only to one PetDog |
| passwordless street-dog follow links | follow/revoke self where token permits | no owner account required | no private access | `RegistryDog` follower/subscription; revocable and non-editing |

### Required data-flow rules

```text
Pet profile creation
  OwnerAccount → PetDog profile fields + private photo
  private photo → metadata-safe storage + image analysis session
  AI breed clue → owner review → confirmed breed OR remains uncertain

Pet assistant
  selected PetDog + owner/member authorization
    → profile + bounded private records + recent veterinary relevance filter
    → observation-only triage context
    → PrivateAssistantCheck saved to the same PetDog timeline

Lost and found
  PetDog → owner-selected public fields → LostDogCase
  FoundReport + eligible evidence → advisory candidate
  human review/confirmation → safe relay notification
  never automatic ownership, recovery, or RegistryDog merge

Community street dog
  anonymous report/search/follow → RegistryDog
  first verified naming proposal → audited canonical name
  later contributions → aliases/corrections, not arbitrary renaming
```

### Part 1 verification evidence

- `PROJECT_PLAN.md` now contains the expanded ten-part Pet Dogs and community implementation
  plan, all acceptance gates, and the full rehearsal journey.
- `docs/COLD_START_PLAN.md` now restates the requirements, strict order, safety checks,
  verification commands, and cross-PC handoff process.
- The source inventory above was regenerated with `rg` across `backend/app` and `frontend/src`.
- `OwnerAccount`, `PrivateDog`, `PrivateDogMember`, private photo/care/reminder records,
  lost cases, and profile-bound assistant checks already exist as baseline implementation;
  Parts 2-9 must still verify and extend them for the expanded requirements.
- The current public registry remains separate from owner PetDog records.
- The health predictor remains abstaining and no disease label is treated as a visible sign.
- The current working tree was checked with `git diff --check`; no Git commit or push was made.

## Part 1 completion evidence

- `backend/app/accounts/models.py` defines `OwnerAccount` and `PrivateDog`.
- Migration `a7b8c9d0e1f2` creates both tables and backfills legacy rows.
- `backend/tests/test_owner_private_dog_foundation.py` covers one-owner/many-dogs and the
  legacy bridge.
- Existing public registry and legacy login routes remain behaviorally unchanged.
- Owner login tokens expire after seven days; caregiver access is role-labelled and
  owner-controlled.
- The next implementation gate is Part 2: owner authentication, private-dog selection, and
  account-isolation tests.
