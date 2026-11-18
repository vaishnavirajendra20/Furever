"""Per-pet visual identity checks for private photo uploads."""

from __future__ import annotations

import io
import uuid
from datetime import UTC, datetime

from PIL import Image

from app.accounts.models import OwnerAccount, PrivateDog, PrivateDogPhoto
from app.api import owners


def _image_bytes() -> bytes:
    image = Image.new("RGB", (16, 16), "pink")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_identity_check_uses_only_this_pet_references(db_session, monkeypatch) -> None:  # noqa: ANN001
    now = datetime.now(UTC)
    owner = OwnerAccount(
        login_id=f"identity-owner-{uuid.uuid4()}",
        password_hash="hash",
        password_salt="salt",
        created_at=now,
        updated_at=now,
    )
    db_session.add(owner)
    db_session.flush()
    dog = PrivateDog(owner_account_id=owner.id, name="Identity Pet", created_at=now, updated_at=now)
    other_dog = PrivateDog(owner_account_id=owner.id, name="Other Pet", created_at=now, updated_at=now)
    db_session.add_all([dog, other_dog])
    db_session.flush()

    monkeypatch.setattr(owners, "embedding", lambda _image: [1.0, 0.0])
    first, first_vector = owners._private_identity_check(db_session, dog, _image_bytes())
    assert first["state"] == "no_reference"
    assert first_vector == "[1.0,0.0]"

    reference = PrivateDogPhoto(
        private_dog_id=dog.id,
        storage_key=f"private/{uuid.uuid4()}.png",
        sha256="a" * 64,
        is_primary=True,
        identity_embedding_json="[1.0, 0.0]",
        identity_state="no_reference",
        created_at=now,
    )
    unrelated = PrivateDogPhoto(
        private_dog_id=other_dog.id,
        storage_key=f"private/{uuid.uuid4()}.png",
        sha256="b" * 64,
        is_primary=True,
        identity_embedding_json="[0.0, 1.0]",
        identity_state="no_reference",
        created_at=now,
    )
    db_session.add_all([reference, unrelated])
    db_session.commit()

    same, _ = owners._private_identity_check(db_session, dog, _image_bytes())
    assert same["state"] == "consistent"
    assert same["reference_photo_id"] == str(reference.id)

    monkeypatch.setattr(owners, "embedding", lambda _image: [0.0, 1.0])
    different, _ = owners._private_identity_check(db_session, dog, _image_bytes())
    assert different["state"] == "needs_confirmation"
    assert different["reference_photo_id"] == str(reference.id)

