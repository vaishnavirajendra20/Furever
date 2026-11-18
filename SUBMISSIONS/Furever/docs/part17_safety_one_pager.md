# Furever safety one-pager

## The boundary

Furever is decision support for community caregivers. It is not a veterinarian, a diagnosis
engine, or a medication prescriber.

## Four safeguards

1. **Identity is reviewable.** A visual match is advisory; ambiguous candidates remain
   pending and every correction preserves an audit trail.
2. **Health is observation-only.** The system records visible signs, quality, confidence,
   provenance, and possible explanations. It does not claim disease certainty.
3. **Urgency has a deterministic floor.** Structured red flags cannot be downgraded by an
   LLM or by free-text prompt injection.
4. **Escalation is human-facing.** Serious cases point to a vet or rescue team and never
   prescribe medication or dosage.

## Privacy

Photos are normalised without EXIF metadata, public summaries omit raw coordinates, and
location is consent-gated. The LLM receives structured observations only, never the source
image, image bytes, path, or URL.

## Honest limitation

The current health predictor safely abstains without an approved labelled dataset. Field
accuracy claims require the multi-photographer pilot and veterinary/rescue review described
in Part 16.
