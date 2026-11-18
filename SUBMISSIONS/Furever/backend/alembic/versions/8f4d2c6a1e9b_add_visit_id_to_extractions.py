"""add visit_id to extractions

Revision ID: 8f4d2c6a1e9b
Revises: b7e3d9f2a1c4
Create Date: 2026-10-22 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8f4d2c6a1e9b"
down_revision: str | None = "b7e3d9f2a1c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # batch mode: SQLite cannot ALTER in a foreign key in place, so the table is rebuilt.
    with op.batch_alter_table("extractions") as batch_op:
        batch_op.add_column(sa.Column("visit_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_extractions_visit_id_visits",
            "visits",
            ["visit_id"],
            ["id"],
        )
    op.create_index(op.f("ix_extractions_visit_id"), "extractions", ["visit_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_extractions_visit_id"), table_name="extractions")
    with op.batch_alter_table("extractions") as batch_op:
        batch_op.drop_constraint("fk_extractions_visit_id_visits", type_="foreignkey")
        batch_op.drop_column("visit_id")
