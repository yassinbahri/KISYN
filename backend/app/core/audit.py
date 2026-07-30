import uuid

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit(
    db: Session, *, tenant_id: uuid.UUID | None, actor: str, action: str, target: str
) -> None:
    db.add(AuditLog(tenant_id=tenant_id, actor=actor, action=action, target=target))
