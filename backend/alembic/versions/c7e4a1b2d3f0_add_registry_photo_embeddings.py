"""Store visual descriptors for registry photo retrieval."""
from alembic import op
import sqlalchemy as sa
revision = "c7e4a1b2d3f0"
down_revision = "f2b6d0a4c8e1"
branch_labels = None
depends_on = None
def upgrade() -> None:
    op.add_column("registry_dog_photos", sa.Column("embedding_json", sa.Text(), nullable=True))
def downgrade() -> None:
    op.drop_column("registry_dog_photos", "embedding_json")
