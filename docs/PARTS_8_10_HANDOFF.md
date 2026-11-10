# Parts 8–10 handoff

The assistant binds private conversations to the selected owner-authorized `PrivateDog` and
persists completed results in `private_assistant_checks`. Registry, lost-alert, and found-report
contexts are explicit and public-safe. Lost/found guidance is limited to markings, evidence
organization, uncertainty, and safe escalation; it cannot decide ownership or disclose private
contact details.

Observation-only health language remains enforced by deterministic red-flag handling, output
filtering, and the LLM image-isolation guard. The predictor abstains without an approved
visible-sign manifest/checkpoint. Public reporting remains anonymous-capable and navigation
exposes Registry, My Dogs, Lost & Found, and Care assistant.

Verification: protected tests **126 passed**; Ruff, frontend typecheck/lint/build, clean Alembic
upgrade to `b7c8d9e0f1a2`, and `scripts/rehearse.ps1` passed. The complete `backend/tests` run
reproduces the known managed-Windows async/GPU harness hang, so no full-suite pass is claimed.
