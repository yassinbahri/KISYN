const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type RiskLevel = "low" | "medium" | "high" | null;

export interface OrgUnitBreakdown {
  org_unit: string;
  user_count: number;
}

export interface PossibleMatch {
  catalog_entry_name: string;
  vendor: string;
  score: number;
}

export interface VendorRiskSource {
  source: string;
  catalog_slug: string;
  category: string;
  data_residency: string;
}

export const DECISION_STATES = [
  "undecided",
  "under_review",
  "approved",
  "tolerated",
  "blocked",
  "exception_granted",
] as const;

export interface Decision {
  state: string;
  owner: string | null;
  due_date: string | null;
  exception_note: string | null;
  decided_by: string | null;
  updated_at: string;
  overdue: boolean;
}

export interface DiscoveredApp {
  id: string;
  app_identifier: string;
  display_name: string;
  user_count: number;
  risk_level: RiskLevel;
  status: "known" | "unknown";
  first_seen: string;
  last_seen: string;
  // Non-null once a completed scan stopped finding the app; such apps are
  // served in Inventory.retired, never in known/unknown.
  absent_since: string | null;
  org_units: OrgUnitBreakdown[];
  act_risk_tier: string;
  scope_risk_tier: string;
  scope_risk_reasons: string[];
  possible_match: PossibleMatch | null;
  vendor_risk_source: VendorRiskSource | null;
  decision: Decision | null;
}

export interface Inventory {
  known: DiscoveredApp[];
  unknown: DiscoveredApp[];
  retired: DiscoveredApp[];
  org_units_suppressed: number;
}

export interface ScanRun {
  id: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  stats_json: Record<string, unknown>;
}

// Mirrors app/compliance/act_classifier.py USE_CASE_TAGS on the backend.
export const USE_CASE_TAGS = [
  "employee_monitoring",
  "hr_recruitment",
  "credit_scoring",
  "biometric",
  "law_enforcement",
  "education_access",
  "critical_infrastructure",
  "customer_facing",
  "general_productivity",
  "none_of_above",
] as const;

export interface Assessment {
  discovered_app_id: string;
  use_case_tags: string[];
  act_risk_tier: string;
  assessed_by: string;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface ComplianceNotice {
  notice_text: string;
  employee_reps_consulted: boolean;
  consultation_date: string | null;
  acknowledged_by: string;
  created_at: string;
  updated_at: string;
}

export interface EnrichmentSuggestion {
  id: string;
  domain: string;
  suggested_name: string | null;
  suggested_vendor: string | null;
  suggested_category: string | null;
  ai_related: boolean | null;
  risk_indicators: string[];
  confidence: number;
  status: "pending" | "approved" | "rejected";
  reviewed_by: string | null;
  created_at: string;
  updated_at: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public code: string | null = null,
  ) {
    super(message);
  }
}

async function request<T>(path: string, apiKey: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    // Always send the session cookie (SSO mode); only send X-API-Key when a
    // key is actually provided (legacy/machine mode). The backend accepts
    // either — see app/core/auth.py::get_current_tenant.
    credentials: "include",
    headers: {
      ...(apiKey ? { "X-API-Key": apiKey } : {}),
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    const body = await response.text().catch(() => "");
    const { message, code } = extractDetail(body);
    throw new ApiError(response.status, message || response.statusText, code);
  }
  return (await response.json()) as T;
}

export interface Session {
  email: string;
  role: string;
  tenant_id: string;
}

// Exchanges an Entra ID token for an httpOnly session cookie (set by the
// server on this response). No token is stored in JS.
export async function createSession(idToken: string): Promise<Session> {
  const response = await fetch(`${API_BASE_URL}/auth/session`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id_token: idToken }),
  });
  if (!response.ok) {
    const body = await response.text().catch(() => "");
    const { message, code } = extractDetail(body);
    throw new ApiError(response.status, message || response.statusText, code);
  }
  return (await response.json()) as Session;
}

export async function getMe(): Promise<Session | null> {
  const response = await fetch(`${API_BASE_URL}/auth/me`, { credentials: "include" });
  if (response.status === 401) return null;
  if (!response.ok) throw new ApiError(response.status, response.statusText);
  return (await response.json()) as Session;
}

export async function logoutSession(): Promise<void> {
  await fetch(`${API_BASE_URL}/auth/logout`, { method: "POST", credentials: "include" }).catch(() => {});
}

export interface DeploymentConfig {
  enrichment_enabled: boolean;
}

// Deployment flags are the same for the whole app and change only on
// redeploy, so fetch once and share the promise — avoids one request per
// expanded unknown-app row.
let configPromise: Promise<DeploymentConfig> | null = null;
export function getConfig(): Promise<DeploymentConfig> {
  if (!configPromise) {
    configPromise = fetch(`${API_BASE_URL}/config`)
      .then((r) => (r.ok ? (r.json() as Promise<DeploymentConfig>) : { enrichment_enabled: false }))
      .catch(() => ({ enrichment_enabled: false }));
  }
  return configPromise;
}

export interface IdpStatus {
  idp_type: string;
  credential_configured: boolean;
}

export interface IdpTestResult {
  ok: boolean;
  message: string;
}

export function getIdpStatus(tenantId: string, apiKey: string): Promise<IdpStatus> {
  return request<IdpStatus>(`/tenants/${tenantId}/idp/status`, apiKey);
}

export function testIdp(tenantId: string, apiKey: string): Promise<IdpTestResult> {
  return request<IdpTestResult>(`/tenants/${tenantId}/idp/test`, apiKey, { method: "POST" });
}

export interface IdpCredentialInput {
  idp_type: "google" | "entra";
  service_account_key?: unknown;
  admin_email?: string;
  customer_id?: string;
  azure_tenant_id?: string;
  client_id?: string;
  client_secret?: string;
}

export function setIdpCredential(tenantId: string, apiKey: string, input: IdpCredentialInput): Promise<IdpStatus> {
  return request<IdpStatus>(`/tenants/${tenantId}/idp/credential`, apiKey, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
}

export function getInventory(tenantId: string, apiKey: string): Promise<Inventory> {
  return request<Inventory>(`/tenants/${tenantId}/inventory`, apiKey);
}

// Downloads the compliance/audit PDF and hands it to the browser as a file.
// Not routed through `request<T>` because the response is a binary blob, not
// JSON — but it reuses the same X-API-Key auth and error extraction.
export async function downloadInventoryReport(tenantId: string, apiKey: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/tenants/${tenantId}/report.pdf`, {
    credentials: "include",
    headers: apiKey ? { "X-API-Key": apiKey } : {},
  });
  if (!response.ok) {
    const body = await response.text().catch(() => "");
    const { message, code } = extractDetail(body);
    throw new ApiError(response.status, message || response.statusText, code);
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match ? match[1] : "shadow-ai-report.pdf";

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function triggerScan(tenantId: string, apiKey: string): Promise<ScanRun> {
  return request<ScanRun>(`/tenants/${tenantId}/scan`, apiKey, { method: "POST" });
}

export function getScans(tenantId: string, apiKey: string): Promise<ScanRun[]> {
  return request<ScanRun[]>(`/tenants/${tenantId}/scans`, apiKey);
}

export function getAssessment(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
): Promise<Assessment | null> {
  return request<Assessment | null>(`/tenants/${tenantId}/apps/${discoveredAppId}/assessment`, apiKey);
}

export function submitAssessment(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
  input: { use_case_tags: string[]; assessed_by: string; notes?: string },
): Promise<Assessment> {
  return request<Assessment>(`/tenants/${tenantId}/apps/${discoveredAppId}/assessment`, apiKey, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
}

export function submitDecision(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
  input: { state: string; owner?: string | null; due_date?: string | null; exception_note?: string | null },
): Promise<Decision> {
  return request<Decision>(`/tenants/${tenantId}/apps/${discoveredAppId}/decision`, apiKey, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
}

export function getComplianceNotice(tenantId: string, apiKey: string): Promise<ComplianceNotice | null> {
  return request<ComplianceNotice | null>(`/tenants/${tenantId}/compliance-notice`, apiKey);
}

export function submitComplianceNotice(
  tenantId: string,
  apiKey: string,
  input: {
    notice_text: string;
    employee_reps_consulted: boolean;
    consultation_date?: string | null;
    acknowledged_by: string;
  },
): Promise<ComplianceNotice> {
  return request<ComplianceNotice>(`/tenants/${tenantId}/compliance-notice`, apiKey, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
}

export function getEnrichment(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
): Promise<EnrichmentSuggestion | null> {
  return request<EnrichmentSuggestion | null>(
    `/tenants/${tenantId}/apps/${discoveredAppId}/enrichment`,
    apiKey,
  );
}

export function triggerEnrichment(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
): Promise<EnrichmentSuggestion> {
  return request<EnrichmentSuggestion>(`/tenants/${tenantId}/apps/${discoveredAppId}/enrich`, apiKey, {
    method: "POST",
  });
}

export function reviewEnrichment(
  tenantId: string,
  apiKey: string,
  discoveredAppId: string,
  input: { status: "approved" | "rejected"; reviewed_by: string },
): Promise<EnrichmentSuggestion> {
  return request<EnrichmentSuggestion>(
    `/tenants/${tenantId}/apps/${discoveredAppId}/enrichment-review`,
    apiKey,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    },
  );
}

function extractDetail(body: string): { message: string; code: string | null } {
  try {
    const parsed = JSON.parse(body) as { detail?: unknown };
    const { detail } = parsed;

    // Structured shape from app.api.errors.api_error: {error_code, message}.
    if (detail && typeof detail === "object" && "message" in detail) {
      const code = "error_code" in detail ? String((detail as { error_code: unknown }).error_code) : null;
      return { message: String((detail as { message: unknown }).message), code };
    }
    if (typeof detail === "string") return { message: detail, code: null };
    if (Array.isArray(detail)) {
      // FastAPI's own validation-error shape (e.g. a missing required header).
      const message = detail
        .map((entry) => (entry && typeof entry === "object" && "msg" in entry ? String(entry.msg) : String(entry)))
        .join("; ");
      return { message, code: null };
    }
  } catch {
    // not JSON - fall through to raw body
  }
  return { message: body, code: null };
}
