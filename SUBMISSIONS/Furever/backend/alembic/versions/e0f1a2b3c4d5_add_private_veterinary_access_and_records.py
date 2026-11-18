"""Add veterinarian accounts, owner grants, and private veterinary records."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e0f1a2b3c4d5"
down_revision: str | None = "d9e0f1a2b3c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "veterinarian_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("veterinarian_id", sa.Uuid(), nullable=False),
        sa.Column("login_id", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("password_salt", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["veterinarian_id"], ["veterinarians.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("login_id"),
        sa.UniqueConstraint("veterinarian_id"),
    )
    op.create_index("ix_veterinarian_accounts_login_id", "veterinarian_accounts", ["login_id"], unique=True)
    op.create_table(
        "private_dog_veterinarian_access",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("veterinarian_account_id", sa.Uuid(), nullable=False),
        sa.Column("granted_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.ForeignKeyConstraint(["veterinarian_account_id"], ["veterinarian_accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("private_dog_id", "veterinarian_account_id"),
    )
    op.create_index("ix_private_dog_veterinarian_access_private_dog_id", "private_dog_veterinarian_access", ["private_dog_id"])
    op.create_index("ix_private_dog_veterinarian_access_veterinarian_account_id", "private_dog_veterinarian_access", ["veterinarian_account_id"])
    op.create_table(
        "private_dog_veterinary_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("record_type", sa.String(), nullable=False),
        sa.Column("veterinarian_account_id", sa.Uuid(), nullable=True),
        sa.Column("visit_at", sa.DateTime(), nullable=False),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("treatment", sa.Text(), nullable=True),
        sa.Column("follow_up", sa.Text(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.ForeignKeyConstraint(["veterinarian_account_id"], ["veterinarian_accounts.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_private_dog_veterinary_records_private_dog_id", "private_dog_veterinary_records", ["private_dog_id"])
    op.create_index("ix_private_dog_veterinary_records_veterinarian_account_id", "private_dog_veterinary_records", ["veterinarian_account_id"])


def downgrade() -> None:
    op.drop_index("ix_private_dog_veterinary_records_veterinarian_account_id", table_name="private_dog_veterinary_records")
    op.drop_index("ix_private_dog_veterinary_records_private_dog_id", table_name="private_dog_veterinary_records")
    op.drop_table("private_dog_veterinary_records")
    op.drop_index("ix_private_dog_veterinarian_access_veterinarian_account_id", table_name="private_dog_veterinarian_access")
    op.drop_index("ix_private_dog_veterinarian_access_private_dog_id", table_name="private_dog_veterinarian_access")
    op.drop_table("private_dog_veterinarian_access")
    op.drop_index("ix_veterinarian_accounts_login_id", table_name="veterinarian_accounts")
    op.drop_table("veterinarian_accounts")
