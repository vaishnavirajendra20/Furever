"""create assessments table

Revision ID: 6b2d8e4a0f3c
Revises: 1d8c4a2e6f9b
Create Date: 2026-10-21 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6b2d8e4a0f3c"
down_revision: Union[str, None] = "1d8c4a2e6f9b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("urgency", sa.String(), nullable=False),
        sa.Column("triggered_red_flags", sa.JSON(), nullable=False),
        sa.Column("present_symptoms", sa.JSON(), nullable=False),
        sa.Column("possible_explanations", sa.JSON(), nullable=False),
        sa.Column("recommended_next_steps", sa.JSON(), nullable=False),
        sa.Column("what_to_monitor", sa.JSON(), nullable=False),
        sa.Column("breed_context", sa.JSON(), nullable=False),
        sa.Column("onset", sa.Text(), nullable=True),
        sa.Column("duration", sa.Text(), nullable=True),
        sa.Column("severity_trend", sa.String(), nullable=True),
        sa.Column("free_text_notes", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_assessments_dog_id"), "assessments", ["dog_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_assessments_dog_id"), table_name="assessments")
    op.drop_table("assessments")
