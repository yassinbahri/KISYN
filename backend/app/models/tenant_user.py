import uuid
from datetime import datetime, timezone

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Ordered least- to most-privileged. RBAC checks compare rank (see
# app/core/auth.py::ROLE_RANK), so a higher role satisfies a lower
# requirement. Deliberately small — a compliance console for a handful of
# named staff, not a general-purpose IAM.
Role = Enum(
    "viewer",  # read the inventory/reports
    "assessor",  # + record use-case assessments
    "compliance_approver",  # + record the employee notice/consultation
    "tenant_owner",  # + manage users/roles for the tenant
    name="tenant_user_role",
)


class TenantUser(Base):
    """A named human authorised to sign in to one tenant's console, keyed by
    their work email (from Entra). Access is an explicit allowlist: no row =
    no access, even for a valid Entra token in the right tenant. entra_oid is
    filled on first successful sign-in for a stable, rename-proof identifier."""

    __tablename__ = "tenant_users"
    __table_args__ = (UniqueConstraint("tenant_id", "email"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    email: Mapped[str] = mapped_column(String(320))  # stored lowercased
    entra_oid: Mapped[str | None] = mapped_column(String(64), default=None)
    role: Mapped[str] = mapped_column(Role)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    last_login_at: Mapped[datetime | None] = mapped_column(default=None)
