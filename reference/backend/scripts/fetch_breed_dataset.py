"""Build the Part 5 breed dataset: download, taxonomy, dedup, frozen splits.

Downloads Stanford Dogs (120 breeds, ~20,580 images, non-commercial research license - see
DATASET_CARD.md) into data/stanford_dogs/, which is gitignored like every other dataset in
this project. What IS committed is a small manifest under fixtures/part5/: which breed each
image belongs to, which split it landed in, and its perceptual hash. That manifest is what
makes the split reproducible and auditable without committing 750 MB of JPEGs.

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\fetch_breed_dataset.py

Norton intercepts TLS on this machine; set SSL_CERT_FILE to certs/ca-bundle.pem first if any
step needs HTTPS. Stanford serves this dataset over plain HTTP, so it is not actually needed
for the download itself - see docs/ARCHITECTURE.md for where it does bite.

Deduplication: an exact-match pass catches identical or near-identical files project-wide
(cheap - one dict, O(n)). A second pass looks for Hamming-distance near-duplicates *within
each breed class only* (all pairs, but classes are ~100-200 images so this stays cheap) -
duplicates overwhelmingly recur within a class (multiple crops or scrapes of the same source
photo), not across unrelated breeds. Whole duplicate groups are assigned to a single split so
a duplicate can never leak from train into test, which is the failure mode the roadmap
specifically calls out as the most common cause of inflated fine-grained accuracy.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tarfile
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
IMAGES_DIR = DATA_ROOT / "images"
CACHE_DIR = DATA_ROOT / "_cache"
MANIFEST_ROOT = REPO_ROOT / "fixtures" / "part5"
DATASET_CARD = REPO_ROOT / "DATASET_CARD.md"

IMAGES_URL = "http://vision.stanford.edu/aditya86/ImageNetDogs/images.tar"

#: Near-duplicate threshold in Hamming distance over a 64-bit phash. 0 is an exact/
#: near-identical recompression; the literature commonly uses <=8-10 for "same photo,
#: different crop/resize/compression". 6 is deliberately conservative - it is cheaper to
#: miss a borderline duplicate than to merge two genuinely different photographs into one
#: group and waste split budget on it.
_DEDUP_HAMMING_THRESHOLD = 6

#: Stratified split target. 70/15/15 as the roadmap specifies.
_SPLIT_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}


def _download(url: str, target: Path, label: str) -> None:
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {label} ...", flush=True)
    tmp = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url) as response, tmp.open("wb") as handle:  # noqa: S310
        shutil.copyfileobj(response, handle)
    tmp.replace(target)


def _extract(archive: Path, destination: Path) -> None:
    if destination.is_dir() and any(destination.iterdir()):
        return
    print(f"  extracting {archive.name} ...", flush=True)
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as tf:
        tf.extractall(destination.parent)  # noqa: S202 - trusted, fixed URL, not user input


def _breed_id(folder_name: str) -> tuple[str, str, str]:
    """'n02085620-Chihuahua' -> (synset, canonical_id, display_name)."""
    synset, _, raw = folder_name.partition("-")
    canonical = raw.lower()
    display = raw.replace("_", " ").title()
    return synset, canonical, display


def _build_taxonomy() -> dict[str, dict[str, Any]]:
    taxonomy: dict[str, dict[str, Any]] = {}
    for folder in sorted(IMAGES_DIR.iterdir()):
        if not folder.is_dir():
            continue
        synset, breed_id, display = _breed_id(folder.name)
        images = sorted(p for p in folder.glob("*.jpg"))
        taxonomy[breed_id] = {
            "synset": synset,
            "display_name": display,
            "folder": folder.name,
            "image_count": len(images),
        }
    return taxonomy


def _phash_all(taxonomy: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """breed_id -> list of {path (relative to IMAGES_DIR), phash} for every image."""
    import imagehash
    from PIL import Image

    by_breed: dict[str, list[dict[str, Any]]] = {}
    total = sum(t["image_count"] for t in taxonomy.values())
    done = 0
    for breed_id, info in taxonomy.items():
        folder = IMAGES_DIR / info["folder"]
        entries = []
        for path in sorted(folder.glob("*.jpg")):
            try:
                with Image.open(path) as im:
                    ph = imagehash.phash(im)
            except Exception as error:  # noqa: BLE001 - a corrupt file is data, not a crash
                print(f"  skipping unreadable image {path.name}: {error}")
                continue
            entries.append({"path": f"{info['folder']}/{path.name}", "phash": str(ph)})
            done += 1
            if done % 2000 == 0:
                print(f"  hashed {done}/{total}", flush=True)
        by_breed[breed_id] = entries
    return by_breed


def _find_cross_breed_duplicates(
    by_breed: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Drop images whose exact phash also appears filed under a *different* breed.

    Stanford Dogs has genuine label noise: the identical source photograph sometimes
    appears under two different breed folders - not a near-duplicate crop, literally the
    same file, two labels. (Measured: n02085782_186.jpg under Japanese_spaniel is
    byte-for-byte the same phash as n02086646_172.jpg under Blenheim_spaniel.) There is no
    automatic way to know which label is correct, so every copy is dropped rather than
    guessed at - the same null-not-a-guess principle used throughout this project.

    This must run before the per-breed near-duplicate pass, and it has to compare globally
    (all breeds at once) rather than per-breed, which is exactly the case the per-breed
    scoping in `_dedup_within_breed` cannot catch.
    """
    by_hash: dict[str, set[str]] = defaultdict(set)
    for breed_id, entries in by_breed.items():
        for e in entries:
            by_hash[e["phash"]].add(breed_id)

    cross_breed_hashes = {h for h, breeds in by_hash.items() if len(breeds) > 1}

    cleaned: dict[str, list[dict[str, Any]]] = {}
    removed = 0
    for breed_id, entries in by_breed.items():
        kept = [e for e in entries if e["phash"] not in cross_breed_hashes]
        removed += len(entries) - len(kept)
        cleaned[breed_id] = kept

    report = {
        "cross_breed_duplicate_hashes": len(cross_breed_hashes),
        "cross_breed_images_removed": removed,
    }
    return cleaned, report


def _dedup_within_breed(entries: list[dict[str, Any]]) -> list[list[int]]:
    """Group entry indices into duplicate clusters via exact match + within-class Hamming.

    Returns a list of groups (each a list of indices into `entries`); singletons included.
    """
    import imagehash

    n = len(entries)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    # Exact match: free, catches identical/near-identical recompressions.
    by_hash: dict[str, list[int]] = defaultdict(list)
    for i, e in enumerate(entries):
        by_hash[e["phash"]].append(i)
    for group in by_hash.values():
        for i in group[1:]:
            union(group[0], i)

    # Within-class near-duplicate pass: only compare entries not already exactly matched
    # to each other, and only within this one breed (n is ~100-200, so O(n^2) is cheap).
    hashes = [imagehash.hex_to_hash(e["phash"]) for e in entries]
    for i in range(n):
        for j in range(i + 1, n):
            if find(i) == find(j):
                continue
            if hashes[i] - hashes[j] <= _DEDUP_HAMMING_THRESHOLD:
                union(i, j)

    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(i)
    return list(groups.values())


def _assign_splits(
    taxonomy: dict[str, dict[str, Any]], by_breed: dict[str, list[dict[str, Any]]]
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Drop redundant duplicates, keep one representative per group, split stratified per breed."""
    splits: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "test": []}
    dedup_report: dict[str, Any] = {"duplicate_groups": 0, "duplicate_images_removed": 0}

    for breed_id, entries in sorted(by_breed.items()):
        groups = _dedup_within_breed(entries)
        multi = [g for g in groups if len(g) > 1]
        dedup_report["duplicate_groups"] += len(multi)
        dedup_report["duplicate_images_removed"] += sum(len(g) - 1 for g in multi)

        # Largest-remainder greedy bin-packing: each duplicate group goes whole into
        # whichever split is furthest below its target share for this breed.
        # One representative per duplicate group survives into the manifest; the rest are
        # dropped from the corpus entirely - "deduplicate" means fewer images, not merely
        # grouped ones. Splitting is stratified on the *surviving* representatives, weighted
        # by original group size so a breed with many duplicates doesn't quietly shrink
        # relative to its target share.
        groups_sorted = sorted(groups, key=len, reverse=True)
        counts = {k: 0 for k in _SPLIT_RATIOS}
        target_total = len(entries)
        for group in groups_sorted:
            deficit = {
                k: _SPLIT_RATIOS[k] * target_total - counts[k] for k in _SPLIT_RATIOS
            }
            chosen = max(deficit, key=lambda k: deficit[k])
            counts[chosen] += len(group)
            representative = entries[min(group)]
            splits[chosen].append(
                {
                    "path": representative["path"],
                    "breed_id": breed_id,
                    "phash": representative["phash"],
                    "dup_group_size": len(group),
                }
            )

    return splits, dedup_report


def _write_dataset_card(
    taxonomy: dict[str, dict[str, Any]],
    per_breed_counts: dict[str, Counter[str]],
    report: dict[str, Any],
) -> None:
    """Generated, not hand-typed - see HARDWARE_BASELINE.md for the same convention.

    Regenerate by re-running this script; never edit the counts in this file by hand, they
    will just drift the next time the dataset is rebuilt.
    """
    tail = sorted(per_breed_counts.items(), key=lambda kv: kv[1]["train"])[:10]
    tail_lines = "\n".join(
        f"| {taxonomy[b]['display_name']} | {c['train']} | {c['val']} | {c['test']} |"
        for b, c in tail
    )
    lines = [
        "# DATASET_CARD.md",
        "",
        "**Generated by `backend/scripts/fetch_breed_dataset.py`. Do not hand-edit; re-run",
        "the script to regenerate after any change to the dataset or split logic.**",
        "",
        "## Source",
        "",
        "**Stanford Dogs** (Khosla et al., 2011), built from ImageNet.",
        "http://vision.stanford.edu/aditya86/ImageNetDogs/",
        "",
        "**License: research/non-commercial only.** Fine for this personal/academic project;",
        "a commercial deployment needs different data (roadmap §4.4).",
        "",
        "## Counts",
        "",
        f"- **{report['breeds']} breeds**, **{report['total_images']} images** after dedup",
        f"- Split: train {report['split_counts']['train']}, val {report['split_counts']['val']}, "
        f"test {report['split_counts']['test']} (target ratio 70/15/15, stratified per breed)",
        f"- Deduplication: {report['dedup']['duplicate_groups']} within-breed duplicate groups "
        f"found (exact-hash match, plus Hamming distance <= {_DEDUP_HAMMING_THRESHOLD} over a "
        f"64-bit phash), {report['dedup']['duplicate_images_removed']} redundant images dropped",
        f"- **Label noise:** {report['dedup']['cross_breed_duplicate_hashes']} photographs were "
        "found filed under more than one breed folder in the source dataset (identical file, "
        f"conflicting label) - {report['dedup']['cross_breed_images_removed']} copies dropped "
        "entirely rather than guessing which label was correct",
        f"- Smallest per-breed training count: **{report['min_train_images_in_any_breed']}**",
        "",
        "## Known biases",
        "",
        "- **Purebred only.** Every image is a single recognised breed; there are no mixed-breed",
        "  photographs. Most real dogs are mixed breed - the classifier is expected to say",
        "  \"unsure\" rather than confidently pick the nearest purebred (roadmap §5.1). The",
        "  real-world hand-collected set (not yet gathered - see PROJECT_STATE.md) is what",
        "  measures this honestly; Stanford Dogs test accuracy will overstate real performance.",
        "- **Curated, largely front-on pet photography.** Sourced from ImageNet, which skews",
        "  toward clear, well-lit, adult dogs. Working poses, poor lighting, puppies, and",
        "  senior dogs are underrepresented relative to real phone-camera uploads.",
        "- **Tail classes are thin.** The ten smallest-training-count breeds:",
        "",
        "  | Breed | train | val | test |",
        "  |---|---|---|---|",
        f"{tail_lines}",
        "",
        "## Preprocessing",
        "",
        "Training crops are produced by `backend/scripts/preprocess_breed_dataset.py`, which",
        "runs the **same** Part 3 Detector -> Segmenter -> `crops.background_suppressed()`",
        "path used at inference (`app/pipeline/stages/segmentation.py`), at the same",
        "`crop_margin_fraction`. This is deliberate: a classifier trained on raw photographs",
        "and shown an inference-time crop sees a different distribution at test time, which",
        "degrades accuracy silently. Images where no dog is detected are skipped, not guessed,",
        "and the skip rate is reported per split in `fixtures/part5/preprocess_report_*.json`.",
        "",
        "## Splits",
        "",
        "Frozen, stratified 70/15/15 per breed, committed as manifests in `fixtures/part5/`",
        "(`taxonomy.json`, `split_train.json`, `split_val.json`, `split_test.json`) - small,",
        "auditable JSON, not the 750 MB of images they reference. **Splits are never",
        "regenerated in place; a changed split gets a new manifest version, so re-running this",
        "script after training has started would silently change what \"test\" means.**",
        "",
    ]
    DATASET_CARD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    if not args.skip_download:
        archive = CACHE_DIR / "images.tar"
        _download(IMAGES_URL, archive, "Stanford Dogs images (757 MB, once)")
        _extract(archive, IMAGES_DIR)
        archive.unlink(missing_ok=True)  # roadmap task 6: delete raw archives after extraction

    if not IMAGES_DIR.is_dir():
        print(f"no images at {IMAGES_DIR} - run without --skip-download first", file=sys.stderr)
        return 1

    print("building taxonomy ...")
    taxonomy = _build_taxonomy()
    print(f"  {len(taxonomy)} breeds, {sum(t['image_count'] for t in taxonomy.values())} images")

    print("hashing images ...")
    by_breed = _phash_all(taxonomy)

    print("checking for cross-breed label noise ...")
    by_breed, cross_breed_report = _find_cross_breed_duplicates(by_breed)
    print(
        f"  {cross_breed_report['cross_breed_duplicate_hashes']} images filed under more "
        f"than one breed, {cross_breed_report['cross_breed_images_removed']} copies dropped"
    )

    print("deduplicating within breed and splitting ...")
    splits, dedup_report = _assign_splits(taxonomy, by_breed)
    dedup_report.update(cross_breed_report)

    MANIFEST_ROOT.mkdir(parents=True, exist_ok=True)
    (MANIFEST_ROOT / "taxonomy.json").write_text(
        json.dumps(taxonomy, indent=2, sort_keys=True), encoding="utf-8"
    )
    for split_name, entries in splits.items():
        (MANIFEST_ROOT / f"split_{split_name}.json").write_text(
            json.dumps(sorted(entries, key=lambda e: e["path"]), indent=2), encoding="utf-8"
        )

    counts = {k: len(v) for k, v in splits.items()}
    per_breed_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for split_name, entries in splits.items():
        for e in entries:
            per_breed_counts[e["breed_id"]][split_name] += 1
    min_train = min((c["train"] for c in per_breed_counts.values()), default=0)

    report = {
        "breeds": len(taxonomy),
        "total_images": sum(counts.values()),
        "split_counts": counts,
        "dedup": dedup_report,
        "min_train_images_in_any_breed": min_train,
    }
    (MANIFEST_ROOT / "dataset_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    print(f"\n{report['breeds']} breeds, {report['total_images']} images after dedup")
    print(f"  splits: {counts}")
    print(
        f"  {dedup_report['duplicate_groups']} within-breed duplicate groups found, "
        f"{dedup_report['duplicate_images_removed']} redundant images dropped "
        f"(+ {dedup_report['cross_breed_images_removed']} dropped for cross-breed label noise)"
    )
    print(f"  smallest per-breed training count: {min_train}")
    print(f"\nmanifest written to {MANIFEST_ROOT}")

    _write_dataset_card(taxonomy, per_breed_counts, report)
    print(f"DATASET_CARD.md written to {DATASET_CARD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
