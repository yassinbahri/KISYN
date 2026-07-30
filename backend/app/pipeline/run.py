import re
import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog.catalog import fuzzy_match_grant
from app.collectors.base import Collector
from app.compliance.scope_risk import score_scopes
from app.core.config import get_settings
from app.models.catalog_entry import CatalogEntry
from app.models.discovered_app import DiscoveredApp
from app.models.discovered_app_org_unit import DiscoveredAppOrgUnit
from app.models.scan_run import ScanRun
from app.pipeline.aggregate import AggregatedAppOrgUnit, aggregate, aggregate_by_org_unit
from app.pipeline.classify import classify
from app.pipeline.match import match
from app.pipeline.normalize import normalize


class ScanAlreadyRunningError(Exception):
    """A scan is already in progress for this tenant (uq_scan_runs_one_running_per_tenant)."""


# Anything shaped like an employee identifier. Collectors iterate per user —
# GoogleWorkspaceCollector calls tokens.list(userKey=<primaryEmail>) — so a
# failure mid-collection carries that email in its message, and the resulting
# str(exc) used to be persisted verbatim into scan_runs.stats_json and served
# back by GET /tenants/{id}/scans. That silently breaks the product's central
# promise (PRIVACY.md "No per-user records in storage"): the aggregate() step
# is careful never to let a user_ref through, and the error path undid it.
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Google/Entra put the userKey directly in the request path.
_USER_PATH_RE = re.compile(r"(/users/)[^/\s?]+", re.I)
_ERROR_MAX_CHARS = 500


def redact_scan_error(message: str) -> str:
    """Strip employee identifiers from a collector error before it is stored.

    Deliberately redacts rather than dropping the message entirely: the
    operator still needs to know *why* a scan failed (403 vs. timeout vs.
    quota), and that diagnostic value survives redaction fine. Truncated too,
    so a huge upstream HTML error body can't bloat every scan row.
    """
    redacted = _USER_PATH_RE.sub(r"\1[redacted]", message)
    redacted = _EMAIL_RE.sub("[redacted]", redacted)
    if len(redacted) > _ERROR_MAX_CHARS:
        redacted = redacted[:_ERROR_MAX_CHARS].rstrip() + "…"
    return redacted


def run_scan(db: Session, tenant_id: uuid.UUID, collector: Collector) -> ScanRun:
    scan_run = ScanRun(
        tenant_id=tenant_id, started_at=datetime.now(timezone.utc), status="running"
    )
    db.add(scan_run)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ScanAlreadyRunningError(
            f"a scan is already running for tenant {tenant_id}"
        ) from exc

    try:
        raw_grants = list(collector.collect())
        catalog = list(db.execute(select(CatalogEntry)).scalars())

        normalized = (normalize(g) for g in raw_grants)
        matched = (match(g, catalog) for g in normalized)
        classified = [classify(m) for m in matched]
        aggregated = aggregate(classified)
        org_unit_aggregates = aggregate_by_org_unit(classified)

        now = datetime.now(timezone.utc)
        discovered_apps_by_identifier = {
            app.app_identifier: _upsert_discovered_app(db, tenant_id, app, now, catalog)
            for app in aggregated
        }
        db.flush()  # assign ids to newly-inserted DiscoveredApp rows

        org_units_suppressed = _upsert_org_unit_counts(
            db, tenant_id, discovered_apps_by_identifier, org_unit_aggregates, now
        )
        apps_retired = _retire_absent_apps(
            db, tenant_id, set(discovered_apps_by_identifier), now
        )

        scan_run.finished_at = now
        scan_run.status = "completed"
        scan_run.stats_json = {
            "grants_collected": len(raw_grants),
            "apps_discovered": len(aggregated),
            "unknown_apps": sum(1 for a in aggregated if a.status == "unknown"),
            "org_units_suppressed": org_units_suppressed,
            "apps_retired": apps_retired,
        }
    except Exception as exc:
        scan_run.finished_at = datetime.now(timezone.utc)
        scan_run.status = "failed"
        scan_run.stats_json = {"error": redact_scan_error(str(exc))}
        db.commit()
        raise

    db.commit()
    return scan_run


def _upsert_discovered_app(
    db: Session, tenant_id: uuid.UUID, app, seen_at: datetime, catalog: list[CatalogEntry]
) -> DiscoveredApp:
    scope_risk = score_scopes(app.scopes)

    # Advisory only, unknown apps only - never influences status/risk_level.
    fuzzy_match = fuzzy_match_grant(catalog, app.display_name) if app.status == "unknown" else None
    fuzzy_match_catalog_entry_id = fuzzy_match.catalog_entry.id if fuzzy_match else None
    fuzzy_match_score = fuzzy_match.score if fuzzy_match else None

    existing = db.execute(
        select(DiscoveredApp).where(
            DiscoveredApp.tenant_id == tenant_id,
            DiscoveredApp.app_identifier == app.app_identifier,
        )
    ).scalar_one_or_none()

    if existing is None:
        row = DiscoveredApp(
            tenant_id=tenant_id,
            catalog_entry_id=app.catalog_entry_id,
            app_identifier=app.app_identifier,
            display_name=app.display_name,
            user_count=app.user_count,
            first_seen=seen_at,
            last_seen=seen_at,
            risk_level=app.risk_level,
            status=app.status,
            scope_risk_tier=scope_risk.tier,
            scope_risk_reasons=scope_risk.reasons,
            fuzzy_match_catalog_entry_id=fuzzy_match_catalog_entry_id,
            fuzzy_match_score=fuzzy_match_score,
        )
        db.add(row)
        return row

    existing.catalog_entry_id = app.catalog_entry_id
    existing.display_name = app.display_name
    existing.user_count = app.user_count
    existing.last_seen = seen_at
    existing.risk_level = app.risk_level
    existing.status = app.status
    existing.scope_risk_tier = scope_risk.tier
    existing.scope_risk_reasons = scope_risk.reasons
    existing.fuzzy_match_catalog_entry_id = fuzzy_match_catalog_entry_id
    existing.fuzzy_match_score = fuzzy_match_score
    existing.absent_since = None  # seen again this scan
    return existing


def _retire_absent_apps(
    db: Session, tenant_id: uuid.UUID, present_identifiers: set[str], seen_at: datetime
) -> int:
    """Flags apps this scan did not find, so revoked grants stop being reported
    as current usage.

    A completed scan is an authoritative snapshot of what the IdP currently
    grants: an app missing from it means every employee revoked it (or an admin
    did). Without this the inventory only ever grows, and 'Notion AI - 2 users'
    stays on the dashboard forever, which is exactly the number an operator
    would act on. Rows are marked, not deleted, because an AppDecision may hang
    off them and first_seen/absent_since together are the audit trail of when
    the app was in use. Only reached on the success path - a failed scan
    collected nothing and must never be read as 'everything is gone'.
    """
    stale = db.execute(
        select(DiscoveredApp).where(
            DiscoveredApp.tenant_id == tenant_id,
            DiscoveredApp.absent_since.is_(None),
        )
    ).scalars().all()

    retired = 0
    for row in stale:
        if row.app_identifier in present_identifiers:
            continue
        row.absent_since = seen_at
        row.user_count = 0
        # The per-OU breakdown is a live headcount; keeping it would leak a
        # count for a grant nobody holds any more.
        db.execute(
            delete(DiscoveredAppOrgUnit).where(
                DiscoveredAppOrgUnit.discovered_app_id == row.id
            )
        )
        retired += 1
    return retired


def _upsert_org_unit_counts(
    db: Session,
    tenant_id: uuid.UUID,
    discovered_apps_by_identifier: dict[str, DiscoveredApp],
    org_unit_aggregates: list[AggregatedAppOrgUnit],
    seen_at: datetime,
) -> int:
    """Persists per-OU counts that meet the k-anonymity floor this scan;
    anything below it, or missing entirely this scan, is deleted rather than
    left stale — a department dropping below the floor must not leave behind
    a now-too-small count from a previous scan. Returns how many buckets were
    suppressed this scan (a count, not the breakdown, so it can't itself be
    used to re-identify anyone)."""
    threshold = get_settings().k_anonymity_threshold
    qualifying_by_app: dict[uuid.UUID, dict[str, int]] = {}
    suppressed = 0

    for ou in org_unit_aggregates:
        if ou.user_count < threshold:
            suppressed += 1
            continue
        discovered_app = discovered_apps_by_identifier[ou.app_identifier]
        qualifying_by_app.setdefault(discovered_app.id, {})[ou.org_unit] = ou.user_count

    for discovered_app in discovered_apps_by_identifier.values():
        qualifying = qualifying_by_app.get(discovered_app.id, {})
        existing_rows = db.execute(
            select(DiscoveredAppOrgUnit).where(
                DiscoveredAppOrgUnit.tenant_id == tenant_id,
                DiscoveredAppOrgUnit.discovered_app_id == discovered_app.id,
            )
        ).scalars().all()
        existing_by_ou = {row.org_unit: row for row in existing_rows}

        for org_unit, row in existing_by_ou.items():
            if org_unit not in qualifying:
                db.delete(row)

        for org_unit, user_count in qualifying.items():
            row = existing_by_ou.get(org_unit)
            if row is None:
                db.add(
                    DiscoveredAppOrgUnit(
                        tenant_id=tenant_id,
                        discovered_app_id=discovered_app.id,
                        org_unit=org_unit,
                        user_count=user_count,
                        first_seen=seen_at,
                        last_seen=seen_at,
                    )
                )
            else:
                row.user_count = user_count
                row.last_seen = seen_at

    return suppressed
