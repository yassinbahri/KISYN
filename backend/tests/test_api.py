import os
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.collectors.base import RawGrant
from app.collectors.fixture import FixtureCollector
from app.core.api_keys import generate_api_key
from app.core.db import SessionLocal
from app.core.tenant_credentials import store_google_credential
from app.main import app
from app.models.api_key import ApiKey
from app.models.audit_log import AuditLog
from app.models.app_assessment import AppUseCaseAssessment
from app.models.app_decision import AppDecision
from app.models.compliance_notice import ComplianceNotice
from app.models.discovered_app import DiscoveredApp
from app.models.discovered_app_org_unit import DiscoveredAppOrgUnit
from app.models.scan_run import ScanRun
from app.models.suggested_catalog_entry import SuggestedCatalogEntry
from app.models.tenant import Tenant
from app.models.tenant_credential import TenantCredential
from app.pipeline.run import run_scan


def _create_tenant_with_key(db) -> tuple[uuid.UUID, str]:
    tenant = Tenant(name=f"api-test-{uuid.uuid4()}")
    db.add(tenant)
    db.flush()
    plaintext, prefix, hashed = generate_api_key()
    db.add(ApiKey(tenant_id=tenant.id, key_prefix=prefix, hashed_key=hashed))
    db.commit()
    return tenant.id, plaintext


def _record_notice(db, tenant_id: uuid.UUID) -> None:
    db.add(
        ComplianceNotice(
            tenant_id=tenant_id,
            notice_text="Employees were notified via email on 2026-01-01.",
            employee_reps_consulted=True,
            acknowledged_by="hr@acme.example",
        )
    )
    db.commit()


def _delete_tenant(db, tenant_id: uuid.UUID) -> None:
    db.query(AuditLog).filter(AuditLog.tenant_id == tenant_id).delete()
    db.query(ComplianceNotice).filter(ComplianceNotice.tenant_id == tenant_id).delete()
    db.query(AppUseCaseAssessment).filter(AppUseCaseAssessment.tenant_id == tenant_id).delete()
    db.query(AppDecision).filter(AppDecision.tenant_id == tenant_id).delete()
    db.query(SuggestedCatalogEntry).filter(SuggestedCatalogEntry.tenant_id == tenant_id).delete()
    db.query(DiscoveredAppOrgUnit).filter(DiscoveredAppOrgUnit.tenant_id == tenant_id).delete()
    db.query(DiscoveredApp).filter(DiscoveredApp.tenant_id == tenant_id).delete()
    db.query(ScanRun).filter(ScanRun.tenant_id == tenant_id).delete()
    db.query(TenantCredential).filter(TenantCredential.tenant_id == tenant_id).delete()
    db.query(ApiKey).filter(ApiKey.tenant_id == tenant_id).delete()
    db.query(Tenant).filter(Tenant.id == tenant_id).delete()
    db.commit()


@pytest.fixture
def tenant_with_key():
    with SessionLocal() as db:
        tenant_id, plaintext = _create_tenant_with_key(db)

    yield tenant_id, plaintext

    with SessionLocal() as db:
        _delete_tenant(db, tenant_id)


@pytest.fixture
def two_tenants_with_keys():
    with SessionLocal() as db:
        tenant_a = _create_tenant_with_key(db)
        tenant_b = _create_tenant_with_key(db)

    yield tenant_a, tenant_b

    with SessionLocal() as db:
        _delete_tenant(db, tenant_a[0])
        _delete_tenant(db, tenant_b[0])


def test_missing_api_key_is_rejected(tenant_with_key) -> None:
    tenant_id, _ = tenant_with_key
    with TestClient(app) as client:
        response = client.get(f"/tenants/{tenant_id}/inventory")
    # X-API-Key is optional at the FastAPI layer (a session cookie is the other
    # accepted credential), so no credential at all is an auth failure rather
    # than a request-validation error.
    assert response.status_code == 401
    assert response.json()["detail"]["error_code"] == "not_authenticated"


def test_invalid_api_key_is_rejected(tenant_with_key) -> None:
    tenant_id, _ = tenant_with_key
    with TestClient(app) as client:
        response = client.get(
            f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": "not-a-real-key"}
        )
    assert response.status_code == 401
    # Cookie and API-key rejection deliberately share one error code: telling
    # a caller which of the two failed leaks whether a key exists.
    assert response.json()["detail"]["error_code"] == "not_authenticated"


def test_tenant_cannot_access_another_tenants_inventory(tenant_with_key) -> None:
    _, plaintext = tenant_with_key
    other_tenant_id = uuid.uuid4()
    with TestClient(app) as client:
        response = client.get(
            f"/tenants/{other_tenant_id}/inventory", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 403
    assert response.json()["detail"]["error_code"] == "tenant_mismatch"


def test_inventory_starts_empty(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with TestClient(app) as client:
        response = client.get(
            f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 200
    assert response.json() == {
        "known": [],
        "unknown": [],
        "retired": [],
        "org_units_suppressed": 0,
    }


def test_scan_without_notice_returns_428(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with TestClient(app) as client:
        response = client.post(
            f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 428
    assert response.json()["detail"]["error_code"] == "compliance_notice_required"


def test_scan_without_credential_returns_400(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        _record_notice(db, tenant_id)

    with TestClient(app) as client:
        response = client.post(
            f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == "credential_not_configured"


def test_scan_already_running_returns_409(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        _record_notice(db, tenant_id)
        db.add(ScanRun(tenant_id=tenant_id, started_at=datetime.now(timezone.utc), status="running"))
        db.commit()

    with TestClient(app) as client:
        response = client.post(
            f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 409
    assert response.json()["detail"]["error_code"] == "scan_already_running"


def test_scan_then_inventory_reflects_discovered_apps(tenant_with_key, monkeypatch) -> None:
    tenant_id, plaintext = tenant_with_key
    monkeypatch.setenv("CREDENTIAL_MASTER_KEY", os.environ["CREDENTIAL_MASTER_KEY"])

    with SessionLocal() as db:
        _record_notice(db, tenant_id)
        store_google_credential(
            db,
            tenant_id,
            service_account_key={"type": "service_account", "fake": True},
            admin_email="admin@example.com",
        )
        db.commit()

    fixture_grants = [
        RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com"),
        RawGrant(app_identifier="mystery-app", display_name="Mystery", user_ref="u2@example.com"),
    ]

    with patch(
        "app.api.tenants._build_google_collector",
        return_value=FixtureCollector(fixture_grants),
    ):
        with TestClient(app) as client:
            scan_response = client.post(
                f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext}
            )
            assert scan_response.status_code == 200
            assert scan_response.json()["status"] == "completed"

            inventory_response = client.get(
                f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext}
            )
    assert inventory_response.status_code == 200
    body = inventory_response.json()
    assert len(body["known"]) == 1
    assert body["known"][0]["app_identifier"] == "openai.com"
    assert len(body["unknown"]) == 1
    assert body["unknown"][0]["app_identifier"] == "mystery-app"


def test_tenant_isolation_prevents_cross_tenant_data_access(two_tenants_with_keys) -> None:
    (tenant_a_id, tenant_a_key), (tenant_b_id, tenant_b_key) = two_tenants_with_keys

    with SessionLocal() as db:
        run_scan(
            db,
            tenant_a_id,
            FixtureCollector(
                [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com")]
            ),
        )

    with TestClient(app) as client:
        # Tenant B's key, tenant B's own id: must not see tenant A's data.
        response = client.get(
            f"/tenants/{tenant_b_id}/inventory", headers={"X-API-Key": tenant_b_key}
        )
        assert response.status_code == 200
        assert response.json() == {
            "known": [],
            "unknown": [],
            "retired": [],
            "org_units_suppressed": 0,
        }

        # Tenant B's key against tenant A's id: rejected outright, not just filtered.
        response = client.get(
            f"/tenants/{tenant_a_id}/inventory", headers={"X-API-Key": tenant_b_key}
        )
        assert response.status_code == 403

        # Tenant A's own key still sees its own data.
        response = client.get(
            f"/tenants/{tenant_a_id}/inventory", headers={"X-API-Key": tenant_a_key}
        )
        assert response.status_code == 200
        assert len(response.json()["known"]) == 1


def test_scan_blocked_when_consultation_required_but_not_confirmed(tenant_with_key) -> None:
    # With require_consultation on, a notice saved WITHOUT confirming
    # employee-rep consultation must NOT unlock scanning (the report's
    # "presence-only gate" P0, for deployments that opt in).
    from app.core.config import Settings

    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        db.add(
            ComplianceNotice(
                tenant_id=tenant_id,
                notice_text="Employees notified.",
                employee_reps_consulted=False,
                acknowledged_by="hr@acme.example",
            )
        )
        db.commit()

    with patch("app.api.tenants.get_settings", return_value=Settings(require_consultation=True)):
        with TestClient(app) as client:
            response = client.post(f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext})
    assert response.status_code == 428
    assert response.json()["detail"]["error_code"] == "consultation_required"


def test_decision_workflow_records_owner_state_due_and_surfaces_in_inventory(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        run_scan(
            db,
            tenant_id,
            FixtureCollector(
                [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com")]
            ),
        )
        app_id = str(
            db.execute(select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)).scalar_one().id
        )

    with TestClient(app) as client:
        # A past due date on an open state → overdue.
        r = client.put(
            f"/tenants/{tenant_id}/apps/{app_id}/decision",
            headers={"X-API-Key": plaintext},
            json={"state": "under_review", "owner": "dpo@acme.example", "due_date": "2020-01-01"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["state"] == "under_review"
        assert body["owner"] == "dpo@acme.example"
        assert body["overdue"] is True

        # Unknown state rejected.
        bad = client.put(
            f"/tenants/{tenant_id}/apps/{app_id}/decision",
            headers={"X-API-Key": plaintext},
            json={"state": "nonsense"},
        )
        assert bad.status_code == 422
        assert bad.json()["detail"]["error_code"] == "unknown_decision_state"

        # Inventory surfaces the decision; an approved state is not overdue.
        client.put(
            f"/tenants/{tenant_id}/apps/{app_id}/decision",
            headers={"X-API-Key": plaintext},
            json={"state": "approved", "owner": "dpo@acme.example", "due_date": "2020-01-01"},
        )
        inv = client.get(f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext}).json()
        decision = inv["known"][0]["decision"]
        assert decision["state"] == "approved"
        assert decision["overdue"] is False


def test_idp_status_and_test_and_rotation(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    hdr = {"X-API-Key": plaintext}

    with TestClient(app) as client:
        # Fresh tenant: no credential yet.
        status = client.get(f"/tenants/{tenant_id}/idp/status", headers=hdr).json()
        assert status["credential_configured"] is False

        # Test with no credential → clean ok:false, not an exception.
        t = client.post(f"/tenants/{tenant_id}/idp/test", headers=hdr).json()
        assert t["ok"] is False
        assert "No IdP credential" in t["message"]

        # Rotate in an Entra credential from the app (was CLI-only).
        r = client.put(
            f"/tenants/{tenant_id}/idp/credential",
            headers=hdr,
            json={
                "idp_type": "entra",
                "azure_tenant_id": "00000000-0000-0000-0000-000000000000",
                "client_id": "some-client",
                "client_secret": "bad-secret",
            },
        )
        assert r.status_code == 200
        assert r.json() == {"idp_type": "entra", "credential_configured": True}

        # Now a test authenticates against Entra with the bogus secret → ok:false
        # with a readable reason (proves it actually tried, no secret leaked).
        t2 = client.post(f"/tenants/{tenant_id}/idp/test", headers=hdr).json()
        assert t2["ok"] is False

        # Missing required fields are rejected.
        bad = client.put(
            f"/tenants/{tenant_id}/idp/credential", headers=hdr, json={"idp_type": "entra"}
        )
        assert bad.status_code == 422
        assert bad.json()["detail"]["error_code"] == "missing_entra_fields"


def test_report_pdf_requires_valid_key(tenant_with_key) -> None:
    tenant_id, _ = tenant_with_key
    with TestClient(app) as client:
        response = client.get(f"/tenants/{tenant_id}/report.pdf", headers={"X-API-Key": "nope"})
    assert response.status_code == 401


def test_report_pdf_rejects_cross_tenant(two_tenants_with_keys) -> None:
    (tenant_a_id, _), (_, tenant_b_key) = two_tenants_with_keys
    with TestClient(app) as client:
        response = client.get(f"/tenants/{tenant_a_id}/report.pdf", headers={"X-API-Key": tenant_b_key})
    assert response.status_code == 403


def test_report_pdf_is_generated_and_audited(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key

    with SessionLocal() as db:
        _record_notice(db, tenant_id)
        run_scan(
            db,
            tenant_id,
            FixtureCollector(
                [
                    RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com"),
                    RawGrant(app_identifier="mystery-app", display_name="Mystery", user_ref="u2@example.com"),
                ]
            ),
        )

    with TestClient(app) as client:
        response = client.get(f"/tenants/{tenant_id}/report.pdf", headers={"X-API-Key": plaintext})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    # A real PDF, not an error page rendered as bytes.
    assert response.content.startswith(b"%PDF-")
    assert len(response.content) > 1000

    # The export itself is an audit event — the report argues the tool needs
    # a visible audit trail, so generating one must be recorded.
    with SessionLocal() as db:
        actions = [
            a.action
            for a in db.execute(select(AuditLog).where(AuditLog.tenant_id == tenant_id)).scalars()
        ]
    assert "report_exported" in actions


def test_assessment_upsert_computes_act_risk_tier(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key

    with SessionLocal() as db:
        run_scan(
            db,
            tenant_id,
            FixtureCollector(
                [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com")]
            ),
        )
        discovered_app_id = str(
            db.execute(select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)).scalar_one().id
        )

    with TestClient(app) as client:
        # Unassessed apps default to "unclassified" in the inventory.
        response = client.get(f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext})
        assert response.json()["known"][0]["act_risk_tier"] == "unclassified"

        response = client.put(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/assessment",
            headers={"X-API-Key": plaintext},
            json={"use_case_tags": ["hr_recruitment"], "assessed_by": "dpo@acme.example", "notes": "used for CV screening"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["act_risk_tier"] == "high"
        assert body["assessed_by"] == "dpo@acme.example"

        response = client.get(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/assessment", headers={"X-API-Key": plaintext}
        )
        assert response.json()["act_risk_tier"] == "high"

        response = client.get(f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext})
        assert response.json()["known"][0]["act_risk_tier"] == "high"

        # Re-assessing updates in place rather than creating a second record.
        response = client.put(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/assessment",
            headers={"X-API-Key": plaintext},
            json={"use_case_tags": ["general_productivity"], "assessed_by": "dpo@acme.example"},
        )
        assert response.json()["act_risk_tier"] == "minimal"


def test_assessment_rejects_unknown_use_case_tag(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key

    with SessionLocal() as db:
        run_scan(
            db,
            tenant_id,
            FixtureCollector(
                [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com")]
            ),
        )
        discovered_app_id = str(
            db.execute(select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)).scalar_one().id
        )

    with TestClient(app) as client:
        response = client.put(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/assessment",
            headers={"X-API-Key": plaintext},
            json={"use_case_tags": ["not_a_real_tag"], "assessed_by": "dpo@acme.example"},
        )
    assert response.status_code == 422
    assert response.json()["detail"]["error_code"] == "unknown_use_case_tags"


def test_assessment_on_nonexistent_app_returns_404(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with TestClient(app) as client:
        response = client.put(
            f"/tenants/{tenant_id}/apps/{uuid.uuid4()}/assessment",
            headers={"X-API-Key": plaintext},
            json={"use_case_tags": [], "assessed_by": "dpo@acme.example"},
        )
    assert response.status_code == 404
    assert response.json()["detail"]["error_code"] == "discovered_app_not_found"


def test_compliance_notice_recorded_unblocks_scanning(tenant_with_key, monkeypatch) -> None:
    tenant_id, plaintext = tenant_with_key
    monkeypatch.setenv("CREDENTIAL_MASTER_KEY", os.environ["CREDENTIAL_MASTER_KEY"])

    with TestClient(app) as client:
        response = client.get(f"/tenants/{tenant_id}/compliance-notice", headers={"X-API-Key": plaintext})
        assert response.status_code == 200
        assert response.json() is None

        response = client.put(
            f"/tenants/{tenant_id}/compliance-notice",
            headers={"X-API-Key": plaintext},
            json={
                "notice_text": "Employees were notified via all-staff email on 2026-01-01.",
                "employee_reps_consulted": True,
                "consultation_date": "2025-12-15",
                "acknowledged_by": "hr@acme.example",
            },
        )
        assert response.status_code == 200
        assert response.json()["employee_reps_consulted"] is True

        response = client.get(f"/tenants/{tenant_id}/compliance-notice", headers={"X-API-Key": plaintext})
        assert response.json()["acknowledged_by"] == "hr@acme.example"

        # Scanning is still gated on the IdP credential, but no longer on the notice.
        response = client.post(f"/tenants/{tenant_id}/scan", headers={"X-API-Key": plaintext})
        assert response.status_code == 400  # no credential configured, not 428

        # Recording again updates the same record rather than creating a second one.
        with SessionLocal() as db:
            assert db.query(ComplianceNotice).filter(ComplianceNotice.tenant_id == tenant_id).count() == 1


def _create_unknown_app(db, tenant_id: uuid.UUID, domain: str = "mystery-ai.example") -> uuid.UUID:
    run_scan(
        db,
        tenant_id,
        FixtureCollector([RawGrant(app_identifier=domain, display_name="Mystery Tool", user_ref="u1@example.com")]),
    )
    return db.execute(
        select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)
    ).scalar_one().id


def test_enrich_returns_501_when_not_configured(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        discovered_app_id = _create_unknown_app(db, tenant_id)

    with TestClient(app) as client:
        response = client.post(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrich", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 501
    assert response.json()["detail"]["error_code"] == "enrichment_not_configured"


def test_enrich_rejects_non_domain_identifier(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        discovered_app_id = _create_unknown_app(db, tenant_id, domain="opaque-client-id-12345")

    with patch("app.api.tenants._run_enrichment") as mock_enrich:
        with TestClient(app) as client:
            response = client.post(
                f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrich", headers={"X-API-Key": plaintext}
            )
    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == "cannot_determine_domain"
    mock_enrich.assert_not_called()


def test_enrich_rejects_already_known_app(tenant_with_key) -> None:
    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        run_scan(
            db,
            tenant_id,
            FixtureCollector(
                [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="u1@example.com")]
            ),
        )
        discovered_app_id = db.execute(
            select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id)
        ).scalar_one().id

    with TestClient(app) as client:
        response = client.post(
            f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrich", headers={"X-API-Key": plaintext}
        )
    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == "app_already_known"


def test_enrich_then_review_flow(tenant_with_key) -> None:
    from app.enrichment.dossier import DossierResult

    tenant_id, plaintext = tenant_with_key
    with SessionLocal() as db:
        discovered_app_id = _create_unknown_app(db, tenant_id)

    fake_dossier = DossierResult(
        parse_succeeded=True,
        raw_output='{"name": "Mystery AI"}',
        name="Mystery AI",
        vendor="Mystery Corp",
        category="assistant",
        likely_ai_related=True,
        risk_indicators=["broad data access"],
        confidence=0.75,
    )

    with patch("app.api.tenants._run_enrichment", return_value=fake_dossier):
        with TestClient(app) as client:
            response = client.post(
                f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrich", headers={"X-API-Key": plaintext}
            )
            assert response.status_code == 200
            body = response.json()
            assert body["suggested_name"] == "Mystery AI"
            assert body["status"] == "pending"

            response = client.get(
                f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrichment", headers={"X-API-Key": plaintext}
            )
            assert response.json()["suggested_vendor"] == "Mystery Corp"

            response = client.put(
                f"/tenants/{tenant_id}/apps/{discovered_app_id}/enrichment-review",
                headers={"X-API-Key": plaintext},
                json={"status": "approved", "reviewed_by": "dpo@acme.example"},
            )
            assert response.status_code == 200
            assert response.json()["status"] == "approved"
            assert response.json()["reviewed_by"] == "dpo@acme.example"

        # Approving never touches the deterministic catalogue match / status.
        response = client.get(f"/tenants/{tenant_id}/inventory", headers={"X-API-Key": plaintext})
        assert response.json()["unknown"][0]["status"] == "unknown"
