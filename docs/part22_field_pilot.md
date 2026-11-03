# Part 22 — Field pilot and real-world error review

Part 22 provides the reproducible, anonymized pilot contract. It does not fabricate a
field result: the repository contains the scorer and an empty evidence boundary until a
consented, multi-photographer replay is actually performed.

## Required replay

Use at least two pseudonymous photographers and record same-dog, different-dog, non-dog,
uncertain/low-quality, visible-sign, urgency, record-round-trip, and usability cases. Keep
photos and consent records outside Git. The JSONL outcome manifest may contain only
pseudonymous IDs and outcomes; it must not contain image paths, URLs, GPS, names, phone
numbers, or email addresses.

Run:

```powershell
python backend/scripts/evaluate_part22_pilot.py evaluation/part22_pilot.jsonl
```

The scorer refuses a single-photographer manifest and refuses unresolved critical errors.
It reports identity false merges, health abstentions, urgency agreement, record correctness,
usability timing/ease, review coverage, and a sign-off boundary. Health remains observation-
only; no disease accuracy is calculated.

## Independent review and remediation

Before any competition claim, an independent reviewer must inspect every false match,
false negative, urgent case, privacy case, and record-identity change. A veterinarian or
qualified rescue reviewer must approve visible-health and emergency wording. Critical
taxonomy items (`ID-FM`, `ID-ND`, `H-OVER`, `H-UNDER`, `REC-MIX`, `PRIV-GPS`) block sign-off
until resolved and replayed. If the pilot is absent or pending review, the product must say
that field performance is unmeasured.
