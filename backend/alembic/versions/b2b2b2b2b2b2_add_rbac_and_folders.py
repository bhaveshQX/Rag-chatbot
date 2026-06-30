"""add rbac and folders

Revision ID: b2b2b2b2b2b2
Revises: a1a1a1a1a1a1
Create Date: 2026-06-29 16:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b2b2b2b2b2b2'
down_revision: Union[str, None] = 'a1a1a1a1a1a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='user'),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)

    # 2. Create folders table
    op.create_table(
        'folders',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('parent_folder_id', sa.UUID(), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('owner_id', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_folder_id'], ['folders.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # 3. Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.Column('username', sa.String(length=255), nullable=False),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('detail', sa.String(length=1000), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # 4. Create ai_settings table
    op.create_table(
        'ai_settings',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False, server_default='groq'),
        sa.Column('api_key', sa.String(length=255), nullable=True),
        sa.Column('model', sa.String(length=100), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # 5. Add columns to documents table
    op.add_column('documents', sa.Column('department', sa.String(length=100), nullable=False, server_default='Global'))
    op.add_column('documents', sa.Column('parent_folder_id', sa.UUID(), nullable=True))
    op.add_column('documents', sa.Column('uploaded_by', sa.UUID(), nullable=True))
    op.create_foreign_key('fk_documents_folders', 'documents', 'folders', ['parent_folder_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_documents_users', 'documents', 'users', ['uploaded_by'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_documents_users', 'documents', type_='foreignkey')
    op.drop_constraint('fk_documents_folders', 'documents', type_='foreignkey')
    op.drop_column('documents', 'uploaded_by')
    op.drop_column('documents', 'parent_folder_id')
    op.drop_column('documents', 'department')
    op.drop_table('ai_settings')
    op.drop_table('audit_logs')
    op.drop_table('folders')
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
