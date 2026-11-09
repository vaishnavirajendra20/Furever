"""Add selective-public lost dog cases and audit history."""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op

revision: str = "e7f8a9b0c1d2"
down_revision: str | None = "c1d2e3f4a5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lost_dog_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("private_dog_id", sa.Uuid(), nullable=False),
        sa.Column("public_code", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("public_name", sa.String(), nullable=True),
        sa.Column("public_markings", sa.Text(), nullable=True),
        sa.Column("general_area", sa.String(), nullable=True),
        sa.Column("contact_method", sa.String(), nullable=False),
        sa.Column("selected_photo_ids", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["private_dog_id"], ["private_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("public_code"),
    )
    op.create_index("ix_lost_dog_cases_private_dog_id", "lost_dog_cases", ["private_dog_id"])
    op.create_index("ix_lost_dog_cases_public_code", "lost_dog_cases", ["public_code"])
    op.create_index("ix_lost_dog_cases_status", "lost_dog_cases", ["status"])
    op.create_table(
        "lost_dog_case_audit",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["lost_dog_cases.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lost_dog_case_audit_case_id", "lost_dog_case_audit", ["case_id"])


def downgrade() -> None:
    op.drop_index("ix_lost_dog_case_audit_case_id", table_name="lost_dog_case_audit")
    op.drop_table("lost_dog_case_audit")
    op.drop_index("ix_lost_dog_cases_status", table_name="lost_dog_cases")
    op.drop_index("ix_lost_dog_cases_public_code", table_name="lost_dog_cases")
    op.drop_index("ix_lost_dog_cases_private_dog_id", table_name="lost_dog_cases")
    op.drop_table("lost_dog_cases")
