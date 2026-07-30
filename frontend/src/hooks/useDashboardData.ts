import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  ComplianceNotice,
  Inventory,
  ScanRun,
  getComplianceNotice,
  getInventory,
  getScans,
  triggerScan,
} from "../api";

export function describeError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 401) return "Invalid or revoked API key.";
    if (err.status === 403) return "This API key does not belong to that tenant.";
    if (err.status === 428) return err.message || "Record the employee notice before scanning.";
    if (err.status === 409) return err.message || "A scan is already in progress for this tenant.";
    if (err.status === 400) return err.message || "Request rejected by the server.";
    return `Request failed (${err.status}): ${err.message}`;
  }
  return "Can't reach the service right now. Check your connection — the data shown may be out of date.";
}

export interface DashboardData {
  inventory: Inventory | null;
  scans: ScanRun[];
  notice: ComplianceNotice | null;
  loading: boolean;
  scanning: boolean;
  error: string | null;
  // null = not checked yet, true = an authenticated call succeeded,
  // false = the credentials were rejected (401/403). Lets the UI show
  // "Connected" only after real authentication, not just non-empty fields.
  authOk: boolean | null;
  reloadInventory: () => Promise<void>;
  reloadNotice: () => Promise<void>;
  triggerScanAndReload: () => Promise<void>;
}

export function useDashboardData(tenantId: string, apiKey: string): DashboardData {
  // A tenant id is enough to attempt calls: in SSO mode the session cookie
  // carries auth (apiKey is intentionally ""), in legacy mode the key rides
  // in the X-API-Key header when present.
  const hasCredentials = tenantId.trim() !== "";
  const [inventory, setInventory] = useState<Inventory | null>(null);
  const [scans, setScans] = useState<ScanRun[]>([]);
  const [notice, setNotice] = useState<ComplianceNotice | null>(null);
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [authOk, setAuthOk] = useState<boolean | null>(null);

  const noteAuthOutcome = useCallback((err: unknown) => {
    if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
      setAuthOk(false);
    }
  }, []);

  const reloadInventory = useCallback(async () => {
    if (!hasCredentials) return;
    setLoading(true);
    setError(null);
    try {
      setInventory(await getInventory(tenantId, apiKey));
      setAuthOk(true);
    } catch (err) {
      noteAuthOutcome(err);
      setError(describeError(err));
    } finally {
      setLoading(false);
    }
  }, [tenantId, apiKey, hasCredentials, noteAuthOutcome]);

  const reloadNotice = useCallback(async () => {
    if (!hasCredentials) return;
    try {
      setNotice(await getComplianceNotice(tenantId, apiKey));
    } catch (err) {
      setError(describeError(err));
    }
  }, [tenantId, apiKey, hasCredentials]);

  const reloadScans = useCallback(async () => {
    if (!hasCredentials) return;
    try {
      setScans(await getScans(tenantId, apiKey));
    } catch {
      /* scan history is non-critical — don't surface an error banner for it */
    }
  }, [tenantId, apiKey, hasCredentials]);

  useEffect(() => {
    setAuthOk(null); // reset when credentials change, before re-checking
    reloadInventory();
    reloadNotice();
    reloadScans();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tenantId, apiKey]);

  async function triggerScanAndReload() {
    setScanning(true);
    setError(null);
    try {
      await triggerScan(tenantId, apiKey);
      await reloadInventory();
      await reloadScans();
    } catch (err) {
      setError(describeError(err));
    } finally {
      setScanning(false);
    }
  }

  return { inventory, scans, notice, loading, scanning, error, authOk, reloadInventory, reloadNotice, triggerScanAndReload };
}
