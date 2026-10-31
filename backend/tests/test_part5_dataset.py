"""Sanity checks on Part 5's breed dataset manifest.

These read only the small JSON manifest under fixtures/part5/ - never the 750 MB of
Stanford Dogs images themselves, which are gitignored like every other dataset in this
project (see .gitignore). The manifest is an optional local artifact and these tests are
skipped when the dataset preparation script has not been run.

What they do NOT do: touch the filesystem for the actual images, or assert anything about
model accuracy - that is Part 6's job, with real held-out data.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURE_ROOT = Path(__file__).resolve().parents[2] / "fixtures" / "part5"
_SPLITS = ("train", "val", "test")
pytestmark = pytest.mark.skipif(
    not (FIXTURE_ROOT / "taxonomy.json").exists(),
    reason="Part 5 dataset manifest is not present; run fetch_breed_dataset.py to prepare it",
)


def _require(path: Path) -> Any:
    if not path.exists():
        pytest.fail(
            f"missing {path} - run "
            "backend/.venv/Scripts/python.exe backend/scripts/fetch_breed_dataset.py first"
        )
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def taxonomy() -> dict[str, Any]:
    return _require(FIXTURE_ROOT / "taxonomy.json")


@pytest.fixture(scope="module")
def splits() -> dict[str, list[dict[str, Any]]]:
    return {name: _require(FIXTURE_ROOT / f"split_{name}.json") for name in _SPLITS}


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    return _require(FIXTURE_ROOT / "dataset_report.json")


class TestManifestShape:
    def test_every_entry_has_required_fields(self, splits: dict[str, list[dict[str, Any]]]) -> None:
        for name, entries in splits.items():
            assert entries, f"{name} split is empty"
            for entry in entries:
                assert entry.get("path"), f"entry missing path in {name}: {entry}"
                assert entry.get("breed_id"), f"entry missing breed_id in {name}: {entry}"
                assert entry.get("phash"), f"entry missing phash in {name}: {entry}"

    def test_every_breed_in_splits_is_in_taxonomy(
        self, taxonomy: dict[str, Any], splits: dict[str, list[dict[str, Any]]]
    ) -> None:
        known = set(taxonomy)
        for name, entries in splits.items():
            orphans = {e["breed_id"] for e in entries} - known
            assert not orphans, f"{name} split references breeds absent from taxonomy: {orphans}"

    def test_taxonomy_has_120_breeds(self, taxonomy: dict[str, Any]) -> None:
        # Stanford Dogs is fixed at 120 breeds; a different count means the source archive
        # changed shape or extraction picked up something it should not have.
        assert len(taxonomy) == 120, f"expected 120 breeds, found {len(taxonomy)}"


class TestNoLeakage:
    """The roadmap calls near-duplicate leakage across splits the most common cause of
    inflated fine-grained accuracy. fetch_breed_dataset.py dedupes before splitting and
    keeps exactly one representative per duplicate group - these assert that held."""

    def test_no_path_appears_in_two_splits(self, splits: dict[str, list[dict[str, Any]]]) -> None:
        seen: dict[str, str] = {}
        for name, entries in splits.items():
            for entry in entries:
                path = entry["path"]
                assert path not in seen, (
                    f"{path} appears in both {seen.get(path)} and {name} - a duplicate leaked "
                    "across a split boundary"
                )
                seen[path] = name

    def test_no_exact_phash_collision_across_splits(
        self, splits: dict[str, list[dict[str, Any]]]
    ) -> None:
        seen: dict[str, str] = {}
        for name, entries in splits.items():
            for entry in entries:
                ph = entry["phash"]
                assert ph not in seen, (
                    f"phash {ph} appears in both {seen.get(ph)} and {name} "
                    f"({entry['path']}) - dedup missed an exact duplicate"
                )
                seen[ph] = name


class TestClassBalance:
    def test_every_breed_has_training_images(
        self, taxonomy: dict[str, Any], splits: dict[str, list[dict[str, Any]]]
    ) -> None:
        trained_breeds = {e["breed_id"] for e in splits["train"]}
        missing = set(taxonomy) - trained_breeds
        assert not missing, f"breeds with zero training images: {missing}"

    def test_no_breed_is_catastrophically_thin(self, report: dict[str, Any]) -> None:
        # The roadmap notes some Stanford Dogs classes have barely 150 images total; at a
        # 70% training share that is ~105. This is a floor to catch a broken split or a
        # dedup pass that ate an entire class, not a target - see DATASET_CARD.md for the
        # measured minimum.
        assert report["min_train_images_in_any_breed"] >= 30

    def test_split_ratios_close_to_target(self, report: dict[str, Any]) -> None:
        counts = report["split_counts"]
        total = sum(counts.values())
        assert total > 0
        for name, target in (("train", 0.70), ("val", 0.15), ("test", 0.15)):
            actual = counts[name] / total
            assert abs(actual - target) < 0.05, (
                f"{name} share is {actual:.1%}, expected close to {target:.0%}"
            )


class TestTrivialBaselineSanity:
    """The roadmap requires the harness to be checked against a trivial baseline before
    trusting it. Majority-class accuracy on a balanced 120-way problem should be small -
    if it is not, something is wrong with how the manifest represents class balance."""

    def test_majority_class_share_is_small(
        self, splits: dict[str, list[dict[str, Any]]]
    ) -> None:
        from collections import Counter

        counts = Counter(e["breed_id"] for e in splits["test"])
        largest = counts.most_common(1)[0][1]
        total = sum(counts.values())
        assert largest / total < 0.05, (
            "one breed dominates the test split - majority-class accuracy would be "
            "misleadingly high"
        )
