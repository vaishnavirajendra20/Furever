from __future__ import annotations

import hashlib

import pytest

from scripts.health_dataset import (
    annotator_agreement,
    split_records,
    summarize,
    validate_manifest,
    validate_record,
    validate_splits,
)


def record(group: str, *, private: bool = False, healthy: bool = False) -> dict:
    return {
        "image_id": f"img-{group}",
        "content_sha256": hashlib.sha256(group.encode()).hexdigest(),
        "source_id": "commission-1",
        "license": "consented-commission",
        "license_reference": "consent://commission-1",
        "subject_group_id": group,
        "private": private,
        "quality": {"lighting": "daylight", "blur": "acceptable", "occlusion": "none",
                    "coat_visibility": "clear", "view_quality": "profile", "street_condition": "outdoor"},
        "healthy_negative": healthy,
        "signs": [] if healthy else [{"sign": "redness", "present": True, "confidence": 0.8}],
    }


def test_manifest_requires_provenance_and_licensing() -> None:
    item = record("a")
    item["license"] = "unknown"
    with pytest.raises(ValueError):
        validate_record(item, 1)


def test_healthy_negative_cannot_have_positive_sign() -> None:
    item = record("a", healthy=True)
    item["signs"] = [{"sign": "redness", "confidence": 0.8}]
    with pytest.raises(ValueError):
        validate_record(item, 1)


def test_split_keeps_subject_groups_together_and_is_deterministic() -> None:
    records = [record(f"group-{index}") for index in range(20)]
    first = split_records(records)
    second = split_records(records)
    assert first == second
    assigned = {r["subject_group_id"]: name for name, rows in first.items() for r in rows}
    assert len(assigned) == len(records)
    assert set(assigned.values()) <= {"train", "val", "test"}


def test_summary_counts_health_labels() -> None:
    summary = summarize([record("a"), record("b", healthy=True)])
    assert summary["records"] == 2
    assert summary["labels"] == {"healthy_negative": 1, "redness": 1}


def test_manifest_rejects_duplicate_image_or_content() -> None:
    first = record("a")
    duplicate_image = record("b")
    duplicate_image["image_id"] = first["image_id"]
    with pytest.raises(ValueError, match="image_id"):
        validate_manifest([first, duplicate_image])

    duplicate_content = record("b")
    duplicate_content["content_sha256"] = first["content_sha256"]
    with pytest.raises(ValueError, match="content_sha256"):
        validate_manifest([first, duplicate_content])


def test_manifest_rejects_malformed_sign_annotation() -> None:
    item = record("a")
    item["signs"] = ["redness"]
    with pytest.raises(ValueError, match="annotation"):
        validate_record(item, 1)


def test_manifest_rejects_diagnostic_or_treatment_language_in_neutral_notes() -> None:
    item = record("a")
    item["signs"][0]["neutral_note"] = "confirmed infection; apply antibiotic cream"
    with pytest.raises(ValueError, match="observation-only"):
        validate_record(item, 1)


def test_manifest_requires_present_and_rejects_privacy_fields() -> None:
    missing_present = record("a")
    del missing_present["signs"][0]["present"]
    with pytest.raises(ValueError, match="present"):
        validate_record(missing_present, 1)

    private_field = record("b")
    private_field["latitude"] = 19.0
    with pytest.raises(ValueError, match="privacy-sensitive"):
        validate_record(private_field, 1)


def test_non_negative_record_requires_a_sign() -> None:
    item = record("a")
    item["signs"] = []
    with pytest.raises(ValueError, match="at least one sign"):
        validate_record(item, 1)


def test_quality_coverage_and_annotator_agreement() -> None:
    summary = summarize([record("a")])
    assert summary["quality"]["lighting"] == {"daylight": 1}
    assert annotator_agreement([
        {"annotator_a": ["redness"], "annotator_b": ["redness"]},
        {"annotator_a": ["wound"], "annotator_b": ["redness"]},
    ]) == 0.5
    with pytest.raises(ValueError, match="empty"):
        annotator_agreement([])


def test_split_validation_rejects_subject_leakage_and_incompleteness() -> None:
    first = record("same-subject")
    second = record("other-subject")
    splits = {"train": [first], "val": [second], "test": []}
    with pytest.raises(ValueError, match="leaks"):
        leaked = record("same-subject")
        leaked["image_id"] = "img-leaked"
        splits["val"].append(leaked)
        validate_splits(splits, [first, second, leaked])

    with pytest.raises(ValueError, match="do not match"):
        validate_splits({"train": [first], "val": [], "test": []}, [first, second])
