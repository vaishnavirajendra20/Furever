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
