"""Privacy-clean durable storage for private-pet photos."""

from __future__ import annotations

import hashlib
import io
import os
import tempfile
from pathlib import Path, PurePosixPath
from uuid import UUID

from PIL import Image

from app.config import get_settings


class PrivatePetMediaError(ValueError):
    """Raised when a private-pet image or storage key is unsafe."""


class PrivatePetMediaStore:
    prefix = "private"
    suffix = ".png"

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or get_settings().private_pet_media_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _clean(data: bytes) -> bytes:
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
            raise PrivatePetMediaError("private pet photo is not a readable image") from exc

    def key_for(self, photo_id: UUID) -> str:
        return f"{self.prefix}/{photo_id}{self.suffix}"

    def _path(self, key: str) -> Path:
        relative = PurePosixPath(key)
        if len(relative.parts) != 2 or relative.parts[0] != self.prefix or relative.suffix != self.suffix:
            raise PrivatePetMediaError("invalid private pet media key")
        try:
            UUID(relative.stem)
        except ValueError as exc:
            raise PrivatePetMediaError("invalid private pet media key") from exc
        path = (self.root / Path(*relative.parts)).resolve()
        if self.root not in path.parents:
            raise PrivatePetMediaError("invalid private pet media key")
        return path

    def save(self, photo_id: UUID, data: bytes) -> tuple[str, str]:
        clean = self._clean(data)
        key = self.key_for(photo_id)
        destination = self._path(key)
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

    def path_for(self, key: str) -> Path:
        return self._path(key)


__all__ = ["PrivatePetMediaError", "PrivatePetMediaStore"]
