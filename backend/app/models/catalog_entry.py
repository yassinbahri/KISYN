import uuid
from datetime import datetime, timezone

from sqlalchemy import ARRAY, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

RiskLevel = Enum("low", "medium", "high", name="risk_level")


class CatalogEntry(Base):
    __tablename__ = "catalog_entries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    vendor: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(100))
    domains: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    oauth_client_ids: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    risk_level: Mapped[str] = mapped_column(RiskLevel)
    data_residency: Mapped[str] = mapped_column(String(100), default="unknown")
    notes: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
