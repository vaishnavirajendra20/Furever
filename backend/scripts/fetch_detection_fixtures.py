"""Build the Part 3 detection fixture set from COCO val2017.

Why COCO rather than hand-collected photos: it ships ground-truth *polygon masks* and
class labels, so the mask-IoU target and the dog/not-dog confusion matrix can be measured
against real annotations instead of hand-drawn ones. Hand-collected photos are still
wanted for the cases COCO has no class for - wolf, plush dog, statue, black dog on a dark
background, white dog in snow - and this script never touches manually added entries.

Downloads into fixtures/real/, which is gitignored - fixtures are fetched, not committed:

    fixtures/real/coco/images/*.jpg   the selected photographs
    fixtures/real/coco/masks/*.png    ground-truth masks, single-dog images only
    fixtures/real/labels.json         the label manifest, merged with manual entries

Run it with:

    backend/.venv/Scripts/python.exe backend/scripts/fetch_detection_fixtures.py

Norton intercepts TLS on this machine; set SSL_CERT_FILE to certs/ca-bundle.pem first or
the downloads fail with CERTIFICATE_VERIFY_FAILED. dev.ps1 and check.ps1 already do.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "real"
COCO_ROOT = FIXTURE_ROOT / "coco"
IMAGE_DIR = COCO_ROOT / "images"
MASK_DIR = COCO_ROOT / "masks"
CACHE_DIR = COCO_ROOT / "_cache"
LABELS_PATH = FIXTURE_ROOT / "labels.json"

ANNOTATIONS_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
ANNOTATIONS_MEMBER = "annotations/instances_val2017.json"
IMAGE_URL = "http://images.cocodataset.org/val2017/{file_name}"

SOURCE_TAG = "coco2017-val"

#: Scenario name -> how many images to fetch. Deliberately small: this is a correctness
#: fixture set, not a benchmark. Every scenario maps to a decision the pipeline makes.
DEFAULT_COUNTS: dict[str, int] = {
    "single_dog": 12,
    "multiple_dogs": 6,
    "dog_with_person": 5,
    "dog_with_cat": 3,
    "cat_only": 4,
    "other_animal": 4,
    "no_animal": 6,
    "dog_truncated": 5,
}

ANIMAL_NAMES = {
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
}

DOG_SCENARIOS = {"single_dog", "multiple_dogs", "dog_with_person", "dog_with_cat", "dog_truncated"}
MASKED_SCENARIOS = {"single_dog", "dog_truncated"}


def _download(url: str, target: Path, label: str) -> None:
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {label} ...", flush=True)
    tmp = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url) as response, tmp.open("wb") as handle:  # noqa: S310
        shutil.copyfileobj(response, handle)
    tmp.replace(target)


def _load_annotations() -> dict[str, Any]:
    """Fetch instances_val2017.json, extracting only that member from the archive."""
    target = CACHE_DIR / "instances_val2017.json"
    if not target.exists():
        archive = CACHE_DIR / "annotations_trainval2017.zip"
        _download(ANNOTATIONS_URL, archive, "COCO val2017 annotations (241 MB, once)")
        print("  extracting instances_val2017.json ...", flush=True)
        with zipfile.ZipFile(archive) as zf, zf.open(ANNOTATIONS_MEMBER) as src:
            target.write_bytes(src.read())
        archive.unlink()
    return json.loads(target.read_text(encoding="utf-8"))


def _classify(names: set[str], dog_count: int, truncated: bool) -> str | None:
    """Which scenario an image belongs to, or None if it is not interesting to us."""
    animals = names & ANIMAL_NAMES
    if dog_count == 1 and truncated and animals == {"dog"}:
        return "dog_truncated"
    if dog_count == 1 and animals == {"dog"} and "person" not in names:
        return "single_dog"
    if dog_count >= 2 and animals == {"dog"}:
        return "multiple_dogs"
    if dog_count >= 1 and "cat" in names:
        return "dog_with_cat"
    if dog_count >= 1 and "person" in names:
        return "dog_with_person"
    if dog_count == 0 and animals == {"cat"}:
        return "cat_only"
    if dog_count == 0 and animals:
        return "other_animal"
    if not animals:
        return "no_animal"
    return None


def _polygon_mask(annotations: list[dict[str, Any]], width: int, height: int) -> Image.Image:
    """Rasterise COCO polygons into a binary mask.

    Only polygon segmentations are used; crowd-annotated images are skipped upstream, so
    there is no need for pycocotools and its RLE decoder.
    """
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    for ann in annotations:
        for polygon in ann["segmentation"]:
            points = [(polygon[i], polygon[i + 1]) for i in range(0, len(polygon) - 1, 2)]
            if len(points) >= 3:
                draw.polygon(points, fill=255)
    return mask


def _touches_edge(bbox: list[float], width: int, height: int, tol: float = 3.0) -> bool:
    x, y, w, h = bbox
    return x <= tol or y <= tol or (x + w) >= width - tol or (y + h) >= height - tol


def build(counts: dict[str, int]) -> dict[str, Any]:
    data = _load_annotations()

    categories = {c["id"]: c["name"] for c in data["categories"]}
    images = {img["id"]: img for img in data["images"]}

    by_image: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ann in data["annotations"]:
        by_image[ann["image_id"]].append(ann)

    selected: dict[str, list[dict[str, Any]]] = defaultdict(list)
    # Sorted by id so the same images are chosen on every machine and every run.
    for image_id in sorted(images):
        info = images[image_id]
        annotations = by_image.get(image_id, [])
        if any(a.get("iscrowd") for a in annotations):
            continue

        names = {categories[a["category_id"]] for a in annotations}
        dogs = [a for a in annotations if categories[a["category_id"]] == "dog"]
        # Tiny detections are annotation noise, not photographs of a dog.
        dogs = [a for a in dogs if a["area"] >= 0.01 * info["width"] * info["height"]]
        if not dogs:
            names = names - {"dog"}
        truncated = any(_touches_edge(a["bbox"], info["width"], info["height"]) for a in dogs)

        scenario = _classify(names, len(dogs), truncated)
        if scenario is None or len(selected[scenario]) >= counts.get(scenario, 0):
            continue
        selected[scenario].append({"info": info, "dogs": dogs, "names": sorted(names)})

    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    MASK_DIR.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, Any] = {}
    for scenario, entries in sorted(selected.items()):
        print(f"{scenario}: {len(entries)}")
        for entry in entries:
            info = entry["info"]
            file_name = info["file_name"]
            destination = IMAGE_DIR / file_name
            _download(IMAGE_URL.format(file_name=file_name), destination, file_name)

            record: dict[str, Any] = {
                "source": SOURCE_TAG,
                "scenario": scenario,
                "path": destination.relative_to(FIXTURE_ROOT).as_posix(),
                "width": info["width"],
                "height": info["height"],
                "expect_animal": bool(set(entry["names"]) & ANIMAL_NAMES),
                "expect_dog": scenario in DOG_SCENARIOS,
                "dog_count": len(entry["dogs"]),
                "coco_labels": entry["names"],
                "dog_boxes": [
                    [
                        a["bbox"][0],
                        a["bbox"][1],
                        a["bbox"][0] + a["bbox"][2],
                        a["bbox"][1] + a["bbox"][3],
                    ]
                    for a in entry["dogs"]
                ],
            }

            # Ground-truth masks only where a single dog makes the comparison unambiguous.
            if scenario in MASKED_SCENARIOS and entry["dogs"]:
                mask = _polygon_mask(entry["dogs"], info["width"], info["height"])
                mask_path = MASK_DIR / f"{Path(file_name).stem}.png"
                mask.save(mask_path)
                record["mask"] = mask_path.relative_to(FIXTURE_ROOT).as_posix()
                record["mask_area_px"] = int(np.count_nonzero(np.asarray(mask)))

            manifest[file_name] = record

    return manifest


def merge_labels(fetched: dict[str, Any]) -> dict[str, Any]:
    """Write labels.json, replacing COCO entries and preserving hand-added ones."""
    existing: dict[str, Any] = {}
    if LABELS_PATH.exists():
        existing = json.loads(LABELS_PATH.read_text(encoding="utf-8")).get("images", {})

    manual = {k: v for k, v in existing.items() if v.get("source") != SOURCE_TAG}
    merged = {**manual, **fetched}
    LABELS_PATH.parent.mkdir(parents=True, exist_ok=True)
    LABELS_PATH.write_text(
        json.dumps({"images": dict(sorted(merged.items()))}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\n{len(fetched)} COCO entries, {len(manual)} manual entries -> {LABELS_PATH}")
    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch the Part 3 detection fixture set.")
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Multiply every per-scenario count. Use 0.25 for a quick smoke run.",
    )
    args = parser.parse_args()

    counts = {k: max(1, round(v * args.scale)) for k, v in DEFAULT_COUNTS.items()}
    merge_labels(build(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
