"""add tenant_users (named-user RBAC) and tenants.entra_tenant_id

Revision ID: a1b2c3d4e5f6
Revises: cc877d9053d1
Create Date: 2026-07-30

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "cc877d9053d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Single creation path: create_table below auto-creates this enum type once.
# (No separate .create() — doing both is what caused a DuplicateObject.)
ROLE_ENUM = sa.Enum(
    "viewer", "assessor", "compliance_approver", "tenant_owner", name="tenant_user_role"
)


def upgrade() -> None:
    op.add_column("tenants", sa.Column("entra_tenant_id", sa.String(length=64), nullable=True))
    op.create_index("ix_tenants_entra_tenant_id", "tenants", ["entra_tenant_id"])

    op.create_table(
        "tenant_users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("entra_oid", sa.String(length=64), nullable=True),
        sa.Column("role", ROLE_ENUM, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("last_login_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("tenant_id", "email", name="uq_tenant_users_tenant_email"),
    )
    op.create_index("ix_tenant_users_tenant_id", "tenant_users", ["tenant_id"])


def downgrade() -> None:
    op.drop_index("ix_tenant_users_tenant_id", table_name="tenant_users")
    op.drop_table("tenant_users")
    op.drop_index("ix_tenants_entra_tenant_id", table_name="tenants")
    op.drop_column("tenants", "entra_tenant_id")
    ROLE_ENUM.drop(op.get_bind(), checkfirst=True)
