# AI/developer handoff

Read this file before changing dataset, model, health, benchmark, or evaluation code.
The repository is shareable through Git, but large data and model binaries are intentionally
ignored. Pulling the repository does not download them.

## Current project state

- Read `PROJECT_STATE.md` for the authoritative current part and completion ledger.
- Read `PROJECT_PLAN.md` for acceptance criteria.
- Parts 1–8 and Phase 1 are complete as repository deliverables.
- The active hackathon plan has 8 sequential parts; the new plan starts at Part 1 and the
  current position is Part 1. Existing code is baseline material to audit, not automatic
  completion of the new plan. Use `docs/HACKATHON_RELEASE_SCOPE.md` for the compact demo
  boundary; production external gates remain deferred.
- The health predictor must abstain until an approved observation-only health manifest exists.
- Never invent health metrics or convert disease labels into visible-sign labels.

## Dataset handoff

Read `docs/SHARED_DATASETS.md` for public sources, licenses, local paths, and reproduction
commands. The important rule is:

1. Pull the repository.
2. Download or regenerate the dataset needed for the part being worked on.
3. Run that part's preparation/manifest script.
4. Commit only small reproducible metadata/manifests; never commit ignored archives, photos,
   private queues, or model weights.

### Part 4 identity benchmarks

- DogFaceNet: obtain the Zenodo archive described in `docs/part4_provisional_benchmark.md`,
  then run `backend/scripts/prepare_dogfacenet_manifest.py`.
- Sibetan: obtain the source described in `docs/part4_external_resources.md`, then run
  `backend/scripts/prepare_sibetan_manifest.py`.
- YT-BB-Dog is an optional scale source, not a required default download.

### Part 5 breed data

Run:

```powershell
python backend/scripts/fetch_breed_dataset.py
```

Then use the generated manifest/cache required by the Part 5 training scripts. The source
images remain ignored.

### Part 8 health data

The downloaded Mendeley archive, when present, lives under:
`data/external/mendeley-5dbht54kw7/`. It contains 95 dog groups and 951 images, but its
source labels are disease categories and 33 groups lack a source label. It is a raw
re-annotation candidate, not a directly trainable health dataset.

To prepare a private queue:

```powershell
python backend/scripts/prepare_mendeley_queue.py `
  data/external/mendeley-5dbht54kw7/extracted/5dbht54kw7-1 `
  data/external/mendeley-5dbht54kw7/reannotation_queue.jsonl
```

Do not use `source_label_context` as a model target. The Part 8 health manifest requires
human visible-sign annotation, provenance/privacy review, subject-group splits, and reviewer
agreement. If those are absent, leave the predictor abstaining.

## Verification before handoff

Run the relevant focused tests and then:

```powershell
git diff --check
git status --short
```

Do not mark a part complete merely because a script exists. Verify the files, manifests,
tests, and acceptance criteria. Update `PROJECT_STATE.md` after material changes.
