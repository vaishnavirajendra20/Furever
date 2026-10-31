# Part 3 — detection, dog discrimination and segmentation

How stages B, C and D work, what they deliberately do not do, and what they get wrong.
Measured results live in [`part3_measurements.md`](part3_measurements.md), which is
generated; this file is the reasoning behind them.

## The shape of it

| Stage | Name | Does |
|---|---|---|
| A | `quality` | Frame-level quality gate (Part 2), now able to *defer* a marginal rejection |
| B+C | `detection` | RT-DETR pass → animal present? dog? which dog? |
| D | `segmentation` | SAM 2.1 box-prompted mask, cleaned and measured; derived crops; overlay |
| — | `subject_quality` | Re-measures quality on the dog crop instead of the whole frame |

B and C are one stage because they are one forward pass. The Evidence Packet still
reports `animal_present` and `is_dog` separately, because those answers mean different
things to a user: "that is a cat" and "there is nothing here" need different replies.

## Models

Both Apache-2.0. Ultralytics YOLO is AGPL-3.0 and is excluded on purpose — see
`PROJECT_STATE.md` §4.4.

- **RT-DETR `r50vd_coco_o365`** (~42 M parameters) for detection. `r18vd` was measured
  first and missed dogs that were heavily occluded or in an unusual pose; `r50vd` at a
  0.42 confidence threshold found every dog in the fixture set for no measurable latency
  cost. The full comparison is in the comment above `detector_model` in `app/config.py`.
- **SAM 2.1 tiny** (~31 M parameters) for segmentation, prompted with the detection box.
  A box, not a point: point prompts on a four-legged animal frequently return the head or
  the collar rather than the whole dog.

**Measured VRAM for both models resident: ~361 MB**, steady across 50 consecutive runs
with zero growth (`evaluate_detection.py --soak 50`). That is an order of magnitude below
the 2.5–3.5 GB the roadmap budgeted for the CV stack, which leaves considerably more room
than expected for the classifier in Part 6 and the LLM in Part 8.

## Decisions

### Which dog, when there are several

Ranked by `confidence × area^0.5 × centrality^0.5`, all candidates are reported in
`detection.dog_boxes`. An ambiguous multi-dog first pass is rejected with
`rejection_code: "multiple_dogs"`; the user must choose a subject through
`POST /analysis/{id}/subject` before downstream identification runs.

Each factor alone picks the wrong dog in an obvious way: confidence favours the clearest
dog even when it is a distant bystander, size favours whichever dog stood nearest the
lens, and centrality favours whatever happens to sit mid-frame. The dog someone
deliberately photographed is usually well detected, reasonably large *and* near the
middle.

Near-duplicate boxes are merged at IoU 0.75 first. RT-DETR needs no NMS, but it still
emits near-identical queries for a prominent subject, and counting one dog twice puts a
wrong `dog_count` in the packet and offers the user a choice between the same animal and
itself.

### Deferring a marginal quality rejection

Part 2's gate measures the whole frame, which is the wrong subject. A fixture photograph
of a sharp, well-lit dachshund in a dark room measured 3.62 sharpness with heavy shadow
clipping — dominated by the background — and was rejected, while the dog itself was
perfectly analysable.

So a frame-level rejection on sharpness, exposure or contrast is now **provisional**
unless it falls below a hard floor (`app/imaging/thresholds.py`). The pipeline looks for
the dog anyway and re-measures quality on the dog crop. Resolution rejections are never
provisional; missing pixels stay missing.

**The detector settles the deferred question, because it is the better evidence.** If it
recognised nothing at all — not one object of any class — the frame gate was right and the
user hears the quality reason, since a photo too dark to analyse must say so rather than
claim there is no dog in it. But if it recognised *anything*, the picture is legible and
the quality complaint was wrong. That case is common and specific: flat-shaded images —
drawings, cartoons, screenshots — under-read on any gradient measure for want of texture,
which is the same failure mode Part 2 documented for `Laplacian.var()` and which the hard
floor quietly reintroduced at the bottom of the range. Telling someone their cartoon is
out of focus, and to hold their dog still, is worse than saying nothing. "There is no dog
here" is true and actionable, and when the most confident object is a person we say that
instead.

The hard floors exist only to avoid spending GPU time on a frame with no signal in it.

## Recovery codes and registry safety

Rejected analysis results carry a stable `rejection_code` as well as human guidance:
`not_a_dog`, `multiple_dogs`, or `needs_better_photo`. Registry photo intake applies the
same subject checks before creating a sighting or passport and additionally returns
`subject_too_small` when the detected dog occupies too little of the frame. A detected
dog with a blurry, clipped, flat, or otherwise unusable crop cannot silently become a new
registry identity.

### A mask is measured, not trusted

SAM returns a plausible mask for almost any prompt, including a wrong one, and Part 4
derives body proportions from this outline. So `app/cv/masks.py` measures the result
independently of anything the model says about itself: box fill, solidity, boundary
smoothness, edge contact, fragmentation. A mask below `min_mask_quality` is reported with
a caveat rather than discarded, and an implausible one (a collar, or the whole frame)
drops `mask_available` to false while letting the analysis continue — the detection is
not in doubt just because the outline failed.

## Known limitations

These are documented rather than hidden, because none of them is fixable at this layer.

- **Wolves, foxes, coyotes and dingoes are not COCO classes.** They are reported as dogs,
  usually with high confidence. The open-set rejection score in Part 6 is the second line
  of defence; a small binary discriminator is possible later if it proves to matter.
- **Statues, drawings and photographs-of-photographs of dogs detect as dogs.** COCO's
  `teddy bear` class catches plush toys often enough to be worth a warning when it
  overlaps the chosen dog, but nothing here distinguishes a bronze retriever from a live
  one.
- **`dog_count` is right on 28 of 31** fixture photographs containing dogs, and wrong by
  one either way on the rest. A miscount is visible to the user and correctable from the
  overlay, which is why the count is surfaced rather than acted on silently.
- **The two worst masks in the fixture set score IoU below 0.70.** COCO polygons are
  coarse, so the figure understates real quality, but low-IoU cases are genuinely the
  hard ones — a dog against a similarly-coloured background.
- **Occlusion is inferred from mask shape**, not understood. A dog standing with legs
  apart is concave, and a dog behind a fence is fragmented; the second is caught reliably,
  the first sometimes flags as occluded when nothing is in front of it.

## Fixtures

`backend/scripts/fetch_detection_fixtures.py` builds a 45-image labelled set from COCO
val2017 — ground-truth polygon masks included, so mask IoU is measured against real
annotations rather than hand-drawn ones. It never touches manually added entries in
`labels.json`.

Still wanted, and not obtainable from COCO: **wolf, fox, plush dog, dog statue, black dog
on a dark background, white dog in snow**. Drop them into `fixtures/real/`, add a
`labels.json` entry with `expect_dog` and `dog_count`, and re-run
`evaluate_detection.py`. The last two are the classic segmentation failures and belong in
the set permanently so regressions are caught.
