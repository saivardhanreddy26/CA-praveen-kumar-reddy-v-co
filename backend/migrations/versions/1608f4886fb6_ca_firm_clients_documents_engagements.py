"""add clients, documents, engagements, tax_computations; add users.role

Revision ID: 1608f4886fb6
Revises: bd972e38661c
Create Date: 2026-07-27 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1608f4886fb6'
down_revision: Union[str, Sequence[str], None] = 'bd972e38661c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()

    # Each Enum below is used as an inline column type exactly once (in the
    # add_column/create_table calls further down), which is what actually
    # emits its CREATE TYPE. Do not also call .create() explicitly here —
    # SQLAlchemy's table-create DDL hooks re-emit CREATE TYPE unconditionally
    # for any inline Enum column, so a separate explicit create causes a
    # duplicate-type error the moment the table is created.
    user_role = sa.Enum('admin', 'staff', 'client', name='user_role')
    document_type = sa.Enum(
        'broker_statement', 'form_16', 'form_26as', 'bank_statement',
        'gst_invoice', 'purchase_invoice', 'sales_invoice', 'ledger_export',
        'payroll_register', 'other', name='document_type',
    )
    document_status = sa.Enum('uploaded', 'processing', 'processed', 'failed', name='document_status')
    engagement_type = sa.Enum(
        'income_tax_return', 'gst_return', 'tds_return', 'bookkeeping',
        'statutory_audit', 'advisory', 'other', name='engagement_type',
    )
    engagement_status = sa.Enum(
        'open', 'in_progress', 'awaiting_client', 'review', 'completed',
        name='engagement_status',
    )
    computation_type = sa.Enum(
        'schedule_fa', 'capital_gains', 'schedule_fsi_tr', 'gst_liability',
        'tds_liability', name='computation_type',
    )

    # user_role backs an ADD COLUMN, not a CREATE TABLE, so unlike the other
    # enums it has no inline-table-create hook to auto-create it — do it
    # explicitly here, just this once.
    user_role.create(bind, checkfirst=True)

    # --- users: add role column (existing rows default to 'staff') ---
    op.add_column(
        'users',
        sa.Column('role', user_role, nullable=False, server_default='staff'),
    )

    # --- clients ---
    op.create_table(
        'clients',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('full_name', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('phone', sa.String(), nullable=True),
        sa.Column('pan', sa.String(), nullable=True),
        sa.Column('address_line1', sa.String(), nullable=True),
        sa.Column('address_line2', sa.String(), nullable=True),
        sa.Column('city', sa.String(), nullable=True),
        sa.Column('state', sa.String(), nullable=True),
        sa.Column('postal_code', sa.String(), nullable=True),
        sa.Column('country', sa.String(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['created_by_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )
    op.create_index(op.f('ix_clients_id'), 'clients', ['id'], unique=False)
    op.create_index(op.f('ix_clients_email'), 'clients', ['email'], unique=True)
    op.create_index(op.f('ix_clients_pan'), 'clients', ['pan'], unique=False)

    # --- documents ---
    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('client_id', sa.Integer(), nullable=False),
        sa.Column('uploaded_by_user_id', sa.Integer(), nullable=False),
        sa.Column('original_filename', sa.String(), nullable=False),
        sa.Column('storage_path', sa.String(), nullable=False),
        sa.Column('doc_type', document_type, nullable=False),
        sa.Column('status', document_status, nullable=False),
        sa.Column('extracted_data', sa.JSON(), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['client_id'], ['clients.id']),
        sa.ForeignKeyConstraint(['uploaded_by_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_documents_id'), 'documents', ['id'], unique=False)
    op.create_index(op.f('ix_documents_client_id'), 'documents', ['client_id'], unique=False)

    # --- engagements ---
    op.create_table(
        'engagements',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('client_id', sa.Integer(), nullable=False),
        sa.Column('assigned_to_user_id', sa.Integer(), nullable=True),
        sa.Column('engagement_type', engagement_type, nullable=False),
        sa.Column('period_label', sa.String(), nullable=True),
        sa.Column('status', engagement_status, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['client_id'], ['clients.id']),
        sa.ForeignKeyConstraint(['assigned_to_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_engagements_id'), 'engagements', ['id'], unique=False)
    op.create_index(op.f('ix_engagements_client_id'), 'engagements', ['client_id'], unique=False)

    # --- tax_computations ---
    op.create_table(
        'tax_computations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('engagement_id', sa.Integer(), nullable=False),
        sa.Column('source_document_id', sa.Integer(), nullable=True),
        sa.Column('computation_type', computation_type, nullable=False),
        sa.Column('input_data', sa.JSON(), nullable=True),
        sa.Column('result_data', sa.JSON(), nullable=True),
        sa.Column('report_file_path', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['engagement_id'], ['engagements.id']),
        sa.ForeignKeyConstraint(['source_document_id'], ['documents.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_tax_computations_id'), 'tax_computations', ['id'], unique=False)
    op.create_index(
        op.f('ix_tax_computations_engagement_id'), 'tax_computations', ['engagement_id'], unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_tax_computations_engagement_id'), table_name='tax_computations')
    op.drop_index(op.f('ix_tax_computations_id'), table_name='tax_computations')
    op.drop_table('tax_computations')

    op.drop_index(op.f('ix_engagements_client_id'), table_name='engagements')
    op.drop_index(op.f('ix_engagements_id'), table_name='engagements')
    op.drop_table('engagements')

    op.drop_index(op.f('ix_documents_client_id'), table_name='documents')
    op.drop_index(op.f('ix_documents_id'), table_name='documents')
    op.drop_table('documents')

    op.drop_index(op.f('ix_clients_pan'), table_name='clients')
    op.drop_index(op.f('ix_clients_email'), table_name='clients')
    op.drop_index(op.f('ix_clients_id'), table_name='clients')
    op.drop_table('clients')

    op.drop_column('users', 'role')

    bind = op.get_bind()
    for name in (
        'computation_type', 'engagement_status', 'engagement_type',
        'document_status', 'document_type', 'user_role',
    ):
        sa.Enum(name=name).drop(bind, checkfirst=True)
