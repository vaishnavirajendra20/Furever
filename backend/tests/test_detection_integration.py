"""The real models, on real photographs.

Marked ``gpu`` and skipped unless the fixture set has been fetched, because it needs
RT-DETR and SAM 2.1 weights and a few seconds of compute. Everything about the *logic*
is covered by the fast stubbed tests; what this covers is the part they cannot - that the
wrappers still speak the API the installed transformers version offers, and that VRAM
comes back afterwards.

Fetch the fixtures with:

    backend/.venv/Scripts/python.exe backend/scripts/fetch_detection_fixtures.py

The full picture - confusion matrix, IoU, latency - comes from
``backend/scripts/evaluate_detection.py``, not from an assertion here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.imaging.normalize import normalise
from app.imaging.validation import validate_upload
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import cuda_available, model_manager, vram_used_mb
from app.services.analysis_service import build_pipeline

FIXTURE_ROOT = Path(__file__).resolve().parents[2] / "fixtures" / "real"
LABELS = FIXTURE_ROOT / "labels.json"

pytestmark = [
    pytest.mark.gpu,
    # Opts out of the suite-wide model stubbing in conftest.py - this file wants the
    # actual weights, which is the whole point of it.
    pytest.mark.real_models,
    pytest.mark.skipif(not LABELS.is_file(), reason="fixtures/real is empty - fetch it first"),
]


def _fixture(scenario: str) -> Path | None:
    records = json.loads(LABELS.read_text(encoding="utf-8"))["images"]
    for _name, record in sorted(records.items()):
        if record["scenario"] == scenario:
            return FIXTURE_ROOT / record["path"]
    return None


def _run(path: Path) -> PipelineContext:
    normalised = normalise(validate_upload(path.read_bytes()))
    context = PipelineContext()
    context.artifacts.update(
        analysis_image=normalised.analysis,
        working_image=normalised.working,
        original_width=normalised.original_width,
        original_height=normalised.original_height,
    )
    return build_pipeline().run(context)


def test_a_real_photo_of_a_dog_is_detected_and_outlined() -> None:
    path = _fixture("single_dog")
    assert path is not None, "no single-dog fixture available"

    context = _run(path)

    assert not context.aborted
    assert context.packet.detection is not None
    assert context.packet.detection.is_dog
    assert context.packet.segmentation is not None
    assert context.packet.segmentation.mask_available
    assert context.packet.image_quality.subject_coverage is not None


def test_a_real_photo_of_a_cat_is_not_called_a_dog() -> None:
    path = _fixture("cat_only")
    assert path is not None, "no cat fixture available"

    context = _run(path)

    assert context.aborted
    assert context.packet.detection is not None
    assert not context.packet.detection.is_dog


def test_vram_returns_to_baseline_after_release() -> None:
    """With 6 GB the LLM phase cannot start until the CV stack has genuinely let go."""
    if not cuda_available():
        pytest.skip("no CUDA device")

    path = _fixture("single_dog")
    assert path is not None
    _run(path)

    assert (vram_used_mb() or 0.0) > 0.0
    report = model_manager.release_all()
    assert report["clean"], report
