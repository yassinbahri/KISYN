"""Short-lived, signed session token carried in an httpOnly cookie — the
browser-side replacement for the shared API key that used to live in
localStorage (the report's P0). Contains only the tenant, the named user,
and their role; signed (HS256) with `session_secret`, so it can't be forged
or edited client-side, and expires so a leaked cookie is time-bounded.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

SESSION_COOKIE_NAME = "sa_session"
_SESSION_TTL = timedelta(hours=8)
_ALGO = "HS256"


@dataclass(frozen=True)
class SessionPrincipal:
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    role: str


def create_session_token(
    secret: str, *, tenant_id: uuid.UUID, user_id: uuid.UUID, email: str, role: str
) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "tid": str(tenant_id),
            "uid": str(user_id),
            "email": email,
            "role": role,
            "iat": now,
            "exp": now + _SESSION_TTL,
        },
        secret,
        algorithm=_ALGO,
    )


def verify_session_token(secret: str, token: str) -> SessionPrincipal | None:
    try:
        claims = jwt.decode(token, secret, algorithms=[_ALGO])
        return SessionPrincipal(
            tenant_id=uuid.UUID(claims["tid"]),
            user_id=uuid.UUID(claims["uid"]),
            email=claims["email"],
            role=claims["role"],
        )
    except Exception:
        return None
