import uuid
from datetime import datetime, timezone

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    idp_type: Mapped[str] = mapped_column(String(50), default="google")
    # The customer's Entra directory (tenant) id — the `tid` claim in a
    # signed-in user's Entra token maps back to this ShadowAI tenant. Null
    # until SSO is configured for the customer.
    entra_tenant_id: Mapped[str | None] = mapped_column(String(64), default=None, index=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
