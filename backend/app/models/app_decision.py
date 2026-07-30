import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Governance lifecycle state for a discovered app — the "what are we doing
# about this?" the report said the inventory lacked. Deliberately a small,
# explicit set. "exception_granted" means knowingly allowed despite risk
# (justification expected in exception_note).
DECISION_STATES = (
    "undecided",
    "under_review",
    "approved",
    "tolerated",
    "blocked",
    "exception_granted",
)

# States that count as an open item still needing action (drives the
# overdue/open-work signals).
OPEN_STATES = {"undecided", "under_review"}


class AppDecision(Base):
    """One current governance decision per discovered app (update in place,
    no history table for v1) — owner, decision state, due date, and an
    optional exception justification, so a finding has an accountable person
    and a closing date instead of just a risk label."""

    __tablename__ = "app_decisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "discovered_app_id", name="uq_decision_tenant_discovered_app"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    discovered_app_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("discovered_apps.id"), index=True)
    state: Mapped[str] = mapped_column(String(30), default="undecided")
    owner: Mapped[str | None] = mapped_column(String(255), default=None)
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    exception_note: Mapped[str | None] = mapped_column(String, default=None)
    decided_by: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )
