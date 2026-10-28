# Part 4 — pose, morphometrics, appearance

How the feature layer works, what it refuses to do, and which of its numbers are calibrated
against reality and which are not. Written 2026-09-03.

Read `docs/pose_bakeoff.md` for why ViTPose+ was chosen, and `docs/part4_depth_gate.md` for
the depth decision.

## What this part turns the dog into

Part 3 leaves an outlined dog. Part 4 turns that outline into named, measurable features —
the vocabulary the Evidence Packet speaks in, and the thing Part 8's verification agent
checks the classifier's answer *against*. Without them the LLM would only be able to
rubber-stamp a breed prediction it has no independent evidence about.

```
mask + crops  ->  pose (Stage F)  ->  view, posture  ->  morphometrics
                                                     \-> ear shape, tail carriage
              ->  appearance (Stage E)               ->  colour, pattern, coat
              ->  depth (Stage G, gated)             ->  foreshortening trust score
```

## The rule everything obeys

**A measurement that could not be taken is `None`.** Not zero, not a fallback, not a value
carried over from a lower-confidence landmark.

This is enforced in `app/cv/morphometrics.py` and tested in
`tests/test_part4_invariants.py`, which is marked `@pytest.mark.protected`. A ratio is
refused when any of these hold:

- a landmark it needs is missing or below `pose_keypoint_confidence_floor`;
- the **view** forbids it — length in a frontal view is foreshortened to nonsense;
- the **posture** forbids it — a lying dog has no meaningful leg-to-body ratio;
- the **mask** it would be measured against is below `min_mask_quality`.

Every refusal records a reason, which is logged. A silent omission is indistinguishable
from a bug.

## View and posture are gates, not labels

`app/cv/view_posture.py` decides these before anything is measured, because they determine
what *may* be measured. Both are geometric rules over landmarks rather than learned
classifiers — there is no labelled view/posture corpus for dogs, so a learned model would
be trained on labels we invented anyway, and a rule that can be read and argued with is
worth more.

**View** comes from lateral landmark separation: in profile the two shoulders project
almost on top of each other; head-on they separate to nearly the width of the chest.
Normalised by neck-to-tail span, so it is scale-invariant.

**Posture** comes from limb folding and spine tilt. Standing has hocks and elbows well
below hips and shoulders with a level spine; lying has neither leg extended; sitting has the
rear collapsed while the front stays extended.

Measurement is permitted only for a **standing dog in profile**. That is deliberately
strict, and it means a large share of real uploads will produce no proportions at all —
which is the correct outcome, and why the system degrades to a classifier-only result
rather than to wrong numbers.

## The six ratios

| Ratio | Measured from | Notes |
|---|---|---|
| `height_to_length_ratio` | shoulder to ground, over neck-to-tail | Ground line prefers the mask bottom over a paw landmark |
| `leg_to_body_ratio` | shoulder to front paw | Standing only |
| `chest_depth_ratio` | shoulder-to-elbow drop | A proxy — AP-10K has no brisket landmark |
| `muzzle_to_skull_ratio` | nose-to-eye over eye-to-neck | Head landmarks only, so it survives a three-quarter view |
| `ear_to_head_ratio` | **mask contour** | AP-10K has no ear keypoints |
| `tail_to_body_ratio` | **mask contour** | AP-10K gives a tail *base* and no tip |

The last two come from `app/cv/contour_features.py` rather than from pose, and they are the
least certain things this part produces. Cropped ears are never claimed: a cropped ear and a
naturally erect ear differ in ways a silhouette cannot settle, and guessing at a surgical
alteration would be an unpleasant error to show a user. Docked and bobtail are likewise
never claimed, because both look identical to a rear-occluded dog.

## Asymmetry is an observation, never a finding

`_asymmetry()` compares left and right landmark heights, normalised by body length. The
strings it produces are hedged to the photograph — "sit at noticeably different heights in
this photo" — and a protected test asserts they contain none of *lame, limp, injury,
diagnosis, fracture, pain*.

Roadmap §5.5 is the reason: a single still photograph cannot establish a clinical fact, and
Part 9's triage must treat these as context only.

## Colour

CIELAB k-means over masked pixels, mapped to a closed vocabulary, with `unknown` allowed
when a cluster centre sits too far from every reference.

Two things about the white balance are worth knowing:

**Plain grey-world fails on the photographs this application actually receives.** A dog on
vivid grass makes the frame average green, and "correcting" that pushes a white dog magenta.
This was not hypothetical — it was caught by `test_colour_ignores_the_background` during
Part 4, with the white dog coming out at Lab (81, 42, −28).

**The fix is to estimate the illuminant from low-saturation pixels only.** A vividly
coloured pixel is evidence about the grass, not about the light falling on it. The cut is
absolute (`_NEUTRAL_SATURATION`), not a percentile — a percentile always admits some
fraction of the frame, so a photo that is three-quarters grass would still be judged mostly
by the grass, which is the exact failure being prevented. When no neutral surface exists
anywhere, no correction is applied and colour confidence drops instead.

## Coat length is read from the silhouette, not the interior

Counter-intuitive but correct, and the roadmap specifies it: a long coat makes the outline
ragged and soft, while a smooth coat gives a crisp edge. Interior texture is dominated by
markings and lighting — a black dog has almost no measurable interior texture whatever its
coat length.

The boundary gradient is normalised by the image's own 99th-percentile gradient magnitude,
following the project's `edge_sharpness` convention. Without that normalisation, blur and
coat length are the same signal, and an out-of-focus photo of a short-coated dog reads as
long-coated.

## What is measured, and what is still assumed

This is the honest part.

**Measured and verified:**

- The install-friction bake-off (`docs/pose_bakeoff.md`) — both alternatives were attempted
  and both failed, with the actual errors recorded.
- Boundary roughness is monotone in edge softness: 0.50 crisp → 0.90 at blur radius 2 →
  0.95 at radius 5. Tested.
- Every `None`-gating rule, by the protected invariant suite.
- The feature vector's fixed length and its missing-versus-zero distinction.

**Not yet calibrated — these thresholds are reasoned guesses, not fitted values:**

- `_SHORT_MAX` / `_MEDIUM_MAX`, the coat-length cut points. The *signal* is verified; the
  *labels* are not. A synthetic block has no coat, so tuning against one would fit the
  fixture rather than the phenomenon.
- The view spread thresholds (0.25, 0.55) and every posture drop threshold.
- The Lab reference points in `COLOUR_VOCABULARY`, and `_MAX_VOCABULARY_DISTANCE`.
- `foreshortening_threshold`.

### Measured on 31 real dog photographs, and it is not good

After fixing the broken pose checkpoint (see `docs/pose_bakeoff.md`), the view/posture
distribution over the 31 COCO dog fixtures is:

| Classification | Count |
|---|---|
| frontal / anything | 19 |
| unknown / unknown | 8 |
| three_quarter | 2 |
| profile | **0** |
| **usable_for_measurement** | **0 of 31** |

**No morphometric ratio is currently produced for any real photograph.** Nineteen of
thirty-one dogs reading as head-on is not credible for a general photo corpus, so the view
rule's lateral-spread thresholds (0.25 and 0.55) are not merely uncalibrated - they are
probably wrong.

They have deliberately **not** been adjusted. There is no ground truth to adjust them
against, and tuning thresholds until a pleasing number of photographs become "measurable"
is fitting to noise, not calibration - it would manufacture measurements rather than earn
them. The refusal path is verified and correct; the acceptance path is unproven.

This makes the annotation step blocking rather than optional, and it is the single most
important thing to do next in this part.

**These four accuracy criteria are therefore not yet ticked:**

- [ ] Colour vocabulary correct on ≥85% of the colour fixture set
- [ ] View classification >85%
- [ ] Posture classification >85%
- [ ] Morphometrics within tolerance on an annotated set

They are blocked on ground truth, not on code. There is no file anywhere in this repository
that says what colour the dog in a given photograph actually is.

## How to unblock the accuracy criteria

```powershell
# 1. Label. Predictions are pre-filled, so this is correcting, not typing.
backend\.venv\Scripts\python.exe backend\scripts\annotate_part4.py
#    then open http://127.0.0.1:8009

# 2. Score against those labels.
backend\.venv\Scripts\python.exe backend\scripts\evaluate_part4.py
```

`evaluate_part4.py` **refuses to run without annotations** rather than falling back to
self-generated labels. A score measured against the code's own output is not evidence of
anything, and it would look like evidence, which is worse than having no number at all.

Once there are numbers, calibrate the thresholds listed above against them and re-run. Then
tick the criteria in the roadmap with the measured figures.

### 2026-09-05 update — this was done, and recalibration is not the fix

45 COCO images were hand-annotated. Along the way, two tooling bugs were found and fixed:
the fixture directory (`fixtures/real/coco/images`) is Part 3's detector-precision set, which
deliberately includes 14 non-dog distractors and 7 ambiguous multi-dog scenes with no way to
tell the annotator which dog the pipeline measured. Both `annotate_part4.py` and
`evaluate_part4.py` now filter against `fixtures/real/labels.json` (`expect_dog`/`dog_count`),
leaving 24 clean, unambiguous labels — real ground truth, correctly scoped.

Scored against those 24: **view 14.3% (n=21), posture 25.0% (n=20), colour 83.3% (n=24)** —
all below the 85% gate. `ear_shape` and `tail_carriage` both scored 0%, but that is a
downstream consequence of the view gate (`_EAR_VIEWS` requires `profile_*`/`three_quarter`,
which the view classifier essentially never outputs correctly) rather than a separate bug.

A follow-up diagnostic measured three independent geometric signals against the same 24
labels: the existing shoulder/hip lateral-spread ratio, the detection box's aspect ratio,
and the segmentation mask's own shape (eccentricity via image moments — the whole silhouette,
not two keypoints). **All three overlap heavily across true view classes.** Mask elongation
for `profile_left`/`profile_right` ranged 1.3–6.7; `frontal` ranged 1.7–4.7 — nearly the same
span. The dominant driver is posture, not view: a sitting frontal dog and a standing profile
dog can produce a similar 2D silhouette, while a jumping profile dog looks nothing like a
standing one. **This rules out threshold recalibration as the fix** — the signal itself does
not separate the classes, on three independent measures, not one bad guess.

24 labels across 5 view × 6 posture classes is also 1–3 examples per cell: too thin to fit
any new rule (geometric or learned) without overfitting to this specific set — exactly the
"tuning until a pleasing number" trap this document already warned against, just with a
model instead of a threshold.

**Decision: Part 4 is deferred rather than reworked blind.** See `PROJECT_STATE.md` §3.2 for
the resume trigger (Part 6, task 10) and what a real fix needs (more class-balanced data, or
a different signal — posture-conditioned features and a small learned classifier are both
untried). Breed identification itself does not depend on any of this; see that same section
for why deferring is safe.
