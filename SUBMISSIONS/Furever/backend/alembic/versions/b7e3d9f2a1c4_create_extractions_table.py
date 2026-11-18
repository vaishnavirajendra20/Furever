"""create extractions table

Revision ID: b7e3d9f2a1c4
Revises: 4c8f2a9e6d1b
Create Date: 2026-10-22 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e3d9f2a1c4"
down_revision: str | None = "4c8f2a9e6d1b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "extractions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scan_id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["document_scans.id"]),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scan_id"),
    )
    op.create_index(op.f("ix_extractions_scan_id"), "extractions", ["scan_id"], unique=True)
    op.create_index(op.f("ix_extractions_dog_id"), "extractions", ["dog_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_extractions_dog_id"), table_name="extractions")
    op.drop_index(op.f("ix_extractions_scan_id"), table_name="extractions")
    op.drop_table("extractions")
