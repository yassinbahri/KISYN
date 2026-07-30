import { useEffect, useState } from "react";

const STORAGE_KEY = "shadowai.credentials";

export interface StoredCredentials {
  tenantId: string;
  apiKey: string;
}

function load(): StoredCredentials {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { tenantId: "", apiKey: "" };
    return JSON.parse(raw) as StoredCredentials;
  } catch {
    return { tenantId: "", apiKey: "" };
  }
}

export function useStoredCredentials(): [StoredCredentials, (next: StoredCredentials) => void] {
  const [credentials, setCredentials] = useState<StoredCredentials>(load);

  useEffect(() => {
    // Never leave an empty/cleared credential object behind — remove the key
    // entirely so no bearer secret lingers in localStorage (esp. in SSO mode,
    // where auth lives in an httpOnly cookie, never in JS-readable storage).
    if (!credentials.tenantId && !credentials.apiKey) {
      localStorage.removeItem(STORAGE_KEY);
    } else {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(credentials));
    }
  }, [credentials]);

  return [credentials, setCredentials];
}
