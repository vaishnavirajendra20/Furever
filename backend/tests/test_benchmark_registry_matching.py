"""Contract tests for the Part 4 benchmark harness."""

from __future__ import annotations

import json

import pytest
from PIL import Image

from scripts import benchmark_registry_matching as benchmark


def _write_image(path, colour: tuple[int, int, int]) -> None:
    Image.new("RGB", (20, 20), colour).save(path)


def test_manifest_requires_two_photographers_and_reference_coverage(tmp_path) -> None:
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {"image": "a.png", "dog_id": "dog-a", "photographer": "p1", "split": "reference"}
        )
        + "\n"
        + json.dumps(
            {"image": "b.png", "dog_id": "dog-a", "photographer": "p1", "split": "query"}
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="at least two provenance sources"):
        benchmark.load_manifest(manifest)


def test_manifest_rejects_unidentified_reference_rows(tmp_path) -> None:
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        "\n".join(
            json.dumps(row)
            for row in [
                {"image": "a.png", "dog_id": None, "photographer": "p1", "split": "reference"},
                {"image": "b.png", "dog_id": None, "photographer": "p2", "split": "query"},
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="reference rows require a dog_id"):
        benchmark.load_manifest(manifest)


def test_benchmark_reports_known_and_new_dog_metrics(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_image(tmp_path / "ref-a.png", (220, 40, 40))
    _write_image(tmp_path / "query-a.png", (210, 45, 45))
    _write_image(tmp_path / "new.png", (40, 220, 40))
    rows = [
        {"image": "ref-a.png", "dog_id": "dog-a", "photographer": "p1", "split": "reference"},
        {"image": "query-a.png", "dog_id": "dog-a", "photographer": "p2", "split": "query"},
        {"image": "new.png", "dog_id": None, "photographer": "p2", "split": "query"},
    ]
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")

    monkeypatch.setattr(
        benchmark,
        "embedding",
        lambda image: list(image.resize((1, 1)).getdata()[0]),
    )
    report = benchmark.evaluate(benchmark.load_manifest(manifest), tmp_path, threshold=0.9, margin=0.0)

    assert report["queries"] == 2
    assert report["rank1_accuracy"] == 1.0
    assert report["rank5_accuracy"] == 1.0
    assert report["new_dog_queries"] == 1
    assert report["new_dog_rejection_rate"] == 1.0
    assert report["mean_query_latency_ms"] >= 0
    assert report["p95_query_latency_ms"] >= 0
    assert report["descriptor_version"] == benchmark.ENCODER_VERSION


def test_capture_source_manifest_is_distinguished_from_photographer(tmp_path) -> None:
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        "\n".join(
            json.dumps(row)
            for row in [
                {"image": "a.png", "dog_id": "dog-a", "capture_source": "camera-1", "split": "reference"},
                {"image": "b.png", "dog_id": "dog-a", "capture_source": "camera-2", "split": "query"},
            ]
        ),
        encoding="utf-8",
    )
    rows = benchmark.load_manifest(manifest)
    assert {row["provenance_key"] for row in rows} == {"capture_source"}
