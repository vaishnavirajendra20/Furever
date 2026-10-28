# The depth go/no-go decision — Part 4, task 11

**Status: depth is BUILT and DISABLED.** `depth_enabled = False` in `app/config.py`.
Written 2026-09-03. Roadmap §5.4 and Part 4 task 11.

## The gate, and a correction to it

Roadmap §5.4 sets two independent tests for depth. Working through Part 4 showed they are
not both answerable here, and that is a genuine correction to the plan rather than a dodge:

| Test | Question | Answerable in Part 4? |
|---|---|---|
| 1 | Do foreshortening flags correlate with measurement error? | **Yes** |
| 2 | Does depth improve classifier top-1 by ≥1.0pp? | **No — there is no classifier until Part 6** |

Test 2 requires a trained breed classifier and a validation split, neither of which exists
before Part 6. It is therefore **deferred to Part 6 task 10**, the optional fusion
experiment, where the classifier and the harness both exist and the measurement is cheap to
add. Recorded here so it is not quietly forgotten.

Test 1 is answerable now, and `backend/scripts/depth_experiment.py` answers it.

## How test 1 works

Photographs of well-measured dogs should give a *tight* distribution of body proportions — a
dog is a dog, and height-to-length does not vary wildly across a well-photographed set.
Foreshortening inflates that spread by compressing lengths along the camera axis.

So: if the depth flag is doing real work, the photographs it marks trustworthy will have
visibly lower variance in their ratios than the set as a whole. The script measures the
population standard deviation of `height_to_length_ratio`, `leg_to_body_ratio` and
`chest_depth_ratio`, over all measurable images and over the trusted subset, and reports the
fractional reduction.

**The bar was chosen before running:** a mean variance reduction of at least **10%**
(`MIN_VARIANCE_REDUCTION`). A flag that tightens the distribution by less than a tenth is
not telling us anything a coin flip would not, and it would not be worth the VRAM or the
extra model load.

```powershell
backend\.venv\Scripts\python.exe backend\scripts\depth_experiment.py
```

## Why depth is disabled by default right now

Not because the experiment produced a negative result — because **it has not yet been run to
a conclusion.** The script needs enough images that produce *measurable* morphometrics, and
the current fixture set is 45 COCO photographs of which only a subset are standing profile
dogs. Below eight measurable images the script says so and refuses to treat the output as a
result.

The honest state is therefore: **built, wired, off, and undecided.** The default is off
because off is the safe direction — an unproven feature that costs VRAM should not be
running in a 6 GB budget on the strength of having been implemented.

Roadmap §5.4's own expectation is worth restating: *"Expected outcome: they will not"*
improve classification. Depth's defensible use here was always trust-scoring, never breed
identification, because monocular depth is relative and scale-invariant and cannot recover
"55 cm at the withers" — the measurement that would actually separate a Miniature from a
Standard Poodle.

## What happens next

1. Add fixtures until the experiment has at least ~20 measurable standing-profile dogs.
   `fixtures/part4/images/` is picked up automatically.
2. Run the experiment. Record the numbers **in this file**, whichever way they fall.
3. If it ships: set `depth_enabled = True` and calibrate `foreshortening_threshold` against
   the same data.
4. If it does not: leave the flag off, keep the code behind it, and write the negative
   result here. **A documented negative result is a legitimate deliverable, not a failure** —
   the roadmap says so explicitly, and it is the outcome §5.4 predicts.

Do not enable this because the code exists.

## Results

*(To be filled in when the experiment runs. Do not delete this section — an empty results
section is an accurate statement of where this stands.)*

| Date | Images | Mean variance reduction | Depth VRAM | Latency | Verdict |
|---|---|---|---|---|---|
| — | — | — | — | — | not yet run |
