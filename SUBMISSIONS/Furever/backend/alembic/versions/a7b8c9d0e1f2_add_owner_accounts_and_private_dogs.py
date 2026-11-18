"""Add owner accounts and private dog profiles.

The data migration creates one owner account and one private dog for every legacy dog
row. Credentials are copied as password hashes, never as plaintext. Existing routes still
use the legacy table until later plan parts migrate their dependencies.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision: str = "a7b8c9d0e1f2"
down_revision: str | None = "d2e3f4a5b6c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _db_uuid(value: uuid.UUID | str) -> str:
    """Use SQLite/PostgreSQL-compatible text for untyped migration parameters."""
    return value.hex if isinstance(value, uuid.UUID) else value


def upgrade() -> None:
    op.create_table(
        "owner_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("login_id", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("password_salt", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("login_id"),
    )
    op.create_index("ix_owner_accounts_login_id", "owner_accounts", ["login_id"])

    op.create_table(
        "private_dogs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_account_id", sa.Uuid(), nullable=False),
        sa.Column("legacy_dog_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("breed", sa.String(), nullable=True),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("sex", sa.String(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("allergies", sa.Text(), nullable=True),
        sa.Column("medical_conditions", sa.Text(), nullable=True),
        sa.Column("archived_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["legacy_dog_id"], ["dogs.id"]),
        sa.ForeignKeyConstraint(["owner_account_id"], ["owner_accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("legacy_dog_id"),
    )
    op.create_index("ix_private_dogs_owner_account_id", "private_dogs", ["owner_account_id"])
    op.create_index("ix_private_dogs_legacy_dog_id", "private_dogs", ["legacy_dog_id"])
    op.create_table(
        "private_dog_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("owner_account_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["owner_account_id"], ["owner_accounts.id"]),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("private_dog_id", "owner_account_id"),
    )
    op.create_index("ix_private_dog_members_private_dog_id", "private_dog_members", ["private_dog_id"])
    op.create_index("ix_private_dog_members_owner_account_id", "private_dog_members", ["owner_account_id"])
    op.create_table(
        "private_dog_photos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index("ix_private_dog_photos_private_dog_id", "private_dog_photos", ["private_dog_id"])

    bind = op.get_bind()
    legacy_dogs = bind.execute(
        sa.text(
            "SELECT id, login_id, password_hash, password_salt, name, breed, "
            "date_of_birth, sex, weight_kg, allergies, medical_conditions, "
            "created_at, updated_at FROM dogs"
        )
    ).mappings().all()
    for legacy in legacy_dogs:
        owner_id = uuid.uuid4()
        private_dog_id = uuid.uuid4()
        bind.execute(
            sa.text(
                "INSERT INTO owner_accounts "
                "(id, login_id, password_hash, password_salt, display_name, created_at, updated_at) "
                "VALUES (:id, :login_id, :password_hash, :password_salt, :display_name, :created_at, :updated_at)"
            ),
            {
                "id": _db_uuid(owner_id),
                "login_id": legacy["login_id"],
                "password_hash": legacy["password_hash"],
                "password_salt": legacy["password_salt"],
                "display_name": None,
                "created_at": legacy["created_at"] or datetime.now(UTC),
                "updated_at": legacy["updated_at"] or datetime.now(UTC),
            },
        )
        bind.execute(
            sa.text(
                "INSERT INTO private_dogs "
                "(id, owner_account_id, legacy_dog_id, name, breed, date_of_birth, sex, "
                "weight_kg, allergies, medical_conditions, created_at, updated_at) "
                "VALUES (:id, :owner_account_id, :legacy_dog_id, :name, :breed, :date_of_birth, "
                ":sex, :weight_kg, :allergies, :medical_conditions, :created_at, :updated_at)"
            ),
            {
                "id": _db_uuid(private_dog_id),
                "owner_account_id": _db_uuid(owner_id),
                "legacy_dog_id": _db_uuid(legacy["id"]),
                "name": legacy["name"],
                "breed": legacy["breed"],
                "date_of_birth": legacy["date_of_birth"],
                "sex": legacy["sex"],
                "weight_kg": legacy["weight_kg"],
                "allergies": legacy["allergies"],
                "medical_conditions": legacy["medical_conditions"],
                "created_at": legacy["created_at"] or datetime.now(UTC),
                "updated_at": legacy["updated_at"] or datetime.now(UTC),
            },
        )


def downgrade() -> None:
    op.drop_index("ix_private_dog_photos_private_dog_id", table_name="private_dog_photos")
    op.drop_table("private_dog_photos")
    op.drop_index("ix_private_dog_members_owner_account_id", table_name="private_dog_members")
    op.drop_index("ix_private_dog_members_private_dog_id", table_name="private_dog_members")
    op.drop_table("private_dog_members")
    op.drop_index("ix_private_dogs_legacy_dog_id", table_name="private_dogs")
    op.drop_index("ix_private_dogs_owner_account_id", table_name="private_dogs")
    op.drop_table("private_dogs")
    op.drop_index("ix_owner_accounts_login_id", table_name="owner_accounts")
    op.drop_table("owner_accounts")
