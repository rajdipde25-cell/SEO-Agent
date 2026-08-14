"""add native seo analytics tables

Revision ID: 12cee9a9fdf1
Revises: 4f3daf1304cc
Create Date: 2026-07-10 13:05:19.559202

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '12cee9a9fdf1'
down_revision: Union[str, None] = '4f3daf1304cc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('backlink_records',
    sa.Column('website_id', sa.UUID(), nullable=False),
    sa.Column('source_url', sa.String(length=2048), nullable=False),
    sa.Column('target_url', sa.String(length=2048), nullable=False),
    sa.Column('anchor_text', sa.Text(), nullable=True),
    sa.Column('domain_rating', sa.Float(), nullable=True),
    sa.Column('is_dofollow', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['website_id'], ['websites.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('domain_metrics',
    sa.Column('website_id', sa.UUID(), nullable=False),
    sa.Column('authority_score', sa.Float(), nullable=True),
    sa.Column('organic_keywords_count', sa.Integer(), nullable=True),
    sa.Column('organic_traffic_est', sa.Float(), nullable=True),
    sa.Column('referring_domains', sa.Integer(), nullable=True),
    sa.Column('total_backlinks', sa.Integer(), nullable=True),
    sa.Column('snapshot_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['website_id'], ['websites.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('keyword_rankings',
    sa.Column('website_id', sa.UUID(), nullable=False),
    sa.Column('keyword', sa.String(length=512), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('search_volume', sa.Integer(), nullable=True),
    sa.Column('cpc', sa.Float(), nullable=True),
    sa.Column('url', sa.String(length=2048), nullable=True),
    sa.Column('serp_features', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['website_id'], ['websites.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('keyword_rankings')
    op.drop_table('domain_metrics')
    op.drop_table('backlink_records')
