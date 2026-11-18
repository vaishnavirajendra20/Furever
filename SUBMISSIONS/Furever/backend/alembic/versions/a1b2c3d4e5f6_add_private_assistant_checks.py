"""Persist assistant results against the selected private profile."""
from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op

revision: str = "b7c8d9e0f1a2"
down_revision: str | None = "f8a9b0c1d2e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:
    op.create_table("private_assistant_checks",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False), sa.Column("urgency", sa.String(), nullable=False),
        sa.Column("triggered_red_flags", sa.JSON(), nullable=False), sa.Column("present_symptoms", sa.JSON(), nullable=False),
        sa.Column("possible_explanations", sa.JSON(), nullable=False), sa.Column("recommended_next_steps", sa.JSON(), nullable=False),
        sa.Column("what_to_monitor", sa.JSON(), nullable=False), sa.Column("onset", sa.Text(), nullable=True),
        sa.Column("duration", sa.Text(), nullable=True), sa.Column("severity_trend", sa.String(), nullable=True),
        sa.Column("free_text_notes", sa.JSON(), nullable=False), sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]), sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("session_id"))
    op.create_index("ix_private_assistant_checks_private_dog_id", "private_assistant_checks", ["private_dog_id"])

def downgrade() -> None:
    op.drop_index("ix_private_assistant_checks_private_dog_id", table_name="private_assistant_checks")
    op.drop_table("private_assistant_checks")
