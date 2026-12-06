"""super admins

Only super admins manage users and data. Admins that exist already had those
rights, so they become super admins.

Revision ID: c7d2e9a1f4b3
Revises: b3c41f7e9a20
Create Date: 2026-12-06 12:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c7d2e9a1f4b3'
down_revision = 'b3c41f7e9a20'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.add_column(sa.Column('is_superadmin', sa.Boolean(), nullable=False,
                                      server_default=sa.false()))
    op.execute('UPDATE "user" SET is_superadmin = is_admin')


def downgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.drop_column('is_superadmin')
