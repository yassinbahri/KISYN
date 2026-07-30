import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import api_error
from app.api.schemas import (
    AssessmentIn,
    AssessmentOut,
    ComplianceNoticeIn,
    ComplianceNoticeOut,
    DecisionIn,
    DecisionOut,
    DiscoveredAppOut,
    EnrichmentReviewIn,
    IdpCredentialIn,
    IdpStatusOut,
    IdpTestOut,
    InventoryOut,
    OrgUnitBreakdownOut,
    PossibleMatchOut,
    ScanRunOut,
    SuggestedCatalogEntryOut,
    VendorRiskSourceOut,
)
from app.collectors.base import Collector
from app.collectors.entra import EntraCollector
from app.collectors.google_workspace import REQUIRED_SCOPES, GoogleWorkspaceCollector
from app.compliance.act_classifier import USE_CASE_TAGS, classify
from app.core.audit import record_audit
from app.core.auth import audit_actor, get_current_tenant, require_role
from app.core.config import get_settings
from app.core.db import get_db
from app.core.tenant_credentials import load_credential, store_entra_credential, store_google_credential
from app.enrichment import llm
from app.enrichment.dossier import DossierResult, build_dossier, looks_like_domain
from app.models.app_assessment import AppUseCaseAssessment
from app.models.app_decision import DECISION_STATES, OPEN_STATES, AppDecision
from app.models.catalog_entry import CatalogEntry
from app.models.compliance_notice import ComplianceNotice
from app.models.discovered_app import DiscoveredApp
from app.models.discovered_app_org_unit import DiscoveredAppOrgUnit
from app.models.scan_run import ScanRun
from app.models.suggested_catalog_entry import SuggestedCatalogEntry
from app.models.tenant import Tenant
from app.pipeline.run import ScanAlreadyRunningError, run_scan
from app.reports.inventory_report import ComplianceSummary, ReportApp, build_inventory_report_pdf

router = APIRouter(prefix="/tenants/{tenant_id}", tags=["tenants"])


def _require_matching_tenant(tenant_id: uuid.UUID, tenant: Tenant) -> None:
    if tenant.id != tenant_id:
        raise api_error(status.HTTP_403_FORBIDDEN, "tenant_mismatch", "tenant mismatch")


def _build_google_collector(credential: dict) -> GoogleWorkspaceCollector:
    from google.oauth2 import service_account

    google_creds = service_account.Credentials.from_service_account_info(
        credential["service_account_key"], scopes=REQUIRED_SCOPES
    ).with_subject(credential["admin_email"])
    return GoogleWorkspaceCollector(
        credentials=google_creds, customer_id=credential.get("customer_id", "my_customer")
    )


def _build_entra_collector(credential: dict) -> EntraCollector:
    import msal

    app = msal.ConfidentialClientApplication(
        client_id=credential["client_id"],
        client_credential=credential["client_secret"],
        authority=f"https://login.microsoftonline.com/{credential['azure_tenant_id']}",
    )
    token_result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    if "access_token" not in token_result:
        raise api_error(
            status.HTTP_502_BAD_GATEWAY,
            "entra_auth_failed",
            "failed to authenticate with Microsoft Entra ID",
        )
    return EntraCollector(access_token=token_result["access_token"])


def _build_collector(tenant: Tenant, credential: dict) -> Collector:
    if tenant.idp_type == "entra":
        return _build_entra_collector(credential)
    return _build_google_collector(credential)


@router.post("/scan", response_model=ScanRunOut)
def trigger_scan(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> ScanRunOut:
    _require_matching_tenant(tenant_id, tenant)

    # Cheap early check before touching credentials or calling out to the IdP.
    # The DB-level partial unique index (uq_scan_runs_one_running_per_tenant)
    # is the real race-safe guard for the narrow window between this check and
    # the insert inside run_scan; this just avoids the common-case wasted
    # external auth call and audit-log churn.
    already_running = db.execute(
        select(ScanRun).where(ScanRun.tenant_id == tenant.id, ScanRun.status == "running")
    ).scalar_one_or_none()
    if already_running is not None:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "scan_already_running",
            "a scan is already in progress for this tenant",
        )

    notice = db.execute(
        select(ComplianceNotice).where(ComplianceNotice.tenant_id == tenant.id)
    ).scalar_one_or_none()
    if notice is None:
        raise api_error(
            status.HTTP_428_PRECONDITION_REQUIRED,
            "compliance_notice_required",
            "no employee notice/consultation record on file for this tenant — "
            "record one via PUT /tenants/{id}/compliance-notice before scanning "
            "(Arbeidsmiljøloven §9-1/9-2 requires informing, and for control "
            "measures consulting, employee representatives before deployment)",
        )

    # When the deployment enforces consultation (not just a recorded notice),
    # a notice that was saved WITHOUT confirming employee-representative
    # consultation must not unlock scanning — this closes the report's
    # "presence-only gate" finding for deployments that opt in.
    if get_settings().require_consultation and not notice.employee_reps_consulted:
        raise api_error(
            status.HTTP_428_PRECONDITION_REQUIRED,
            "consultation_required",
            "this deployment requires employee-representative consultation before scanning; "
            "the notice on file records that consultation has NOT been confirmed "
            "(Arbeidsmiljøloven §9-2)",
        )

    credential = load_credential(db, tenant.id)
    if credential is None:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "credential_not_configured",
            "no IdP credential configured for this tenant",
        )

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=f"tenant:{tenant.id}",
        action="idp_credential_read",
        target=tenant.idp_type,
    )

    collector = _build_collector(tenant, credential)
    try:
        scan_run = run_scan(db, tenant.id, collector)
    except ScanAlreadyRunningError:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "scan_already_running",
            "a scan is already in progress for this tenant",
        ) from None
    return scan_run


@router.get("/inventory", response_model=InventoryOut)
def get_inventory(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> InventoryOut:
    _require_matching_tenant(tenant_id, tenant)

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=f"tenant:{tenant.id}",
        action="inventory_read",
        target="discovered_apps",
    )
    db.commit()

    apps = db.execute(
        select(DiscoveredApp).where(DiscoveredApp.tenant_id == tenant.id)
    ).scalars().all()

    org_unit_rows = db.execute(
        select(DiscoveredAppOrgUnit).where(DiscoveredAppOrgUnit.tenant_id == tenant.id)
    ).scalars().all()
    org_units_by_app: dict[uuid.UUID, list[DiscoveredAppOrgUnit]] = {}
    for row in org_unit_rows:
        org_units_by_app.setdefault(row.discovered_app_id, []).append(row)

    assessments_by_app: dict[uuid.UUID, AppUseCaseAssessment] = {
        a.discovered_app_id: a
        for a in db.execute(
            select(AppUseCaseAssessment).where(AppUseCaseAssessment.tenant_id == tenant.id)
        ).scalars()
    }

    decisions_by_app: dict[uuid.UUID, AppDecision] = {
        d.discovered_app_id: d
        for d in db.execute(select(AppDecision).where(AppDecision.tenant_id == tenant.id)).scalars()
    }
    today = datetime.now(timezone.utc).date()

    referenced_entry_ids = {a.fuzzy_match_catalog_entry_id for a in apps if a.fuzzy_match_catalog_entry_id}
    referenced_entry_ids |= {a.catalog_entry_id for a in apps if a.catalog_entry_id}
    catalog_entries_by_id: dict[uuid.UUID, CatalogEntry] = {
        e.id: e
        for e in db.execute(select(CatalogEntry).where(CatalogEntry.id.in_(referenced_entry_ids))).scalars()
    } if referenced_entry_ids else {}

    def _decision_out(app_id: uuid.UUID) -> DecisionOut | None:
        d = decisions_by_app.get(app_id)
        if d is None:
            return None
        overdue = d.due_date is not None and d.due_date < today and d.state in OPEN_STATES
        return DecisionOut(
            state=d.state,
            owner=d.owner,
            due_date=d.due_date,
            exception_note=d.exception_note,
            decided_by=d.decided_by,
            updated_at=d.updated_at,
            overdue=overdue,
        )

    def to_out(app: DiscoveredApp) -> DiscoveredAppOut:
        assessment = assessments_by_app.get(app.id)
        possible_match = None
        if app.fuzzy_match_catalog_entry_id and app.fuzzy_match_score is not None:
            matched_entry = catalog_entries_by_id.get(app.fuzzy_match_catalog_entry_id)
            if matched_entry:
                possible_match = PossibleMatchOut(
                    catalog_entry_name=matched_entry.name,
                    vendor=matched_entry.vendor,
                    score=app.fuzzy_match_score,
                )
        vendor_risk_source = None
        if app.catalog_entry_id:
            entry = catalog_entries_by_id.get(app.catalog_entry_id)
            if entry:
                vendor_risk_source = VendorRiskSourceOut(
                    catalog_slug=entry.slug,
                    category=entry.category,
                    data_residency=entry.data_residency,
                )

        return DiscoveredAppOut(
            id=app.id,
            app_identifier=app.app_identifier,
            display_name=app.display_name,
            user_count=app.user_count,
            risk_level=app.risk_level,
            status=app.status,
            first_seen=app.first_seen,
            last_seen=app.last_seen,
            absent_since=app.absent_since,
            org_units=[
                OrgUnitBreakdownOut(org_unit=row.org_unit, user_count=row.user_count)
                for row in org_units_by_app.get(app.id, [])
            ],
            act_risk_tier=assessment.act_risk_tier if assessment else "unclassified",
            scope_risk_tier=app.scope_risk_tier or "unclassified",
            scope_risk_reasons=app.scope_risk_reasons,
            possible_match=possible_match,
            vendor_risk_source=vendor_risk_source,
            decision=_decision_out(app.id),
        )

    # Retired apps are excluded from known/unknown rather than dropped: the
    # dashboard's counts must describe what employees can use *now*, or an
    # operator chases a tool that was already revoked.
    current = [a for a in apps if a.absent_since is None]
    known = [to_out(a) for a in current if a.status == "known"]
    unknown = [to_out(a) for a in current if a.status == "unknown"]
    retired = [
        to_out(a)
        for a in sorted(
            (a for a in apps if a.absent_since is not None),
            key=lambda a: a.absent_since,
            reverse=True,
        )
    ]

    latest_scan = db.execute(
        select(ScanRun)
        .where(ScanRun.tenant_id == tenant.id)
        .order_by(ScanRun.started_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    org_units_suppressed = (latest_scan.stats_json.get("org_units_suppressed", 0) if latest_scan else 0)

    return InventoryOut(
        known=known,
        unknown=unknown,
        retired=retired,
        org_units_suppressed=org_units_suppressed,
    )


@router.get("/scans", response_model=list[ScanRunOut])
def list_scans(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> list[ScanRun]:
    """Recent scan runs, newest first — gives the dashboard a 'data as of'
    marker, a last-success signal, and run-to-run comparison, instead of
    only ever showing the latest materialised inventory (the report's 'no
    operational scan lifecycle' finding)."""
    _require_matching_tenant(tenant_id, tenant)
    return list(
        db.execute(
            select(ScanRun)
            .where(ScanRun.tenant_id == tenant.id)
            .order_by(ScanRun.started_at.desc())
            .limit(10)
        ).scalars()
    )


@router.get("/idp/status", response_model=IdpStatusOut)
def idp_status(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> IdpStatusOut:
    _require_matching_tenant(tenant_id, tenant)
    return IdpStatusOut(
        idp_type=tenant.idp_type,
        credential_configured=load_credential(db, tenant.id) is not None,
    )


@router.post("/idp/test", response_model=IdpTestOut)
def idp_test(
    tenant_id: uuid.UUID,
    request: Request,
    tenant: Tenant = Depends(require_role("tenant_owner")),
    db: Session = Depends(get_db),
) -> IdpTestOut:
    """Connection test without running a full scan: confirms a credential is
    configured and that it can authenticate to the IdP. Never raises on a bad
    credential — returns ok/false with a readable reason (no secret leaked).
    Note: this proves authentication; the read *permissions* are exercised on
    the first real scan."""
    _require_matching_tenant(tenant_id, tenant)
    credential = load_credential(db, tenant.id)
    if credential is None:
        return IdpTestOut(ok=False, message="No IdP credential is configured for this tenant yet.")
    try:
        _build_collector(tenant, credential)
    except Exception as exc:  # noqa: BLE001 - surface a readable reason, not a stack trace
        return IdpTestOut(ok=False, message=f"Could not authenticate to {tenant.idp_type}: {type(exc).__name__}")

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=audit_actor(request, tenant),
        action="idp_connection_tested",
        target=tenant.idp_type,
    )
    db.commit()
    return IdpTestOut(ok=True, message=f"Authenticated to {tenant.idp_type}. Read access is verified on the first scan.")


@router.put("/idp/credential", response_model=IdpStatusOut)
def set_idp_credential(
    tenant_id: uuid.UUID,
    body: IdpCredentialIn,
    request: Request,
    tenant: Tenant = Depends(require_role("tenant_owner")),
    db: Session = Depends(get_db),
) -> IdpStatusOut:
    """Set or rotate the IdP credential from the app (was CLI-only). Stored
    encrypted via the existing tenant-credential vault; the old value is
    overwritten in place."""
    _require_matching_tenant(tenant_id, tenant)

    if body.idp_type == "google":
        if not body.service_account_key or not body.admin_email:
            raise api_error(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "missing_google_fields",
                "google requires service_account_key and admin_email",
            )
        store_google_credential(
            db,
            tenant.id,
            service_account_key=body.service_account_key,
            admin_email=body.admin_email,
            customer_id=body.customer_id or "my_customer",
        )
    elif body.idp_type == "entra":
        if not (body.azure_tenant_id and body.client_id and body.client_secret):
            raise api_error(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "missing_entra_fields",
                "entra requires azure_tenant_id, client_id and client_secret",
            )
        store_entra_credential(
            db,
            tenant.id,
            azure_tenant_id=body.azure_tenant_id,
            client_id=body.client_id,
            client_secret=body.client_secret,
        )
    else:
        raise api_error(status.HTTP_422_UNPROCESSABLE_CONTENT, "unknown_idp_type", "idp_type must be 'google' or 'entra'")

    tenant.idp_type = body.idp_type
    record_audit(
        db,
        tenant_id=tenant.id,
        actor=audit_actor(request, tenant),
        action="idp_credential_rotated",
        target=body.idp_type,
    )
    db.commit()
    return IdpStatusOut(idp_type=tenant.idp_type, credential_configured=True)


@router.get("/report.pdf")
def export_inventory_report(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> Response:
    """The filable export/audit artifact: a board/DPIA/auditor PDF built from
    the same rows the inventory endpoint serves, so every headline number in
    it reconciles against the table below it. See
    app/reports/inventory_report.py for the honesty guarantees baked into the
    document (coverage statement, spelled-out high-risk definition, corrected
    grant semantics)."""
    _require_matching_tenant(tenant_id, tenant)

    # Same current-only filter as the inventory endpoint — the docstring above
    # promises every headline number in the PDF reconciles against that table.
    apps = db.execute(
        select(DiscoveredApp).where(
            DiscoveredApp.tenant_id == tenant.id,
            DiscoveredApp.absent_since.is_(None),
        )
    ).scalars().all()
    assessments_by_app: dict[uuid.UUID, AppUseCaseAssessment] = {
        a.discovered_app_id: a
        for a in db.execute(
            select(AppUseCaseAssessment).where(AppUseCaseAssessment.tenant_id == tenant.id)
        ).scalars()
    }

    report_apps = [
        ReportApp(
            display_name=app.display_name,
            status=app.status,
            risk_level=app.risk_level,
            scope_risk_tier=app.scope_risk_tier,
            act_risk_tier=(
                assessments_by_app[app.id].act_risk_tier if app.id in assessments_by_app else None
            ),
            user_count=app.user_count,
            last_seen=app.last_seen,
            scope_risk_reasons=list(app.scope_risk_reasons or []),
        )
        for app in apps
    ]

    notice = db.execute(
        select(ComplianceNotice).where(ComplianceNotice.tenant_id == tenant.id)
    ).scalar_one_or_none()
    compliance = (
        ComplianceSummary(
            recorded=True,
            notice_text=notice.notice_text,
            employee_reps_consulted=notice.employee_reps_consulted,
            consultation_date=notice.consultation_date,
            acknowledged_by=notice.acknowledged_by,
        )
        if notice is not None
        else ComplianceSummary(recorded=False)
    )

    latest_scan = db.execute(
        select(ScanRun)
        .where(ScanRun.tenant_id == tenant.id)
        .order_by(ScanRun.started_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    org_units_suppressed = latest_scan.stats_json.get("org_units_suppressed", 0) if latest_scan else 0
    data_as_of = latest_scan.started_at if latest_scan else None

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=f"tenant:{tenant.id}",
        action="report_exported",
        target="inventory_report_pdf",
    )
    db.commit()

    pdf_bytes = build_inventory_report_pdf(
        tenant_name=tenant.name,
        idp_type=tenant.idp_type,
        apps=report_apps,
        compliance=compliance,
        org_units_suppressed=org_units_suppressed,
        k_anonymity_threshold=get_settings().k_anonymity_threshold,
        data_as_of=data_as_of,
    )

    filename = f"shadow-ai-report-{tenant.name.lower().replace(' ', '-')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _get_discovered_app_or_404(db: Session, tenant_id: uuid.UUID, discovered_app_id: uuid.UUID) -> DiscoveredApp:
    app = db.execute(
        select(DiscoveredApp).where(
            DiscoveredApp.tenant_id == tenant_id, DiscoveredApp.id == discovered_app_id
        )
    ).scalar_one_or_none()
    if app is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "discovered_app_not_found", "discovered app not found")
    return app


@router.put("/apps/{discovered_app_id}/assessment", response_model=AssessmentOut)
def upsert_assessment(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    body: AssessmentIn,
    request: Request,
    tenant: Tenant = Depends(require_role("assessor")),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    _require_matching_tenant(tenant_id, tenant)
    _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    unknown_tags = set(body.use_case_tags) - set(USE_CASE_TAGS)
    if unknown_tags:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "unknown_use_case_tags",
            f"unknown use_case_tags: {sorted(unknown_tags)}",
        )

    act_risk_tier = classify(set(body.use_case_tags))

    existing = db.execute(
        select(AppUseCaseAssessment).where(
            AppUseCaseAssessment.tenant_id == tenant.id,
            AppUseCaseAssessment.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()

    if existing is None:
        existing = AppUseCaseAssessment(tenant_id=tenant.id, discovered_app_id=discovered_app_id)
        db.add(existing)

    existing.use_case_tags = body.use_case_tags
    existing.act_risk_tier = act_risk_tier
    existing.assessed_by = body.assessed_by
    existing.notes = body.notes

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=audit_actor(request, tenant),
        action="app_assessment_updated",
        target=str(discovered_app_id),
    )
    db.commit()
    db.refresh(existing)
    return existing


@router.get("/apps/{discovered_app_id}/assessment", response_model=AssessmentOut | None)
def get_assessment(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> AssessmentOut | None:
    _require_matching_tenant(tenant_id, tenant)
    _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    return db.execute(
        select(AppUseCaseAssessment).where(
            AppUseCaseAssessment.tenant_id == tenant.id,
            AppUseCaseAssessment.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()


@router.put("/apps/{discovered_app_id}/decision", response_model=DecisionOut)
def upsert_decision(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    body: DecisionIn,
    request: Request,
    tenant: Tenant = Depends(require_role("assessor")),
    db: Session = Depends(get_db),
) -> DecisionOut:
    """Record the governance decision for a discovered app — owner, state,
    due date, and an optional exception justification. Gives each finding an
    accountable person and a closing date (the report's 'dashboard is not a
    governance workflow' gap)."""
    _require_matching_tenant(tenant_id, tenant)
    _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    if body.state not in DECISION_STATES:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "unknown_decision_state",
            f"state must be one of {list(DECISION_STATES)}",
        )

    existing = db.execute(
        select(AppDecision).where(
            AppDecision.tenant_id == tenant.id,
            AppDecision.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = AppDecision(tenant_id=tenant.id, discovered_app_id=discovered_app_id)
        db.add(existing)

    existing.state = body.state
    existing.owner = body.owner
    existing.due_date = body.due_date
    existing.exception_note = body.exception_note
    existing.decided_by = audit_actor(request, tenant)

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=audit_actor(request, tenant),
        action="app_decision_recorded",
        target=str(discovered_app_id),
    )
    db.commit()
    db.refresh(existing)

    today = datetime.now(timezone.utc).date()
    overdue = existing.due_date is not None and existing.due_date < today and existing.state in OPEN_STATES
    return DecisionOut(
        state=existing.state,
        owner=existing.owner,
        due_date=existing.due_date,
        exception_note=existing.exception_note,
        decided_by=existing.decided_by,
        updated_at=existing.updated_at,
        overdue=overdue,
    )


@router.put("/compliance-notice", response_model=ComplianceNoticeOut)
def upsert_compliance_notice(
    tenant_id: uuid.UUID,
    body: ComplianceNoticeIn,
    request: Request,
    tenant: Tenant = Depends(require_role("compliance_approver")),
    db: Session = Depends(get_db),
) -> ComplianceNoticeOut:
    _require_matching_tenant(tenant_id, tenant)

    existing = db.execute(
        select(ComplianceNotice).where(ComplianceNotice.tenant_id == tenant.id)
    ).scalar_one_or_none()

    if existing is None:
        existing = ComplianceNotice(tenant_id=tenant.id)
        db.add(existing)

    existing.notice_text = body.notice_text
    existing.employee_reps_consulted = body.employee_reps_consulted
    existing.consultation_date = body.consultation_date
    existing.acknowledged_by = body.acknowledged_by

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=audit_actor(request, tenant),
        action="compliance_notice_recorded",
        target="compliance_notice",
    )
    db.commit()
    db.refresh(existing)
    return existing


@router.get("/compliance-notice", response_model=ComplianceNoticeOut | None)
def get_compliance_notice(
    tenant_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> ComplianceNoticeOut | None:
    _require_matching_tenant(tenant_id, tenant)

    return db.execute(
        select(ComplianceNotice).where(ComplianceNotice.tenant_id == tenant.id)
    ).scalar_one_or_none()


def _run_enrichment(domain: str) -> DossierResult:
    """Split out so tests can patch this one call instead of loading a real
    model - mirrors how `_build_google_collector` is patched in test_api.py."""
    settings = get_settings()
    if not settings.enrichment_enabled or not settings.llm_model_path:
        raise api_error(
            status.HTTP_501_NOT_IMPLEMENTED,
            "enrichment_not_configured",
            "local-LLM enrichment is not enabled on this deployment",
        )

    def generate_fn(prompt: str) -> str:
        return llm.generate(prompt, settings.llm_model_path)  # type: ignore[arg-type]

    return build_dossier(domain, generate_fn)


@router.post("/apps/{discovered_app_id}/enrich", response_model=SuggestedCatalogEntryOut)
def enrich_app(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> SuggestedCatalogEntryOut:
    _require_matching_tenant(tenant_id, tenant)
    app = _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    if app.status != "unknown":
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "app_already_known",
            "enrichment is only for apps in the unknown bucket",
        )
    if not looks_like_domain(app.app_identifier):
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "cannot_determine_domain",
            "this app's identifier isn't a domain we can fetch a public page for",
        )

    dossier = _run_enrichment(app.app_identifier)

    existing = db.execute(
        select(SuggestedCatalogEntry).where(
            SuggestedCatalogEntry.tenant_id == tenant.id,
            SuggestedCatalogEntry.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = SuggestedCatalogEntry(
            tenant_id=tenant.id, discovered_app_id=discovered_app_id, domain=app.app_identifier
        )
        db.add(existing)

    existing.suggested_name = dossier.name
    existing.suggested_vendor = dossier.vendor
    existing.suggested_category = dossier.category
    existing.ai_related = dossier.likely_ai_related
    existing.risk_indicators = dossier.risk_indicators
    existing.confidence = dossier.confidence
    existing.raw_model_output = dossier.raw_output
    existing.status = "pending"
    existing.reviewed_by = None

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=f"tenant:{tenant.id}",
        action="app_enrichment_triggered",
        target=str(discovered_app_id),
    )
    db.commit()
    db.refresh(existing)
    return existing


@router.get("/apps/{discovered_app_id}/enrichment", response_model=SuggestedCatalogEntryOut | None)
def get_enrichment(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> SuggestedCatalogEntryOut | None:
    _require_matching_tenant(tenant_id, tenant)
    _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    return db.execute(
        select(SuggestedCatalogEntry).where(
            SuggestedCatalogEntry.tenant_id == tenant.id,
            SuggestedCatalogEntry.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()


@router.put("/apps/{discovered_app_id}/enrichment-review", response_model=SuggestedCatalogEntryOut)
def review_enrichment(
    tenant_id: uuid.UUID,
    discovered_app_id: uuid.UUID,
    body: EnrichmentReviewIn,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
) -> SuggestedCatalogEntryOut:
    _require_matching_tenant(tenant_id, tenant)
    _get_discovered_app_or_404(db, tenant.id, discovered_app_id)

    if body.status not in ("approved", "rejected"):
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "invalid_review_status",
            "status must be 'approved' or 'rejected'",
        )

    suggestion = db.execute(
        select(SuggestedCatalogEntry).where(
            SuggestedCatalogEntry.tenant_id == tenant.id,
            SuggestedCatalogEntry.discovered_app_id == discovered_app_id,
        )
    ).scalar_one_or_none()
    if suggestion is None:
        raise api_error(
            status.HTTP_404_NOT_FOUND, "suggestion_not_found", "no enrichment suggestion on file for this app"
        )

    suggestion.status = body.status
    suggestion.reviewed_by = body.reviewed_by

    record_audit(
        db,
        tenant_id=tenant.id,
        actor=f"tenant:{tenant.id}",
        action="app_enrichment_reviewed",
        target=str(discovered_app_id),
    )
    db.commit()
    db.refresh(suggestion)
    return suggestion
