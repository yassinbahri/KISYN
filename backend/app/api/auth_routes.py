"""Named-user sign-in via Entra (Azure AD) OIDC. The browser completes the
Entra login (MSAL) and posts the resulting ID token here; the server
validates it, enforces the per-tenant allowlist, and issues an httpOnly
session cookie. No bearer secret is ever stored in the browser.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.errors import api_error
from app.core.audit import record_audit
from app.core.config import get_settings
from app.core.db import get_db
from app.core.oidc import OidcError, verify_entra_id_token
from app.core.session import SESSION_COOKIE_NAME, create_session_token, verify_session_token
from app.models.tenant import Tenant
from app.models.tenant_user import TenantUser

router = APIRouter(prefix="/auth", tags=["auth"])


class SessionIn(BaseModel):
    id_token: str


class SessionOut(BaseModel):
    email: str
    role: str
    tenant_id: str


def _set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=8 * 3600,
        path="/",
    )


@router.post("/session", response_model=SessionOut)
def create_session(
    body: SessionIn,
    response: Response,
    db: Session = Depends(get_db),
) -> SessionOut:
    settings = get_settings()
    if not settings.entra_audience:
        raise api_error(status.HTTP_501_NOT_IMPLEMENTED, "sso_not_configured", "Entra SSO is not configured")

    try:
        # Module-level ref so tests can patch it with a mock validator that
        # doesn't call Azure (see tests/test_auth_oidc.py).
        claims = verify_entra_id_token(body.id_token, audience=settings.entra_audience)
    except OidcError as exc:
        raise api_error(status.HTTP_401_UNAUTHORIZED, "invalid_id_token", str(exc)) from exc

    # Map the Entra directory to a ShadowAI tenant.
    tenant = db.execute(
        select(Tenant).where(Tenant.entra_tenant_id == claims.tid)
    ).scalar_one_or_none()
    if tenant is None:
        raise api_error(status.HTTP_403_FORBIDDEN, "unknown_directory", "this Entra directory is not onboarded")

    # Allowlist: no row for this email = no access, even with a valid token.
    user = db.execute(
        select(TenantUser).where(
            TenantUser.tenant_id == tenant.id, func.lower(TenantUser.email) == claims.email
        )
    ).scalar_one_or_none()
    if user is None:
        raise api_error(
            status.HTTP_403_FORBIDDEN,
            "not_authorised",
            "your account is not assigned a role on this tenant",
        )

    user.entra_oid = claims.oid
    user.last_login_at = datetime.now(timezone.utc)
    record_audit(db, tenant_id=tenant.id, actor=claims.email, action="user_signed_in", target="auth")
    db.commit()

    token = create_session_token(
        settings.session_secret, tenant_id=tenant.id, user_id=user.id, email=user.email, role=user.role
    )
    _set_session_cookie(response, token)
    return SessionOut(email=user.email, role=user.role, tenant_id=str(tenant.id))


@router.get("/me", response_model=SessionOut)
def whoami(request: Request) -> SessionOut:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    principal = verify_session_token(get_settings().session_secret, token) if token else None
    if principal is None:
        raise api_error(status.HTTP_401_UNAUTHORIZED, "not_authenticated", "no active session")
    return SessionOut(email=principal.email, role=principal.role, tenant_id=str(principal.tenant_id))


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return {"status": "signed_out"}
