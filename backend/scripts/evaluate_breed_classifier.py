"""Part 5's evaluation harness: one command, one report, from any checkpoint path.

Built before any model exists, on purpose - the roadmap's stated reason is that judging
every future experiment against a harness written *after* the fact means tuning against a
moving target and discovering leakage after a week of training runs. To prove this harness
is trustworthy before it is ever asked to judge something real, it can also score two
trivial baselines that need no trained model at all:

    # prove the harness reports sane numbers (roadmap-mandated, no model required)
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_classifier.py --baseline random
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_classifier.py --baseline majority

    # score a real checkpoint (Part 6)
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_classifier.py --checkpoint path/to/model.pt

Checkpoint contract (what Part 6 must save): a dict with keys `state_dict`, `arch` (a timm
model name), `classes` (breed_id list, in the order logits are indexed), and `input_size`.

Defaults to the **val** split - touching **test** requires `--split test` explicitly, so a
casual run during development cannot quietly become the number quoted at the end (this is
the roadmap's own stated guard against "the temptation to look at the test set").
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.cv.energy import energy_score  # noqa: E402

REPO_ROOT = ROOT.parent
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "part5"
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
OOD_LABELS = REPO_ROOT / "fixtures" / "real" / "labels.json"
OOD_IMAGES = REPO_ROOT / "fixtures" / "real" / "coco" / "images"


def _load_split(split: str) -> list[dict[str, Any]]:
    path = FIXTURE_ROOT / f"split_{split}.json"
    if not path.exists():
        print(f"no manifest at {path} - run fetch_breed_dataset.py first", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def _load_taxonomy() -> list[str]:
    path = FIXTURE_ROOT / "taxonomy.json"
    taxonomy = json.loads(path.read_text(encoding="utf-8"))
    return sorted(taxonomy)


def _baseline_predict(
    name: str, entries: list[dict[str, Any]], classes: list[str], train_counts: Counter[str]
) -> tuple[np.ndarray, np.ndarray]:
    """Return (probs [n, k], labels [n]) for a trivial baseline - no images touched."""
    k = len(classes)
    index = {c: i for i, c in enumerate(classes)}
    labels = np.array([index[e["breed_id"]] for e in entries])
    n = len(entries)

    if name == "random":
        rng = np.random.default_rng(0)
        raw = rng.random((n, k))
        probs = raw / raw.sum(axis=1, keepdims=True)
        return probs, labels

    if name == "majority":
        freq = np.array([train_counts.get(c, 0) for c in classes], dtype=np.float64)
        freq = freq / freq.sum()
        probs = np.tile(freq, (n, 1))
        return probs, labels

    raise ValueError(f"unknown baseline {name!r}")


def load_checkpoint_model(checkpoint_path: Path, device: str) -> tuple[Any, list[str], float, Any]:
    """Return (model, classes, temperature, transform) for a checkpoint - the one place
    that owns "how a checkpoint's image preprocessing and forward pass work", shared by
    every script that needs to run a real checkpoint (this harness,
    `calibrate_breed_classifier.py`, `tune_ood_rejection.py`) so they can never quietly
    diverge on it. `temperature` defaults to 1.0 for any checkpoint that doesn't carry one
    yet (i.e. still uncalibrated - Part 6 task 6).
    """
    import timm
    import torch
    from torchvision import transforms

    ckpt = torch.load(checkpoint_path, map_location=device, weights_only=False)
    classes: list[str] = ckpt["classes"]
    temperature = float(ckpt.get("temperature", 1.0))
    model = timm.create_model(ckpt["arch"], num_classes=len(classes))
    model.load_state_dict(ckpt["state_dict"])
    model.to(device).eval()

    size = ckpt.get("input_size", 224)
    transform = transforms.Compose(
        [
            transforms.Resize((size, size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    return model, classes, temperature, transform


def image_paths_logits(model: Any, transform: Any, paths: list[Path], device: str) -> np.ndarray:
    """Raw logits [n, k] for an arbitrary list of image files - not tied to the
    split/breed_id directory layout `checkpoint_logits` expects, so this is what OOD
    scoring (Part 6 task 7) uses to run a checkpoint over `fixtures/real/`'s non-dog
    images."""
    import torch
    from PIL import Image

    logits_list = []
    with torch.no_grad():
        for path in paths:
            with Image.open(path) as im:
                tensor = transform(im.convert("RGB")).unsqueeze(0).to(device)
            logits_list.append(model(tensor).cpu().numpy()[0])
    return np.array(logits_list)


def checkpoint_logits(
    checkpoint_path: Path, entries: list[dict[str, Any]], split: str, device: str
) -> tuple[np.ndarray, np.ndarray, list[str], float]:
    """Return (raw logits [n, k], labels [n], classes, temperature) by running a real
    checkpoint over one split's preprocessed images - no softmax applied. Shared with
    `calibrate_breed_classifier.py` (Part 6 task 6), which needs the pre-softmax logits to
    fit a temperature.
    """
    model, classes, temperature, transform = load_checkpoint_model(checkpoint_path, device)
    index = {c: i for i, c in enumerate(classes)}

    preproc_dir = DATA_ROOT / "preprocessed" / split
    paths_and_labels = [
        (preproc_dir / entry["breed_id"] / Path(entry["path"]).name, index[entry["breed_id"]])
        for entry in entries
    ]
    paths_and_labels = [(p, label) for p, label in paths_and_labels if p.exists()]

    logits = image_paths_logits(model, transform, [p for p, _ in paths_and_labels], device)
    labels = np.array([label for _, label in paths_and_labels])
    return logits, labels, classes, temperature


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=1, keepdims=True)


def _top_k_accuracy(probs: np.ndarray, labels: np.ndarray, k: int) -> float:
    top_k = np.argsort(-probs, axis=1)[:, :k]
    hits = (top_k == labels[:, None]).any(axis=1)
    return float(hits.mean())


def _macro_f1_and_per_class(
    probs: np.ndarray, labels: np.ndarray, classes: list[str]
) -> tuple[float, dict[str, dict[str, float]]]:
    preds = np.argmax(probs, axis=1)
    per_class: dict[str, dict[str, float]] = {}
    f1s = []
    for i, name in enumerate(classes):
        tp = int(np.sum((preds == i) & (labels == i)))
        fp = int(np.sum((preds == i) & (labels != i)))
        fn = int(np.sum((preds != i) & (labels == i)))
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        per_class[name] = {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}
        f1s.append(f1)
    return float(np.mean(f1s)) if f1s else 0.0, per_class


def _confusion_matrix(probs: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    preds = np.argmax(probs, axis=1)
    cm = np.zeros((k, k), dtype=np.int64)
    for t, p in zip(labels, preds, strict=True):
        cm[t, p] += 1
    return cm


def _expected_calibration_error(
    probs: np.ndarray, labels: np.ndarray, n_bins: int = 15
) -> tuple[float, list[dict[str, float]]]:
    confidences = probs.max(axis=1)
    preds = np.argmax(probs, axis=1)
    correct = (preds == labels).astype(np.float64)

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins: list[dict[str, float]] = []
    n = len(labels)
    for lo, hi in zip(bin_edges[:-1], bin_edges[1:], strict=True):
        mask = (confidences > lo) & (confidences <= hi) if lo > 0 else (confidences >= lo) & (confidences <= hi)
        count = int(mask.sum())
        if count == 0:
            bins.append({"lo": round(float(lo), 3), "hi": round(float(hi), 3), "count": 0,
                         "accuracy": 0.0, "confidence": 0.0})
            continue
        bin_acc = float(correct[mask].mean())
        bin_conf = float(confidences[mask].mean())
        ece += (count / n) * abs(bin_acc - bin_conf)
        bins.append({"lo": round(float(lo), 3), "hi": round(float(hi), 3), "count": count,
                      "accuracy": round(bin_acc, 4), "confidence": round(bin_conf, 4)})
    return ece, bins


def _plot_reliability_diagram(bins: list[dict[str, float]], ece: float, out_path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    centers = [(b["lo"] + b["hi"]) / 2 for b in bins]
    accs = [b["accuracy"] for b in bins]
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], "k--", label="perfect calibration")
    ax.bar(centers, accs, width=1 / len(bins), edgecolor="black", alpha=0.7, label="observed")
    ax.set_xlabel("confidence")
    ax.set_ylabel("accuracy")
    ax.set_title(f"Reliability diagram (ECE={ece:.4f})")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def load_ood_paths() -> list[Path]:
    """Image paths for `fixtures/real/`'s non-dog images (cat, other-animal) - the Part 5
    OOD/rejection set. Small by design decision, not oversight: see PROJECT_STATE.md
    section 3.1 - it's a proof-of-concept set (currently 14 images), expansion deferred
    until a trustworthy AUROC is actually needed."""
    if not OOD_LABELS.exists():
        return []
    manifest = json.loads(OOD_LABELS.read_text(encoding="utf-8")).get("images", {})
    paths = [OOD_IMAGES / name for name, e in manifest.items() if not e.get("expect_dog")]
    return [p for p in paths if p.exists()]


def auroc_from_scores(id_scores: np.ndarray, ood_scores: np.ndarray | None) -> float | None:
    """AUROC separating in-distribution from out-of-distribution, given precomputed
    OOD-ness scores for each set (higher score = more OOD-looking). Callers decide what
    the score actually is - `1 - max softmax probability` for the trivial baselines,
    `energy_score` for real checkpoints (Part 6 task 7) - this function only ranks.
    """
    if ood_scores is None or len(ood_scores) == 0:
        return None

    scores = np.concatenate([id_scores, ood_scores])
    y = np.concatenate([np.zeros(len(id_scores)), np.ones(len(ood_scores))])

    # Rank-sum (Mann-Whitney) AUROC needs *tied* scores to share the *average* of the ranks
    # they span - plain argsort hands out distinct sequential ranks even to equal values,
    # which manufactures spurious separation out of nothing. Concretely: a baseline that
    # ignores the image entirely gives every ID and OOD example the identical score, and
    # naive argsort-based ranking reported AUROC 1.0 for that - a baseline with zero actual
    # discriminative signal read as "perfect". scipy.stats.rankdata(method="average") is
    # the standard fix.
    from scipy.stats import rankdata

    ranks = rankdata(scores, method="average")
    n_pos = float(y.sum())
    n_neg = float(len(y) - n_pos)
    if n_pos == 0 or n_neg == 0:
        return None
    auc = (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
    return float(auc)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", default="val", choices=["val", "test"],
                         help="test requires deliberately opting in - see module docstring")
    parser.add_argument("--checkpoint", type=Path, default=None)
    parser.add_argument("--baseline", choices=["random", "majority"], default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "docs" / "part5_eval_report.json")
    args = parser.parse_args()

    if not args.checkpoint and not args.baseline:
        print("pass either --checkpoint <path> or --baseline random|majority", file=sys.stderr)
        return 1
    if args.split == "test" and not args.checkpoint:
        print("refusing to score a baseline against the test split - it proves nothing "
              "and normalizes touching test casually", file=sys.stderr)
        return 1

    entries = _load_split(args.split)
    classes = _load_taxonomy()
    ood_paths = load_ood_paths()

    if args.baseline:
        train_entries = _load_split("train")
        train_counts = Counter(e["breed_id"] for e in train_entries)
        probs, labels = _baseline_predict(args.baseline, entries, classes, train_counts)
        run_name = f"baseline:{args.baseline}"

        if ood_paths:
            fake_entries = [{"breed_id": classes[0]} for _ in ood_paths]  # label unused for OOD score
            ood_probs, _ = _baseline_predict(args.baseline, fake_entries, classes, train_counts)
            ood_auroc = auroc_from_scores(1.0 - probs.max(axis=1), 1.0 - ood_probs.max(axis=1))
        else:
            ood_auroc = None
    else:
        logits, labels, classes, temperature = checkpoint_logits(args.checkpoint, entries, args.split, args.device)
        probs = _softmax(logits / temperature)
        run_name = f"checkpoint:{args.checkpoint.name}"

        if ood_paths:
            model, _, _, transform = load_checkpoint_model(args.checkpoint, args.device)
            ood_logits = image_paths_logits(model, transform, ood_paths, args.device)
            ood_auroc = auroc_from_scores(
                energy_score(logits, temperature), energy_score(ood_logits, temperature)
            )
        else:
            ood_auroc = None

    if len(probs) == 0:
        print("no predictions produced - is the preprocessed cache built for this split?", file=sys.stderr)
        return 1

    top1 = _top_k_accuracy(probs, labels, 1)
    top3 = _top_k_accuracy(probs, labels, 3)
    top5 = _top_k_accuracy(probs, labels, 5)
    macro_f1, per_class = _macro_f1_and_per_class(probs, labels, classes)
    cm = _confusion_matrix(probs, labels, len(classes))
    ece, bins = _expected_calibration_error(probs, labels)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    plot_path = args.out.with_suffix(".reliability.png")
    _plot_reliability_diagram(bins, ece, plot_path)

    worst = sorted(per_class.items(), key=lambda kv: kv[1]["f1"])[:10]

    report = {
        "run": run_name,
        "split": args.split,
        "n": int(len(labels)),
        "top1": round(top1, 4),
        "top3": round(top3, 4),
        "top5": round(top5, 4),
        "macro_f1": round(macro_f1, 4),
        "ece": round(ece, 4),
        "ood_auroc": round(ood_auroc, 4) if ood_auroc is not None else None,
        "worst_10_classes_by_f1": dict(worst),
        "reliability_diagram": str(plot_path),
    }
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    np.save(args.out.with_suffix(".confusion.npy"), cm)

    print(f"\n{run_name} on {args.split} (n={report['n']})")
    print(f"  top-1  {top1:.1%}")
    print(f"  top-3  {top3:.1%}")
    print(f"  top-5  {top5:.1%}")
    print(f"  macro-F1  {macro_f1:.4f}")
    print(f"  ECE  {ece:.4f}")
    print(f"  OOD AUROC  {ood_auroc:.4f}" if ood_auroc is not None else "  OOD AUROC  n/a")
    print(f"\nreport -> {args.out}")
    print(f"reliability diagram -> {plot_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
