"""add_remediation_loop_fields

Adds closed-loop remediation columns to patch_proposals (real file content +
opened PR url) and the patch_events audit-trail table.

Revision ID: c9d4e1a7f2b8
Revises: ba21928b6b35
Create Date: 2026-07-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9d4e1a7f2b8'
down_revision: Union[str, None] = 'ba21928b6b35'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('patch_proposals', sa.Column('file_path', sa.String(length=1024), nullable=True))
    op.add_column('patch_proposals', sa.Column('file_content', sa.Text(), nullable=True))
    op.add_column('patch_proposals', sa.Column('commit_message', sa.String(length=512), nullable=True))
    op.add_column('patch_proposals', sa.Column('vcs_pr_url', sa.String(length=1024), nullable=True))

    op.create_table(
        'patch_events',
        sa.Column('proposal_id', sa.UUID(), nullable=True),
        sa.Column('issue_id', sa.UUID(), nullable=False),
        sa.Column(
            'event_type',
            sa.Enum('PROPOSED', 'PR_OPENED', 'FAILED', 'REJECTED', name='patcheventtype'),
            nullable=False,
        ),
        sa.Column('actor_user_id', sa.UUID(), nullable=True),
        sa.Column('detail', sa.Text(), nullable=True),
        sa.Column('vcs_pr_url', sa.String(length=1024), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['proposal_id'], ['patch_proposals.id'], ),
        sa.ForeignKeyConstraint(['issue_id'], ['issues.id'], ),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_patch_events_issue_id'), 'patch_events', ['issue_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_patch_events_issue_id'), table_name='patch_events')
    op.drop_table('patch_events')
    op.drop_column('patch_proposals', 'vcs_pr_url')
    op.drop_column('patch_proposals', 'commit_message')
    op.drop_column('patch_proposals', 'file_content')
    op.drop_column('patch_proposals', 'file_path')
    # Drop the enum type on backends that materialize it (PostgreSQL).
    bind = op.get_bind()
    if bind.dialect.name == 'postgresql':
        sa.Enum(name='patcheventtype').drop(bind, checkfirst=True)
