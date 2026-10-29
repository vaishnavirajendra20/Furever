"""Add human identity review and append-only audit records."""

import sqlalchemy as sa

from alembic import op

revision = "e8f1b2c3d4a5"
down_revision = "c7e4a1b2d3f0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("registry_dogs", recreate="always") as batch:
        batch.add_column(sa.Column("merged_into_dog_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_registry_dogs_merged_into_dog_id",
            "registry_dogs",
            ["merged_into_dog_id"],
            ["id"],
        )
    op.create_index("ix_registry_dogs_merged_into_dog_id", "registry_dogs", ["merged_into_dog_id"])

    op.create_table(
        "registry_match_decisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("photo_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_dog_id", sa.Uuid(), nullable=True),
        sa.Column("decision", sa.String(), nullable=False),
        sa.Column("reviewer_role", sa.String(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("visible_marks", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("confidence_language", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["candidate_dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["photo_id"], ["registry_dog_photos.id"]),
        sa.ForeignKeyConstraint(["reviewer_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_registry_match_decisions_photo_id", "registry_match_decisions", ["photo_id"])
    op.create_index(
        "ix_registry_match_decisions_candidate_dog_id",
        "registry_match_decisions",
        ["candidate_dog_id"],
    )

    op.create_table(
        "registry_match_audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("photo_id", sa.Uuid(), nullable=True),
        sa.Column("source_dog_id", sa.Uuid(), nullable=True),
        sa.Column("target_dog_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("reviewer_role", sa.String(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("event_hash", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["photo_id"], ["registry_dog_photos.id"]),
        sa.ForeignKeyConstraint(["source_dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["target_dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["reviewer_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_hash"),
    )
    op.create_index("ix_registry_match_audit_events_photo_id", "registry_match_audit_events", ["photo_id"])
    op.create_index("ix_registry_match_audit_events_source_dog_id", "registry_match_audit_events", ["source_dog_id"])
    op.create_index("ix_registry_match_audit_events_target_dog_id", "registry_match_audit_events", ["target_dog_id"])


def downgrade() -> None:
    op.drop_index("ix_registry_match_audit_events_target_dog_id", table_name="registry_match_audit_events")
    op.drop_index("ix_registry_match_audit_events_source_dog_id", table_name="registry_match_audit_events")
    op.drop_index("ix_registry_match_audit_events_photo_id", table_name="registry_match_audit_events")
    op.drop_table("registry_match_audit_events")
    op.drop_index("ix_registry_match_decisions_candidate_dog_id", table_name="registry_match_decisions")
    op.drop_index("ix_registry_match_decisions_photo_id", table_name="registry_match_decisions")
    op.drop_table("registry_match_decisions")
    op.drop_index("ix_registry_dogs_merged_into_dog_id", table_name="registry_dogs")
    with op.batch_alter_table("registry_dogs", recreate="always") as batch:
        batch.drop_constraint("fk_registry_dogs_merged_into_dog_id", type_="foreignkey")
        batch.drop_column("merged_into_dog_id")
