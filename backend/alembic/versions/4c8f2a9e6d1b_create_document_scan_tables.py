"""create document scan tables

Revision ID: 4c8f2a9e6d1b
Revises: 6b2d8e4a0f3c
Create Date: 2026-10-22 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4c8f2a9e6d1b"
down_revision: str | None = "6b2d8e4a0f3c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "document_scans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_document_scans_dog_id"), "document_scans", ["dog_id"], unique=False
    )

    op.create_table(
        "scan_pages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scan_id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(), nullable=False),
        sa.Column("stored_filename", sa.String(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("ocr_text", sa.Text(), nullable=True),
        sa.Column("ocr_confidence", sa.Float(), nullable=True),
        sa.Column("unreadable", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["document_scans.id"]),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scan_pages_scan_id"), "scan_pages", ["scan_id"], unique=False)
    op.create_index(op.f("ix_scan_pages_dog_id"), "scan_pages", ["dog_id"], unique=False)
    op.create_index(op.f("ix_scan_pages_sha256"), "scan_pages", ["sha256"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_scan_pages_sha256"), table_name="scan_pages")
    op.drop_index(op.f("ix_scan_pages_dog_id"), table_name="scan_pages")
    op.drop_index(op.f("ix_scan_pages_scan_id"), table_name="scan_pages")
    op.drop_table("scan_pages")
    op.drop_index(op.f("ix_document_scans_dog_id"), table_name="document_scans")
    op.drop_table("document_scans")
