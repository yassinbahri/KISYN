"""add absent_since to discovered_apps

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-07-30 00:00:00.000000

Lets a scan retire apps it no longer finds, so revoked grants stop being
reported as current usage. Existing rows stay NULL (= present), which is the
correct starting state: the next completed scan decides what is really gone.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'discovered_apps',
        sa.Column('absent_since', sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('discovered_apps', 'absent_since')
