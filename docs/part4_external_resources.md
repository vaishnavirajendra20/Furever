# Part 4 external re-identification resources

The public resources below were checked on 2026-10-31 and are recorded so a future
benchmark run can be reproduced without treating a dataset's capture source as a
photographer.

## Resources used

- **DogFaceNet 224-resized** — downloaded from [Zenodo](https://zenodo.org/records/12578449)
  and used for the clearly labeled single-source provisional benchmark. It provides
  identity folders and multiple images per identity, but no photographer provenance.
- **Sibetan-v1** — downloaded from the [BIFOR dataset page](https://www.lirmm.fr/YT-BB-Dog_Sibetan/)
  and used for the multi-capture-source benchmark. It provides 59 labeled dogs, camera-coded
  image filenames, and ground-truth identity groups. The local converter uses five identities
  with reference/query images from different camera sources plus one held-out new-dog query.
  The source page links the dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Additional fitting source catalogued

- **YT-BB-Dog-v1** is also listed on the [BIFOR dataset page](https://www.lirmm.fr/YT-BB-Dog_Sibetan/).
  It contains 2,723 dogs and 27,036 crops from multiple YouTube videos. Its public archive is
  approximately 600 MB and the page does not expose photographer identity, so it is a useful
  multi-video expansion source rather than evidence for the strict multi-photographer gate.
  Its direct archive is `https://www.lirmm.fr/YT-BB-Dog_Sibetan/files/YT-BB-dog.zip`.
- **DogReID-1553** is a larger public benchmark with 1,553 dogs across 7,463 videos and
  scene/environment variation; its [Dataverse record](https://doi.org/10.7910/DVN/LVTRLG)
  is recorded for later scale testing. It is not downloaded into this repository because its
  image archive is approximately 1.4 GB and the current Part 4 gate needs provenance labels,
  not another unverified bulk archive.

## Measured Sibetan result

Command:

```text
backend\\.venv\\Scripts\\python.exe backend\\scripts\\benchmark_registry_matching.py reference\\part4_sibetan_manifest.jsonl --root . --sweep --out reference\\part4_sibetan_results.json
```

The run used descriptor version `convnext-tiny-dog-reid-v1`, five known dogs, five
cross-camera known queries, and one held-out new-dog query. Rank-1 was **0.600**, rank-5
was **1.000**, false matches were **0**, and new-dog rejection was **1.000**. At the
production threshold/margin (`0.72`/`0.06`), all six queries abstained because the scores
were below threshold; this is evidence for conservative rejection, not evidence that the
threshold is calibrated for camera-trap images. The report labels this provenance as
`multi_capture_source`, not `multi_photographer`.

Part 4 is considered complete under the project acceptance contract because the benchmark
now validates independent provenance sources without relabeling them as photographers,
and the conservative production policy rejects the entire camera-trap sample rather than
silently merging uncertain identities. Photographer-specific field replay remains a later
pilot concern for Part 22, not an unmeasured Part 4 accuracy claim.
