"""Persist per-pet visual identity comparison results for private photos."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f0a1b2c3d4e5"
down_revision: str | None = "e0f1a2b3c4d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("private_dog_photos") as batch:
        batch.add_column(sa.Column("identity_embedding_json", sa.Text(), nullable=True))
        batch.add_column(sa.Column("identity_state", sa.String(), nullable=False, server_default="no_reference"))
        batch.add_column(sa.Column("identity_score", sa.Float(), nullable=True))
        batch.add_column(sa.Column("identity_reference_photo_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("identity_checked_at", sa.DateTime(), nullable=True))
        batch.add_column(sa.Column("identity_user_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.create_foreign_key("fk_private_photo_identity_reference", "private_dog_photos", ["identity_reference_photo_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("private_dog_photos") as batch:
        batch.drop_constraint("fk_private_photo_identity_reference", type_="foreignkey")
        batch.drop_column("identity_user_confirmed")
        batch.drop_column("identity_checked_at")
        batch.drop_column("identity_reference_photo_id")
        batch.drop_column("identity_score")
        batch.drop_column("identity_state")
        batch.drop_column("identity_embedding_json")
