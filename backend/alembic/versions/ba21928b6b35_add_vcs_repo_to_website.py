"""add_vcs_repo_to_website

Revision ID: ba21928b6b35
Revises: 7a1f9c3e2b6d
Create Date: 2026-07-13 01:31:11.406252

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ba21928b6b35'
down_revision: Union[str, None] = '7a1f9c3e2b6d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('websites', sa.Column('vcs_repo', sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column('websites', 'vcs_repo')
