import uuid
from datetime import datetime, timezone

from sqlalchemy import ARRAY, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AppUseCaseAssessment(Base):
    """One current use-case assessment per discovered app (update in place,
    no history table for v1). act_risk_tier is server-computed from
    use_case_tags via app/compliance/act_classifier.py, not user-editable."""

    __tablename__ = "app_use_case_assessments"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "discovered_app_id", name="uq_assessment_tenant_discovered_app"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    discovered_app_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("discovered_apps.id"), index=True
    )
    use_case_tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    act_risk_tier: Mapped[str] = mapped_column(String(20), default="unclassified")
    assessed_by: Mapped[str] = mapped_column(String(255))
    notes: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
