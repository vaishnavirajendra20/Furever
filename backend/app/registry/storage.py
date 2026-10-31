"""Durable, privacy-clean storage for shared-registry photos.

Registry media is deliberately separate from :mod:`app.storage.session_store`:
analysis uploads are disposable, while a registry reference photo is part of a
shared care passport and must survive restarts and session cleanup.
"""

from __future__ import annotations

import hashlib
import io
import os
import tempfile
import time
from pathlib import Path, PurePosixPath
from uuid import UUID

from PIL import Image

from app.config import get_settings

REGISTRY_PREFIX = "references"
REGISTRY_SUFFIX = ".png"


class RegistryMediaError(ValueError):
    """Raised when a registry media key or payload is unsafe."""


class RegistryMediaStore:
    """Filesystem adapter for durable registry images.

    Keys are generated from database UUIDs and validated again on every read. The
    adapter never accepts an uploaded filename and writes atomically so a restart
    cannot expose a half-written image.
    """

    def __init__(self, root: Path | None = None, orphan_ttl_seconds: int | None = None) -> None:
        settings = get_settings()
        self.root = (root or settings.registry_media_dir).resolve()
        self.orphan_ttl_seconds = (
            orphan_ttl_seconds
            if orphan_ttl_seconds is not None
            else settings.registry_media_orphan_ttl_seconds
        )
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key_for(photo_id: UUID) -> str:
        return f"{REGISTRY_PREFIX}/{photo_id}{REGISTRY_SUFFIX}"

    def _safe_path(self, storage_key: str) -> Path:
        if not storage_key or "\\" in storage_key:
            raise RegistryMediaError("invalid registry media key")
        relative = PurePosixPath(storage_key)
        if relative.is_absolute() or ".." in relative.parts:
            raise RegistryMediaError("invalid registry media key")
        if len(relative.parts) != 2 or relative.parts[0] != REGISTRY_PREFIX:
            raise RegistryMediaError("invalid registry media key")
        try:
            UUID(relative.stem)
        except ValueError as exc:
            raise RegistryMediaError("invalid registry media key") from exc
        if relative.suffix != REGISTRY_SUFFIX:
            raise RegistryMediaError("invalid registry media key")
        path = (self.root / Path(*relative.parts)).resolve()
        if self.root not in path.parents:
            raise RegistryMediaError("invalid registry media key")
        return path

    @staticmethod
    def _privacy_clean_png(data: bytes) -> bytes:
        try:
            with Image.open(io.BytesIO(data)) as source:
                source.load()
                image = source.convert("RGB")
                clean = Image.new("RGB", image.size)
                clean.putdata(list(image.getdata()))
                output = io.BytesIO()
                clean.save(output, format="PNG", optimize=True)
                return output.getvalue()
        except Exception as exc:
            raise RegistryMediaError("registry media is not a readable image") from exc

    def save(self, photo_id: UUID, data: bytes) -> tuple[str, str]:
        """Write a metadata-free PNG and return ``(storage_key, sha256)``."""
        clean = self._privacy_clean_png(data)
        key = self.key_for(photo_id)
        destination = self._safe_path(key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=f".{photo_id}.", suffix=".tmp", dir=destination.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(clean)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return key, hashlib.sha256(clean).hexdigest()

    def path_for(self, storage_key: str) -> Path:
        return self._safe_path(storage_key)

    def exists(self, storage_key: str) -> bool:
        return self.path_for(storage_key).is_file()

    def delete(self, storage_key: str) -> bool:
        path = self.path_for(storage_key)
        try:
            path.unlink()
        except FileNotFoundError:
            return False
        return True

    def cleanup_orphans(self, referenced_keys: set[str], *, now: float | None = None) -> list[str]:
        """Delete only old unreferenced PNGs below the registry media root."""
        current = time.time() if now is None else now
        removed: list[str] = []
        references = set(referenced_keys)
        base = self.root / REGISTRY_PREFIX
        if not base.is_dir():
            return removed
        for path in base.glob("*.png"):
            key = f"{REGISTRY_PREFIX}/{path.name}"
            if key in references:
                continue
            try:
                if current - path.stat().st_mtime <= self.orphan_ttl_seconds:
                    continue
                path.unlink()
                removed.append(key)
            except OSError:
                continue
        return removed

    def migrate_legacy_file(self, legacy_path: Path, photo_id: UUID) -> tuple[str, str]:
        """Copy a legacy ``uploads/registry`` photo into durable storage."""
        if not legacy_path.is_file():
            raise FileNotFoundError(legacy_path)
        return self.save(photo_id, legacy_path.read_bytes())


__all__ = ["RegistryMediaError", "RegistryMediaStore"]
