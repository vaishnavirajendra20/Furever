"""Part 6 tasks 2, 3, 4, 5, 6: fine-tune a timm backbone on the breed dataset
(PROJECT_ROADMAP.md Part 6).

Architecture-generic by design, so the same script serves task 2 (ConvNeXt-Tiny at
224px, the default), task 3 (EfficientNetV2-S, `--arch`), and task 4 (a short high-
resolution continuation of whichever candidate wins, `--input-size 320 --init-checkpoint
...`).

Two-stage schedule per task 5: freeze the pretrained backbone and train only the head for
`--epochs-head` epochs (lets a sensible head form before any gradient reaches the backbone,
so early noisy gradients don't scramble pretrained features), then unfreeze everything for
`--epochs-finetune` epochs with a discriminative learning rate - the backbone at a much
lower LR than the head, since it only needs gentle adjustment, not retraining from scratch.

Pretrained weights are downloaded once via `_hf_weights.ensure_safetensors` (PowerShell,
not `huggingface_hub`'s own downloader - see CLAUDE.md's environment traps section). The
pretrained classifier head is dropped before loading, since it is the wrong shape for 120
breed classes - identified generically by comparing shapes against a freshly-initialized
120-class model rather than assuming a fixed parameter name, since different `timm`
architectures name their head differently (`head.fc.*` for ConvNeXt, `classifier.*` for
EfficientNet).

`--init-checkpoint` starts from a previously fine-tuned checkpoint's *weights* instead of
the ImageNet backbone - task 4's progressive-resize continuation ("224px to convergence,
then a short fine-tune at 320px") needs this so the higher-resolution stage does not start
from scratch. The head/backbone parameter split (which drives stage A's freeze and stage
B's discriminative LR) is still derived from the ImageNet-pretrained load, since that is a
structural fact about the architecture, not about which weights are currently loaded.

Must beat `train_breed_baseline.py`'s frozen DINOv2 linear-probe number, or the extra
training time and complexity isn't worth it (task 1's whole point).

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_finetune.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_finetune.py --epochs-head 1 --epochs-finetune 1  # timing trial
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_finetune.py --arch tf_efficientnetv2_s.in21k_ft_in1k --out ..\\models\\breed_classifier\\efficientnetv2_s_finetuned.pt
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_finetune.py --input-size 320 --epochs-head 0 --epochs-finetune 5 --init-checkpoint ..\\models\\breed_classifier\\convnext_tiny_finetuned.pt --out ..\\models\\breed_classifier\\convnext_tiny_320px.pt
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

from _hf_weights import ensure_safetensors  # noqa: E402

REPO_ROOT = ROOT.parent
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "part5"
DATA_ROOT = REPO_ROOT / "data" / "stanford_dogs"
PREPROC_ROOT = DATA_ROOT / "preprocessed"
CACHE_ROOT = ROOT / ".cache" / "timm"
MODEL_ROOT = REPO_ROOT / "models" / "breed_classifier"

DEFAULT_ARCH = "convnext_tiny.fb_in22k_ft_in1k"
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def _load_split(split: str) -> list[dict[str, Any]]:
    path = FIXTURE_ROOT / f"split_{split}.json"
    if not path.exists():
        print(f"no manifest at {path} - run fetch_breed_dataset.py first", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def _load_taxonomy() -> list[str]:
    """Must match evaluate_breed_classifier.py's own `_load_taxonomy()` exactly - see that
    module's docstring for why (label-index alignment between training and the harness)."""
    taxonomy = json.loads((FIXTURE_ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    return sorted(taxonomy)


def _build_model(arch: str, num_classes: int) -> tuple[Any, set[str]]:
    """A fresh `arch` with the pretrained ImageNet backbone and a randomly initialized
    `num_classes`-class head.

    The pretrained checkpoint's own classifier is the wrong shape for 120 breed classes,
    so it must be dropped before `load_state_dict` - but different architectures name
    that layer differently. Identified generically: any pretrained key whose shape does
    not match the freshly-initialized model's own parameter of the same name is a
    head/classifier weight, dropped rather than assumed to be named `head.fc.*`. Returns
    the model and the set of parameter names this identified as "head", so callers can
    freeze/split by structure rather than by a hard-coded prefix.
    """
    import timm
    from safetensors.torch import load_file

    weights_path = CACHE_ROOT / f"{arch}.safetensors"
    ensure_safetensors(f"timm/{arch}", weights_path)
    model = timm.create_model(arch, pretrained=False, num_classes=num_classes)
    own_state = model.state_dict()
    pretrained_state = load_file(str(weights_path))
    filtered = {
        k: v for k, v in pretrained_state.items() if k in own_state and v.shape == own_state[k].shape
    }
    missing, unexpected = model.load_state_dict(filtered, strict=False)
    assert not unexpected, f"unexpected extra keys: {unexpected}"
    head_params = set(missing)
    assert head_params, "no head parameters identified - shape-based detection found nothing to drop"
    return model, head_params


class BreedImageDataset:
    """`torch.utils.data.Dataset` over one split's preprocessed images. Entries whose
    preprocessed file is missing are dropped at construction time (skip, don't guess - the
    same rule preprocess_breed_dataset.py applies to building the cache in the first
    place)."""

    def __init__(self, entries: list[dict[str, Any]], split: str, classes: list[str], transform: Any) -> None:
        import torch  # noqa: F401 - imported for the Dataset base class below

        index = {c: i for i, c in enumerate(classes)}
        preproc_dir = PREPROC_ROOT / split
        self.samples: list[tuple[Path, int]] = []
        skipped = 0
        for entry in entries:
            path = preproc_dir / entry["breed_id"] / Path(entry["path"]).name
            if not path.exists():
                skipped += 1
                continue
            self.samples.append((path, index[entry["breed_id"]]))
        if skipped:
            print(f"  {split}: skipped {skipped} entries with no preprocessed file")
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[Any, int]:
        from PIL import Image

        path, label = self.samples[idx]
        with Image.open(path) as im:
            tensor = self.transform(im.convert("RGB"))
        return tensor, label


def _make_datasets(classes: list[str], input_size: int) -> tuple[Any, Any]:
    from torchvision import transforms

    train_transform = transforms.Compose(
        [
            transforms.RandomResizedCrop(input_size, scale=(0.7, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    # Matches evaluate_breed_classifier.py's own eval-time transform exactly (plain
    # resize, no crop) - training-time val accuracy must track what the harness reports,
    # not a locally-invented preprocessing that would silently diverge from it.
    eval_transform = transforms.Compose(
        [
            transforms.Resize((input_size, input_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )

    train_ds = BreedImageDataset(_load_split("train"), "train", classes, train_transform)
    val_ds = BreedImageDataset(_load_split("val"), "val", classes, eval_transform)
    return train_ds, val_ds


def _evaluate(model: Any, loader: Any, device: str) -> float:
    import torch

    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            with torch.autocast(device_type="cuda", enabled=device == "cuda"):
                logits = model(images)
            correct += (logits.argmax(dim=1) == labels).sum().item()
            total += labels.size(0)
    return correct / total if total else 0.0


def _run_stage(
    model: Any,
    train_loader: Any,
    val_loader: Any,
    optimizer: Any,
    device: str,
    epochs: int,
    stage_name: str,
    best_state: dict[str, Any] | None,
    best_acc: float,
) -> tuple[dict[str, Any], float]:
    import torch
    from torch import nn

    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(epochs, 1))
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")

    for epoch in range(epochs):
        model.train()
        start = time.time()
        running_loss = 0.0
        n_batches = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda", enabled=device == "cuda"):
                logits = model(images)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += loss.item()
            n_batches += 1
        scheduler.step()

        val_acc = _evaluate(model, val_loader, device)
        epoch_time = time.time() - start
        vram = torch.cuda.max_memory_allocated() / 1e6 if device == "cuda" else 0.0
        print(
            f"  [{stage_name}] epoch {epoch + 1}/{epochs}  "
            f"loss={running_loss / max(n_batches, 1):.4f}  val_top1={val_acc:.4f}  "
            f"time={epoch_time:.0f}s  peak_vram={vram:.0f}MB"
        )
        if val_acc > best_acc:
            best_acc = val_acc
            best_state = {k: v.detach().clone().cpu() for k, v in model.state_dict().items()}

    return best_state if best_state is not None else {k: v.detach().clone().cpu() for k, v in model.state_dict().items()}, best_acc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--arch", default=DEFAULT_ARCH, help="a timm model name")
    parser.add_argument("--input-size", type=int, default=224)
    parser.add_argument(
        "--init-checkpoint", type=Path, default=None,
        help="start from this checkpoint's weights instead of the ImageNet backbone "
        "(task 4's progressive-resize continuation)",
    )
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--epochs-head", type=int, default=3, help="stage A: backbone frozen")
    parser.add_argument("--epochs-finetune", type=int, default=15, help="stage B: backbone unfrozen")
    parser.add_argument("--head-lr", type=float, default=1e-3)
    parser.add_argument("--finetune-head-lr", type=float, default=1e-4)
    parser.add_argument("--finetune-backbone-lr", type=float, default=1e-5)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--version", default=None, help="defaults to '<arch>_<input_size>px_v1'")
    parser.add_argument("--out", type=Path, default=None, help="defaults to models/breed_classifier/<arch stem>_<input_size>px.pt")
    args = parser.parse_args()

    import torch
    from torch.utils.data import DataLoader

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    device = args.device if torch.cuda.is_available() or args.device == "cpu" else "cpu"
    if device != args.device:
        print("cuda not available, falling back to cpu", file=sys.stderr)
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    classes = _load_taxonomy()
    print(f"{len(classes)} breed classes")

    print(f"Building datasets at {args.input_size}px...")
    train_ds, val_ds = _make_datasets(classes, args.input_size)
    print(f"  train: {len(train_ds)} images, val: {len(val_ds)} images")
    train_loader = DataLoader(
        train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.num_workers,
        pin_memory=device == "cuda", drop_last=True,
    )
    val_loader = DataLoader(
        val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers,
        pin_memory=device == "cuda",
    )

    print(f"Building {args.arch} (pretrained backbone, fresh {len(classes)}-class head)...")
    model, head_params = _build_model(args.arch, len(classes))
    print(f"  head parameters: {sorted(head_params)}")

    if args.init_checkpoint:
        print(f"Loading starting weights from {args.init_checkpoint}...")
        ckpt = torch.load(args.init_checkpoint, map_location="cpu", weights_only=False)
        assert ckpt["classes"] == classes, "class order mismatch between init checkpoint and current taxonomy"
        assert ckpt["arch"] == args.arch, (
            f"init checkpoint arch {ckpt['arch']!r} does not match --arch {args.arch!r}"
        )
        model.load_state_dict(ckpt["state_dict"])

    model = model.to(device)

    best_state: dict[str, Any] | None = None
    best_acc = -1.0

    if args.epochs_head > 0:
        print(f"\nStage A: head only, {args.epochs_head} epochs...")
        for name, p in model.named_parameters():
            p.requires_grad_(name in head_params)
        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad], lr=args.head_lr, weight_decay=1e-4
        )
        best_state, best_acc = _run_stage(
            model, train_loader, val_loader, optimizer, device, args.epochs_head, "head", best_state, best_acc
        )

    if args.epochs_finetune > 0:
        print(f"\nStage B: full fine-tune (discriminative LR), {args.epochs_finetune} epochs...")
        for p in model.parameters():
            p.requires_grad_(True)
        head_p = [p for n, p in model.named_parameters() if n in head_params]
        backbone_p = [p for n, p in model.named_parameters() if n not in head_params]
        optimizer = torch.optim.AdamW(
            [
                {"params": backbone_p, "lr": args.finetune_backbone_lr},
                {"params": head_p, "lr": args.finetune_head_lr},
            ],
            weight_decay=1e-4,
        )
        best_state, best_acc = _run_stage(
            model, train_loader, val_loader, optimizer, device, args.epochs_finetune, "finetune", best_state, best_acc
        )

    print(f"\nbest val top-1 across both stages: {best_acc:.4f}")

    arch_stem = args.arch.split(".")[0]
    out_path = args.out or (MODEL_ROOT / f"{arch_stem}_{args.input_size}px.pt")
    version = args.version or f"{arch_stem}_{args.input_size}px_v1"

    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "state_dict": best_state,
        "arch": args.arch,
        "classes": classes,
        "input_size": args.input_size,
        "version": version,
    }
    torch.save(checkpoint, out_path)
    print(f"checkpoint -> {out_path}")
    print(
        "\nScore it with the real harness:\n"
        f"  backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_classifier.py "
        f"--checkpoint {out_path} --device {device}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
