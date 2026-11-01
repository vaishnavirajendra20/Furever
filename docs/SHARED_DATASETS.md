# Shared dataset access

Large datasets, archives, and model weights are intentionally excluded from Git. This
file is the tracked handoff for another developer: pull the repository, then obtain only
the sources needed for the part being worked on.

AI agents should read the repository-root `AGENTS.md` before using any dataset. It contains
the operational rules, preparation commands, and health-label safety boundary.

## Local data currently present on the original workstation

- `data/external/mendeley-5dbht54kw7/`: 1.08 GB Mendeley canine skin archive plus
  extracted images and a private re-annotation queue. It is not committed.
- `reference/`: DogFaceNet, YT-BB-Dog, and Sibetan reference archives and extracted files.
  It is not committed.
- `models/`: local breed-classifier checkpoints. It is not committed and can be rebuilt
  by the training scripts.

The other developer will not receive these local binaries through `git pull`; they should
download or regenerate them using the sources below.

## Public sources and reproduction paths

| Resource | Use | Access | Reproduction |
| --- | --- | --- | --- |
| [Mendeley canine skin dataset](https://data.mendeley.com/datasets/5dbht54kw7/1) | Part 8 raw candidate only; requires visible-sign re-annotation | CC BY 4.0; 1.08 GB archive | Download `https://data.mendeley.com/public-api/zip/5dbht54kw7/download/1` into `data/external/mendeley-5dbht54kw7/dataset-v1.zip`, extract, then run `backend/scripts/prepare_mendeley_queue.py` |
| [DogFaceNet 224-resized](https://zenodo.org/records/12578449) | Part 4 identity benchmark | Follow the Zenodo record and the instructions in `docs/part4_provisional_benchmark.md` | Use `backend/scripts/prepare_dogfacenet_manifest.py` after obtaining the archive |
| [Sibetan / YT-BB-Dog source page](https://www.lirmm.fr/YT-BB-Dog_Sibetan/) | Part 4 cross-camera benchmark | CC BY 4.0 as documented in `docs/part4_external_resources.md` | Use `backend/scripts/prepare_sibetan_manifest.py` after obtaining Sibetan |
| [YT-BB-Dog archive](https://www.lirmm.fr/YT-BB-Dog_Sibetan/files/YT-BB-dog.zip) | Optional Part 4 scale source | Follow the source page's terms | Download only when scale testing is needed |
| Stanford Dogs | Part 5 breed training pipeline | Downloaded by the repository's fetch script | Run `python backend/scripts/fetch_breed_dataset.py` |

## Important rules

- Do not commit the archives, extracted photos, private queues, or model weights.
- Verify the source license before using a dataset for a new part.
- Do not turn disease labels into Part 7 visible-sign labels without human review.
- If a dataset is unavailable, use the repository's documented abstaining/fallback path
  rather than inventing a metric.

After downloading a source, run the relevant manifest/preprocessing script and commit only
the generated small metadata/manifests that are explicitly tracked by that part.
