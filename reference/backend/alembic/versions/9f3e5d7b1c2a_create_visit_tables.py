"""create visit, document and audit tables

Revision ID: 9f3e5d7b1c2a
Revises: 7a1c9f3d5b2e
Create Date: 2026-10-21 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f3e5d7b1c2a'
down_revision: Union[str, Sequence[str], None] = '7a1c9f3d5b2e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'visits',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('dog_id', sa.Uuid(), nullable=False),
        sa.Column('veterinarian_name', sa.String(), nullable=True),
        sa.Column('clinic_name', sa.String(), nullable=True),
        sa.Column('clinic_address', sa.String(), nullable=True),
        sa.Column('clinic_phone', sa.String(), nullable=True),
        sa.Column('clinic_email', sa.String(), nullable=True),
        sa.Column('veterinarian_registration_id', sa.String(), nullable=True),
        sa.Column('visit_date', sa.DateTime(), nullable=True),
        sa.Column('reason_for_visit', sa.Text(), nullable=True),
        sa.Column('symptoms_reported', sa.Text(), nullable=True),
        sa.Column('diagnosis', sa.Text(), nullable=True),
        sa.Column('examination_findings', sa.Text(), nullable=True),
        sa.Column('tests_and_results', sa.Text(), nullable=True),
        sa.Column('treatments_prescribed', sa.Text(), nullable=True),
        sa.Column('medication_instructions', sa.Text(), nullable=True),
        sa.Column('follow_up_recommendations', sa.Text(), nullable=True),
        sa.Column('follow_up_appointment_date', sa.Date(), nullable=True),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('verification_status', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dog_id'], ['dogs.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_visits_dog_id', 'visits', ['dog_id'])

    op.create_table(
        'visit_documents',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('visit_id', sa.Uuid(), nullable=False),
        sa.Column('dog_id', sa.Uuid(), nullable=False),
        sa.Column('original_filename', sa.String(), nullable=False),
        sa.Column('stored_filename', sa.String(), nullable=False),
        sa.Column('content_type', sa.String(), nullable=False),
        sa.Column('sha256', sa.String(), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dog_id'], ['dogs.id']),
        sa.ForeignKeyConstraint(['visit_id'], ['visits.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_visit_documents_visit_id', 'visit_documents', ['visit_id'])
    op.create_index('ix_visit_documents_dog_id', 'visit_documents', ['dog_id'])
    op.create_index('ix_visit_documents_sha256', 'visit_documents', ['sha256'])

    op.create_table(
        'visit_audit',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('visit_id', sa.Uuid(), nullable=False),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('snapshot_json', sa.Text(), nullable=False),
        sa.Column('recorded_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['visit_id'], ['visits.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_visit_audit_visit_id', 'visit_audit', ['visit_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_visit_audit_visit_id', table_name='visit_audit')
    op.drop_table('visit_audit')
    op.drop_index('ix_visit_documents_sha256', table_name='visit_documents')
    op.drop_index('ix_visit_documents_dog_id', table_name='visit_documents')
    op.drop_index('ix_visit_documents_visit_id', table_name='visit_documents')
    op.drop_table('visit_documents')
    op.drop_index('ix_visits_dog_id', table_name='visits')
    op.drop_table('visits')
