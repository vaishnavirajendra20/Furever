# Part 14 end-to-end scenario

The supported journey is exposed at `GET /integration/contract` and is intentionally
ordered so a user is never stranded between subsystems:

1. Capture a street-dog photo and sighting.
2. Match it against the shared registry.
3. Confirm, reject, or hold the candidate for human review.
4. Open the shared care passport.
5. Review medical history and visual observations.
6. Ask the safety-bounded chatbot about the passport.
7. Escalate urgent cases to a veterinarian or rescue contact.

The matching and health steps remain conservative: uncertain identity stays pending, and
an observation is never presented as a diagnosis. Optional OCR or location services may
fail with an actionable response without deleting the underlying record.

Run the contract smoke check from PowerShell:

```powershell
./scripts/seed_demo.ps1
```

