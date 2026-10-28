"""create veterinarians, vet_reviews and treatment_outcomes; link visits to veterinarians

Revision ID: e5a7c3d9f1b4
Revises: 8f4d2c6a1e9b
Create Date: 2026-10-22 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e5a7c3d9f1b4"
down_revision: str | None = "8f4d2c6a1e9b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "veterinarians",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("clinic_name", sa.String(), nullable=True),
        sa.Column("clinic_address", sa.String(), nullable=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("registration_id", sa.String(), nullable=True),
        sa.Column("identity_verification_status", sa.String(), nullable=False),
        sa.Column("clinic_verification_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_veterinarians_registration_id"), "veterinarians", ["registration_id"], unique=False
    )

    op.create_table(
        "vet_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("veterinarian_id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("visit_id", sa.Uuid(), nullable=True),
        sa.Column("overall_rating", sa.Integer(), nullable=True),
        sa.Column("communication_rating", sa.Integer(), nullable=True),
        sa.Column("professionalism_rating", sa.Integer(), nullable=True),
        sa.Column("clarity_rating", sa.Integer(), nullable=True),
        sa.Column("accessibility_rating", sa.Integer(), nullable=True),
        sa.Column("improvement_rating", sa.Integer(), nullable=True),
        sa.Column("written_review", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["veterinarian_id"], ["veterinarians.id"]),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_vet_reviews_veterinarian_id"), "vet_reviews", ["veterinarian_id"], unique=False)
    op.create_index(op.f("ix_vet_reviews_dog_id"), "vet_reviews", ["dog_id"], unique=False)
    op.create_index(op.f("ix_vet_reviews_visit_id"), "vet_reviews", ["visit_id"], unique=False)

    op.create_table(
        "treatment_outcomes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("visit_id", sa.Uuid(), nullable=False),
        sa.Column("dog_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("reported_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["visit_id"], ["visits.id"]),
        sa.ForeignKeyConstraint(["dog_id"], ["dogs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_treatment_outcomes_visit_id"), "treatment_outcomes", ["visit_id"], unique=False)
    op.create_index(op.f("ix_treatment_outcomes_dog_id"), "treatment_outcomes", ["dog_id"], unique=False)

    # Link visits to a normalized veterinarian profile (batch mode: SQLite rebuilds the table).
    with op.batch_alter_table("visits") as batch_op:
        batch_op.add_column(sa.Column("veterinarian_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_visits_veterinarian_id_veterinarians", "veterinarians", ["veterinarian_id"], ["id"]
        )
    op.create_index(op.f("ix_visits_veterinarian_id"), "visits", ["veterinarian_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_visits_veterinarian_id"), table_name="visits")
    with op.batch_alter_table("visits") as batch_op:
        batch_op.drop_constraint("fk_visits_veterinarian_id_veterinarians", type_="foreignkey")
        batch_op.drop_column("veterinarian_id")

    op.drop_index(op.f("ix_treatment_outcomes_dog_id"), table_name="treatment_outcomes")
    op.drop_index(op.f("ix_treatment_outcomes_visit_id"), table_name="treatment_outcomes")
    op.drop_table("treatment_outcomes")

    op.drop_index(op.f("ix_vet_reviews_visit_id"), table_name="vet_reviews")
    op.drop_index(op.f("ix_vet_reviews_dog_id"), table_name="vet_reviews")
    op.drop_index(op.f("ix_vet_reviews_veterinarian_id"), table_name="vet_reviews")
    op.drop_table("vet_reviews")

    op.drop_index(op.f("ix_veterinarians_registration_id"), table_name="veterinarians")
    op.drop_table("veterinarians")
