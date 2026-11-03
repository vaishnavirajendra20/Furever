"""Back up, verify, and restore the registry database plus durable reference media."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _media_files(root: Path) -> list[Path]:
    references = root / "references"
    return sorted(references.glob("*.png")) if references.is_dir() else []


def _referenced_keys(database: Path) -> set[str]:
    with sqlite3.connect(database) as connection:
        return {row[0] for row in connection.execute("SELECT storage_key FROM registry_dog_photos")}


def inspect_media(database: Path, media_root: Path) -> dict[str, object]:
    files = _media_files(media_root)
    actual = {f"references/{path.name}" for path in files}
    referenced = _referenced_keys(database)
    missing = sorted(referenced - actual)
    orphans = sorted(actual - referenced)
    with sqlite3.connect(database) as connection:
        expected = dict(connection.execute("SELECT storage_key, sha256 FROM registry_dog_photos"))
    mismatches = sorted(
        key for key in actual & expected.keys() if expected[key] and _sha256(media_root / key) != expected[key]
    )
    return {
        "database": str(database),
        "media_root": str(media_root),
        "referenced": len(referenced),
        "files": len(actual),
        "missing": missing,
        "orphans": orphans,
        "checksum_mismatches": mismatches,
        "ok": not missing and not mismatches,
    }


def backup(database: Path, media_root: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    snapshot_db = output / "registry.db"
    with sqlite3.connect(database) as source, sqlite3.connect(snapshot_db) as target:
        source.backup(target)
    snapshot_media = output / "media"
    if (media_root / "references").is_dir():
        shutil.copytree(media_root / "references", snapshot_media / "references")
    check = inspect_media(snapshot_db, snapshot_media)
    if not check["ok"]:
        raise RuntimeError(f"snapshot integrity failed: {check}")
    manifest = {
        "format": 1,
        "database_sha256": _sha256(snapshot_db),
        "media": [
            {"path": str(path.relative_to(output)).replace("\\", "/"), "sha256": _sha256(path)}
            for path in sorted(output.glob("media/references/*.png"))
        ],
        "integrity": check,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _verify_snapshot(snapshot: Path) -> None:
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    database = snapshot / "registry.db"
    if _sha256(database) != manifest["database_sha256"]:
        raise RuntimeError("snapshot database checksum mismatch")
    for item in manifest["media"]:
        path = snapshot / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"snapshot media checksum mismatch: {item['path']}")


def restore(snapshot: Path, database: Path, media_root: Path, *, confirmed: bool) -> None:
    if not confirmed:
        raise SystemExit("Refusing restore without --confirm-restore")
    _verify_snapshot(snapshot)
    with TemporaryDirectory(prefix="furever-restore-") as temporary:
        staged = Path(temporary)
        shutil.copy2(snapshot / "registry.db", staged / "registry.db")
        shutil.copytree(snapshot / "media", staged / "media")
        target_media = media_root / "references"
        if target_media.exists():
            shutil.rmtree(target_media)
        media_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staged / "media", media_root, dirs_exist_ok=True)
        database.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged / "registry.db", database)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    inspect_parser = subparsers.add_parser("inspect")
    inspect_parser.add_argument("--database", type=Path, required=True)
    inspect_parser.add_argument("--media-root", type=Path, required=True)
    backup_parser = subparsers.add_parser("backup")
    backup_parser.add_argument("--database", type=Path, required=True)
    backup_parser.add_argument("--media-root", type=Path, required=True)
    backup_parser.add_argument("--output", type=Path, required=True)
    restore_parser = subparsers.add_parser("restore")
    restore_parser.add_argument("--snapshot", type=Path, required=True)
    restore_parser.add_argument("--database", type=Path, required=True)
    restore_parser.add_argument("--media-root", type=Path, required=True)
    restore_parser.add_argument("--confirm-restore", action="store_true")
    args = parser.parse_args()
    if args.command == "inspect":
        print(json.dumps(inspect_media(args.database, args.media_root), indent=2, sort_keys=True))
    elif args.command == "backup":
        backup(args.database, args.media_root, args.output)
        print(f"Registry snapshot written to {args.output}")
    else:
        restore(args.snapshot, args.database, args.media_root, confirmed=args.confirm_restore)
        print("Registry database and reference media restored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
