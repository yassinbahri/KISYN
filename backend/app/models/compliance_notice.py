import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ComplianceNotice(Base):
    """Attests that the tenant informed (and, for control measures, consulted)
    employee representatives before scanning began — Arbeidsmiljøloven
    §9-1/9-2. One record per tenant; trigger_scan refuses to run without one
    (app/api/tenants.py)."""

    __tablename__ = "compliance_notices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), unique=True, index=True)
    notice_text: Mapped[str] = mapped_column(String)
    employee_reps_consulted: Mapped[bool] = mapped_column(Boolean, default=False)
    consultation_date: Mapped[date | None] = mapped_column(default=None)
    acknowledged_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
