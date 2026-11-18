"""Ephemeral storage tests.

The data policy says uploads do not persist. That is a privacy promise, so expiry is
proven here rather than assumed - "ephemeral" quietly becoming "permanent" is exactly the
kind of regression that produces no error and no symptom.
"""

from __future__ import annotations

import time
from pathlib import Path
from uuid import uuid4

from PIL import Image

from app.storage.session_store import SessionStore


def _images() -> tuple[Image.Image, Image.Image]:
    working = Image.new("RGB", (400, 300), (110, 90, 70))
    analysis = Image.new("RGB", (200, 150), (110, 90, 70))
    return working, analysis


def test_save_and_load(tmp_path: Path) -> None:
    store = SessionStore(root=tmp_path)
    analysis_id = uuid4()
    working, analysis = _images()

    paths = store.save(analysis_id, working, analysis)

    assert paths.working.is_file()
    assert paths.analysis.is_file()
    assert store.exists(analysis_id)

    loaded = store.load_analysis_image(analysis_id)
    assert loaded is not None
    assert loaded.size == (200, 150)


def test_paths_are_scoped_to_the_analysis_id(tmp_path: Path) -> None:
    """Filenames come from a UUID, never from user input - no traversal surface exists."""
    store = SessionStore(root=tmp_path)
    analysis_id = uuid4()
    paths = store.paths_for(analysis_id)
    assert paths.root.parent == tmp_path
    assert str(analysis_id) in str(paths.root)


def test_delete_removes_everything(tmp_path: Path) -> None:
    store = SessionStore(root=tmp_path)
    analysis_id = uuid4()
    store.save(analysis_id, *_images())

    assert store.delete(analysis_id) is True
    assert not store.exists(analysis_id)
    assert store.load_analysis_image(analysis_id) is None


def test_delete_is_idempotent(tmp_path: Path) -> None:
    store = SessionStore(root=tmp_path)
    assert store.delete(uuid4()) is False


def test_sweep_removes_expired_sessions(tmp_path: Path) -> None:
    """The core privacy guarantee: files actually disappear once the TTL passes."""
    store = SessionStore(root=tmp_path, ttl_seconds=60)
    analysis_id = uuid4()
    store.save(analysis_id, *_images())
    assert store.exists(analysis_id)

    # Advance the clock rather than sleeping.
    removed = store.sweep(now=time.time() + 120)

    assert removed == 1
    assert not store.exists(analysis_id)


def test_sweep_keeps_live_sessions(tmp_path: Path) -> None:
    store = SessionStore(root=tmp_path, ttl_seconds=3600)
    analysis_id = uuid4()
    store.save(analysis_id, *_images())

    assert store.sweep(now=time.time() + 60) == 0
    assert store.exists(analysis_id)


def test_sweep_handles_an_empty_root(tmp_path: Path) -> None:
    assert SessionStore(root=tmp_path / "nothing-here").sweep() == 0


def test_sweep_ignores_stray_files(tmp_path: Path) -> None:
    """A loose file in the data directory must not crash the sweeper."""
    store = SessionStore(root=tmp_path, ttl_seconds=1)
    (tmp_path / "stray.txt").write_text("not a session")
    store.sweep(now=time.time() + 100)
    assert (tmp_path / "stray.txt").exists()
