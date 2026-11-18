"""Part 6 task 6: temperature-scale a checkpoint's confidence (PROJECT_ROADMAP.md Part 6).

"This is non-negotiable - the confidence number is shown to users and consumed by the
LLM, so it must mean something." A single scalar temperature `T` divides the logits
before softmax (`softmax(logits / T)`) - it cannot change which class wins (T>0 preserves
the logit ranking), only how sharp or spread the resulting probabilities are. Fit on the
**validation** split, never train (temperature scaling on train data overfits to the
model's own training-time overconfidence) and never test (touched once, at the very end,
per the harness's own guard).

Standard method (Guo et al., "On Calibration of Modern Neural Networks", 2017): minimize
NLL over a single scalar via LBFGS. Parameterized as `T = exp(log_T)` so `T` can never go
non-positive without an explicit clamp.

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\calibrate_breed_classifier.py --checkpoint ..\\models\\breed_classifier\\convnext_tiny_finetuned.pt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evaluate_breed_classifier import (  # noqa: E402
    REPO_ROOT,
    _expected_calibration_error,
    _load_split,
    _load_taxonomy,
    _plot_reliability_diagram,
    _softmax,
    checkpoint_logits,
)


def _fit_temperature(logits: np.ndarray, labels: np.ndarray) -> float:
    import torch
    import torch.nn.functional as F

    logits_t = torch.from_numpy(logits).float()
    labels_t = torch.from_numpy(labels).long()
    log_temperature = torch.nn.Parameter(torch.zeros(1))
    optimizer = torch.optim.LBFGS([log_temperature], lr=0.05, max_iter=200)

    def closure() -> float:
        optimizer.zero_grad()
        temperature = log_temperature.exp()
        loss = F.cross_entropy(logits_t / temperature, labels_t)
        loss.backward()
        return loss.item()

    optimizer.step(closure)
    return float(log_temperature.exp().item())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument(
        "--out", type=Path, default=None, help="defaults to overwriting --checkpoint in place"
    )
    args = parser.parse_args()

    import torch

    device = args.device if torch.cuda.is_available() or args.device == "cpu" else "cpu"

    classes = _load_taxonomy()
    val_entries = _load_split("val")

    print(f"Running {args.checkpoint.name} over val (n={len(val_entries)}) to collect logits...")
    logits, labels, ckpt_classes, old_temperature = checkpoint_logits(args.checkpoint, val_entries, "val", device)
    assert ckpt_classes == classes, "checkpoint class order does not match the current taxonomy"
    print(f"  {len(labels)} predictions collected (checkpoint's current temperature: {old_temperature:.4f})")

    probs_before = _softmax(logits / old_temperature)
    ece_before, bins_before = _expected_calibration_error(probs_before, labels)
    print(f"\nECE before calibration: {ece_before:.4f}")

    print("Fitting temperature via LBFGS (minimizing NLL on val logits)...")
    fitted_temperature = _fit_temperature(logits, labels)
    print(f"  fitted T = {fitted_temperature:.4f}")

    probs_after = _softmax(logits / fitted_temperature)
    ece_after, bins_after = _expected_calibration_error(probs_after, labels)
    print(f"ECE after calibration:  {ece_after:.4f}")

    # Calibration must never change which class wins - only how sharp the distribution is.
    preds_before = probs_before.argmax(axis=1)
    preds_after = probs_after.argmax(axis=1)
    assert np.array_equal(preds_before, preds_after), "temperature scaling changed a prediction - this must never happen"

    docs_dir = REPO_ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    before_path = docs_dir / f"{args.checkpoint.stem}.reliability_before.png"
    after_path = docs_dir / f"{args.checkpoint.stem}.reliability_after.png"
    _plot_reliability_diagram(bins_before, ece_before, before_path)
    _plot_reliability_diagram(bins_after, ece_after, after_path)
    print(f"\nreliability diagrams -> {before_path}\n                        {after_path}")

    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    ckpt["temperature"] = fitted_temperature
    ckpt["version"] = f"{ckpt.get('version', 'unknown')}_calibrated"
    out_path = args.out or args.checkpoint
    torch.save(ckpt, out_path)
    print(f"\ncalibrated checkpoint -> {out_path} (temperature={fitted_temperature:.4f})")

    if ece_after >= 0.05:
        print(
            f"\nNOTE: ECE {ece_after:.4f} is still above the roadmap's 0.05 target after "
            "calibration. Temperature scaling only ever narrows or widens the existing "
            "confidence distribution - it cannot fix a model whose relative confidence "
            "ranking across examples is itself uninformative. That's a model-quality "
            "question, not a calibration bug.",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
