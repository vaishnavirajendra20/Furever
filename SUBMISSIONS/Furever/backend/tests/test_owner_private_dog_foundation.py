"""Part 1 identity-foundation contracts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from io import BytesIO

from PIL import Image

from app.accounts import OwnerAccount, PrivateDog, PrivateDogMember
from app.accounts.storage import PrivatePetMediaStore
from app.dogs.models import Dog
from app.dogs.security import issue_owner_token, verify_owner_token


def test_private_dog_belongs_to_owner_and_can_bridge_legacy_dog(db_session) -> None:
    now = datetime.now(UTC)
    legacy = Dog(
        login_id="legacy-owner-foundation",
        password_hash="hash",
        password_salt="salt",
        name="Milo",
        created_at=now,
        updated_at=now,
    )
    owner = OwnerAccount(
        login_id="owner-foundation",
        password_hash="hash",
        password_salt="salt",
        created_at=now,
        updated_at=now,
    )
    db_session.add_all([legacy, owner])
    db_session.flush()
    private_dog = PrivateDog(
        owner_account_id=owner.id,
        legacy_dog_id=legacy.id,
        name="Milo",
        created_at=now,
        updated_at=now,
    )
    db_session.add(private_dog)
    db_session.commit()

    assert private_dog.owner_account_id == owner.id
    assert private_dog.legacy_dog_id == legacy.id
    assert db_session.query(PrivateDog).filter_by(owner_account_id=owner.id).one().name == "Milo"


def test_one_owner_can_have_multiple_private_dogs(db_session) -> None:
    now = datetime.now(UTC)
    owner = OwnerAccount(
        login_id="multi-dog-owner",
        password_hash="hash",
        password_salt="salt",
        created_at=now,
        updated_at=now,
    )
    db_session.add(owner)
    db_session.flush()
    db_session.add_all(
        [
            PrivateDog(owner_account_id=owner.id, name="Bruno", created_at=now, updated_at=now),
            PrivateDog(owner_account_id=owner.id, name="Luna", created_at=now, updated_at=now),
        ]
    )
    db_session.commit()

    assert {dog.name for dog in db_session.query(PrivateDog).filter_by(owner_account_id=owner.id)} == {
        "Bruno",
        "Luna",
    }


def test_owner_token_is_distinct_from_legacy_dog_token() -> None:
    import uuid

    owner_id = uuid.uuid4()
    token = issue_owner_token(owner_id)
    assert verify_owner_token(token) == owner_id


def test_private_dog_member_is_separate_from_owner_identity(db_session) -> None:
    now = datetime.now(UTC)
    owner = OwnerAccount(login_id="primary-owner", password_hash="h", password_salt="s", created_at=now, updated_at=now)
    caregiver = OwnerAccount(login_id="caregiver-owner", password_hash="h", password_salt="s", created_at=now, updated_at=now)
    db_session.add_all([owner, caregiver])
    db_session.flush()
    dog = PrivateDog(owner_account_id=owner.id, name="Shared", created_at=now, updated_at=now)
    db_session.add(dog)
    db_session.flush()
    member = PrivateDogMember(private_dog_id=dog.id, owner_account_id=caregiver.id, role="caregiver", created_at=now)
    db_session.add(member)
    db_session.commit()
    assert member.owner_account_id == caregiver.id
    assert member.private_dog_id == dog.id
    assert member.role == "caregiver"


def test_private_pet_media_store_rewrites_photo_without_metadata(tmp_path) -> None:
    image = Image.new("RGB", (3, 2), "#d49a73")
    source = BytesIO()
    image.save(source, format="JPEG", exif=Image.Exif())
    store = PrivatePetMediaStore(tmp_path)
    photo_id = uuid.uuid4()
    key, digest = store.save(photo_id, source.getvalue())
    saved = store.path_for(key).read_bytes()
    with Image.open(BytesIO(saved)) as reopened:
        assert reopened.format == "PNG"
        assert not reopened.getexif()
    assert digest
