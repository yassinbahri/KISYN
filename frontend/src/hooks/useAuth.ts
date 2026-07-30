import { useCallback, useEffect, useState } from "react";
import { ApiError, Session, createSession, getMe, logoutSession } from "../api";
import { acquireIdToken, msalSignOut, ssoConfigured } from "../lib/msal";
import { StoredCredentials, useStoredCredentials } from "./useStoredCredentials";

export interface AuthState {
  ssoConfigured: boolean;
  ready: boolean; // finished the initial /auth/me check (SSO mode)
  // Resolved access, whichever mode: tenantId is always set when usable.
  tenantId: string;
  apiKey: string; // "" in SSO mode — the cookie carries auth instead
  session: Session | null; // the named user, when signed in via SSO
  signInError: string | null;
  signingIn: boolean;
  signIn: () => Promise<void>;
  signOut: () => Promise<void>;
  setApiKeyCredentials: (next: StoredCredentials) => void; // legacy fallback
}

export function useAuth(): AuthState {
  const [credentials, setApiKeyCredentials] = useStoredCredentials();
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(!ssoConfigured);
  const [signingIn, setSigningIn] = useState(false);
  const [signInError, setSignInError] = useState<string | null>(null);

  // On load in SSO mode, ask the server whether we already have a valid
  // session cookie (survives reload without any token in JS).
  useEffect(() => {
    if (!ssoConfigured) return;
    // Purge any legacy API key from localStorage — under SSO the only
    // credential is the httpOnly cookie, never a JS-readable bearer token.
    setApiKeyCredentials({ tenantId: "", apiKey: "" });
    getMe()
      .then(setSession)
      .catch(() => setSession(null))
      .finally(() => setReady(true));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const signIn = useCallback(async () => {
    setSigningIn(true);
    setSignInError(null);
    try {
      const idToken = await acquireIdToken();
      setSession(await createSession(idToken));
    } catch (err) {
      setSignInError(
        err instanceof ApiError ? err.message : err instanceof Error ? err.message : "Sign-in failed.",
      );
    } finally {
      setSigningIn(false);
    }
  }, []);

  const signOut = useCallback(async () => {
    await logoutSession();
    await msalSignOut();
    setSession(null);
  }, []);

  if (ssoConfigured) {
    return {
      ssoConfigured: true,
      ready,
      tenantId: session?.tenant_id ?? "",
      apiKey: "", // cookie-based; never a bearer token in JS/localStorage
      session,
      signInError,
      signingIn,
      signIn,
      signOut,
      setApiKeyCredentials,
    };
  }

  // Legacy API-key mode (SSO not configured for this deployment).
  return {
    ssoConfigured: false,
    ready: true,
    tenantId: credentials.tenantId,
    apiKey: credentials.apiKey,
    session: null,
    signInError: null,
    signingIn: false,
    signIn: async () => {},
    signOut: async () => setApiKeyCredentials({ tenantId: "", apiKey: "" }),
    setApiKeyCredentials,
  };
}
