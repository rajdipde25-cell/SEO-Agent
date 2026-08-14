"""add keyword position history table

Revision ID: 7a1f9c3e2b6d
Revises: ce520043ed5d
Create Date: 2026-07-11 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7a1f9c3e2b6d'
down_revision: Union[str, None] = 'ce520043ed5d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('keyword_position_history',
    sa.Column('website_id', sa.UUID(), nullable=False),
    sa.Column('keyword', sa.String(length=512), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('search_volume', sa.Integer(), nullable=True),
    sa.Column('snapshot_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['website_id'], ['websites.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        'ix_keyword_position_history_website_keyword_snapshot',
        'keyword_position_history',
        ['website_id', 'keyword', 'snapshot_at'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_keyword_position_history_website_keyword_snapshot', table_name='keyword_position_history')
    op.drop_table('keyword_position_history')
