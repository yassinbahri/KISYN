import uuid
from datetime import datetime

from sqlalchemy import ARRAY, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.catalog_entry import RiskLevel


class DiscoveredApp(Base):
    __tablename__ = "discovered_apps"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "app_identifier", name="uq_discovered_app_tenant_identifier"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    catalog_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("catalog_entries.id"), default=None
    )
    app_identifier: Mapped[str] = mapped_column(String(500))
    display_name: Mapped[str] = mapped_column(String(255))
    user_count: Mapped[int] = mapped_column(default=0)
    first_seen: Mapped[datetime]
    last_seen: Mapped[datetime]
    # Set when a completed scan no longer finds this app, cleared when it comes
    # back. The row is kept rather than deleted so an AppDecision made about it
    # survives, but the inventory must not keep reporting a revoked app as
    # current usage - see _retire_absent_apps in app/pipeline/run.py.
    absent_since: Mapped[datetime | None] = mapped_column(default=None)
    risk_level: Mapped[str | None] = mapped_column(RiskLevel, default=None)
    status: Mapped[str] = mapped_column(String(20), default="unknown")
    # Deterministic scope-sensitivity scoring (app/compliance/scope_risk.py) -
    # independent of vendor risk_level above; not an ML/AI signal.
    scope_risk_tier: Mapped[str | None] = mapped_column(String(20), default=None)
    scope_risk_reasons: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    # Advisory-only fuzzy-match suggestion for unknown apps
    # (app/catalog/catalog.py::fuzzy_match_grant) - never promotes status.
    fuzzy_match_catalog_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("catalog_entries.id"), default=None
    )
    fuzzy_match_score: Mapped[float | None] = mapped_column(default=None)
