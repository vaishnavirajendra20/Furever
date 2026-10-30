# Part 13 governance and privacy boundary

The shared registry uses five explicit roles: contributor, volunteer, veterinarian,
rescue, and administrator. The authorization matrix lives in
`backend/app/registry/governance.py`; client-supplied role strings are never sufficient
to perform moderation or veterinary verification.

Public reports are append-only moderation queue items. They can be rate-limited, held, or
dismissed without rewriting a dog identity, sighting, or verified health history. Every
report and review is linked into `registry_audit_events` with a digest of the previous
event.

Privacy rules:

- Public records contain only approximate neighbourhood labels.
- Vulnerable-dog coordinates are rounded more coarsely and remain restricted.
- Exports remove raw latitude/longitude and storage keys.
- Unverified reports have a retention expiry; verified provenance is retained longer for
  care continuity and auditability.
- Review operations require an administrator in the governance service layer.

Known deployment boundary: the local prototype's contributor identity system is still
separate from the legacy dog-account login. A production deployment must connect the
role matrix to a trusted identity provider before exposing administrator workflows.
