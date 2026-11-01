# Mendeley canine dataset audit

Checked 2026-11-01 after downloading the public CC BY 4.0 archive from the
[Mendeley dataset record](https://data.mendeley.com/datasets/5dbht54kw7/1).

## Archive audit

- Downloaded archive: `data/external/mendeley-5dbht54kw7/dataset-v1.zip`.
- The archive extracts successfully and is excluded from Git by the repository's
  `data/` ignore rule.
- Extracted content: 95 dog folders and 951 JPEG images.
- Most dog folders contain 10 images; one contains 11.
- `image_label.txt` contains labels for only 62 of the 95 dog folders; 33 folders have
  no source label.
- Existing labels are `Healthy`, `Bacterial_dermatosis`, `Fungal_infections`, and
  `Hypersensitivity_allergic_dermatosis`.

## Decision

The archive is a useful raw image source, but it is not an approved Part 8 manifest.
The disease categories must not be converted automatically into visible signs, and
the 33 unlabeled dog groups cannot be assigned labels by inference. A human annotator
must review the images using the Part 7 visible-sign vocabulary, with a second reviewer
checking a blinded overlap sample. The original disease label may remain provenance
metadata, but must not become a model target.

The source is therefore ready for re-annotation, not for training or a claimed health
metric. Until re-annotation, privacy review, reviewer agreement, and subject-group
splits are complete, Part 8 remains open and Part 9 must abstain.

## Prepared queue

The repository now provides `backend/scripts/prepare_mendeley_queue.py`, which created
the ignored private queue at `data/external/mendeley-5dbht54kw7/reannotation_queue.jsonl`.
It contains all 951 images, stable subject groups, license provenance, and the original
label only as non-target context. Run the existing local annotator against that queue;
do not copy `source_label_context` into a visible-sign annotation.
