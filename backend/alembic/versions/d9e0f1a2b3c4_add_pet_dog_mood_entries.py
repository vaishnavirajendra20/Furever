"""Add profile-scoped, explicitly timed PetDog mood observations."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d9e0f1a2b3c4"
down_revision: str | None = "c8d9e0f1a2b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "private_dog_mood_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("entry_at", sa.DateTime(), nullable=False),
        sa.Column("mood", sa.String(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_private_dog_mood_entries_private_dog_id",
        "private_dog_mood_entries",
        ["private_dog_id"],
    )
    op.create_index(
        "ix_private_dog_moods_dog_time",
        "private_dog_mood_entries",
        ["private_dog_id", "entry_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_private_dog_moods_dog_time", table_name="private_dog_mood_entries")
    op.drop_index(
        "ix_private_dog_mood_entries_private_dog_id", table_name="private_dog_mood_entries"
    )
    op.drop_table("private_dog_mood_entries")
