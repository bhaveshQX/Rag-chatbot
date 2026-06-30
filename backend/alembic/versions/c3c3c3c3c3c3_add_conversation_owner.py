"""add conversation owner

Revision ID: c3c3c3c3c3c3
Revises: b2b2b2b2b2b2
Create Date: 2026-06-30 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c3c3c3c3c3c3'
down_revision: Union[str, None] = 'b2b2b2b2b2b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('conversations', sa.Column('owner_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        'fk_conversations_owner',
        'conversations',
        'users',
        ['owner_id'],
        ['id'],
        ondelete='CASCADE'
    )
    op.create_index(
        op.f('ix_conversations_owner_id'),
        'conversations',
        ['owner_id'],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_conversations_owner_id'), table_name='conversations')
    op.drop_constraint('fk_conversations_owner', 'conversations', type_='foreignkey')
    op.drop_column('conversations', 'owner_id')
