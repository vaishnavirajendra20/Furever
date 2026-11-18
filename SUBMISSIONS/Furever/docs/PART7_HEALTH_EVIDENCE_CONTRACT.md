# Part 7 — Visible-health taxonomy and evidence contract

This contract defines what an image pipeline may record. It is veterinary-informed
screening language, not a diagnostic protocol. A result must remain useful when read by a
rescuer or volunteer who has not seen the image.

## Taxonomy

| ID | Observable sign | Examples of acceptable wording |
|---|---|---|
| `hair_loss` | Reduced or absent hair | “reduced hair visible on the left flank” |
| `redness` | Red or inflamed-looking colour change | “red colour change around the ear opening” |
| `crusting` | Adherent dry crust or scab-like material | “crusted material on the outer ear” |
| `scaling` | Flakes or scale-like surface material | “visible flakes over the shoulder” |
| `wound` | Visible break in the skin surface | “possible open skin area; image quality limits assessment” |
| `swelling` | Localised enlargement or asymmetry | “area appears enlarged compared with the other side” |
| `discharge` | Visible fluid or material leaving an opening | “visible discharge at the eye” |
| `eye_change` | Visible eye-area change | “eye appears partly closed or cloudy in this image” |
| `ear_change` | Visible ear-area change | “ear flap appears reddened or held differently” |
| `visible_parasite` | Visible insect, tick, or attached organism-like object | “small dark attached object visible; identity not confirmed” |
| `body_condition_concern` | Visible thinness or excess body covering | “ribs appear prominent from this angle” |
| `mobility_posture` | Visible stance, gait, or weight-bearing difference | “one hind limb appears less weight-bearing in this frame” |

The system may record `present=false` when a sign was specifically assessed and not seen.
It must use `confidence=null` or `quality_sufficient=false` when the image cannot support a
reliable judgement. It must not turn a missing view into a negative observation.

## Evidence fields and boundaries

`sign`, `present`, confidence, image quality, anatomical location, extent, and a neutral
evidence note describe the observation. `possible_explanations` are hypotheses for a later
conversation only. `urgency` is a conservative triage category, not a diagnosis.

The packet must never contain a confirmed diagnosis, disease claim, medication name,
dosage, prescription, treatment plan, or claim that the image proves pain, infection,
fracture, allergy, cancer, or any other condition. Confirmed diagnoses and prescriptions
belong only to a recorded veterinary visit.

## Annotation guide

Annotators label only what is visible in the supplied frame. They do not infer from breed,
location, owner text, or a familiar disease pattern. Mark the sign present only when the
visual evidence is sufficient; otherwise mark it unmeasured/low quality. Record one
anatomical region and a short neutral note. Do not use “looks like”, disease names, or
treatment language in the evidence note. A second annotator reviews ambiguous, low-quality,
and safety-relevant examples; disagreements are retained for agreement reporting.

## Confidence and quality rules

- confidence is a probability in `[0, 1]`, and is omitted when no calibrated estimate exists;
- quality is independent from confidence; blur, occlusion, lighting, distance, and view can
  make an observation unsupported;
- `present=true` is not permission to name a disease;
- uncertainty must be visible to downstream triage, never silently converted to “normal”;
- urgent means “seek prompt professional assessment may be appropriate”, not “this is an
  emergency diagnosis”.

## Prohibited output

The health packet and any owner-facing rendering must not say or imply: “diagnosed with”,
“definitely”, “confirmed”, a disease diagnosis from the photo, medication or dosage advice,
or a treatment prescription. Safe phrasing is “visible sign”, “possible explanation”, and
“the image is not enough to determine the cause; a veterinarian can assess it”.
