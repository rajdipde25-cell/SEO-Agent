"""add domain_metrics history index

Revision ID: ce520043ed5d
Revises: 12cee9a9fdf1
Create Date: 2026-07-10 20:19:51.419220

domain_metrics now accumulates one row per refresh (a history table) instead
of being updated in place, so /analytics/{id}/history can chart trends. This
just adds the index that query relies on; no column/table changes needed
since the table never had a uniqueness constraint on website_id.
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'ce520043ed5d'
down_revision: Union[str, None] = '12cee9a9fdf1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        'ix_domain_metrics_website_snapshot',
        'domain_metrics',
        ['website_id', 'snapshot_at'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_domain_metrics_website_snapshot', table_name='domain_metrics')
