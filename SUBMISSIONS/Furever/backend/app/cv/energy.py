"""Energy-based OOD scoring (Liu et al. 2020), shared by training-time tooling
(`backend/scripts/evaluate_breed_classifier.py`, `tune_ood_rejection.py`) and the live
`BreedClassifier` (Part 6 task 12) - both must score a checkpoint's logits identically,
since the OOD threshold stored in a checkpoint was tuned against exactly this function.
"""

from __future__ import annotations

import numpy as np


def energy_score(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    """``E(x) = -T * logsumexp(logits / T)``. Lower (more negative) means one logit
    dominated the rest - confidently in-distribution; higher (closer to zero) means no
    logit stood out - more OOD-looking. Computed from raw logit magnitudes rather than a
    normalized distribution, so it doesn't collapse once one class is even slightly ahead
    of the rest, unlike max softmax probability.
    """
    from scipy.special import logsumexp

    return -temperature * logsumexp(logits / temperature, axis=-1)


__all__ = ["energy_score"]
