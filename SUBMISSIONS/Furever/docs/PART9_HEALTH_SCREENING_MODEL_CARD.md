# Part 9 — Visible health screening model card

The first Part 9 implementation is a conservative inference boundary, not a trained
medical model. It accepts a predictor that returns Part 7 `HealthObservation` values and
defaults to abstention until a measured checkpoint is available.

The stage runs only after dog and subject-quality gates. It abstains for degraded quality,
records an empty observation list, and adds a user-facing warning. It cannot emit a disease,
diagnosis, medication, or prescription because its output is validated as the Part 7
observation schema.

An injected predictor is inactive unless the caller explicitly passes
`checkpoint_approved=True`. This release gate prevents a configured but unmeasured
predictor from becoming a production health claim; the shipped analysis service uses the
default abstaining path.

No sensitivity, specificity, calibration, subgroup, latency, or VRAM claim is made yet.
Those measurements require the approved Part 8 image manifest, a frozen test split, and a
trained baseline; they must be recorded before replacing the default abstaining predictor.
