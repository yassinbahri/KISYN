from fastapi import Depends, Header, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import api_error
from app.core.api_keys import hash_key
from app.core.config import get_settings
from app.core.db import get_db
from app.core.session import SESSION_COOKIE_NAME, SessionPrincipal, verify_session_token
from app.models.api_key import ApiKey
from app.models.tenant import Tenant

# Higher rank satisfies a lower requirement (see require_role). A machine
# API key is treated as full trust (it's an operator/automation credential),
# so it bypasses the role check entirely.
ROLE_RANK = {"viewer": 0, "assessor": 1, "compliance_approver": 2, "tenant_owner": 3}


def _principal_from_cookie(request: Request) -> SessionPrincipal | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    return verify_session_token(get_settings().session_secret, token)


def get_current_tenant(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> Tenant:
    """Accepts either a named-user session cookie (humans, via Entra SSO) or
    an X-API-Key (machine/automation/CLI). The authenticated principal, when
    a human, is stashed on request.state.principal so downstream RBAC and
    audit can attribute the action to a named person instead of the tenant."""
    principal = _principal_from_cookie(request)
    if principal is not None:
        tenant = db.get(Tenant, principal.tenant_id)
        if tenant is not None:
            request.state.principal = principal
            return tenant

    if x_api_key:
        key_row = db.execute(
            select(ApiKey).where(ApiKey.hashed_key == hash_key(x_api_key), ApiKey.revoked_at.is_(None))
        ).scalar_one_or_none()
        if key_row is not None:
            tenant = db.get(Tenant, key_row.tenant_id)
            if tenant is not None:
                request.state.principal = None  # machine credential, no named user
                return tenant

    raise api_error(status.HTTP_401_UNAUTHORIZED, "not_authenticated", "sign in or provide a valid API key")


def audit_actor(request: Request, tenant: Tenant) -> str:
    """Human email when signed in via SSO, else the machine tenant identity —
    so the audit log records WHO acted, not just which tenant."""
    principal = getattr(request.state, "principal", None)
    return principal.email if principal is not None else f"tenant:{tenant.id}"


def require_role(minimum: str):
    """Dependency factory: gate an endpoint on a minimum role. A machine API
    key (no named principal) passes — it's an operator credential. A signed-in
    human must hold `minimum` or higher."""
    threshold = ROLE_RANK[minimum]

    def checker(request: Request, tenant: Tenant = Depends(get_current_tenant)) -> Tenant:
        principal = getattr(request.state, "principal", None)
        if principal is None:
            return tenant  # machine key = full trust
        if ROLE_RANK.get(principal.role, -1) < threshold:
            raise api_error(
                status.HTTP_403_FORBIDDEN,
                "insufficient_role",
                f"this action requires the '{minimum}' role or higher",
            )
        return tenant

    return checker
