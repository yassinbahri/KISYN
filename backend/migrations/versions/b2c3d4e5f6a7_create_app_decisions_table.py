"""create app_decisions table (finding workflow)

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-30

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "app_decisions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("discovered_app_id", sa.Uuid(), sa.ForeignKey("discovered_apps.id"), nullable=False),
        sa.Column("state", sa.String(length=30), nullable=False, server_default="undecided"),
        sa.Column("owner", sa.String(length=255), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("exception_note", sa.String(), nullable=True),
        sa.Column("decided_by", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "discovered_app_id", name="uq_decision_tenant_discovered_app"),
    )
    op.create_index("ix_app_decisions_tenant_id", "app_decisions", ["tenant_id"])
    op.create_index("ix_app_decisions_discovered_app_id", "app_decisions", ["discovered_app_id"])


def downgrade() -> None:
    op.drop_index("ix_app_decisions_discovered_app_id", table_name="app_decisions")
    op.drop_index("ix_app_decisions_tenant_id", table_name="app_decisions")
    op.drop_table("app_decisions")
