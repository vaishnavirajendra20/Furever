"""Version registry descriptors so incompatible vectors are ignored safely."""

from alembic import op
import sqlalchemy as sa

revision = "b8c9d0e1f2a3"
down_revision = "f2b6d0a4c8e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "registry_dog_photos",
        sa.Column("descriptor_version", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("registry_dog_photos", "descriptor_version")
