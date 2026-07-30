import { useEffect, useState } from "react";
import {
  ApiError,
  DiscoveredApp,
  EnrichmentSuggestion,
  getConfig,
  getEnrichment,
  reviewEnrichment,
  triggerEnrichment,
} from "../api";

export function EnrichmentPanel({ app, tenantId, apiKey }: { app: DiscoveredApp; tenantId: string; apiKey: string }) {
  const [suggestion, setSuggestion] = useState<EnrichmentSuggestion | null | undefined>(undefined);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enrichmentEnabled, setEnrichmentEnabled] = useState<boolean | null>(null);

  useEffect(() => {
    getConfig().then((c) => setEnrichmentEnabled(c.enrichment_enabled));
    getEnrichment(tenantId, apiKey, app.id)
      .then(setSuggestion)
      .catch(() => setSuggestion(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [app.id]);

  async function handleEnrich() {
    setLoading(true);
    setError(null);
    try {
      setSuggestion(await triggerEnrichment(tenantId, apiKey, app.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not run enrichment.");
    } finally {
      setLoading(false);
    }
  }

  async function handleReview(status: "approved" | "rejected") {
    setError(null);
    try {
      setSuggestion(await reviewEnrichment(tenantId, apiKey, app.id, { status, reviewed_by: "dashboard-user" }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the review.");
    }
  }

  return (
    <div className="detail-card enrichment-panel">
      <h3 className="detail-card-title">AI-assisted dossier</h3>
      <p className="detail-card-hint">
        Reads only this vendor's public homepage, on a locally-hosted model — nothing leaves the EEA. It
        never changes this app's classification automatically.
      </p>
      {!suggestion &&
        (enrichmentEnabled === false ? (
          <p className="detail-card-hint enrichment-disabled">
            Local-AI enrichment isn't enabled on this deployment.
          </p>
        ) : (
          <button type="button" onClick={handleEnrich} disabled={loading || enrichmentEnabled === null}>
            {loading ? "Enriching…" : "Enrich with local AI"}
          </button>
        ))}
      {suggestion && (
        <div className="enrichment-result">
          <dl>
            <dt>Suggested name</dt>
            <dd>{suggestion.suggested_name ?? "—"}</dd>
            <dt>Suggested vendor</dt>
            <dd>{suggestion.suggested_vendor ?? "—"}</dd>
            <dt>Category</dt>
            <dd>{suggestion.suggested_category ?? "—"}</dd>
            <dt>Confidence</dt>
            <dd>{Math.round(suggestion.confidence * 100)}%</dd>
            {suggestion.risk_indicators.length > 0 && (
              <>
                <dt>Risk indicators</dt>
                <dd>{suggestion.risk_indicators.join(", ")}</dd>
              </>
            )}
          </dl>
          {suggestion.status === "pending" ? (
            <div className="detail-form-fields">
              <button type="button" onClick={() => handleReview("approved")}>
                Approve
              </button>
              <button type="button" className="button-ghost" onClick={() => handleReview("rejected")}>
                Reject
              </button>
              <button type="button" className="button-ghost" onClick={handleEnrich} disabled={loading}>
                {loading ? "Re-enriching…" : "Re-run"}
              </button>
            </div>
          ) : (
            <p className="enrichment-review-status">
              Marked <strong>{suggestion.status}</strong> by {suggestion.reviewed_by}.
            </p>
          )}
        </div>
      )}
      {error && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
