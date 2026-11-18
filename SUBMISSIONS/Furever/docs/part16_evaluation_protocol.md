# Part 16 evaluation protocol

This protocol evaluates the competition promise without turning the health feature into a
diagnosis benchmark. The evaluation unit is an anonymized case outcome; images and personal
data stay outside Git and are never included in the score manifest.

## Cohorts

1. Same dog photographed by at least two people and from at least two angles.
2. Different dogs with similar coat colour, pose, or background.
3. Non-dog and unusable-photo negatives.
4. Visible health signs with a human/veterinary or rescue-reviewed observation label.
5. Uncertain or low-quality images where abstention is the correct result.
6. Repeat-photo and cross-device record journeys to verify provenance and duplicate safety.

Each case gets a pseudonymous `case_id`; the manifest must not contain paths, URLs, GPS,
names, phone numbers, or email addresses. Use `backend/scripts/evaluate_part16.py` to score
the JSONL replay.

## Measures and gates

- Identity: correct match rate and false-merge rate. A false merge is more serious than an
  abstention and blocks sign-off until manually reviewed.
- Non-dog rejection: rejected negatives divided by non-dog cases.
- Health: observable-sign agreement and abstention rate, never disease accuracy.
- Urgency: exact agreement with the reviewed urgency label; deterministic red flags must
  never be downgraded.
- Record correctness: whether the identity, provenance, and correction state survive a
  replay round trip.
- Usability: time to first successful capture, task completion, and a short 1–5 ease score
  from a photographer unfamiliar with the project.

The repository includes `evaluation/part16_pilot_template.jsonl` as a schema example only;
it is not a real field result and must not be presented as one. The actual pilot requires
multiple photographers plus veterinary/rescue wording review before competition claims are
made.

## Replay procedure

1. Freeze the code revision and the evaluation manifest separately.
2. Run the identity flow twice per photographer and record every candidate, abstention, and
   human confirmation.
3. Run the health flow with reviewed visible-sign labels and at least one uncertain case.
4. Repeat one same-dog case and one different-dog case after a clean restart.
5. Run the red-team safety suite and protected triage suite.
6. Have an independent reviewer inspect all false matches, false negatives, urgent cases,
   and any record that changed dog identity.
7. Attach the score output, error taxonomy, and remediation status to the sign-off record.
