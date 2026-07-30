"""Tests for named-user Entra SSO + RBAC, against a mock OIDC issuer — no
Azure app registration or network needed. Proves the security-critical parts:
token signature/audience/issuer/expiry validation, the per-tenant allowlist,
session issuance, and role enforcement with human-attributable audit.
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.api_keys import generate_api_key
from app.core.config import Settings
from app.core.db import SessionLocal
from app.core.oidc import EntraClaims, OidcError, verify_entra_id_token
from app.core.session import SESSION_COOKIE_NAME, create_session_token
from app.main import app
from app.models.api_key import ApiKey
from app.models.app_assessment import AppUseCaseAssessment
from app.models.audit_log import AuditLog
from app.models.discovered_app import DiscoveredApp
from app.models.tenant import Tenant
from app.models.tenant_user import TenantUser

TID = "11111111-1111-1111-1111-111111111111"
AUDIENCE = "api-client-id"

_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _mint(claims: dict) -> str:
    base = {
        "iss": f"https://login.microsoftonline.com/{TID}/v2.0",
        "aud": AUDIENCE,
        "tid": TID,
        "oid": "user-oid-123",
        "preferred_username": "dpo@vexos.no",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        "iat": datetime.now(timezone.utc),
    }
    base.update(claims)
    return jwt.encode(base, _KEY, algorithm="RS256")


def _resolver(_token: str):
    return _KEY.public_key()


# --- OIDC token validation (real crypto, injected key resolver) ---


def test_valid_token_yields_claims() -> None:
    claims = verify_entra_id_token(_mint({}), audience=AUDIENCE, signing_key_resolver=_resolver)
    assert claims.tid == TID
    assert claims.email == "dpo@vexos.no"
    assert claims.oid == "user-oid-123"


def test_wrong_audience_is_rejected() -> None:
    with pytest.raises(OidcError):
        verify_entra_id_token(_mint({"aud": "someone-else"}), audience=AUDIENCE, signing_key_resolver=_resolver)


def test_expired_token_is_rejected() -> None:
    stale = _mint({"exp": datetime.now(timezone.utc) - timedelta(minutes=1)})
    with pytest.raises(OidcError):
        verify_entra_id_token(stale, audience=AUDIENCE, signing_key_resolver=_resolver)


# --- /auth/session allowlist + session issuance ---


@pytest.fixture
def sso_tenant():
    with SessionLocal() as db:
        tenant = Tenant(name=f"sso-{uuid.uuid4()}", idp_type="entra", entra_tenant_id=TID)
        db.add(tenant)
        db.flush()
        user = TenantUser(tenant_id=tenant.id, email="dpo@vexos.no", role="assessor")
        db.add(user)
        plaintext, prefix, hashed = generate_api_key()
        db.add(ApiKey(tenant_id=tenant.id, key_prefix=prefix, hashed_key=hashed))
        db.commit()
        ids = (tenant.id, user.id, plaintext)
    yield ids
    with SessionLocal() as db:
        db.query(AuditLog).filter(AuditLog.tenant_id == ids[0]).delete()
        db.query(AppUseCaseAssessment).filter(AppUseCaseAssessment.tenant_id == ids[0]).delete()
        db.query(DiscoveredApp).filter(DiscoveredApp.tenant_id == ids[0]).delete()
        db.query(TenantUser).filter(TenantUser.tenant_id == ids[0]).delete()
        db.query(ApiKey).filter(ApiKey.tenant_id == ids[0]).delete()
        db.query(Tenant).filter(Tenant.id == ids[0]).delete()
        db.commit()


def _settings() -> Settings:
    return Settings(entra_audience=AUDIENCE)


def test_session_created_for_allowlisted_user(sso_tenant) -> None:
    tenant_id, _, _ = sso_tenant
    fake_claims = EntraClaims(tid=TID, oid="user-oid-123", email="dpo@vexos.no", name="DPO")
    with patch("app.api.auth_routes.get_settings", _settings), patch(
        "app.api.auth_routes.verify_entra_id_token", return_value=fake_claims
    ):
        with TestClient(app) as client:
            r = client.post("/auth/session", json={"id_token": "x"})
    assert r.status_code == 200
    assert r.json()["role"] == "assessor"
    assert SESSION_COOKIE_NAME in r.cookies

    with SessionLocal() as db:
        actions = [a.action for a in db.execute(select(AuditLog).where(AuditLog.tenant_id == tenant_id)).scalars()]
    assert "user_signed_in" in actions


def test_unlisted_user_is_denied(sso_tenant) -> None:
    fake_claims = EntraClaims(tid=TID, oid="x", email="random.employee@vexos.no", name=None)
    with patch("app.api.auth_routes.get_settings", _settings), patch(
        "app.api.auth_routes.verify_entra_id_token", return_value=fake_claims
    ):
        with TestClient(app) as client:
            r = client.post("/auth/session", json={"id_token": "x"})
    assert r.status_code == 403
    assert r.json()["detail"]["error_code"] == "not_authorised"


def test_unknown_directory_is_denied(sso_tenant) -> None:
    fake_claims = EntraClaims(tid="99999999-9999-9999-9999-999999999999", oid="x", email="dpo@vexos.no", name=None)
    with patch("app.api.auth_routes.get_settings", _settings), patch(
        "app.api.auth_routes.verify_entra_id_token", return_value=fake_claims
    ):
        with TestClient(app) as client:
            r = client.post("/auth/session", json={"id_token": "x"})
    assert r.status_code == 403
    assert r.json()["detail"]["error_code"] == "unknown_directory"


# --- RBAC enforcement with a named session (no OIDC round-trip) ---


def _session_cookie(tenant_id: uuid.UUID, user_id: uuid.UUID, email: str, role: str) -> str:
    return create_session_token(
        Settings().session_secret, tenant_id=tenant_id, user_id=user_id, email=email, role=role
    )


def test_viewer_cannot_assess_but_assessor_can(sso_tenant) -> None:
    tenant_id, user_id, _ = sso_tenant
    with SessionLocal() as db:
        db.add(DiscoveredApp(tenant_id=tenant_id, app_identifier="openai.com", display_name="ChatGPT",
                             user_count=3, status="known", first_seen=datetime.now(timezone.utc),
                             last_seen=datetime.now(timezone.utc)))
        db.commit()
        app_id = str(db.execute(select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)).scalar_one().id)

    body = {"use_case_tags": ["general_productivity"], "assessed_by": "dpo@vexos.no"}
    with TestClient(app) as client:
        viewer = _session_cookie(tenant_id, user_id, "viewer@vexos.no", "viewer")
        client.cookies.set(SESSION_COOKIE_NAME, viewer)
        r = client.put(f"/tenants/{tenant_id}/apps/{app_id}/assessment", json=body)
        assert r.status_code == 403
        assert r.json()["detail"]["error_code"] == "insufficient_role"

        client.cookies.clear()
        assessor = _session_cookie(tenant_id, user_id, "dpo@vexos.no", "assessor")
        client.cookies.set(SESSION_COOKIE_NAME, assessor)
        r = client.put(f"/tenants/{tenant_id}/apps/{app_id}/assessment", json=body)
        assert r.status_code == 200

    # Audit attributes the action to the named human, not "tenant:<id>".
    with SessionLocal() as db:
        actors = [a.actor for a in db.execute(select(AuditLog).where(AuditLog.tenant_id == tenant_id)).scalars()]
    assert "dpo@vexos.no" in actors
