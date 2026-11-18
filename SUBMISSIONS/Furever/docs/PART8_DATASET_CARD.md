# Part 8 — Visible-health dataset card and operating policy

## Status

The repository contains the validator, split checker, and local annotation CLI. It does
not contain an approved health-image collection, so the measured-health path is deferred.
The release-safe fallback is active: no health model metric is reported and the Part 9
predictor abstains.

## Intended data

The collection is for observation-only screening of visible signs in street dogs. It must
include healthy negatives, confusing lookalikes, multiple coat colours, lighting and camera
conditions, occlusion, street backgrounds, and more than one image per subject where
consent permits. Subject groups—not filenames—are the unit of split isolation.

## Required manifest fields

`backend/scripts/health_dataset.py` validates metadata-only JSONL records containing a
content SHA-256, source and license references, pseudonymous subject group, privacy flag,
quality fields, healthy-negative status, and visible-sign annotations. GPS, image paths,
person metadata, and other precise location or identity fields are rejected.

## Annotation policy

Annotators record only what is visibly present: the Part 7 signs (`hair_loss`, `redness`,
`crusting`, `scaling`, `wound`, `swelling`, `discharge`, `eye_change`, `ear_change`,
`visible_parasite`, `body_condition_concern`, and `mobility_posture`). They do not record a
diagnosis, treatment, medication, dosage, or certainty beyond bounded annotation confidence.
Low-quality or ambiguous images remain eligible for an explicit abstention/insufficient-
evidence label in the future annotation schema; they must not be forced into a positive
class. Each sign may include a normalized `region` (`x`, `y`, `width`, `height`) and a
short neutral `neutral_note`; regions must stay within 0–1 image coordinates. A confusing
lookalike records the visible sign and neutral evidence, never a disease name.

The local workflow is:

1. Prepare a private queue containing local `image_path` values plus provenance.
2. Run `python backend/scripts/annotate_health_dataset.py queue.jsonl manifest.jsonl`.
3. Review the metadata-only manifest and run `python backend/scripts/health_dataset.py manifest.jsonl --split splits --check-splits splits`.
4. Review a blinded overlap sample with `annotator_agreement` before freezing the manifest.

The output manifest never contains the local image paths.

## Provenance, licensing, and privacy

Every image needs a source identifier, a usable license or written consent reference, and
a pseudonymous subject group. Private/consented images remain outside Git and outside any
public demo package. Public releases contain only approved metadata and synthetic examples.
No face, person, GPS, or exact capture location metadata is retained in the manifest.

## Split and quality gates

Exact content duplicates are rejected. Each subject group must occur in only one of train,
validation, or test. Splits are deterministic (seed 7) and must be frozen before model
selection. Class counts, quality coverage, provenance, licensing, and annotator agreement
are reviewed before training. Missing data is a release blocker, not a reason to invent a
metric.

## Current limitation

No approved labelled health-image set is present in this repository as of 2026-11-01.
Online review found public candidates, but none currently provides an approved,
observation-only manifest with verified provenance, privacy, subject grouping, and reviewer
sign-off. That measured-data path is intentionally deferred. The current release remains
safe because the predictor abstains and no health metric is claimed.
