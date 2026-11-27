"""admin configuration and editable profiles

Revision ID: 8d4f2b6a1c90
Revises: b6173084c7ef
Create Date: 2026-11-28 00:10:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = '8d4f2b6a1c90'
down_revision = 'b6173084c7ef'
branch_labels = None
depends_on = None


USER_PROFILE_COLUMNS = (
    ('first_name', sa.String(length=80), True),
    ('last_name', sa.String(length=80), True),
    ('phone', sa.String(length=40), True),
    ('job_title', sa.String(length=120), True),
    ('organization', sa.String(length=160), True),
    ('avatar_url', sa.Text(), True),
)


def upgrade() -> None:
    with op.batch_alter_table('users') as batch_op:
        for name, column_type, nullable in USER_PROFILE_COLUMNS:
            batch_op.add_column(sa.Column(name, column_type, nullable=nullable))
        batch_op.add_column(sa.Column('timezone', sa.String(length=64), nullable=False, server_default='UTC'))
        batch_op.add_column(sa.Column('preferred_language', sa.String(length=32), nullable=False, server_default='en'))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()))

    op.create_table(
        'configuration_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('section', sa.String(length=64), nullable=False),
        sa.Column('key', sa.String(length=128), nullable=False),
        sa.Column('label', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('value_type', sa.String(length=32), nullable=False),
        sa.Column('value_json', sa.JSON(), nullable=False),
        sa.Column('default_json', sa.JSON(), nullable=False),
        sa.Column('options_json', sa.JSON(), nullable=False),
        sa.Column('meta_json', sa.JSON(), nullable=False),
        sa.Column('sensitive', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('requires_confirmation', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('resettable', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('updated_by_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['updated_by_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('section', 'key', name='uq_configuration_section_key'),
    )
    op.create_index('ix_configuration_entries_id', 'configuration_entries', ['id'], unique=False)
    op.create_index('ix_configuration_entries_section', 'configuration_entries', ['section'], unique=False)
    op.create_index('ix_configuration_entries_key', 'configuration_entries', ['key'], unique=False)

    op.create_table(
        'configuration_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('entry_id', sa.Integer(), nullable=False),
        sa.Column('section', sa.String(length=64), nullable=False),
        sa.Column('key', sa.String(length=128), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('old_value_json', sa.JSON(), nullable=False),
        sa.Column('new_value_json', sa.JSON(), nullable=False),
        sa.Column('changed_by_id', sa.Integer(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['changed_by_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['entry_id'], ['configuration_entries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_configuration_history_id', 'configuration_history', ['id'], unique=False)
    op.create_index('ix_configuration_history_entry_id', 'configuration_history', ['entry_id'], unique=False)
    op.create_index('ix_configuration_history_section', 'configuration_history', ['section'], unique=False)
    op.create_index('ix_configuration_history_key', 'configuration_history', ['key'], unique=False)

    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('event', sa.String(length=80), nullable=False),
        sa.Column('channel', sa.String(length=32), nullable=False, server_default='in_app'),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_notifications_id', 'notifications', ['id'], unique=False)
    op.create_index('ix_notifications_user_id', 'notifications', ['user_id'], unique=False)
    op.create_index('ix_notifications_event', 'notifications', ['event'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_notifications_event', table_name='notifications')
    op.drop_index('ix_notifications_user_id', table_name='notifications')
    op.drop_index('ix_notifications_id', table_name='notifications')
    op.drop_table('notifications')
    op.drop_index('ix_configuration_history_key', table_name='configuration_history')
    op.drop_index('ix_configuration_history_section', table_name='configuration_history')
    op.drop_index('ix_configuration_history_entry_id', table_name='configuration_history')
    op.drop_index('ix_configuration_history_id', table_name='configuration_history')
    op.drop_table('configuration_history')
    op.drop_index('ix_configuration_entries_key', table_name='configuration_entries')
    op.drop_index('ix_configuration_entries_section', table_name='configuration_entries')
    op.drop_index('ix_configuration_entries_id', table_name='configuration_entries')
    op.drop_table('configuration_entries')
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('updated_at')
        batch_op.drop_column('preferred_language')
        batch_op.drop_column('timezone')
        for name, _, _ in reversed(USER_PROFILE_COLUMNS):
            batch_op.drop_column(name)
