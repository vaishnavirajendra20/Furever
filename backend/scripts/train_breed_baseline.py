"""Part 6 task 1: DINOv2 ViT-S/14 linear-probe baseline (PROJECT_ROADMAP.md Part 6).

"Establish the baseline first" - the roadmap's own words: freeze a strong pretrained
backbone, extract its embeddings once, and train a linear head on top. This takes minutes.
Every subsequent fine-tuning experiment (ConvNeXt-Tiny, EfficientNetV2-S) must beat this
number, or its extra complexity, training time, and VRAM cost isn't worth it.

**A new environment trap, found while building this**: `huggingface_hub`'s downloader now
uses `httpx` instead of `requests`, and `httpx`'s SSL verification fails against Norton's
TLS interception even with `SSL_CERT_FILE` set and even with the Windows trust store
appended directly into `certifi`'s own bundle (neither fixes it - confirmed with a raw
`ssl.create_default_context(cafile=...)` handshake test, which fails identically).
PowerShell's `Invoke-WebRequest` reaches the same URL over the same network without any
special configuration, because it uses Windows' native trust store and AIA chain-building,
which a Python-side static CA bundle file cannot replicate. So `_hf_weights.ensure_safetensors`
downloads the `.safetensors` file with PowerShell once, to `backend/.cache/dinov2/`, and
everything after that loads it locally - no `huggingface_hub` network call, ever, for this
checkpoint. See CLAUDE.md's environment traps section - the same helper is reused by every
other Part 6 training script.

Usage:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_baseline.py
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
CACHE_ROOT = ROOT / ".cache" / "dinov2"
MODEL_ROOT = REPO_ROOT / "models" / "breed_classifier"

ARCH = "vit_small_patch14_dinov2.lvd142m"
WEIGHTS_PATH = CACHE_ROOT / f"{ARCH}.safetensors"
NATIVE_INPUT_SIZE = 518  # DINOv2's own pretraining resolution - see module docstring.
FEATURE_DIM = 384  # ViT-S width.


def _load_split(split: str) -> list[dict[str, Any]]:
    path = FIXTURE_ROOT / f"split_{split}.json"
    if not path.exists():
        print(f"no manifest at {path} - run fetch_breed_dataset.py first", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def _load_taxonomy() -> list[str]:
    """Sorted breed_id list - must match evaluate_breed_classifier.py's own
    `_load_taxonomy()` exactly, or label indices between training and the harness
    silently disagree."""
    taxonomy = json.loads((FIXTURE_ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    return sorted(taxonomy)


def _load_frozen_backbone(device: str) -> Any:
    import timm
    from safetensors.torch import load_file

    ensure_safetensors(f"timm/{ARCH}", WEIGHTS_PATH)
    model = timm.create_model(ARCH, pretrained=False, num_classes=0)
    state_dict = load_file(str(WEIGHTS_PATH))
    missing, unexpected = model.load_state_dict(state_dict, strict=False)
    if missing or unexpected:
        print(f"unexpected checkpoint mismatch: missing={missing}, unexpected={unexpected}", file=sys.stderr)
        raise SystemExit(1)
    model.to(device).eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return model


class _ImagePathDataset:
    """Loads and transforms one preprocessed image per index - minimal, no torchvision
    Dataset subclass needed since this is only ever iterated once per split."""

    def __init__(self, entries: list[dict[str, Any]], split: str) -> None:
        self.entries = entries
        self.split = split

    def __len__(self) -> int:
        return len(self.entries)

    def path_for(self, entry: dict[str, Any]) -> Path:
        return PREPROC_ROOT / self.split / entry["breed_id"] / Path(entry["path"]).name


def _extract_embeddings(
    model: Any, entries: list[dict[str, Any]], split: str, classes: list[str], device: str, batch_size: int
) -> tuple[np.ndarray, np.ndarray]:
    """(features [n, FEATURE_DIM], labels [n]) - one frozen forward pass per image.

    Skips entries whose preprocessed file is missing (same "skip, don't guess" rule as
    preprocess_breed_dataset.py; a handful are expected, matching that script's reported
    98.8% keep rate).
    """
    import torch
    from PIL import Image
    from torchvision import transforms

    transform = transforms.Compose(
        [
            transforms.Resize((NATIVE_INPUT_SIZE, NATIVE_INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    index = {c: i for i, c in enumerate(classes)}
    ds = _ImagePathDataset(entries, split)

    features: list[np.ndarray] = []
    labels: list[int] = []
    batch_tensors: list[Any] = []
    batch_labels: list[int] = []
    skipped = 0

    def _flush() -> None:
        if not batch_tensors:
            return
        batch = torch.stack(batch_tensors).to(device)
        with torch.no_grad(), torch.autocast(device_type="cuda" if device == "cuda" else "cpu", enabled=device == "cuda"):
            out = model(batch)
        features.append(out.float().cpu().numpy())
        labels.extend(batch_labels)
        batch_tensors.clear()
        batch_labels.clear()

    start = time.time()
    for i, entry in enumerate(entries):
        path = ds.path_for(entry)
        if not path.exists():
            skipped += 1
            continue
        with Image.open(path) as im:
            batch_tensors.append(transform(im.convert("RGB")))
        batch_labels.append(index[entry["breed_id"]])
        if len(batch_tensors) >= batch_size:
            _flush()
        if (i + 1) % 2000 == 0:
            print(f"  {split}: {i + 1}/{len(entries)} ({time.time() - start:.0f}s)")
    _flush()

    if skipped:
        print(f"  {split}: skipped {skipped} entries with no preprocessed file")

    return np.concatenate(features, axis=0), np.array(labels, dtype=np.int64)


def _get_or_extract_embeddings(
    model: Any, split: str, classes: list[str], device: str, batch_size: int, force: bool
) -> tuple[np.ndarray, np.ndarray]:
    cache_path = CACHE_ROOT / f"embeddings_{split}.npz"
    if cache_path.exists() and not force:
        data = np.load(cache_path)
        print(f"  {split}: loaded {len(data['labels'])} cached embeddings from {cache_path}")
        return data["features"], data["labels"]

    entries = _load_split(split)
    print(f"  {split}: extracting embeddings for {len(entries)} images...")
    features, labels = _extract_embeddings(model, entries, split, classes, device, batch_size)
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    np.savez(cache_path, features=features, labels=labels)
    print(f"  {split}: cached {len(labels)} embeddings -> {cache_path}")
    return features, labels


def _train_linear_probe(
    train_features: np.ndarray,
    train_labels: np.ndarray,
    val_features: np.ndarray,
    val_labels: np.ndarray,
    num_classes: int,
    device: str,
    epochs: int,
) -> tuple[Any, float]:
    """Trains nn.Linear(FEATURE_DIM, num_classes) on cached embeddings. Fast: the whole
    dataset fits in memory and on the GPU at once, no need for a DataLoader.

    Returns (best state_dict, best val top-1 accuracy) - the epoch with the best val
    accuracy is kept, not necessarily the last one (early-stopping-by-selection rather
    than by halting, since each epoch here costs milliseconds).
    """
    import torch
    from torch import nn

    head = nn.Linear(FEATURE_DIM, num_classes).to(device)
    optimizer = torch.optim.AdamW(head.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    x_train = torch.from_numpy(train_features).to(device)
    y_train = torch.from_numpy(train_labels).to(device)
    x_val = torch.from_numpy(val_features).to(device)
    y_val = torch.from_numpy(val_labels).to(device)

    best_state: dict[str, Any] | None = None
    best_acc = -1.0
    for epoch in range(epochs):
        head.train()
        optimizer.zero_grad()
        logits = head(x_train)
        loss = criterion(logits, y_train)
        loss.backward()
        optimizer.step()
        scheduler.step()

        head.eval()
        with torch.no_grad():
            val_logits = head(x_val)
            val_acc = (val_logits.argmax(dim=1) == y_val).float().mean().item()
        if val_acc > best_acc:
            best_acc = val_acc
            best_state = {k: v.detach().clone() for k, v in head.state_dict().items()}
        if (epoch + 1) % 20 == 0 or epoch == epochs - 1:
            print(f"  epoch {epoch + 1}/{epochs}  loss={loss.item():.4f}  val_top1={val_acc:.4f}")

    assert best_state is not None
    return best_state, best_acc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=200)
    parser.add_argument("--force-reextract", action="store_true", help="ignore cached embeddings")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out", type=Path, default=MODEL_ROOT / "baseline_dinov2_linear_probe.pt"
    )
    args = parser.parse_args()

    import torch

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    device = args.device if torch.cuda.is_available() or args.device == "cpu" else "cpu"
    if device != args.device:
        print("cuda not available, falling back to cpu", file=sys.stderr)

    classes = _load_taxonomy()
    print(f"{len(classes)} breed classes")

    print("Loading frozen DINOv2 ViT-S/14 backbone...")
    backbone = _load_frozen_backbone(device)

    print("Extracting/loading embeddings...")
    train_features, train_labels = _get_or_extract_embeddings(
        backbone, "train", classes, device, args.batch_size, args.force_reextract
    )
    val_features, val_labels = _get_or_extract_embeddings(
        backbone, "val", classes, device, args.batch_size, args.force_reextract
    )
    del backbone
    if device == "cuda":
        torch.cuda.empty_cache()

    print(f"\nTraining linear probe ({args.epochs} epochs)...")
    best_head_state, best_val_acc = _train_linear_probe(
        train_features, train_labels, val_features, val_labels, len(classes), device, args.epochs
    )
    print(f"\nbest val top-1 (linear probe training loop): {best_val_acc:.4f}")

    print("\nAssembling harness-compatible checkpoint...")
    import timm
    from safetensors.torch import load_file

    full_model = timm.create_model(ARCH, pretrained=False, num_classes=len(classes))
    backbone_state = load_file(str(WEIGHTS_PATH))
    missing, unexpected = full_model.load_state_dict(backbone_state, strict=False)
    # The only expected mismatch: `head.*` isn't in the num_classes=0 pretrained checkpoint.
    assert set(missing) == {"head.weight", "head.bias"}, f"unexpected missing keys: {missing}"
    assert not unexpected, f"unexpected extra keys: {unexpected}"
    full_model.head.load_state_dict(best_head_state)

    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "state_dict": full_model.state_dict(),
        "arch": ARCH,
        "classes": classes,
        "input_size": NATIVE_INPUT_SIZE,
        "version": "baseline_dinov2_linear_probe_v1",
    }
    torch.save(checkpoint, args.out)
    print(f"checkpoint -> {args.out}")
    print(
        "\nScore it with the real harness:\n"
        f"  backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_classifier.py "
        f"--checkpoint {args.out} --device {device}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
