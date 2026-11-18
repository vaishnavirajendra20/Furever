# Pose model bake-off — Part 4, task 1

**Decision: ViTPose+ *base* with the AP-10K expert, run through `transformers`.**
Measured 2026-09-03. Roadmap Part 4 task 1.

> The `-small` variant was chosen first and then rejected on measurement: its AP-10K expert
> is broken. See "The variant choice was decided by measurement" below - it is the most
> important section in this file.

The roadmap named two candidates — SuperAnimal-Quadruped (DeepLabCut) and ViTPose + AP-10K
(MMPose) — and six criteria: keypoint completeness, confidence under non-standard postures,
inference latency, VRAM, **installation friction on Windows**, and licence.

Installation friction decided it before any image was scored, and that is a legitimate
outcome: it is one of the six criteria, not a shortcut past them. Both alternatives were
attempted, and both failed in ways that are recorded here rather than asserted.

## What was measured, and how

`pip install --dry-run` against the project venv, which performs full dependency resolution
without modifying anything. The venv holds Python 3.12.1, torch 2.13.0+cu126, numpy 2.5.2,
scipy 1.18.1, OpenCV 5.0.0.

### MMPose — cannot be installed

```
ERROR: Failed to build 'mmcv' when getting requirements to build wheel
ModuleNotFoundError: No module named 'pkg_resources'
```

`mmcv` publishes no wheel for this Python/torch/Windows combination, so pip falls back to
building it from source. The build fails immediately: `mmcv`'s `setup.py` imports
`pkg_resources`, which modern setuptools no longer provides in the isolated build
environment. Getting past it needs a pinned older setuptools *and* an MSVC toolchain to
compile the CUDA extensions — and would then need to be reproduced by anyone who ever sets
this project up again.

### DeepLabCut — installs, but breaks the existing stack

Resolution succeeds. What it would do is the problem:

| Package | Installed | DeepLabCut wants |
|---|---|---|
| **numpy** | **2.5.2** | **1.26.4** — a major-version downgrade |
| scipy | 1.18.1 | 1.17.1 |
| opencv-python-headless | 5.0.0 | 4.11.0.86 |
| opencv-python | *(deliberately absent)* | 4.11.0.86 — the GUI build |

The numpy downgrade is disqualifying on its own. torch 2.13.0+cu126, OpenCV 5.0 and the
rest of the Part 1–3 stack are built against numpy 2.x; dropping to 1.26.4 to add a pose
model would break detection and segmentation, which already work and are already measured.

It would also install `opencv-python`, the GUI build that `pyproject.toml` explicitly avoids
in favour of `opencv-python-headless`.

The roadmap anticipated this and offers a mitigation: isolate the pose model in its own venv
behind a subprocess or local HTTP boundary. That remains available, and the `PipelineStage`
interface would make the swap invisible to the rest of the system. It was not taken here
because a third candidate needed no isolation at all.

### ViTPose+ — already present

`transformers` 5.16.1, already in the venv for RT-DETR and SAM 2.1, ships
`VitPoseForPoseEstimation`. No new dependency, no build step, no version conflict, no
subprocess boundary. The checkpoint downloads into the existing `backend/.cache/hf`.

This candidate is *the same architecture the roadmap named* — ViTPose with AP-10K weights.
Only the runtime differs: `transformers` rather than MMPose. The model that was chosen is
the model that was planned.

## Scoring the two runnable configurations

`backend/scripts/pose_bakeoff.py` scores the ViTPose variants on the fixture photographs for
keypoint completeness, mean confidence, the fraction of images that end up measurable, and
latency and VRAM. Run it with:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\pose_bakeoff.py
```

Results land in `docs/pose_bakeoff.json`.

### The variant choice was decided by measurement, and it mattered enormously

**`vitpose-plus-small`'s AP-10K expert is broken. Use `vitpose-plus-base`.**

This was found by running the pipeline over real photographs rather than by reading
documentation, and it had been silently corrupting everything downstream.

ViTPose+ is one backbone with six dataset-specific expert heads. On the **small**
checkpoint, only expert 0 (COCO) produces usable output on a dog:

| Expert | Keypoints landing inside the dog's box (small) | (base) |
|---|---|---|
| 0 — COCO | 17/17 | 15-17/17 |
| 1 — AIC | 3/17 | 6-12/17 |
| 2 — MPII | 2/17 | 11-17/17 |
| **3 — AP-10K** | **1/17** | **14-17/17** |
| 4 — APT-36K | 2/17 | 13-17/17 |
| 5 — COCO-WholeBody | 0/17 | 0/17 |

On the small checkpoint the AP-10K expert collapsed `neck` and `tail_base` onto the same
pixel - a neck-to-tail body span of **1 to 6 pixels** on most photographs. Since every
morphometric normalises by that span, and posture is judged by limb drop *relative to* it,
the consequence was that **20 of 31 real dog photographs classified as "lying"**. Nothing
was obviously wrong in any log; the numbers were simply meaningless.

Switching to `vitpose-plus-base` restored real spans (13-131 px, 0.07-0.48 of box width)
and dropped "lying" from 20 of 31 to 1 of 31.

**Measured cost of the larger checkpoint:** 478 MB VRAM, 26 ms per photograph, 654 MB total
for the CV stack against 5,602 MB usable. The roadmap's note that there is far more VRAM
headroom than budgeted is what makes this affordable.

The lesson generalises: **a pose model that loads, returns 17 confident keypoints, and
releases its VRAM cleanly can still be entirely wrong.** Confidence scores were 0.85-1.00
for landmarks stacked on top of each other. Nothing short of checking the geometry against
a real photograph would have caught it.

> **Status: the remaining runtime scores are not filled in here.** `pose_bakeoff.py` will
> produce completeness and latency figures across the fixture set; the accuracy half of
> Part 4 is blocked on annotation (see `docs/part4_features.md`).

## The trap this leaves behind

The expert is selected at inference by `dataset_index`. The checkpoint's `id2label`
describes **COCO humans** — wrists, ankles — because COCO is expert 0. Passing
`dataset_index=3` selects the AP-10K expert, and the same 17 output channels then mean
*animal* keypoints.

**The config's label map is not corrected for this.** Trusting it would silently mislabel
every landmark: "left_wrist" where the model means "left front paw". The correct mapping
lives in `AP10K_KEYPOINTS` in `app/cv/pose.py`, and `app/cv/pose.py` raises rather than
relabelling if a checkpoint ever returns a different number of keypoints.

Expert order is COCO, AIC, MPII, **AP-10K**, APT-36K, COCO-WholeBody.

## Licence

Apache-2.0 (`transformers`, and the ViTPose weights on the Hub), consistent with the
project's deliberate Apache path — see roadmap §4.1. DeepLabCut is LGPL-3.0 and MMPose is
Apache-2.0, so neither was excluded on licence grounds; both were excluded on installability.

## If this needs revisiting

The reason to revisit is accuracy, not convenience. If ViTPose+ AP-10K turns out to place
landmarks poorly on real user photographs — particularly on sitting, lying and head-on dogs,
which the roadmap flags as a large share of real uploads — then SuperAnimal-Quadruped in an
isolated venv behind a subprocess boundary is the next thing to try, and the cost of that
isolation is worth paying for a materially better model. Measure first.
