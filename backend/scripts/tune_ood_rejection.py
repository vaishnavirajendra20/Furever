"""Part 6 task 7: sweep an open-set rejection threshold (PROJECT_ROADMAP.md Part 6).

"...select an operating point that favours saying 'unsure' over being confidently wrong."
Given the Part 5 OOD/rejection set is thin (currently 14 images - see PROJECT_STATE.md
section 3.1), the operating point chosen here is deliberately conservative by default: the
tightest threshold that would still have caught every one of the known OOD examples, even
at the cost of a higher false-rejection rate on real dogs. This matches the project's
over-triage-preferred default used elsewhere (the Part 9 red-flag design) and is honest
about what a proof-of-concept OOD set can and can't support - a tighter, better-calibrated
threshold needs a bigger OOD set (wolves, foxes, plush toys, statues, more cats) before it
can be trusted for real users.

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\tune_ood_rejection.py --checkpoint ..\\models\\breed_classifier\\convnext_tiny_finetuned.pt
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
    _load_split,
    _load_taxonomy,
    auroc_from_scores,
    checkpoint_logits,
    energy_score,
    image_paths_logits,
    load_checkpoint_model,
    load_ood_paths,
)


def _roc_points(id_scores: np.ndarray, ood_scores: np.ndarray) -> list[dict[str, float]]:
    """(threshold, id_false_reject_rate, ood_recall) at every distinct score - "reject if
    energy >= threshold" is the whole rule, so each distinct observed score is exactly one
    place the rule's behaviour can change."""
    thresholds = sorted(set(ood_scores.tolist()) | set(id_scores.tolist()), reverse=True)
    return [
        {
            "threshold": float(t),
            "id_false_reject_rate": float((id_scores >= t).mean()),
            "ood_recall": float((ood_scores >= t).mean()),
        }
        for t in thresholds
    ]


def _plot_roc(points: list[dict[str, float]], chosen: dict[str, float], out_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs = [p["id_false_reject_rate"] for p in points]
    ys = [p["ood_recall"] for p in points]
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], "k--", alpha=0.3, label="chance")
    ax.plot(xs, ys, marker="o", markersize=3, label="operating points")
    ax.scatter(
        [chosen["id_false_reject_rate"]], [chosen["ood_recall"]],
        color="red", zorder=5, label="chosen threshold",
    )
    ax.set_xlabel("ID false-rejection rate (real dogs incorrectly flagged unsure)")
    ax.set_ylabel("OOD recall (non-dogs correctly flagged unsure)")
    ax.set_title("Open-set rejection ROC (energy score)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument(
        "--target-ood-recall",
        type=float,
        default=1.0,
        help="favour catching at least this fraction of known OOD examples, even at a "
        "higher ID false-reject cost (default: catch all of them - see module docstring)",
    )
    args = parser.parse_args()

    device = args.device
    classes = _load_taxonomy()
    val_entries = _load_split("val")

    ood_paths = load_ood_paths()
    if not ood_paths:
        print("no OOD images found under fixtures/real/ - nothing to tune against", file=sys.stderr)
        return 1
    print(f"OOD set: {len(ood_paths)} images (see PROJECT_STATE.md section 3.1 - a thin, proof-of-concept set)")

    print(f"Running {args.checkpoint.name} over val (n={len(val_entries)}) and the OOD set...")
    id_logits, id_labels, ckpt_classes, temperature = checkpoint_logits(args.checkpoint, val_entries, "val", device)
    assert ckpt_classes == classes, "checkpoint class order does not match the current taxonomy"

    model, _, _, transform = load_checkpoint_model(args.checkpoint, device)
    ood_logits = image_paths_logits(model, transform, ood_paths, device)

    id_scores = energy_score(id_logits, temperature)
    ood_scores = energy_score(ood_logits, temperature)

    auroc = auroc_from_scores(id_scores, ood_scores)
    print(f"\nOOD AUROC: {auroc:.4f}" if auroc is not None else "\nOOD AUROC: n/a")

    points = _roc_points(id_scores, ood_scores)
    qualifying = [p for p in points if p["ood_recall"] >= args.target_ood_recall]
    if not qualifying:
        print(f"no threshold reaches {args.target_ood_recall:.0%} OOD recall on this set", file=sys.stderr)
        return 1
    # Favour "unsure" over "confidently wrong": among thresholds that catch enough OOD,
    # pick the one that rejects the *fewest* real dogs - the tightest boundary that still
    # meets the recall bar, not an arbitrarily conservative one.
    chosen = min(qualifying, key=lambda p: p["id_false_reject_rate"])

    n_ood_caught = round(chosen["ood_recall"] * len(ood_paths))
    n_id_rejected = round(chosen["id_false_reject_rate"] * len(id_labels))
    print(f"\nChosen operating point (>= {args.target_ood_recall:.0%} OOD recall, minimum ID false-reject rate):")
    print(f"  energy threshold:      {chosen['threshold']:.4f}")
    print(f"  OOD recall achieved:   {chosen['ood_recall']:.4f}  ({n_ood_caught}/{len(ood_paths)} OOD images)")
    print(f"  ID false-reject rate:  {chosen['id_false_reject_rate']:.4f}  ({n_id_rejected}/{len(id_labels)} real dogs)")

    docs_dir = REPO_ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    roc_path = docs_dir / f"{args.checkpoint.stem}.ood_roc.png"
    _plot_roc(points, chosen, roc_path)
    print(f"\nROC plot -> {roc_path}")

    import torch

    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    ckpt["ood_energy_threshold"] = chosen["threshold"]
    ckpt["ood_auroc"] = auroc
    torch.save(ckpt, args.checkpoint)
    print(f"\nsaved ood_energy_threshold={chosen['threshold']:.4f} into {args.checkpoint}")

    if len(ood_paths) < 20:
        print(
            f"\nNOTE: only {len(ood_paths)} OOD images - this threshold is a proof-of-concept, "
            "not a trustworthy production operating point. Expand fixtures/real/ (wolves, "
            "foxes, plush toys, statues, more cats) before relying on this rejection "
            "boundary for real users. See PROJECT_STATE.md section 3.1.",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
