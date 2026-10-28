"""create medications table

Revision ID: 1d8c4a2e6f9b
Revises: 9f3e5d7b1c2a
Create Date: 2026-10-21 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1d8c4a2e6f9b'
down_revision: Union[str, Sequence[str], None] = '9f3e5d7b1c2a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'medications',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('dog_id', sa.Uuid(), nullable=False),
        sa.Column('visit_id', sa.Uuid(), nullable=True),
        sa.Column('source_document_id', sa.Uuid(), nullable=True),
        sa.Column('prescribing_veterinarian', sa.String(), nullable=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('normalized_name', sa.String(), nullable=True),
        sa.Column('brand_name', sa.String(), nullable=True),
        sa.Column('strength', sa.String(), nullable=True),
        sa.Column('dosage_amount', sa.String(), nullable=True),
        sa.Column('dosage_unit', sa.String(), nullable=True),
        sa.Column('route', sa.String(), nullable=True),
        sa.Column('frequency', sa.String(), nullable=True),
        sa.Column('duration', sa.String(), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('warnings', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('verification_status', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dog_id'], ['dogs.id']),
        sa.ForeignKeyConstraint(['visit_id'], ['visits.id']),
        sa.ForeignKeyConstraint(['source_document_id'], ['visit_documents.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_medications_dog_id', 'medications', ['dog_id'])
    op.create_index('ix_medications_visit_id', 'medications', ['visit_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_medications_visit_id', table_name='medications')
    op.drop_index('ix_medications_dog_id', table_name='medications')
    op.drop_table('medications')
