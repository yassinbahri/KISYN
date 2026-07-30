import { PublicClientApplication } from "@azure/msal-browser";

const clientId = import.meta.env.VITE_ENTRA_CLIENT_ID as string | undefined;
const authority = import.meta.env.VITE_ENTRA_AUTHORITY as string | undefined;
const redirectUri = (import.meta.env.VITE_ENTRA_REDIRECT_URI as string | undefined) ?? window.location.origin;

// SSO is only offered when the deployment is configured for it; otherwise the
// dashboard falls back to the legacy API-key login. This lets the same build
// run with or without Entra.
export const ssoConfigured = Boolean(clientId && authority);

let instance: PublicClientApplication | null = null;

async function getInstance(): Promise<PublicClientApplication> {
  if (!ssoConfigured) throw new Error("Entra SSO is not configured");
  if (!instance) {
    instance = new PublicClientApplication({
      auth: { clientId: clientId!, authority: authority!, redirectUri },
      // sessionStorage, not localStorage: MSAL's cache clears on tab close,
      // and our own bearer credential lives in an httpOnly cookie, never JS.
      cache: { cacheLocation: "sessionStorage" },
    });
    await instance.initialize();
  }
  return instance;
}

/** Opens the Microsoft sign-in popup and returns the raw ID token to hand to
 *  the backend's /auth/session. Never persists a bearer token in the browser. */
export async function acquireIdToken(): Promise<string> {
  const msal = await getInstance();
  const result = await msal.loginPopup({ scopes: ["openid", "profile", "email"] });
  if (!result.idToken) throw new Error("no ID token returned from Microsoft");
  return result.idToken;
}

export async function msalSignOut(): Promise<void> {
  if (!ssoConfigured || !instance) return;
  const accounts = instance.getAllAccounts();
  instance.setActiveAccount(accounts[0] ?? null);
  // Clear MSAL's local cache without a full Microsoft redirect (the app's own
  // session is what actually gates access, and it's cleared server-side).
  await instance.clearCache();
}
