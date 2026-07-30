import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, inspect, select

from app.catalog.catalog import upsert_seed_catalog
from app.collectors.base import RawGrant
from app.collectors.fixture import FixtureCollector
from app.core.db import SessionLocal
from app.models.discovered_app import DiscoveredApp
from app.models.discovered_app_org_unit import DiscoveredAppOrgUnit
from app.models.scan_run import ScanRun
from app.models.tenant import Tenant
from app.pipeline.run import ScanAlreadyRunningError, run_scan

FAKE_EMAILS = ["alice@acme-test.example", "bob@acme-test.example", "carol@acme-test.example"]


def _make_tenant(db) -> Tenant:
    tenant = Tenant(name=f"test-{uuid.uuid4()}")
    db.add(tenant)
    db.flush()
    return tenant


def _delete_tenant_data(db, tenant_id) -> None:
    # run_scan commits internally, so tests clean up explicitly instead of rollback.
    db.execute(delete(DiscoveredAppOrgUnit).where(DiscoveredAppOrgUnit.tenant_id == tenant_id))
    db.execute(delete(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant_id))
    db.execute(delete(ScanRun).where(ScanRun.tenant_id == tenant_id))
    db.execute(delete(Tenant).where(Tenant.id == tenant_id))
    db.commit()


def test_no_user_identifier_columns_on_discovered_app() -> None:
    columns = {c.name.lower() for c in inspect(DiscoveredApp).columns}
    forbidden_substrings = ["email", "user_id", "user_ref", "username", "user_email"]
    for column in columns:
        for bad in forbidden_substrings:
            assert bad not in column, f"DiscoveredApp.{column} looks like a user identifier"


def test_scan_aggregates_and_drops_user_identifiers() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        # Two grants for the same app_identifier (different users) exercise
        # user_count aggregation; the third app_identifier matches nothing
        # in the catalogue (no dot => no domain fallback either) => unknown.
        grants = [
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                scopes=["email"],
                user_ref=FAKE_EMAILS[0],
            ),
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                scopes=["email"],
                user_ref=FAKE_EMAILS[1],
            ),
            RawGrant(
                app_identifier="mystery-tool-client-id",
                display_name="Mystery Tool",
                scopes=["email"],
                user_ref=FAKE_EMAILS[2],
            ),
        ]
        collector = FixtureCollector(grants)

        try:
            scan_run = run_scan(db, tenant.id, collector)

            assert scan_run.status == "completed"
            assert scan_run.stats_json["grants_collected"] == 3
            assert scan_run.stats_json["apps_discovered"] == 2
            assert scan_run.stats_json["unknown_apps"] == 1

            apps = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalars().all()
            assert len(apps) == 2

            chatgpt = next(a for a in apps if a.app_identifier == "openai.com")
            assert chatgpt.status == "known"
            assert chatgpt.risk_level == "high"
            assert chatgpt.user_count == 2

            unknown = next(a for a in apps if a.status == "unknown")
            assert unknown.catalog_entry_id is None
            assert unknown.risk_level is None
            assert unknown.user_count == 1

            # No fake email/user identifier should appear anywhere in persisted rows.
            for app in apps:
                for value in (app.app_identifier, app.display_name):
                    for email in FAKE_EMAILS:
                        assert email not in value
            for value in scan_run.stats_json.values():
                assert str(value) not in FAKE_EMAILS
        finally:
            _delete_tenant_data(db, tenant.id)


def test_rescan_upserts_and_updates_last_seen_only() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        try:
            first_run = run_scan(
                db,
                tenant.id,
                FixtureCollector(
                    [RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="a@x.example")]
                ),
            )
            app_after_first = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            first_seen_1 = app_after_first.first_seen
            assert app_after_first.user_count == 1

            second_run = run_scan(
                db,
                tenant.id,
                FixtureCollector(
                    [
                        RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="a@x.example"),
                        RawGrant(app_identifier="openai.com", display_name="ChatGPT", user_ref="b@x.example"),
                    ]
                ),
            )

            rows = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalars().all()
            assert len(rows) == 1, "same app_identifier must upsert, not duplicate"
            app_after_second = rows[0]
            assert app_after_second.user_count == 2
            assert app_after_second.first_seen == first_seen_1
            assert app_after_second.last_seen >= app_after_first.last_seen
            assert second_run.id != first_run.id
        finally:
            _delete_tenant_data(db, tenant.id)


def test_org_unit_breakdown_suppresses_groups_below_k_anonymity_floor() -> None:
    from app.core.config import get_settings

    threshold = get_settings().k_anonymity_threshold  # default 5

    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        # Engineering meets the floor (>= threshold distinct users); Sales
        # does not (2 users) and must never get a persisted OU row.
        grants = [
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                user_ref=f"eng-user-{i}@acme-test.example",
                org_unit="/Engineering",
            )
            for i in range(threshold)
        ] + [
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                user_ref=f"sales-user-{i}@acme-test.example",
                org_unit="/Sales",
            )
            for i in range(2)
        ]

        try:
            scan_run = run_scan(db, tenant.id, FixtureCollector(grants))
            assert scan_run.stats_json["org_units_suppressed"] == 1

            discovered_app = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            ou_rows = db.execute(
                select(DiscoveredAppOrgUnit).where(
                    DiscoveredAppOrgUnit.discovered_app_id == discovered_app.id
                )
            ).scalars().all()
            assert len(ou_rows) == 1
            assert ou_rows[0].org_unit == "/Engineering"
            assert ou_rows[0].user_count == threshold

            # Rescan: Engineering shrinks below the floor -> its row must be
            # deleted, not left behind with a stale (now too-small) count.
            shrunk_grants = [
                RawGrant(
                    app_identifier="openai.com",
                    display_name="ChatGPT",
                    user_ref=f"eng-user-{i}@acme-test.example",
                    org_unit="/Engineering",
                )
                for i in range(2)
            ]
            second_scan = run_scan(db, tenant.id, FixtureCollector(shrunk_grants))
            assert second_scan.stats_json["org_units_suppressed"] == 1

            ou_rows_after = db.execute(
                select(DiscoveredAppOrgUnit).where(
                    DiscoveredAppOrgUnit.discovered_app_id == discovered_app.id
                )
            ).scalars().all()
            assert ou_rows_after == []
        finally:
            _delete_tenant_data(db, tenant.id)


def test_run_scan_rejects_when_another_scan_is_already_running() -> None:
    """DB-level guard (uq_scan_runs_one_running_per_tenant): the real
    race-safe backstop behind the API layer's early check."""
    with SessionLocal() as db:
        tenant = _make_tenant(db)
        db.add(
            ScanRun(tenant_id=tenant.id, started_at=datetime.now(timezone.utc), status="running")
        )
        db.commit()

        try:
            with pytest.raises(ScanAlreadyRunningError):
                run_scan(db, tenant.id, FixtureCollector([]))

            # The session must be usable again after the caught IntegrityError
            # (i.e. run_scan rolled back cleanly rather than leaving it aborted).
            assert db.execute(select(Tenant).where(Tenant.id == tenant.id)).scalar_one() is not None
        finally:
            _delete_tenant_data(db, tenant.id)


def test_scan_computes_scope_risk_tier_on_discovered_app() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        grants = [
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                scopes=["openid", "profile"],
                user_ref="a@acme-test.example",
            ),
            RawGrant(
                app_identifier="openai.com",
                display_name="ChatGPT",
                scopes=["https://www.googleapis.com/auth/gmail.readonly"],
                user_ref="b@acme-test.example",
            ),
        ]

        try:
            run_scan(db, tenant.id, FixtureCollector(grants))
            app = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            assert app.scope_risk_tier == "high"
            assert "can read or send email" in app.scope_risk_reasons
        finally:
            _delete_tenant_data(db, tenant.id)


def test_unknown_app_gets_advisory_fuzzy_match_suggestion() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        grants = [
            RawGrant(
                app_identifier="opaque-client-id-12345",
                display_name="ChatGPT Enterprise Connector",
                user_ref="a@acme-test.example",
            ),
            RawGrant(
                app_identifier="opaque-client-id-99999",
                display_name="Totally Unrelated Widget",
                user_ref="b@acme-test.example",
            ),
        ]

        try:
            run_scan(db, tenant.id, FixtureCollector(grants))
            apps = {
                a.display_name: a
                for a in db.execute(
                    select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
                ).scalars()
            }

            variant = apps["ChatGPT Enterprise Connector"]
            assert variant.status == "unknown"  # fuzzy match never promotes status
            assert variant.fuzzy_match_catalog_entry_id is not None
            assert variant.fuzzy_match_score is not None and variant.fuzzy_match_score >= 80

            unrelated = apps["Totally Unrelated Widget"]
            assert unrelated.fuzzy_match_catalog_entry_id is None
        finally:
            _delete_tenant_data(db, tenant.id)


def _grants(app_identifier: str, display_name: str, count: int) -> list[RawGrant]:
    return [
        RawGrant(
            app_identifier=app_identifier,
            display_name=display_name,
            user_ref=f"u{i}@acme-test.example",
            org_unit="/Engineering",
        )
        for i in range(count)
    ]


def test_scan_retires_apps_that_are_no_longer_granted() -> None:
    """A revoked app must stop being reported as current usage.

    Before this, _upsert_discovered_app only ever inserted or updated, so a tool
    every employee had disconnected stayed in the inventory forever with its
    last-known headcount — the exact number an operator would act on.
    """
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        try:
            run_scan(
                db,
                tenant.id,
                FixtureCollector(
                    _grants("openai.com", "ChatGPT", 3) + _grants("cid-notion", "Notion AI", 2)
                ),
            )
            assert (
                len(
                    db.execute(
                        select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
                    ).scalars().all()
                )
                == 2
            )

            # Everyone revokes Notion AI; ChatGPT stays.
            second = run_scan(db, tenant.id, FixtureCollector(_grants("openai.com", "ChatGPT", 1)))
            assert second.stats_json["apps_retired"] == 1

            rows = {
                a.app_identifier: a
                for a in db.execute(
                    select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
                ).scalars()
            }
            notion = rows["cid-notion"]
            assert notion.absent_since is not None
            assert notion.user_count == 0, "a revoked app must not report a headcount"
            # The per-OU breakdown is a live headcount, so it goes too.
            assert (
                db.execute(
                    select(DiscoveredAppOrgUnit).where(
                        DiscoveredAppOrgUnit.discovered_app_id == notion.id
                    )
                ).scalars().all()
                == []
            )
            # The row itself survives so any decision recorded against it does.
            assert notion.first_seen is not None

            chatgpt = rows["openai.com"]
            assert chatgpt.absent_since is None
            assert chatgpt.user_count == 1
        finally:
            _delete_tenant_data(db, tenant.id)


def test_retired_app_is_reinstated_when_it_reappears() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        try:
            run_scan(db, tenant.id, FixtureCollector(_grants("cid-notion", "Notion AI", 2)))
            run_scan(db, tenant.id, FixtureCollector([]))
            retired = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            assert retired.absent_since is not None

            third = run_scan(db, tenant.id, FixtureCollector(_grants("cid-notion", "Notion AI", 1)))
            back = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            assert back.absent_since is None
            assert back.user_count == 1
            assert third.stats_json["apps_retired"] == 0
        finally:
            _delete_tenant_data(db, tenant.id)


def test_failed_scan_does_not_retire_anything() -> None:
    """A failed scan collected nothing; treating that as 'everything is gone'
    would empty the inventory on the first transient IdP outage."""

    class ExplodingCollector:
        def collect(self):
            raise RuntimeError("upstream 503")
            yield  # pragma: no cover - generator marker

    with SessionLocal() as db:
        upsert_seed_catalog(db)
        tenant = _make_tenant(db)
        db.commit()

        try:
            run_scan(db, tenant.id, FixtureCollector(_grants("openai.com", "ChatGPT", 2)))
            with pytest.raises(RuntimeError):
                run_scan(db, tenant.id, ExplodingCollector())

            app = db.execute(
                select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
            ).scalar_one()
            assert app.absent_since is None
            assert app.user_count == 2
        finally:
            _delete_tenant_data(db, tenant.id)


def test_failed_scan_error_does_not_persist_employee_identifiers() -> None:
    """The collectors iterate per user — GoogleWorkspaceCollector calls
    tokens.list(userKey=<primaryEmail>) — so a mid-collection failure carries
    that email in its message, and stats_json is served verbatim by
    GET /tenants/{id}/scans. PRIVACY.md promises no per-user records in storage.
    """

    class FailingCollector:
        def collect(self):
            raise RuntimeError(
                "HttpError 403 when requesting https://admin.googleapis.com/admin/"
                f"directory/v1/users/{FAKE_EMAILS[0]}/tokens?alt=json: Not Authorized"
            )
            yield  # pragma: no cover - generator marker

    with SessionLocal() as db:
        tenant = _make_tenant(db)
        db.commit()

        try:
            with pytest.raises(RuntimeError):
                run_scan(db, tenant.id, FailingCollector())

            scan_run = db.execute(
                select(ScanRun).where(ScanRun.tenant_id == tenant.id)
            ).scalar_one()
            assert scan_run.status == "failed"
            stored = str(scan_run.stats_json)
            assert FAKE_EMAILS[0] not in stored
            assert "acme-test.example" not in stored
            # The operator still needs to know *why* it failed.
            assert "403" in stored
        finally:
            _delete_tenant_data(db, tenant.id)


def test_redact_scan_error_keeps_diagnostics_and_bounds_length() -> None:
    from app.pipeline.run import redact_scan_error

    assert redact_scan_error("timed out after 30s") == "timed out after 30s"
    assert "[redacted]" in redact_scan_error("failed for jane.doe+work@sub.acme.example")
    assert redact_scan_error("/users/some-opaque-id/tokens") == "/users/[redacted]/tokens"
    assert len(redact_scan_error("x" * 5000)) <= 501
