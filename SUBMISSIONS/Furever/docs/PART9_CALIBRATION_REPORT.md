# Part 9 — Calibration and evaluation status

The health screening boundary is implemented, but no trained health checkpoint is
released. `backend/app/cv/health_screening.py` defines the conservative decision rules:
insufficient image evidence abstains, high unknown score becomes uncertain, and a visible
sign requires a calibrated score above the positive threshold.

Sensitivity, specificity, precision, calibration error, subgroup analysis, false-positive
and false-negative review, latency, and VRAM measurements are **deferred**. They require
the approved Part 8 manifest, a frozen test split, and a trained checkpoint. This project
does not claim those metrics without those inputs.

The inference stage continues to emit Part 7 observations only. It cannot emit a disease,
diagnosis, medication, dosage, or treatment plan. Region overlays remain represented by the
observation `location` and `evidence_note` fields; raw image bytes never cross the packet
boundary.
