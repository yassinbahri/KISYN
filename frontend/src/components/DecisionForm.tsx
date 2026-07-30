import { FormEvent, useState } from "react";
import { ApiError, DECISION_STATES, Decision, DiscoveredApp, submitDecision } from "../api";
import { formatTagLabel } from "../lib/format";

export function DecisionForm({
  app,
  tenantId,
  apiKey,
  onDecided,
}: {
  app: DiscoveredApp;
  tenantId: string;
  apiKey: string;
  onDecided: () => void;
}) {
  const current = app.decision;
  const [state, setState] = useState(current?.state ?? "undecided");
  const [owner, setOwner] = useState(current?.owner ?? "");
  const [dueDate, setDueDate] = useState(current?.due_date ?? "");
  const [exceptionNote, setExceptionNote] = useState(current?.exception_note ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setFormError(null);
    try {
      await submitDecision(tenantId, apiKey, app.id, {
        state,
        owner: owner || null,
        due_date: dueDate || null,
        exception_note: exceptionNote || null,
      });
      onDecided();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not save the decision.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="detail-card decision-form" onSubmit={handleSubmit}>
      <h3 className="detail-card-title">Governance decision</h3>
      <p className="detail-card-hint">
        Who owns this, what have we decided, and by when? Separate from the risk signals — this is the
        action.
      </p>
      {current && (
        <p className="detail-card-hint">
          Last set by <strong>{current.decided_by ?? "—"}</strong> on{" "}
          {new Date(current.updated_at).toLocaleString()}.
          {current.overdue && <span className="decision-overdue"> · Overdue</span>}
        </p>
      )}
      <div className="detail-form-fields">
        <label>
          Decision
          <select value={state} onChange={(e) => setState(e.target.value)}>
            {DECISION_STATES.map((s) => (
              <option key={s} value={s}>
                {formatTagLabel(s)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Owner
          <input value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="accountable person" />
        </label>
        <label>
          Due date
          <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        </label>
        <label>
          Exception note (if allowed despite risk)
          <input
            value={exceptionNote}
            onChange={(e) => setExceptionNote(e.target.value)}
            placeholder="justification"
          />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? "Saving…" : "Save decision"}
        </button>
      </div>
      {formError && (
        <p className="error-banner" role="alert">
          {formError}
        </p>
      )}
    </form>
  );
}

// Small inline badge for the row, so the decision state is visible without expanding.
export function DecisionBadge({ decision }: { decision: Decision | null }) {
  if (!decision || decision.state === "undecided") {
    return <span className="decision-badge decision-undecided">Undecided</span>;
  }
  const cls =
    decision.state === "approved" || decision.state === "tolerated"
      ? "decision-ok"
      : decision.state === "blocked"
        ? "decision-blocked"
        : decision.state === "exception_granted"
          ? "decision-exception"
          : "decision-review";
  return (
    <span className={`decision-badge ${cls}`}>
      {formatTagLabel(decision.state)}
      {decision.overdue && <span className="decision-overdue"> · overdue</span>}
    </span>
  );
}
