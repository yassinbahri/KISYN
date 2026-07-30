import { FormEvent, useEffect, useState } from "react";
import { ApiError, DiscoveredApp, USE_CASE_TAGS, getAssessment, submitAssessment } from "../api";
import { formatTagLabel } from "../lib/format";

export function AssessmentForm({
  app,
  tenantId,
  apiKey,
  onAssessed,
}: {
  app: DiscoveredApp;
  tenantId: string;
  apiKey: string;
  onAssessed: () => void;
}) {
  const [tags, setTags] = useState<string[]>([]);
  const [assessedBy, setAssessedBy] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [existing, setExisting] = useState<{ assessed_by: string; updated_at: string } | null>(null);

  // Load any prior assessment so reopening the form shows what was saved
  // (tags, assessor, notes) instead of a blank form — otherwise a reviewer
  // can't see or safely edit the existing decision, and re-saving silently
  // wipes it. Fixes the P1 "saved assessment evidence disappears" bug.
  useEffect(() => {
    let cancelled = false;
    getAssessment(tenantId, apiKey, app.id)
      .then((prior) => {
        if (cancelled || !prior) return;
        setTags(prior.use_case_tags);
        setAssessedBy(prior.assessed_by);
        setNotes(prior.notes);
        setExisting({ assessed_by: prior.assessed_by, updated_at: prior.updated_at });
      })
      .catch(() => {
        /* no prior assessment / fetch failed — leave the form empty */
      });
    return () => {
      cancelled = true;
    };
  }, [tenantId, apiKey, app.id]);

  function toggleTag(tag: string) {
    setTags((current) => (current.includes(tag) ? current.filter((t) => t !== tag) : [...current, tag]));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setFormError(null);
    try {
      await submitAssessment(tenantId, apiKey, app.id, {
        use_case_tags: tags,
        assessed_by: assessedBy,
        notes,
      });
      onAssessed();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not save the assessment.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="detail-card assessment-form" onSubmit={handleSubmit}>
      <h3 className="detail-card-title">Use-case assessment</h3>
      <p className="detail-card-hint">
        How is <strong>{app.display_name}</strong> actually used here? This maps to the EU AI Act risk
        tier — separate from the vendor's general risk rating.
      </p>
      {existing && (
        <p className="detail-card-hint">
          Last assessed by <strong>{existing.assessed_by}</strong> on{" "}
          {new Date(existing.updated_at).toLocaleString()}. Editing will update that record.
        </p>
      )}
      <fieldset className="use-case-tags">
        <legend className="visually-hidden">Use-case tags</legend>
        {USE_CASE_TAGS.map((tag) => (
          <label key={tag} className="use-case-tag">
            <input type="checkbox" checked={tags.includes(tag)} onChange={() => toggleTag(tag)} />
            {formatTagLabel(tag)}
          </label>
        ))}
      </fieldset>
      <div className="detail-form-fields">
        <label>
          Assessed by
          <input
            value={assessedBy}
            onChange={(e) => setAssessedBy(e.target.value)}
            placeholder="you@acme.example"
            required
          />
        </label>
        <label>
          Notes (optional)
          <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="context for this assessment" />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? "Saving…" : "Save assessment"}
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
