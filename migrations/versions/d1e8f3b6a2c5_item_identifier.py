"""item identifier

An optional name for one copy of a product, e.g. "Lab B". Without it the copy
is called by its number, #1, #2, ...

Revision ID: d1e8f3b6a2c5
Revises: c7d2e9a1f4b3
Create Date: 2026-12-06 14:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd1e8f3b6a2c5'
down_revision = 'c7d2e9a1f4b3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('item', schema=None) as batch_op:
        batch_op.add_column(sa.Column('identifier', sa.String(length=50), nullable=True))


def downgrade():
    with op.batch_alter_table('item', schema=None) as batch_op:
        batch_op.drop_column('identifier')
