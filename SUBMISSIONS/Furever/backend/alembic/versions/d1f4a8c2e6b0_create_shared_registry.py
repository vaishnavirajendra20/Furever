"""Create shared street-dog registry entities.

Revision ID: d1f4a8c2e6b0
Revises: e5a7c3d9f1b4
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d1f4a8c2e6b0"
down_revision: str | None = "e5a7c3d9f1b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contributors",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=True),
        sa.Column("contact_hash", sa.String(), nullable=True),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("contact_hash"),
    )
    op.create_table(
        "registry_dogs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("public_code", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=True),
        sa.Column("breed_guess", sa.String(), nullable=True),
        sa.Column("sex", sa.String(), nullable=True),
        sa.Column("estimated_age", sa.String(), nullable=True),
        sa.Column("sterilization_status", sa.String(), nullable=False),
        sa.Column("vaccination_status", sa.String(), nullable=False),
        sa.Column("distinguishing_marks", sa.Text(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("public_code"),
    )
    op.create_index("ix_registry_dogs_public_code", "registry_dogs", ["public_code"])
    op.create_table(
        "dog_aliases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("alias", sa.String(), nullable=False),
        sa.Column("neighborhood", sa.String(), nullable=True),
        sa.Column("source_contributor_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["source_contributor_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dog_id", "alias", "neighborhood", name="uq_dog_alias_neighborhood"),
    )
    op.create_index("ix_dog_aliases_dog_id", "dog_aliases", ["dog_id"])
    op.create_table(
        "sightings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("contributor_id", sa.Uuid(), nullable=True),
        sa.Column("observed_at", sa.DateTime(), nullable=False),
        sa.Column("location_label", sa.String(), nullable=True),
        sa.Column("latitude_approx", sa.Float(), nullable=True),
        sa.Column("longitude_approx", sa.Float(), nullable=True),
        sa.Column("location_precision", sa.String(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["contributor_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sightings_dog_id", "sightings", ["dog_id"])
    op.create_index("ix_sightings_contributor_id", "sightings", ["contributor_id"])
    op.create_table(
        "registry_dog_photos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("sighting_id", sa.Uuid(), nullable=True),
        sa.Column("contributor_id", sa.Uuid(), nullable=True),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("captured_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["sighting_id"], ["sightings.id"]),
        sa.ForeignKeyConstraint(["contributor_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index("ix_registry_dog_photos_dog_id", "registry_dog_photos", ["dog_id"])
    op.create_index("ix_registry_dog_photos_sighting_id", "registry_dog_photos", ["sighting_id"])
    op.create_index("ix_registry_dog_photos_sha256", "registry_dog_photos", ["sha256"])
    op.create_table(
        "registry_care_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("contributor_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("event_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("verified_by_veterinarian_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["contributor_id"], ["contributors.id"]),
        sa.ForeignKeyConstraint(["verified_by_veterinarian_id"], ["veterinarians.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_registry_care_events_dog_id", "registry_care_events", ["dog_id"])
    op.create_table(
        "registry_dog_legacy_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("registry_dog_id", sa.Uuid(), nullable=False),
        sa.Column("legacy_dog_id", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["legacy_dog_id"], ["dogs.id"]),
        sa.ForeignKeyConstraint(["registry_dog_id"], ["registry_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("legacy_dog_id"),
        sa.UniqueConstraint("registry_dog_id"),
    )
    op.create_index(
        "ix_registry_dog_legacy_links_legacy_dog_id",
        "registry_dog_legacy_links",
        ["legacy_dog_id"],
    )
    op.create_index(
        "ix_registry_dog_legacy_links_registry_dog_id",
        "registry_dog_legacy_links",
        ["registry_dog_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_registry_dog_legacy_links_registry_dog_id", table_name="registry_dog_legacy_links")
    op.drop_index("ix_registry_dog_legacy_links_legacy_dog_id", table_name="registry_dog_legacy_links")
    op.drop_table("registry_dog_legacy_links")
    op.drop_index("ix_registry_care_events_dog_id", table_name="registry_care_events")
    op.drop_table("registry_care_events")
    op.drop_index("ix_registry_dog_photos_sha256", table_name="registry_dog_photos")
    op.drop_index("ix_registry_dog_photos_sighting_id", table_name="registry_dog_photos")
    op.drop_index("ix_registry_dog_photos_dog_id", table_name="registry_dog_photos")
    op.drop_table("registry_dog_photos")
    op.drop_index("ix_sightings_contributor_id", table_name="sightings")
    op.drop_index("ix_sightings_dog_id", table_name="sightings")
    op.drop_table("sightings")
    op.drop_index("ix_dog_aliases_dog_id", table_name="dog_aliases")
    op.drop_table("dog_aliases")
    op.drop_index("ix_registry_dogs_public_code", table_name="registry_dogs")
    op.drop_table("registry_dogs")
    op.drop_table("contributors")
