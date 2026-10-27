"""create mood_entries table

Revision ID: a1b2c3d4e5f6
Revises: e5a7c3d9f1b4
Create Date: 2026-10-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "e5a7c3d9f1b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "mood_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("mood", sa.String(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dog_id", "entry_date", name="uq_mood_dog_date"),
    )
    op.create_index("ix_mood_entries_dog_id", "mood_entries", ["dog_id"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_mood_entries_dog_id", table_name="mood_entries")
    op.drop_table("mood_entries")
