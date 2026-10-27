"""Measure Part 3 against the labelled fixture set.

Produces the numbers Part 3's completion criteria are stated in - the dog/not-dog
confusion matrix, mask IoU against COCO's ground-truth polygons, per-stage latency, and
whether VRAM comes back after the run - and writes them to docs/part3_measurements.md.

This is the file to re-run after touching a threshold. Thresholds in this project are
calibrated against measurements, never against intuition (PROJECT_STATE.md section 6).

    backend/.venv/Scripts/python.exe backend/scripts/evaluate_detection.py
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.imaging.normalize import normalise  # noqa: E402
from app.imaging.validation import validate_upload  # noqa: E402
from app.pipeline.context import PipelineContext  # noqa: E402
from app.pipeline.model_manager import model_manager, vram_used_mb  # noqa: E402
from app.services.analysis_service import build_pipeline  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "real"
LABELS_PATH = FIXTURE_ROOT / "labels.json"
REPORT_PATH = REPO_ROOT / "docs" / "part3_measurements.md"


@dataclass
class Row:
    name: str
    scenario: str
    expect_dog: bool
    got_dog: bool
    expect_count: int
    got_count: int
    dog_confidence: float | None
    mask_quality: float | None
    iou: float | None
    occluded: bool
    truncated: bool
    seconds: float
    aborted_reason: str | None


@dataclass
class Summary:
    rows: list[Row] = field(default_factory=list)

    @property
    def true_positive(self) -> int:
        return sum(1 for r in self.rows if r.expect_dog and r.got_dog)

    @property
    def false_negative(self) -> int:
        return sum(1 for r in self.rows if r.expect_dog and not r.got_dog)

    @property
    def false_positive(self) -> int:
        return sum(1 for r in self.rows if not r.expect_dog and r.got_dog)

    @property
    def true_negative(self) -> int:
        return sum(1 for r in self.rows if not r.expect_dog and not r.got_dog)

    @property
    def precision(self) -> float:
        denominator = self.true_positive + self.false_positive
        return self.true_positive / denominator if denominator else 0.0

    @property
    def recall(self) -> float:
        denominator = self.true_positive + self.false_negative
        return self.true_positive / denominator if denominator else 0.0

    @property
    def ious(self) -> list[float]:
        return [r.iou for r in self.rows if r.iou is not None]


def _ground_truth_mask(record: dict[str, Any], size: tuple[int, int]) -> np.ndarray | None:
    """Load the COCO mask and resample it to the analysis image's size.

    Nearest-neighbour, because a binary mask resampled with interpolation acquires grey
    edges that quietly inflate or deflate the IoU depending on the threshold you pick.
    """
    relative = record.get("mask")
    if not relative:
        return None
    path = FIXTURE_ROOT / relative
    if not path.is_file():
        return None
    with Image.open(path) as img:
        resized = img.convert("L").resize(size, Image.Resampling.NEAREST)
    return np.asarray(resized) > 127


def _iou(predicted: np.ndarray, truth: np.ndarray) -> float:
    intersection = np.logical_and(predicted, truth).sum()
    union = np.logical_or(predicted, truth).sum()
    return float(intersection / union) if union else 0.0


def evaluate(limit: int | None = None) -> Summary:
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))["images"]
    runner = build_pipeline()
    summary = Summary()

    for index, (name, record) in enumerate(sorted(labels.items())):
        if limit is not None and index >= limit:
            break
        path = FIXTURE_ROOT / record["path"]
        if not path.is_file():
            print(f"  missing: {path}")
            continue

        upload = validate_upload(path.read_bytes())
        normalised = normalise(upload)

        context = PipelineContext()
        context.artifacts.update(
            analysis_image=normalised.analysis,
            working_image=normalised.working,
            original_width=normalised.original_width,
            original_height=normalised.original_height,
        )

        started = time.perf_counter()
        context = runner.run(context)
        elapsed = time.perf_counter() - started

        packet = context.packet
        detection = packet.detection
        segmentation = packet.segmentation

        iou = None
        mask = context.artifacts.get("mask")
        if mask is not None:
            truth = _ground_truth_mask(record, normalised.analysis.size)
            if truth is not None:
                iou = _iou(mask > 0, truth)

        summary.rows.append(
            Row(
                name=name,
                scenario=record["scenario"],
                expect_dog=bool(record["expect_dog"]),
                got_dog=bool(detection and detection.is_dog),
                expect_count=int(record["dog_count"]),
                got_count=detection.dog_count if detection else 0,
                dog_confidence=detection.dog_confidence if detection else None,
                mask_quality=segmentation.mask_quality if segmentation else None,
                iou=iou,
                occluded=bool(detection and detection.occluded),
                truncated=bool(detection and detection.truncated),
                seconds=elapsed,
                aborted_reason=context.abort_reason,
            )
        )
        flag = "ok " if summary.rows[-1].expect_dog == summary.rows[-1].got_dog else "MISS"
        print(
            f"  {flag} {name} {record['scenario']:<16} "
            f"dog={summary.rows[-1].got_dog} n={summary.rows[-1].got_count} "
            f"iou={iou if iou is None else round(iou, 3)} {elapsed:.2f}s"
        )

    return summary


def report(summary: Summary, vram: dict[str, Any]) -> str:
    ious = summary.ious
    times = [r.seconds for r in summary.rows]
    misses = [r for r in summary.rows if r.expect_dog != r.got_dog]
    count_wrong = [r for r in summary.rows if r.expect_dog and r.got_count != r.expect_count]

    lines = [
        "# Part 3 measurements",
        "",
        "Generated by `backend/scripts/evaluate_detection.py`. Do not edit by hand -",
        "re-run it after changing any detection or mask threshold.",
        "",
        f"Fixtures: **{len(summary.rows)}** images from COCO val2017 "
        f"(`backend/scripts/fetch_detection_fixtures.py`).",
        "",
        "## Dog / not-dog",
        "",
        "| | predicted dog | predicted not-dog |",
        "|---|---|---|",
        f"| **is a dog** | {summary.true_positive} | {summary.false_negative} |",
        f"| **is not a dog** | {summary.false_positive} | {summary.true_negative} |",
        "",
        f"Precision **{summary.precision:.3f}**, recall **{summary.recall:.3f}**.",
        "",
    ]

    if misses:
        lines += ["Disagreements:", ""]
        lines += [
            f"- `{r.name}` ({r.scenario}): expected dog={r.expect_dog}, got {r.got_dog}."
            + (f" Reason given: {r.aborted_reason}" if r.aborted_reason else "")
            for r in misses
        ]
        lines.append("")

    lines += [
        "## Dog count",
        "",
        f"Correct on **{len([r for r in summary.rows if r.expect_dog]) - len(count_wrong)}"
        f"/{len([r for r in summary.rows if r.expect_dog])}** images containing dogs.",
        "",
    ]
    if count_wrong:
        lines += [
            f"- `{r.name}`: expected {r.expect_count}, got {r.got_count}" for r in count_wrong
        ] + [""]

    lines += ["## Mask IoU against COCO polygons", ""]
    if ious:
        lines += [
            f"- images with ground truth: **{len(ious)}**",
            f"- mean IoU: **{statistics.mean(ious):.3f}** (target > 0.85)",
            f"- median IoU: **{statistics.median(ious):.3f}**",
            f"- worst: **{min(ious):.3f}**, best: **{max(ious):.3f}**",
            f"- below 0.70: **{len([i for i in ious if i < 0.70])}**",
            "",
            "COCO polygons are coarse - they are traced by annotators at low vertex counts,",
            "so a pixel-accurate mask scores meaningfully below 1.0 against them. Read this",
            "number as a floor on segmentation quality, not a ceiling on it.",
            "",
        ]
    else:
        lines += ["No ground-truth masks were available.", ""]

    truncated_rows = [r for r in summary.rows if r.scenario == "dog_truncated" and r.got_dog]
    flagged = [r for r in truncated_rows if r.truncated]
    occluded = [r for r in summary.rows if r.occluded]
    lines += [
        "## Truncation and occlusion",
        "",
        f"- fixtures labelled `dog_truncated` where the dog was found: **{len(truncated_rows)}**",
        f"- of those, flagged `truncated`: **{len(flagged)}**",
        f"- flagged `occluded` across the whole set: **{len(occluded)}**",
        "",
        "Both flags matter downstream rather than here: Part 4 measures body proportions",
        "from the outline, and a dog that runs off the frame or is half hidden makes every",
        "one of those ratios wrong in a way nothing later can detect.",
        "",
    ]

    # The first image pays for loading both models, which is not what a user experiences
    # on any request after the first. Reporting one number for both would hide the real
    # steady-state figure behind a one-off cost.
    warmup, steady = times[0], times[1:] or times
    lines += [
        "## Latency",
        "",
        f"- first image, including model load: **{warmup:.2f} s**",
        f"- steady state: mean **{statistics.mean(steady):.2f} s**, "
        f"median **{statistics.median(steady):.2f} s**, max **{max(steady):.2f} s** "
        "per image (target < 3 s)",
        "",
        "## VRAM",
        "",
        f"- after `release_all()`: **{vram.get('vram_after_mb')} MB** "
        f"(threshold {vram.get('threshold_mb')} MB, clean: {vram.get('clean')})",
        "",
    ]
    return "\n".join(lines) + "\n"


def soak(runs: int) -> dict[str, Any]:
    """Run the pipeline ``runs`` times on one photo and watch VRAM.

    The leak test. With 6 GB of VRAM the LLM phase cannot start until the CV stack has
    genuinely let go, so a slow leak would not fail loudly - it would quietly push the
    LLM into system memory and make everything an order of magnitude slower with no
    error at all (PROJECT_STATE.md section 4.4).
    """
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))["images"]
    record = next(r for r in labels.values() if r["scenario"] == "single_dog")
    data = (FIXTURE_ROOT / record["path"]).read_bytes()
    runner = build_pipeline()

    samples: list[float] = []
    for index in range(runs):
        normalised = normalise(validate_upload(data))
        context = PipelineContext()
        context.artifacts.update(
            analysis_image=normalised.analysis,
            working_image=normalised.working,
            original_width=normalised.original_width,
            original_height=normalised.original_height,
        )
        runner.run(context)
        context.release_artifacts()
        current = vram_used_mb()
        if current is not None:
            samples.append(current)
        if (index + 1) % 10 == 0:
            print(f"  {index + 1}/{runs} runs, VRAM {current} MB")

    report_data: dict[str, Any] = {"runs": runs}
    if samples:
        # Compare the settled figure after a few runs with the final one: allocator churn
        # in the first runs is normal, a rising trend afterwards is not.
        settled = samples[min(4, len(samples) - 1)]
        report_data.update(
            settled_mb=round(settled, 1),
            final_mb=round(samples[-1], 1),
            growth_mb=round(samples[-1] - settled, 1),
            peak_mb=round(max(samples), 1),
        )
    report_data["release"] = model_manager.release_all()
    return report_data


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Part 3 on the fixture set.")
    parser.add_argument("--limit", type=int, default=None, help="Only the first N fixtures.")
    parser.add_argument(
        "--soak",
        type=int,
        default=0,
        help="Instead of evaluating, run the pipeline N times and report VRAM growth.",
    )
    parser.add_argument("--no-report", action="store_true", help="Print only, do not write.")
    args = parser.parse_args()

    if not LABELS_PATH.is_file():
        print(f"No fixtures. Run fetch_detection_fixtures.py first ({LABELS_PATH} missing).")
        return 1

    if args.soak:
        print(json.dumps(soak(args.soak), indent=2))
        return 0

    summary = evaluate(args.limit)
    before = vram_used_mb()
    vram = model_manager.release_all()
    vram["vram_during_mb"] = before

    text = report(summary, vram)
    print()
    print(text)
    if not args.no_report:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(text, encoding="utf-8")
        print(f"written to {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
