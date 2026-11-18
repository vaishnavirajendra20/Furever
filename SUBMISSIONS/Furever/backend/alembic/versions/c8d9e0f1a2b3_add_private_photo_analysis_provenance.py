"""Persist private-pet photo primary state and AI provenance."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c8d9e0f1a2b3"
down_revision: str | None = "b7c8d9e0f1a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("private_dog_photos") as batch:
        batch.add_column(sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("analysis_state", sa.String(), nullable=False, server_default="pending"))
        batch.add_column(sa.Column("analysis_id", sa.String(), nullable=True))
        batch.add_column(sa.Column("analysis_payload", sa.JSON(), nullable=True))
        batch.add_column(sa.Column("ai_breed", sa.String(), nullable=True))
        batch.add_column(sa.Column("ai_decision", sa.String(), nullable=True))
        batch.add_column(sa.Column("owner_confirmed_breed", sa.String(), nullable=True))
        batch.add_column(sa.Column("owner_confirmed_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("private_dog_photos") as batch:
        batch.drop_column("owner_confirmed_at")
        batch.drop_column("owner_confirmed_breed")
        batch.drop_column("ai_decision")
        batch.drop_column("ai_breed")
        batch.drop_column("analysis_payload")
        batch.drop_column("analysis_id")
        batch.drop_column("analysis_state")
        batch.drop_column("is_primary")
