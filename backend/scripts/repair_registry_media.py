"""Audit and repair registry photos moved out of ephemeral ``uploads`` storage.

Run without ``--apply`` first. The command only copies legacy files and updates their
database keys with ``--apply``; missing files are reported and never fabricated.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import select

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.db.base import SessionLocal
from app.registry.models import DogPhoto
from app.registry.storage import RegistryMediaStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="copy files and update database keys")
    parser.add_argument(
        "--cleanup-orphans", action="store_true", help="delete old unreferenced durable media when applying"
    )
    args = parser.parse_args()
    settings = get_settings()
    store = RegistryMediaStore()
    migrated = missing = 0
    with SessionLocal() as db:
        photos = db.scalars(select(DogPhoto)).all()
        referenced: set[str] = set()
        for photo in photos:
            if photo.storage_key.startswith("references/"):
                referenced.add(photo.storage_key)
                if not store.exists(photo.storage_key):
                    print(f"MISSING durable photo {photo.id}: {photo.storage_key}")
                    missing += 1
                continue
            if not photo.storage_key.startswith("registry/"):
                print(f"SKIP unsupported storage key {photo.id}: {photo.storage_key}")
                continue
            legacy_path = Path(settings.data_dir) / photo.storage_key
            if not legacy_path.is_file():
                print(f"MISSING legacy photo {photo.id}: {legacy_path}")
                missing += 1
                continue
            new_key = store.key_for(photo.id)
            print(f"MIGRATE {photo.id}: {legacy_path} -> {new_key}")
            if args.apply:
                key, digest = store.migrate_legacy_file(legacy_path, photo.id)
                photo.storage_key = key
                photo.sha256 = digest
                referenced.add(key)
                migrated += 1
        if args.apply:
            db.commit()
    if args.cleanup_orphans:
        if not args.apply:
            print("REFUSE cleanup without --apply")
            return 2
        removed = store.cleanup_orphans(referenced)
        for key in removed:
            print(f"REMOVE orphan {key}")
    print(f"migrated={migrated} missing={missing} apply={args.apply}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
