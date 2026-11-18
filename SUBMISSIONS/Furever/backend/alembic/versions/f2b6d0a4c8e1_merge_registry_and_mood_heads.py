"""Merge the existing mood and registry migration heads."""

from collections.abc import Sequence

revision: str = "f2b6d0a4c8e1"
down_revision: tuple[str, str] = ("a1b2c3d4e5f6", "d1f4a8c2e6b0")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
