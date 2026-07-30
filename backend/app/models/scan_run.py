import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ScanRun(Base):
    __tablename__ = "scan_runs"
    __table_args__ = (
        # DB-enforced mutual exclusion: at most one 'running' scan per tenant.
        # Prevents two overlapping scans from racing on DiscoveredApp upserts
        # (see app/pipeline/run.py) rather than just discouraging it at the
        # application layer, which can't close the check-then-act race alone.
        Index(
            "uq_scan_runs_one_running_per_tenant",
            "tenant_id",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), index=True)
    started_at: Mapped[datetime]
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    status: Mapped[str] = mapped_column(String(20), default="running")
    stats_json: Mapped[dict] = mapped_column(JSONB, default=dict)
