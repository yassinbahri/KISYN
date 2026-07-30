import uuid
from datetime import datetime, timezone

from sqlalchemy import ARRAY, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class SuggestedCatalogEntry(Base):
    """A local-LLM-drafted catalogue suggestion for one tenant's unknown app,
    pending human review. Approving this is a documented decision on the
    tenant's own record - it never writes to the shared CatalogEntry table
    or changes DiscoveredApp.status; those stay a deterministic,
    catalogue-matched signal, kept structurally separate from "AI guessed
    this" (app/enrichment/dossier.py)."""

    __tablename__ = "suggested_catalog_entries"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "discovered_app_id", name="uq_suggested_entry_tenant_discovered_app"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    discovered_app_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("discovered_apps.id"), index=True
    )
    domain: Mapped[str] = mapped_column(String(500))
    suggested_name: Mapped[str | None] = mapped_column(String(255), default=None)
    suggested_vendor: Mapped[str | None] = mapped_column(String(255), default=None)
    suggested_category: Mapped[str | None] = mapped_column(String(255), default=None)
    ai_related: Mapped[bool | None] = mapped_column(default=None)
    risk_indicators: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    confidence: Mapped[float] = mapped_column(default=0.0)
    raw_model_output: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|approved|rejected
    reviewed_by: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
