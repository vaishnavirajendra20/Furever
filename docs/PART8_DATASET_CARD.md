# Part 8 — Skin and visible-sign dataset card

## Scope

This pipeline stores metadata and annotations, not photographs. It is designed for the
Part 7 visible-sign taxonomy and supports healthy negatives and confusing lookalikes. A
health label is a visible observation, never a disease label.

## Data sources and licensing

Every image must have a `source_id`, source URL or collection record, license name, license
proof/reference, and permitted use. Public images are accepted only when the license allows
the intended academic use. Contributor or commissioned images require recorded consent and
must be marked `private=true`; their local path or URL is never exported to the Evidence
Packet or public manifests. Unknown licensing is rejected.

## Annotation fields

Annotations are JSON Lines. Each record contains an immutable `image_id`, a content hash,
source/provenance, dog context, quality metadata, one or more Part 7 signs, and a stable
`subject_group_id`. The group ID prevents images of the same dog or near-duplicate capture
from crossing train/validation/test boundaries.

Each sign includes `present`, confidence, and an optional normalized region. Healthy negatives
use an empty sign list with `healthy_negative=true`. A confusing lookalike records the visible
sign and a short neutral note; it does not receive a disease name.

## Quality and privacy policy

Reject records with missing provenance, unknown licensing, missing content hash, raw GPS,
face/person metadata, or an unapproved public path. Record blur, lighting, occlusion, coat
visibility, and view quality. Do not infer a negative label when the relevant body region is
not visible. Remove EXIF and retain only the minimum context needed for subgroup analysis.

## Split policy

Splits are deterministic, seeded, and grouped by `subject_group_id`. Exact content hashes and
duplicate groups must remain in one split. The test manifest is frozen by version and is not
regenerated in place; a changed test set receives a new version.

## Evaluation record

Before model selection, produce counts by sign, healthy-negative status, quality band, coat
visibility, lighting, and source. Report missing/unknown values. Annotator agreement is
reported on a reviewed overlap sample. A baseline measurement is required before Part 9;
this pipeline does not claim model accuracy by itself.
