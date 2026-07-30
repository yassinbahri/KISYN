import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class OrgUnitBreakdownOut(BaseModel):
    org_unit: str
    user_count: int


class PossibleMatchOut(BaseModel):
    catalog_entry_name: str
    vendor: str
    score: float


class VendorRiskSourceOut(BaseModel):
    """Provenance for a known app's vendor risk/residency: makes visible
    that these come from the internal seed catalogue (not a live per-tenant
    assessment), with the catalogue category and stated residency, so the
    claim isn't shown as an unattributed fact."""
    source: str = "Internal catalogue"
    catalog_slug: str
    category: str
    data_residency: str


class DecisionIn(BaseModel):
    state: str
    owner: str | None = None
    due_date: date | None = None
    exception_note: str | None = None


class DecisionOut(BaseModel):
    state: str
    owner: str | None
    due_date: date | None
    exception_note: str | None
    decided_by: str | None
    updated_at: datetime
    # Server-computed: an open item (undecided/under_review) past its due date.
    overdue: bool = False


class DiscoveredAppOut(BaseModel):
    id: uuid.UUID
    app_identifier: str
    display_name: str
    user_count: int
    risk_level: str | None
    status: str
    first_seen: datetime
    last_seen: datetime
    # Non-null once a completed scan stopped finding the app (every grant
    # revoked). Such apps are served in `retired`, never in known/unknown.
    absent_since: datetime | None = None
    org_units: list[OrgUnitBreakdownOut] = []
    act_risk_tier: str = "unclassified"
    scope_risk_tier: str = "unclassified"
    scope_risk_reasons: list[str] = []
    possible_match: PossibleMatchOut | None = None
    vendor_risk_source: VendorRiskSourceOut | None = None
    decision: DecisionOut | None = None


class InventoryOut(BaseModel):
    known: list[DiscoveredAppOut]
    unknown: list[DiscoveredAppOut]
    # Apps the latest scans no longer find. Kept out of known/unknown so the
    # headline counts describe current exposure, but still returned so an
    # operator can see a tool was dropped (and its decision history survives).
    retired: list[DiscoveredAppOut] = []
    org_units_suppressed: int = 0


class IdpStatusOut(BaseModel):
    idp_type: str
    credential_configured: bool


class IdpTestOut(BaseModel):
    ok: bool
    message: str


class IdpCredentialIn(BaseModel):
    idp_type: str  # "google" | "entra"
    # Google Workspace
    service_account_key: dict | None = None
    admin_email: str | None = None
    customer_id: str | None = None
    # Microsoft Entra
    azure_tenant_id: str | None = None
    client_id: str | None = None
    client_secret: str | None = None


class ScanRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    started_at: datetime
    finished_at: datetime | None
    stats_json: dict


class AssessmentIn(BaseModel):
    use_case_tags: list[str]
    assessed_by: str
    notes: str = ""


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    discovered_app_id: uuid.UUID
    use_case_tags: list[str]
    act_risk_tier: str
    assessed_by: str
    notes: str
    created_at: datetime
    updated_at: datetime


class ComplianceNoticeIn(BaseModel):
    notice_text: str
    employee_reps_consulted: bool
    consultation_date: date | None = None
    acknowledged_by: str


class ComplianceNoticeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notice_text: str
    employee_reps_consulted: bool
    consultation_date: date | None
    acknowledged_by: str
    created_at: datetime
    updated_at: datetime


class SuggestedCatalogEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    domain: str
    suggested_name: str | None
    suggested_vendor: str | None
    suggested_category: str | None
    ai_related: bool | None
    risk_indicators: list[str]
    confidence: float
    status: str
    reviewed_by: str | None
    created_at: datetime
    updated_at: datetime


class EnrichmentReviewIn(BaseModel):
    status: str  # "approved" | "rejected"
    reviewed_by: str
