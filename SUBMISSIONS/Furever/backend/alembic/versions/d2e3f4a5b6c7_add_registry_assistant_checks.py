"""Persist completed care-assistant checks on shared registry passports."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d2e3f4a5b6c7"
down_revision: str | None = "c9d0e1f2a3b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "registry_assistant_checks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("registry_dog_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("urgency", sa.String(), nullable=False),
        sa.Column("triggered_red_flags", sa.JSON(), nullable=False),
        sa.Column("present_symptoms", sa.JSON(), nullable=False),
        sa.Column("possible_explanations", sa.JSON(), nullable=False),
        sa.Column("recommended_next_steps", sa.JSON(), nullable=False),
        sa.Column("what_to_monitor", sa.JSON(), nullable=False),
        sa.Column("onset", sa.Text(), nullable=True),
        sa.Column("duration", sa.Text(), nullable=True),
        sa.Column("severity_trend", sa.String(), nullable=True),
        sa.Column("free_text_notes", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["registry_dog_id"], ["registry_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id"),
    )
    op.create_index(
        "ix_registry_assistant_checks_registry_dog_id",
        "registry_assistant_checks",
        ["registry_dog_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_registry_assistant_checks_registry_dog_id", table_name="registry_assistant_checks")
    op.drop_table("registry_assistant_checks")
