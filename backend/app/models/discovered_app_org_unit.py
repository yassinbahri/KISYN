import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class DiscoveredAppOrgUnit(Base):
    """Per-department breakdown of a DiscoveredApp. A row only exists if its
    user_count met the tenant's k-anonymity threshold at persistence time
    (app/pipeline/run.py) — there is no row with a suppressed count, ever."""

    __tablename__ = "discovered_app_org_units"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "discovered_app_id", "org_unit", name="uq_discovered_app_org_unit"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    discovered_app_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("discovered_apps.id"), index=True
    )
    org_unit: Mapped[str] = mapped_column(String(500))
    user_count: Mapped[int] = mapped_column(default=0)
    first_seen: Mapped[datetime]
    last_seen: Mapped[datetime]
