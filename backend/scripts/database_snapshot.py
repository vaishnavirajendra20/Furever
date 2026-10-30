"""Create or restore a consistent SQLite snapshot for local deployment rehearsal."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def backup(source: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    source_db = sqlite3.connect(source)
    output_db = sqlite3.connect(output)
    try:
        source_db.backup(output_db)
    finally:
        output_db.close()
        source_db.close()


def restore(snapshot: Path, target: Path, *, confirmed: bool) -> None:
    if not confirmed:
        raise SystemExit("Refusing to replace the database without --confirm-restore")
    temporary = target.with_suffix(target.suffix + ".restore.tmp")
    if temporary.exists():
        temporary.unlink()
    backup(snapshot, temporary)
    temporary.replace(target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    backup_parser = subparsers.add_parser("backup")
    backup_parser.add_argument("--source", type=Path, required=True)
    backup_parser.add_argument("--output", type=Path, required=True)
    restore_parser = subparsers.add_parser("restore")
    restore_parser.add_argument("--snapshot", type=Path, required=True)
    restore_parser.add_argument("--target", type=Path, required=True)
    restore_parser.add_argument("--confirm-restore", action="store_true")
    args = parser.parse_args()
    if args.command == "backup":
        backup(args.source, args.output)
        print(f"SQLite snapshot written to {args.output}")
    else:
        restore(args.snapshot, args.target, confirmed=args.confirm_restore)
        print(f"SQLite database restored to {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
