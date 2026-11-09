"""Add private passport events, reminders, and explicit sharing state."""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op

revision: str = "c1d2e3f4a5b6"
down_revision: str | None = "b1c2d3e4f5a6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("private_dogs") as batch:
        batch.add_column(sa.Column("sharing_mode", sa.String(), nullable=False, server_default="private"))
    op.create_table(
        "private_dog_care_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("event_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("visibility", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_private_dog_care_events_private_dog_id", "private_dog_care_events", ["private_dog_id"])
    op.create_table(
        "private_dog_reminders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("due_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_private_dog_reminders_private_dog_id", "private_dog_reminders", ["private_dog_id"])


def downgrade() -> None:
    op.drop_index("ix_private_dog_reminders_private_dog_id", table_name="private_dog_reminders")
    op.drop_table("private_dog_reminders")
    op.drop_index("ix_private_dog_care_events_private_dog_id", table_name="private_dog_care_events")
    op.drop_table("private_dog_care_events")
    with op.batch_alter_table("private_dogs") as batch:
        batch.drop_column("sharing_mode")
