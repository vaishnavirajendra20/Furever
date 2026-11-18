# Judge FAQ

## What is original here?

Furever joins visual re-identification, community sightings, provenance-aware care history,
visible-sign screening, a safety-bounded assistant, and real-world escalation in one street-
dog workflow. The identity is a shared dog record, not a contributor account.

## Does the AI diagnose the dog?

No. The visual model can record an observable sign and uncertainty. The assistant can explain
possible concerns and urgency, but a veterinarian must assess the dog. Medication and dosage
advice is blocked.

## What happens when the match is uncertain?

The system abstains or presents candidates for human confirmation. It never silently attaches
a sighting to a different dog's passport.

## What happens to location data?

Precise GPS is not shown in public care summaries. Location sharing is consent-gated and
stored at approximate precision; vulnerable locations are protected more aggressively.

## Can the same photo be used again?

Yes. Repeat photos are allowed for follow-up checks and do not create duplicate passports.

## What happens if the backend, map service, or LLM is unavailable?

The UI says what failed and offers a retry or deterministic fallback. A failed optional
service does not rewrite the underlying care record.

## What have you measured?

The repository contains protected safety tests, deterministic matching tests, a replay
scorecard, and a deployment rehearsal. Real-world identity and health metrics require the
planned multi-photographer pilot; we do not present template data as field performance.
