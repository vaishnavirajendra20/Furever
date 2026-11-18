"""Part 2 durable registry-media and ephemeral-session storage tests."""

from __future__ import annotations

import io
import os
import shutil
import time
from uuid import uuid4

import pytest
from PIL import Image, PngImagePlugin

from app.registry.storage import RegistryMediaError, RegistryMediaStore
from app.storage.session_store import SessionStore


def _png_with_metadata() -> bytes:
    image = Image.new("RGB", (12, 8), "orange")
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("GPSLatitude", "51.5014")
    metadata.add_text("Comment", "private original metadata")
    output = io.BytesIO()
    image.save(output, format="PNG", pnginfo=metadata)
    return output.getvalue()


def test_registry_media_survives_new_store_and_strips_metadata(tmp_path) -> None:
    photo_id = uuid4()
    first = RegistryMediaStore(tmp_path / "registry-media")
    key, digest = first.save(photo_id, _png_with_metadata())

    restarted = RegistryMediaStore(tmp_path / "registry-media")
    path = restarted.path_for(key)
    assert path.is_file()
    assert restarted.exists(key)
    assert len(digest) == 64
    with Image.open(path) as image:
        assert not image.getexif()
        assert "Comment" not in image.info


def test_registry_media_rejects_traversal_and_wrong_keys(tmp_path) -> None:
    store = RegistryMediaStore(tmp_path / "registry-media")
    for key in ("../secret.png", "references/../../secret.png", "uploads/x.png", "references/x.png"):
        with pytest.raises(RegistryMediaError):
            store.path_for(key)


def test_orphan_cleanup_never_removes_referenced_media(tmp_path) -> None:
    store = RegistryMediaStore(tmp_path / "registry-media", orphan_ttl_seconds=10)
    referenced_key, _ = store.save(uuid4(), _png_with_metadata())
    orphan_key, _ = store.save(uuid4(), _png_with_metadata())
    orphan = store.path_for(orphan_key)
    old = time.time() - 100
    os.utime(orphan, (old, old))

    removed = store.cleanup_orphans({referenced_key}, now=time.time())
    assert removed == [orphan_key]
    assert store.exists(referenced_key)
    assert not orphan.exists()


def test_session_sweeper_cannot_delete_durable_registry_media(tmp_path) -> None:
    sessions = SessionStore(tmp_path / "uploads", ttl_seconds=0)
    durable = RegistryMediaStore(tmp_path / "registry-media")
    photo_key, _ = durable.save(uuid4(), _png_with_metadata())
    analysis_id = uuid4()
    sessions.paths_for(analysis_id).root.mkdir(parents=True)
    old = time.time() - 100
    os.utime(sessions.paths_for(analysis_id).root, (old, old))

    assert sessions.sweep(now=time.time()) == 1
    assert durable.exists(photo_key)


def test_backup_restore_round_trip(tmp_path) -> None:
    source = RegistryMediaStore(tmp_path / "registry-media")
    key, _ = source.save(uuid4(), _png_with_metadata())
    backup = tmp_path / "backup"
    shutil.copytree(source.root, backup)

    restored = RegistryMediaStore(tmp_path / "restored")
    shutil.copytree(backup, restored.root, dirs_exist_ok=True)
    assert restored.exists(key)
