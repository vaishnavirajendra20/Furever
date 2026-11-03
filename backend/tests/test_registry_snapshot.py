from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

from scripts.registry_snapshot import backup, inspect_media, restore


def _database(path: Path, storage_key: str, digest: str) -> None:
    with sqlite3.connect(path) as db:
        db.execute("create table registry_dog_photos (storage_key text, sha256 text)")
        db.execute("insert into registry_dog_photos values (?, ?)", (storage_key, digest))


def test_inspect_detects_missing_and_orphan(tmp_path: Path) -> None:
    database = tmp_path / "registry.db"
    media = tmp_path / "media"
    (media / "references").mkdir(parents=True)
    orphan = media / "references" / f"{uuid4()}.png"
    orphan.write_bytes(b"orphan")
    missing_key = f"references/{uuid4()}.png"
    _database(database, missing_key, "a" * 64)
    result = inspect_media(database, media)
    assert result["missing"] == [missing_key]
    assert len(result["orphans"]) == 1
    assert result["ok"] is False


def test_backup_and_restore_preserve_database_and_media(tmp_path: Path) -> None:
    database = tmp_path / "registry.db"
    media = tmp_path / "media"
    (media / "references").mkdir(parents=True)
    image = media / "references" / f"{uuid4()}.png"
    image.write_bytes(b"reference")
    key = f"references/{image.name}"
    _database(database, key, hashlib.sha256(b"reference").hexdigest())
    snapshot = tmp_path / "snapshot"
    backup(database, media, snapshot)
    target_db = tmp_path / "restored.db"
    target_media = tmp_path / "restored-media"
    restore(snapshot, target_db, target_media, confirmed=True)
    assert inspect_media(target_db, target_media)["ok"] is True


def test_restore_requires_confirmation(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="confirm-restore"):
        restore(tmp_path / "snapshot", tmp_path / "db", tmp_path / "media", confirmed=False)
