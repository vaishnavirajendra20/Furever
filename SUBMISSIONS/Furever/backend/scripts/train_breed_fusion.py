"""Part 6 task 10: the optional fusion experiment (PROJECT_ROADMAP.md Part 6).

"Concatenate the Part 4 morphometric/appearance vector before the head. Measure whether
it helps... Report the result honestly either way - it may well not help, since the CNN
already sees the same pixels."

This is a standalone experiment, deliberately not integrated into the production
checkpoint contract (`evaluate_breed_classifier.py`'s `load_checkpoint_model` assumes a
plain `timm.create_model(arch, num_classes=...)`, and `app/cv/breed_classifier.py` only
ever calls the crop through that same contract at inference time). Wiring a second input
into the live `BreedStage` would mean running Part 4's pose/appearance stages on every
request just to feed this vector, for a technique with no evidence yet that it earns its
keep - the roadmap's own prediction. If this experiment shows a real win, integrating it
for real is worth doing properly as its own follow-up; if not (the likely case), the
honest negative result is the deliverable.

Needs `extract_part4_features.py`'s cached vectors (`.cache/part4_features/{split}.npz`)
and a backbone checkpoint already fine-tuned by `train_breed_finetune.py` (used as the
non-fusion baseline this must beat, and as the backbone this continues training from, so
the comparison isolates the effect of the extra vector rather than differences in how long
each model trained).

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_fusion.py --base-checkpoint ..\\models\\breed_classifier\\convnext_tiny_224px.pt
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))


REPO_ROOT = ROOT.parent
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "part5"
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
PREPROC_ROOT = DATA_ROOT / "preprocessed"
FEATURES_DIR = ROOT / ".cache" / "part4_features"
CACHE_ROOT = ROOT / ".cache" / "timm"
MODEL_ROOT = REPO_ROOT / "models" / "breed_classifier"

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def _load_split(split: str) -> list[dict[str, Any]]:
    path = FIXTURE_ROOT / f"split_{split}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _load_taxonomy() -> list[str]:
    taxonomy = json.loads((FIXTURE_ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    return sorted(taxonomy)


def _load_feature_vectors(split: str) -> dict[str, np.ndarray]:
    path = FEATURES_DIR / f"{split}.npz"
    if not path.exists():
        print(f"no cached features at {path} - run extract_part4_features.py first", file=sys.stderr)
        raise SystemExit(1)
    data = np.load(path, allow_pickle=False)
    return dict(zip(data["keys"].tolist(), data["vectors"], strict=True))


class FusionDataset:
    """Yields (image_tensor, feature_vector, label). Rows without a cached Part 4 vector
    are dropped - the same skip-don't-guess rule every other dataset builder in this
    project applies, and here it also keeps the fusion and non-fusion comparisons on
    exactly the same rows (a row missing from one is missing from both, since the vector
    cache is built from a superset of the CNN's own preprocessed-file check)."""

    def __init__(
        self, entries: list[dict[str, Any]], split: str, classes: list[str],
        feature_vectors: dict[str, np.ndarray], transform: Any,
    ) -> None:
        index = {c: i for i, c in enumerate(classes)}
        preproc_dir = PREPROC_ROOT / split
        self.samples: list[tuple[Path, np.ndarray, int]] = []
        skipped = 0
        for entry in entries:
            filename = Path(entry["path"]).name
            key = f"{entry['breed_id']}/{filename}"
            path = preproc_dir / entry["breed_id"] / filename
            vector = feature_vectors.get(key)
            if not path.exists() or vector is None:
                skipped += 1
                continue
            self.samples.append((path, vector, index[entry["breed_id"]]))
        if skipped:
            print(f"  {split}: skipped {skipped} entries with no preprocessed file or cached vector")
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[Any, Any, int]:
        import torch
        from PIL import Image

        path, vector, label = self.samples[idx]
        with Image.open(path) as im:
            tensor = self.transform(im.convert("RGB"))
        return tensor, torch.from_numpy(vector.astype(np.float32)), label


def _build_fusion_model(arch: str, num_classes: int, feature_length: int) -> Any:
    """Backbone features, concatenated with the Part 4 vector, through a fresh linear
    head. A factory function rather than a module-level `nn.Module` class, so this file
    imports cleanly even where torch is unavailable (matching every other script here)."""
    import timm
    import torch
    from torch import nn

    backbone = timm.create_model(arch, pretrained=False, num_classes=0)  # num_classes=0: features only
    backbone_out = backbone.num_features

    class _Fusion(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.backbone = backbone
            self.head = nn.Linear(backbone_out + feature_length, num_classes)

        def forward(self, image: Any, vector: Any) -> Any:
            image_features = self.backbone(image)
            combined = torch.cat([image_features, vector], dim=1)
            return self.head(combined)

    return _Fusion()


def _evaluate(model: Any, loader: Any, device: str) -> float:
    import torch

    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for images, vectors, labels in loader:
            images, vectors, labels = images.to(device), vectors.to(device), labels.to(device)
            with torch.autocast(device_type="cuda", enabled=device == "cuda"):
                logits = model(images, vectors)
            correct += (logits.argmax(dim=1) == labels).sum().item()
            total += labels.size(0)
    return correct / total if total else 0.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-checkpoint", type=Path, required=True, help="the non-fusion checkpoint to compare against and continue from")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--head-lr", type=float, default=1e-3)
    parser.add_argument("--backbone-lr", type=float, default=1e-5)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=MODEL_ROOT / "fusion_experiment.pt")
    args = parser.parse_args()

    import torch
    from torch import nn
    from torch.utils.data import DataLoader
    from torchvision import transforms

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    device = args.device if torch.cuda.is_available() or args.device == "cpu" else "cpu"
    base_ckpt = torch.load(args.base_checkpoint, map_location="cpu", weights_only=False)
    arch = base_ckpt["arch"]
    classes = base_ckpt["classes"]
    input_size = base_ckpt["input_size"]
    assert classes == _load_taxonomy(), "base checkpoint's class order does not match the current taxonomy"

    print(f"Loading cached Part 4 feature vectors ({FEATURES_DIR})...")
    train_vectors = _load_feature_vectors("train")
    val_vectors = _load_feature_vectors("val")
    feature_length = next(iter(train_vectors.values())).shape[0]
    print(f"  feature length: {feature_length}")

    eval_transform = transforms.Compose(
        [transforms.Resize((input_size, input_size)), transforms.ToTensor(), transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)]
    )
    train_transform = transforms.Compose(
        [
            transforms.RandomResizedCrop(input_size, scale=(0.7, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )

    train_ds = FusionDataset(_load_split("train"), "train", classes, train_vectors, train_transform)
    val_ds = FusionDataset(_load_split("val"), "val", classes, val_vectors, eval_transform)
    print(f"  train: {len(train_ds)} images, val: {len(val_ds)} images")
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.num_workers, pin_memory=device == "cuda", drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, pin_memory=device == "cuda")

    print(f"Building fusion model ({arch} backbone + {feature_length}-dim vector)...")
    model = _build_fusion_model(arch, len(classes), feature_length)

    # Start from the already-fine-tuned backbone, not ImageNet - isolates what the extra
    # vector adds rather than re-measuring how well the backbone alone can be fine-tuned.
    # base_ckpt's state_dict comes from a *plain* `timm.create_model(arch, num_classes=120)`
    # (train_breed_finetune.py's own checkpoint contract) - its keys are never prefixed
    # with "backbone." (that prefix only exists on this script's own `_Fusion` wrapper's
    # state_dict, one level up), so no prefix-stripping is needed or correct here - an
    # earlier version of this script stripped len("backbone.") characters off every key
    # unconditionally, silently mangling all of them and loading a near-random backbone.
    #
    # Which keys belong to the classifier varies by architecture (ConvNeXt keeps a
    # `head.norm` normalization layer that is NOT part of the classifier - only
    # `head.fc` is - while EfficientNet's whole head is `classifier.*`), so - the same
    # shape-comparison trick `train_breed_finetune.py::_build_model` uses - a key is kept
    # only if the num_classes=0 backbone actually has a same-shaped parameter under that
    # name; dropped otherwise. A hard-coded `("head.", "classifier.")` prefix filter (an
    # earlier version of this line) over-dropped `head.norm.*` along with `head.fc.*`.
    backbone_own_state = model.backbone.state_dict()
    backbone_state = {
        k: v for k, v in base_ckpt["state_dict"].items()
        if k in backbone_own_state and v.shape == backbone_own_state[k].shape
    }
    missing, unexpected = model.backbone.load_state_dict(backbone_state, strict=False)
    print(f"  backbone loaded from {args.base_checkpoint.name} (missing={len(missing)}, unexpected={len(unexpected)})")
    assert not missing and not unexpected, (
        f"backbone weights did not load cleanly (missing={missing[:5]}..., unexpected={unexpected[:5]}...) "
        "- the base checkpoint's architecture does not match --base-checkpoint's own arch field, "
        "or the key-stripping logic above needs revisiting"
    )
    model = model.to(device)

    optimizer = torch.optim.AdamW(
        [
            {"params": model.backbone.parameters(), "lr": args.backbone_lr},
            {"params": model.head.parameters(), "lr": args.head_lr},
        ],
        weight_decay=1e-4,
    )
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(args.epochs, 1))
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")

    best_acc = -1.0
    best_state: dict[str, Any] | None = None
    for epoch in range(args.epochs):
        model.train()
        start = time.time()
        running_loss = 0.0
        n_batches = 0
        for images, vectors, labels in train_loader:
            images, vectors, labels = images.to(device), vectors.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda", enabled=device == "cuda"):
                logits = model(images, vectors)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += loss.item()
            n_batches += 1
        scheduler.step()

        val_acc = _evaluate(model, val_loader, device)
        vram = torch.cuda.max_memory_allocated() / 1e6 if device == "cuda" else 0.0
        print(f"  epoch {epoch + 1}/{args.epochs}  loss={running_loss / max(n_batches, 1):.4f}  val_top1={val_acc:.4f}  time={time.time() - start:.0f}s  peak_vram={vram:.0f}MB")
        if val_acc > best_acc:
            best_acc = val_acc
            best_state = {k: v.detach().clone().cpu() for k, v in model.state_dict().items()}

    print(f"\nfusion model best val top-1: {best_acc:.4f}")

    # Fair comparison: score the *non-fusion* base checkpoint on exactly the same val rows
    # the fusion model was scored on (a subset - only rows with a cached Part 4 vector),
    # not the base checkpoint's own full-val number reported elsewhere. Otherwise a
    # difference could just reflect which rows happened to have vectors, not the vector's
    # own effect.
    print("\nScoring the non-fusion base checkpoint on the same val rows for a fair comparison...")
    import timm as _timm

    plain_base = _timm.create_model(arch, num_classes=len(classes))
    plain_base.load_state_dict(base_ckpt["state_dict"])
    plain_base = plain_base.to(device).eval()
    base_correct = 0
    base_total = 0
    with torch.no_grad():
        for images, _vectors, labels in val_loader:
            images, labels = images.to(device), labels.to(device)
            logits = plain_base(images)
            base_correct += (logits.argmax(dim=1) == labels).sum().item()
            base_total += labels.size(0)
    base_val_top1 = base_correct / base_total if base_total else 0.0
    print(f"  base checkpoint on the same {base_total} rows: {base_val_top1:.4f}")

    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    torch.save(
        {"state_dict": best_state, "arch": arch, "classes": classes, "input_size": input_size,
         "feature_vector_length": feature_length, "version": f"{arch}_fusion_experiment_v1"},
        args.out,
    )
    print(f"checkpoint -> {args.out} (experiment only - not wired into the live pipeline; see module docstring)")

    docs_dir = REPO_ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "base_checkpoint": args.base_checkpoint.name,
        "arch": arch,
        "feature_vector_length": feature_length,
        "train_n": len(train_ds),
        "val_n": len(val_ds),
        "epochs": args.epochs,
        "fusion_val_top1": round(best_acc, 4),
        "base_val_top1_same_rows": round(base_val_top1, 4),
        "delta": round(best_acc - base_val_top1, 4),
    }
    (docs_dir / "part6_fusion_experiment.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"report -> {docs_dir / 'part6_fusion_experiment.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
