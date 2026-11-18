"""Add found reports, advisory lost-case candidates, and safe notifications."""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op

revision: str = "f8a9b0c1d2e3"
down_revision: str | None = "e7f8a9b0c1d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("found_dog_reports",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("public_code", sa.String(), nullable=False),
        sa.Column("observed_at", sa.DateTime(), nullable=False), sa.Column("location_label", sa.String(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True), sa.Column("contact_preference", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("public_code"))
    op.create_index("ix_found_dog_reports_public_code", "found_dog_reports", ["public_code"])
    op.create_table("found_dog_photos",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False), sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False), sa.ForeignKeyConstraint(["report_id"], ["found_dog_reports.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("storage_key"))
    op.create_index("ix_found_dog_photos_report_id", "found_dog_photos", ["report_id"])
    op.create_index("ix_found_dog_photos_sha256", "found_dog_photos", ["sha256"])
    for table, fk in (("lost_found_match_candidates", "lost_case_id"), ("lost_found_notifications", "lost_case_id")):
        if table == "lost_found_match_candidates":
            op.create_table(table, sa.Column("id", sa.Uuid(), nullable=False), sa.Column("report_id", sa.Uuid(), nullable=False), sa.Column(fk, sa.Uuid(), nullable=False), sa.Column("state", sa.String(), nullable=False), sa.Column("score", sa.Float(), nullable=True), sa.Column("review_status", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.ForeignKeyConstraint(["report_id"], ["found_dog_reports.id"]), sa.ForeignKeyConstraint([fk], ["lost_dog_cases.id"]), sa.PrimaryKeyConstraint("id"))
        else:
            op.create_table(table, sa.Column("id", sa.Uuid(), nullable=False), sa.Column(fk, sa.Uuid(), nullable=False), sa.Column("report_id", sa.Uuid(), nullable=False), sa.Column("state", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.ForeignKeyConstraint([fk], ["lost_dog_cases.id"]), sa.ForeignKeyConstraint(["report_id"], ["found_dog_reports.id"]), sa.PrimaryKeyConstraint("id"))
        op.create_index(f"ix_{table}_report_id", table, ["report_id"])
        op.create_index(f"ix_{table}_{fk}", table, [fk])


def downgrade() -> None:
    for table, fk in (("lost_found_notifications", "lost_case_id"), ("lost_found_match_candidates", "lost_case_id")):
        op.drop_index(f"ix_{table}_{fk}", table_name=table)
        op.drop_index(f"ix_{table}_report_id", table_name=table)
        op.drop_table(table)
    op.drop_index("ix_found_dog_photos_sha256", table_name="found_dog_photos")
    op.drop_index("ix_found_dog_photos_report_id", table_name="found_dog_photos")
    op.drop_table("found_dog_photos")
    op.drop_index("ix_found_dog_reports_public_code", table_name="found_dog_reports")
    op.drop_table("found_dog_reports")
