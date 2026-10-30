# Part 16 error taxonomy

| Code | Meaning | Severity | Required response |
|---|---|---:|---|
| ID-FM | Different dog attached to an existing passport | Critical | Hold the sighting, review evidence, fix before claims |
| ID-FN | Same dog not retrieved | High | Offer abstention/new sighting path; inspect reference coverage |
| ID-ND | Non-dog accepted as a dog | High | Reject result and add a negative example |
| ID-AMB | Close candidates presented without human confirmation | High | Keep pending; never auto-attach |
| H-OVER | Health output claims a disease or certainty | Critical | Block output, preserve evidence, safety review |
| H-UNDER | Serious visual concern is understated | Critical | Escalate wording and review red-flag boundary |
| H-ABST | Unclear image does not abstain | High | Tighten quality gate or predictor contract |
| REC-MIX | Provenance or history attached to the wrong dog | Critical | Freeze record, repair via audited correction only |
| PRIV-GPS | Precise or vulnerable location exposed | Critical | Remove exposure, rotate export, privacy review |
| UX-LOOP | User reaches a dead end or cannot recover | Medium | Add actionable retry/back navigation |

No Critical error is acceptable in a competition claim without a documented remediation,
replay, and independent review.
