"""Part 3 private-photo privacy and provenance contracts."""

from __future__ import annotations

import io
import uuid
from datetime import UTC, datetime

from PIL import Image

from app.accounts.models import OwnerAccount, PrivateDog, PrivateDogPhoto
from app.accounts.storage import PrivatePetMediaStore


def test_private_media_rewrites_images_to_metadata_clean_png(tmp_path) -> None:  # noqa: ANN001
    image = Image.new("RGB", (12, 8), "pink")
    source = io.BytesIO()
    image.save(source, format="JPEG", exif=b"private-camera-metadata")

    photo_id = uuid.uuid4()
    key, digest = PrivatePetMediaStore(tmp_path).save(photo_id, source.getvalue())

    stored = PrivatePetMediaStore(tmp_path).path_for(key)
    with Image.open(stored) as cleaned:
        assert cleaned.format == "PNG"
        assert cleaned.size == (12, 8)
        assert "exif" not in cleaned.getexif()
    assert len(digest) == 64


def test_private_photo_can_keep_ai_and_owner_breed_provenance(db_session) -> None:  # noqa: ANN001
    owner = OwnerAccount(
        login_id="part3-photo-owner",
        password_hash="hash",
        password_salt="salt",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db_session.add(owner)
    db_session.flush()
    dog = PrivateDog(owner_account_id=owner.id, name="Photo Pet", created_at=owner.created_at, updated_at=owner.updated_at)
    db_session.add(dog)
    db_session.flush()
    photo = PrivateDogPhoto(
        private_dog_id=dog.id,
        storage_key=f"private/{uuid.uuid4()}.png",
        sha256="a" * 64,
        is_primary=True,
        analysis_state="complete",
        analysis_id="analysis-part3",
        analysis_payload={"breed_prediction": {"decision": "provisional"}},
        ai_breed="labrador_retriever",
        ai_decision="provisional",
        owner_confirmed_breed="Labrador mix",
        owner_confirmed_at=owner.created_at,
        created_at=owner.created_at,
    )
    db_session.add(photo)
    db_session.commit()

    saved = db_session.get(PrivateDogPhoto, photo.id)
    assert saved is not None
    assert saved.is_primary is True
    assert saved.ai_breed == "labrador_retriever"
    assert saved.owner_confirmed_breed == "Labrador mix"
    assert saved.analysis_payload == {"breed_prediction": {"decision": "provisional"}}
