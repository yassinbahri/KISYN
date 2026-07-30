import { useState } from "react";
import { ApiError, downloadInventoryReport } from "./api";
import { AppTable } from "./components/AppTable";
import { ComplianceNoticePanel } from "./components/ComplianceNoticePanel";
import { ConnectBar } from "./components/ConnectBar";
import { ScanHistoryPanel } from "./components/ScanHistoryPanel";
import { SetupWizardPanel } from "./components/SetupWizardPanel";
import { StatsBar } from "./components/StatsBar";
import { useAuth } from "./hooks/useAuth";
import { useDashboardData } from "./hooks/useDashboardData";

export default function App() {
  const auth = useAuth();
  const hasAccess = auth.tenantId.trim() !== "" && (auth.ssoConfigured ? auth.session !== null : auth.apiKey.trim() !== "");

  const { inventory, scans, notice, loading, scanning, error, authOk, reloadInventory, reloadNotice, triggerScanAndReload } =
    useDashboardData(auth.tenantId, auth.apiKey);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  async function exportReport() {
    setExporting(true);
    setExportError(null);
    try {
      await downloadInventoryReport(auth.tenantId, auth.apiKey);
    } catch (err) {
      setExportError(err instanceof ApiError ? err.message : "Could not generate the report.");
    } finally {
      setExporting(false);
    }
  }

  function renderAuthControl() {
    if (!auth.ssoConfigured) {
      // Legacy API-key login.
      return (
        <ConnectBar
          credentials={{ tenantId: auth.tenantId, apiKey: auth.apiKey }}
          onConnect={auth.setApiKeyCredentials}
          authOk={authOk}
        />
      );
    }
    if (auth.session) {
      return (
        <div className="connect-chip connect-chip-ok" role="status">
          <span className="connect-chip-dot" aria-hidden="true" />
          <span className="connect-chip-label">
            {auth.session.email} · <strong>{auth.session.role.replace(/_/g, " ")}</strong>
          </span>
          <button type="button" className="connect-chip-edit" onClick={auth.signOut}>
            Sign out
          </button>
        </div>
      );
    }
    return null; // signed-out SSO state is handled by the full-page prompt below
  }

  return (
    <div className="page">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="top-bar">
        <div className="wordmark">
          <span className="wordmark-mark" aria-hidden="true">
            ▲
          </span>
          <div>
            <h1>Shadow-AI Register</h1>
            <p className="subtitle">AI tools discovered across your organisation, by risk level.</p>
          </div>
        </div>
        {renderAuthControl()}
      </header>

      {/* SSO configured but not signed in → dedicated sign-in prompt. */}
      {auth.ssoConfigured && !auth.session && (
        <main id="main-content" tabIndex={-1} className="signin-screen">
          <div className="signin-card">
            <h2>Sign in required</h2>
            <p>This is an internal compliance console. Sign in with your organisation account to continue.</p>
            <button type="button" onClick={auth.signIn} disabled={auth.signingIn || !auth.ready}>
              {auth.signingIn ? "Signing in…" : "Sign in with Microsoft"}
            </button>
            {auth.signInError && (
              <p className="error-banner" role="alert">
                {auth.signInError}
              </p>
            )}
          </div>
        </main>
      )}

      {hasAccess && (
        <main id="main-content" tabIndex={-1}>
          <SetupWizardPanel
            tenantId={auth.tenantId}
            apiKey={auth.apiKey}
            canManage={!auth.ssoConfigured || auth.session?.role === "tenant_owner"}
          />

          <ComplianceNoticePanel
            notice={notice}
            tenantId={auth.tenantId}
            apiKey={auth.apiKey}
            onRecorded={reloadNotice}
          />

          <div className="toolbar">
            <button
              onClick={triggerScanAndReload}
              disabled={scanning || notice === null}
              title={notice === null ? "Record the employee notice below before scanning" : undefined}
            >
              {scanning && <span className="spinner" aria-hidden="true" />}
              {scanning ? "Scanning…" : "Trigger scan"}
            </button>
            <button className="button-ghost" onClick={reloadInventory} disabled={loading}>
              {loading ? "Loading…" : "Refresh"}
            </button>
            <button
              className="button-ghost"
              onClick={exportReport}
              disabled={exporting || !inventory}
              title="Download a board/DPIA/auditor PDF of the current inventory"
            >
              {exporting ? "Preparing…" : "Export report (PDF)"}
            </button>
          </div>

          {error && (
            <p className="error-banner" role="alert">
              {error}
            </p>
          )}
          {exportError && (
            <p className="error-banner" role="alert">
              {exportError}
            </p>
          )}

          <ScanHistoryPanel scans={scans} />

          {inventory && (
            <>
              <p className="coverage-note" role="note">
                <strong>Discovery inventory, not proof of usage.</strong> These are third-party AI
                applications holding an OAuth grant against your accounts, as of the latest scan. It does
                not establish that an AI feature was used or that activity is recent, and does not capture
                AI used without an OAuth grant, via personal accounts, or embedded inside other products.
              </p>
              <StatsBar inventory={inventory} />

              <AppTable
                inventory={inventory}
                tenantId={auth.tenantId}
                apiKey={auth.apiKey}
                onAssessed={reloadInventory}
              />

              {inventory.org_units_suppressed > 0 && (
                <p className="suppressed-note">
                  {inventory.org_units_suppressed} department-level breakdown
                  {inventory.org_units_suppressed === 1 ? "" : "s"} hidden — fewer than the reporting
                  threshold of users to avoid identifying anyone individually.
                </p>
              )}
            </>
          )}
        </main>
      )}
    </div>
  );
}
