"""Add passwordless registry followers and first-finder naming governance."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b1c2d3e4f5a6"
down_revision: str | None = "a7b8c9d0e1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("registry_dogs") as batch:
        batch.add_column(sa.Column("name_locked", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("name_claimed_by_contributor_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("name_claimed_at", sa.DateTime(), nullable=True))
        batch.create_foreign_key(
            "fk_registry_dogs_name_claim_contributor",
            "contributors",
            ["name_claimed_by_contributor_id"],
            ["id"],
        )
        batch.create_index("ix_registry_dogs_name_claimed_by_contributor_id", ["name_claimed_by_contributor_id"])

    op.create_table(
        "registry_follower_subscriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("notifications_enabled", sa.Boolean(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_registry_follower_subscriptions_dog_id", "registry_follower_subscriptions", ["dog_id"])
    op.create_index("ix_registry_follower_subscriptions_token_hash", "registry_follower_subscriptions", ["token_hash"])

    op.create_table(
        "registry_name_correction_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("proposed_name", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requester_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dog_id"], ["registry_dogs.id"]),
        sa.ForeignKeyConstraint(["requester_id"], ["contributors.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_registry_name_correction_requests_dog_id", "registry_name_correction_requests", ["dog_id"])


def downgrade() -> None:
    op.drop_index("ix_registry_name_correction_requests_dog_id", table_name="registry_name_correction_requests")
    op.drop_table("registry_name_correction_requests")
    op.drop_index("ix_registry_follower_subscriptions_token_hash", table_name="registry_follower_subscriptions")
    op.drop_index("ix_registry_follower_subscriptions_dog_id", table_name="registry_follower_subscriptions")
    op.drop_table("registry_follower_subscriptions")
    with op.batch_alter_table("registry_dogs") as batch:
        batch.drop_index("ix_registry_dogs_name_claimed_by_contributor_id")
        batch.drop_constraint("fk_registry_dogs_name_claim_contributor", type_="foreignkey")
        batch.drop_column("name_claimed_at")
        batch.drop_column("name_claimed_by_contributor_id")
        batch.drop_column("name_locked")
