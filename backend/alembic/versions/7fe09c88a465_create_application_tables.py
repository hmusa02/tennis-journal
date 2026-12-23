"""Create application tables

Revision ID: 7fe09c88a465
Revises: 
Create Date: 2026-12-23 11:16:52.077243

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7fe09c88a465'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("email = lower(btrim(email)) AND email <> ''", name=op.f('ck_users_email_normalized')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('courts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('surface', sa.String(length=10), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("btrim(name) = name AND name <> ''", name=op.f('ck_courts_name_trimmed')),
    sa.CheckConstraint("surface IN ('hard', 'clay', 'grass', 'carpet')", name=op.f('ck_courts_surface')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_courts_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_courts')),
    sa.UniqueConstraint('id', 'user_id', name=op.f('uq_courts_id_user_id'))
    )
    op.create_index('uq_courts_user_id_lower_name', 'courts', ['user_id', sa.literal_column('lower(name)')], unique=True)
    op.create_table('opponents',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("btrim(name) = name AND name <> ''", name=op.f('ck_opponents_name_trimmed')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_opponents_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_opponents')),
    sa.UniqueConstraint('id', 'user_id', name=op.f('uq_opponents_id_user_id'))
    )
    op.create_index('uq_opponents_user_id_lower_name', 'opponents', ['user_id', sa.literal_column('lower(name)')], unique=True)
    op.create_table('tags',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=30), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("name = lower(btrim(name)) AND name <> ''", name=op.f('ck_tags_name_normalized')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_tags_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tags')),
    sa.UniqueConstraint('user_id', 'name', name=op.f('uq_tags_user_id_name'))
    )
    op.create_table('matches',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('opponent_id', sa.Integer(), nullable=False),
    sa.Column('court_id', sa.Integer(), nullable=False),
    sa.Column('match_date', sa.Date(), nullable=False),
    sa.Column('score', sa.String(length=50), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(score IS NULL AND status = 'planned') OR (score IS NOT NULL AND status = 'played')", name=op.f('ck_matches_status_follows_score')),
    sa.CheckConstraint("score IS NULL OR score <> ''", name=op.f('ck_matches_score_not_empty')),
    sa.ForeignKeyConstraint(['court_id', 'user_id'], ['courts.id', 'courts.user_id'], name=op.f('fk_matches_court_id_courts'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['opponent_id', 'user_id'], ['opponents.id', 'opponents.user_id'], name=op.f('fk_matches_opponent_id_opponents'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_matches_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_matches'))
    )
    op.create_index(op.f('ix_matches_court_id'), 'matches', ['court_id'], unique=False)
    op.create_index(op.f('ix_matches_opponent_id'), 'matches', ['opponent_id'], unique=False)
    op.create_index('ix_matches_user_id_match_date', 'matches', ['user_id', 'match_date'], unique=False)
    op.create_table('match_tags',
    sa.Column('match_id', sa.Integer(), nullable=False),
    sa.Column('tag_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_match_tags_match_id_matches'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], name=op.f('fk_match_tags_tag_id_tags'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('match_id', 'tag_id', name=op.f('pk_match_tags'))
    )
    op.create_index(op.f('ix_match_tags_tag_id'), 'match_tags', ['tag_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_match_tags_tag_id'), table_name='match_tags')
    op.drop_table('match_tags')
    op.drop_index('ix_matches_user_id_match_date', table_name='matches')
    op.drop_index(op.f('ix_matches_opponent_id'), table_name='matches')
    op.drop_index(op.f('ix_matches_court_id'), table_name='matches')
    op.drop_table('matches')
    op.drop_table('tags')
    op.drop_index('uq_opponents_user_id_lower_name', table_name='opponents')
    op.drop_table('opponents')
    op.drop_index('uq_courts_user_id_lower_name', table_name='courts')
    op.drop_table('courts')
    op.drop_table('users')
