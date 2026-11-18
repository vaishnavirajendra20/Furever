"""Add traceable visual health observations to the shared registry.

Revision ID: f1a2b3c4d5e6
Revises: e8f1b2c3d4a5
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "e8f1b2c3d4a5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "registry_health_observations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("photo_id", sa.Uuid(), nullable=False),
        sa.Column("sighting_id", sa.Uuid(), nullable=False),
        sa.Column("sign", sa.String(), nullable=False),
        sa.Column("present", sa.Boolean(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("quality_sufficient", sa.Boolean(), nullable=False),
        sa.Column("location", sa.String(), nullable=True),
        sa.Column("extent", sa.String(), nullable=False),
        sa.Column("evidence_note", sa.Text(), nullable=True),
        sa.Column("possible_explanations", sa.JSON(), nullable=False),
        sa.Column("urgency", sa.String(), nullable=False),
        sa.Column("model_version", sa.String(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("issue_status", sa.String(), nullable=False),
        sa.Column("escalation_state", sa.String(), nullable=False),
        sa.Column("verified_by_veterinarian_id", sa.Uuid(), nullable=True),
        sa.Column("observed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["photo_id"], ["registry_dog_photos.id"]),
        sa.ForeignKeyConstraint(["sighting_id"], ["sightings.id"]),
        sa.ForeignKeyConstraint(["verified_by_veterinarian_id"], ["veterinarians.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_registry_health_observations_dog_id",
        "registry_health_observations",
        ["dog_id"],
    )
    op.create_index(
        "ix_registry_health_observations_photo_id",
        "registry_health_observations",
        ["photo_id"],
    )
    op.create_index(
        "ix_registry_health_observations_sighting_id",
        "registry_health_observations",
        ["sighting_id"],
    )
    op.create_index(
        "ix_registry_health_observations_verified_by_veterinarian_id",
        "registry_health_observations",
        ["verified_by_veterinarian_id"],
    )
    op.create_table(
        "registry_health_observation_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("observation_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("reviewer_role", sa.String(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["observation_id"], ["registry_health_observations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_registry_health_observation_reviews_observation_id",
        "registry_health_observation_reviews",
        ["observation_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_registry_health_observation_reviews_observation_id",
        table_name="registry_health_observation_reviews",
    )
    op.drop_table("registry_health_observation_reviews")
    op.drop_index(
        "ix_registry_health_observations_verified_by_veterinarian_id",
        table_name="registry_health_observations",
    )
    op.drop_index(
        "ix_registry_health_observations_sighting_id",
        table_name="registry_health_observations",
    )
    op.drop_index(
        "ix_registry_health_observations_photo_id",
        table_name="registry_health_observations",
    )
    op.drop_index(
        "ix_registry_health_observations_dog_id",
        table_name="registry_health_observations",
    )
    op.drop_table("registry_health_observations")
