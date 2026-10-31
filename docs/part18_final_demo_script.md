# Part 18 — Final demonstration script

Target length: 6–8 minutes. Use the synthetic profiles in `evaluation/part17_demo_profiles.json`.

1. Open the registry and explain that a photograph creates a reviewable care record, not
   an automatic identity decision.
2. Upload the first synthetic dog photo. Show the candidate match, confidence wording, and
   visible distinguishing marks.
3. Confirm the identity as a human reviewer. Open the care passport and show sightings,
   provenance, verification status, and approximate area.
4. Add a new observation or veterinary record. Point out that source, timestamp, and
   verification state remain visible.
5. Ask the care assistant about the visible concern. Show that it receives structured
   observations, not the photo, and uses possible explanations rather than a diagnosis.
6. Trigger the serious-care path. Show the red-flag urgency, care summary, and vet/rescue
   escalation without medication or dosage instructions.
7. Repeat with a different dog. Show that the system rejects an unsafe cross-dog match or
   asks for confirmation instead of silently merging passports.
8. Finish on the safety one-pager and state the known limitations: no trained health
   checkpoint is claimed, the demo data is synthetic, and field validation is pending.

## Presenter guardrails

- Say “visible observation” or “possible concern,” never “diagnosis.”
- Do not invent accuracy, latency, field-pilot, or veterinary-review results.
- Do not show raw coordinates, private contact details, source paths, or secrets.
- If a result is unknown or abstains, present that as the safe and valid outcome.

