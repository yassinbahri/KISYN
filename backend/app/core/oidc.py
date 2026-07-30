"""Verifies an Entra (Azure AD) OIDC ID token: signature (RS256, against the
issuer's published JWKS), audience, issuer, and expiry. Multi-tenant — the
token's `tid` claim selects which Entra directory's keys/issuer to validate
against, which is then mapped to a ShadowAI tenant by the caller.

The signing-key resolver and issuer builder are injectable so the logic can
be tested against a mock issuer (a locally-generated RSA key) without any
network call or a real Azure app registration — see tests/test_auth_oidc.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import jwt
from jwt import PyJWKClient


class OidcError(Exception):
    pass


@dataclass(frozen=True)
class EntraClaims:
    tid: str  # Entra directory (tenant) id
    oid: str  # stable per-user object id
    email: str  # lowercased preferred_username / email
    name: str | None


def _entra_issuer(tid: str) -> str:
    return f"https://login.microsoftonline.com/{tid}/v2.0"


def _entra_signing_key(token: str) -> object:
    tid = jwt.decode(token, options={"verify_signature": False}).get("tid")
    if not tid:
        raise OidcError("token has no tid claim")
    jwks_url = f"https://login.microsoftonline.com/{tid}/discovery/v2.0/keys"
    return PyJWKClient(jwks_url).get_signing_key_from_jwt(token).key


def verify_entra_id_token(
    token: str,
    *,
    audience: str,
    signing_key_resolver: Callable[[str], object] = _entra_signing_key,
    issuer_builder: Callable[[str], str] = _entra_issuer,
) -> EntraClaims:
    try:
        unverified = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError as exc:
        raise OidcError(f"malformed token: {exc}") from exc

    tid = unverified.get("tid")
    if not tid:
        raise OidcError("token has no tid claim")

    try:
        key = signing_key_resolver(token)
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer_builder(tid),
        )
    except jwt.PyJWTError as exc:
        raise OidcError(f"token validation failed: {exc}") from exc

    email = (claims.get("preferred_username") or claims.get("email") or "").lower()
    oid = claims.get("oid")
    if not oid or not email:
        raise OidcError("token missing oid or email")
    return EntraClaims(tid=tid, oid=oid, email=email, name=claims.get("name"))
