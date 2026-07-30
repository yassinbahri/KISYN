import { FormEvent, useEffect, useState } from "react";
import { ApiError, IdpStatus, getIdpStatus, setIdpCredential, testIdp } from "../api";

// In-app IdP setup: shows connection status, a no-scan connection test, and a
// credential set/rotate form — the report's "onboarding is operator-led CLI
// work" gap. Mutating actions are gated to Tenant Owners (canManage); the
// backend enforces the same via require_role.
export function SetupWizardPanel({
  tenantId,
  apiKey,
  canManage,
}: {
  tenantId: string;
  apiKey: string;
  canManage: boolean;
}) {
  const [status, setStatus] = useState<IdpStatus | null>(null);
  const [testResult, setTestResult] = useState<{ ok: boolean; message: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [idpType, setIdpType] = useState<"google" | "entra">("entra");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  function reloadStatus() {
    getIdpStatus(tenantId, apiKey)
      .then(setStatus)
      .catch(() => setStatus(null));
  }
  useEffect(reloadStatus, [tenantId, apiKey]);

  async function runTest() {
    setBusy(true);
    setError(null);
    try {
      setTestResult(await testIdp(tenantId, apiKey));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Connection test failed to run.");
    } finally {
      setBusy(false);
    }
  }

  async function saveCredential(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const input =
        idpType === "google"
          ? {
              idp_type: "google" as const,
              admin_email: fields.admin_email,
              customer_id: fields.customer_id || undefined,
              service_account_key: fields.service_account_key ? JSON.parse(fields.service_account_key) : undefined,
            }
          : {
              idp_type: "entra" as const,
              azure_tenant_id: fields.azure_tenant_id,
              client_id: fields.client_id,
              client_secret: fields.client_secret,
            };
      setStatus(await setIdpCredential(tenantId, apiKey, input));
      setShowForm(false);
      setFields({});
      setTestResult(null);
    } catch (err) {
      setError(
        err instanceof SyntaxError
          ? "Service-account key must be valid JSON."
          : err instanceof ApiError
            ? err.message
            : "Could not save the credential.",
      );
    } finally {
      setBusy(false);
    }
  }

  const set = (k: string) => (e: { target: { value: string } }) => setFields((f) => ({ ...f, [k]: e.target.value }));

  return (
    <details className="setup-wizard">
      <summary>
        IdP connection —{" "}
        {status
          ? `${status.idp_type}, ${status.credential_configured ? "credential configured" : "no credential"}`
          : "…"}
      </summary>
      <div className="setup-wizard-body">
        {canManage ? (
          <>
            <div className="detail-form-fields">
              <button type="button" onClick={runTest} disabled={busy}>
                {busy ? "Testing…" : "Test connection"}
              </button>
              <button type="button" className="button-ghost" onClick={() => setShowForm((v) => !v)}>
                {showForm ? "Cancel" : status?.credential_configured ? "Rotate credential" : "Set credential"}
              </button>
            </div>
            {testResult && (
              <p className={testResult.ok ? "idp-test-ok" : "idp-test-fail"} role="status">
                {testResult.ok ? "✓ " : "✗ "}
                {testResult.message}
              </p>
            )}
            {showForm && (
              <form className="detail-form-fields" onSubmit={saveCredential}>
                <label>
                  Identity provider
                  <select value={idpType} onChange={(e) => setIdpType(e.target.value as "google" | "entra")}>
                    <option value="entra">Microsoft Entra ID</option>
                    <option value="google">Google Workspace</option>
                  </select>
                </label>
                {idpType === "entra" ? (
                  <>
                    <label>
                      Azure tenant ID
                      <input value={fields.azure_tenant_id ?? ""} onChange={set("azure_tenant_id")} />
                    </label>
                    <label>
                      Client ID
                      <input value={fields.client_id ?? ""} onChange={set("client_id")} />
                    </label>
                    <label>
                      Client secret
                      <input type="password" value={fields.client_secret ?? ""} onChange={set("client_secret")} />
                    </label>
                  </>
                ) : (
                  <>
                    <label>
                      Admin email (delegated subject)
                      <input value={fields.admin_email ?? ""} onChange={set("admin_email")} />
                    </label>
                    <label>
                      Service-account key (JSON)
                      <textarea value={fields.service_account_key ?? ""} onChange={set("service_account_key")} rows={4} />
                    </label>
                  </>
                )}
                <button type="submit" disabled={busy}>
                  {busy ? "Saving…" : "Save credential"}
                </button>
              </form>
            )}
          </>
        ) : (
          <p className="detail-card-hint">Only a Tenant Owner can test or change the IdP connection.</p>
        )}
        {error && (
          <p className="error-banner" role="alert">
            {error}
          </p>
        )}
      </div>
    </details>
  );
}
