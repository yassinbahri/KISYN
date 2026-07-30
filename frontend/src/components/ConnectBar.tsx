import { FormEvent, useEffect, useRef, useState } from "react";
import { StoredCredentials } from "../hooks/useStoredCredentials";

export function ConnectBar({
  credentials,
  onConnect,
  authOk,
}: {
  credentials: StoredCredentials;
  onConnect: (next: StoredCredentials) => void;
  // null = still verifying, true = an authenticated call succeeded,
  // false = credentials rejected. The chip must reflect this, not merely
  // that the fields are non-empty (the report's false-"Connected" P0).
  authOk: boolean | null;
}) {
  const hasCredentials = credentials.tenantId.trim() !== "" && credentials.apiKey.trim() !== "";
  const [editing, setEditing] = useState(!hasCredentials);
  const changeButtonRef = useRef<HTMLButtonElement>(null);
  const wasEditing = useRef(editing);

  useEffect(() => {
    if (wasEditing.current && !editing && hasCredentials) {
      changeButtonRef.current?.focus();
    }
    wasEditing.current = editing;
  }, [editing, hasCredentials]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    onConnect({
      tenantId: String(form.get("tenantId") ?? ""),
      apiKey: String(form.get("apiKey") ?? ""),
    });
    setEditing(false);
  }

  if (hasCredentials && !editing) {
    const state = authOk === false ? "rejected" : authOk === true ? "ok" : "checking";
    const label =
      state === "rejected" ? (
        <>Credentials rejected — check tenant &amp; key</>
      ) : state === "checking" ? (
        <>
          Verifying — tenant <code>{credentials.tenantId.slice(0, 8)}…</code>
        </>
      ) : (
        <>
          Connected — tenant <code>{credentials.tenantId.slice(0, 8)}…</code>
        </>
      );
    return (
      <div className={`connect-chip connect-chip-${state}`} role="status">
        <span className="connect-chip-dot" aria-hidden="true" />
        <span className="connect-chip-label">{label}</span>
        <button type="button" className="connect-chip-edit" ref={changeButtonRef} onClick={() => setEditing(true)}>
          Change
        </button>
      </div>
    );
  }

  return (
    <form className="connect-form" onSubmit={handleSubmit}>
      <label>
        Tenant ID
        <input name="tenantId" defaultValue={credentials.tenantId} placeholder="tenant UUID" />
      </label>
      <label>
        API key
        <input name="apiKey" defaultValue={credentials.apiKey} type="password" placeholder="tenant API key" />
      </label>
      <button type="submit">Connect</button>
      {hasCredentials && (
        <button type="button" className="connect-form-cancel" onClick={() => setEditing(false)}>
          Cancel
        </button>
      )}
    </form>
  );
}
