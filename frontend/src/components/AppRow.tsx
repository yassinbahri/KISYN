import { useState } from "react";
import { DiscoveredApp, OrgUnitBreakdown } from "../api";
import { formatTimestamp } from "../lib/format";
import { AssessmentForm } from "./AssessmentForm";
import { DecisionBadge, DecisionForm } from "./DecisionForm";
import { EnrichmentPanel } from "./EnrichmentPanel";
import { StatusBadge } from "./StatusBadge";

function OrgUnitBreakdownList({ orgUnits }: { orgUnits: OrgUnitBreakdown[] }) {
  return (
    <ul className="org-unit-list">
      {orgUnits.map((ou) => (
        <li key={ou.org_unit}>
          <span className="org-unit-name">{ou.org_unit}</span>
          <span className="org-unit-count">{ou.user_count} users</span>
        </li>
      ))}
    </ul>
  );
}

export function AppRow({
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
  const [expanded, setExpanded] = useState(false);
  const detailId = `app-detail-${app.app_identifier.replace(/[^a-zA-Z0-9_-]/g, "-")}`;

  return (
    <>
      <tr
        className={[expanded ? "row-expanded" : "", app.absent_since ? "row-retired" : ""]
          .filter(Boolean)
          .join(" ")}
      >
        <td>
          <button
            type="button"
            className="row-expand-toggle"
            onClick={() => setExpanded((v) => !v)}
            aria-expanded={expanded}
            aria-controls={detailId}
          >
            <span className={`row-expand-chevron ${expanded ? "row-expand-chevron-open" : ""}`} aria-hidden="true">
              ▸
            </span>
            {app.display_name}
          </button>
          {app.absent_since && (
            <p className="retired-note">
              No grant found since {formatTimestamp(app.absent_since)}
            </p>
          )}
          {app.possible_match && (
            <p className="possible-match-note">
              Possible match: {app.possible_match.catalog_entry_name} ({Math.round(app.possible_match.score)}%
              confidence)
            </p>
          )}
          <DecisionBadge decision={app.decision} />
        </td>
        <td>
          <StatusBadge tier={app.risk_level} emptyLabel="Unrated" />
        </td>
        <td>
          {/* Blank until a human fills the use-case assessment in the
              expanded row — show it as an explicit call to act, not a grey
              "unclassified" that reads like missing data. */}
          <StatusBadge tier={app.act_risk_tier} emptyLabel="Not assessed" />
        </td>
        <td>
          <StatusBadge tier={app.scope_risk_tier} />
        </td>
        <td className="numeric-cell">{app.user_count}</td>
        <td className="numeric-cell">{formatTimestamp(app.last_seen)}</td>
      </tr>
      {expanded && (
        <tr className="expanded-row" id={detailId}>
          <td colSpan={6}>
            <div className="detail-grid">
              <div className="detail-card">
                <h3 className="detail-card-title">Details</h3>
                <dl className="detail-meta">
                  <dt>First seen</dt>
                  <dd>{formatTimestamp(app.first_seen)}</dd>
                  <dt>Last seen</dt>
                  <dd>{formatTimestamp(app.last_seen)}</dd>
                  {app.absent_since && (
                    <>
                      <dt>No longer granted since</dt>
                      <dd>{formatTimestamp(app.absent_since)}</dd>
                    </>
                  )}
                  <dt>Identifier</dt>
                  <dd className="mono">{app.app_identifier}</dd>
                </dl>
                {app.scope_risk_reasons.length > 0 && (
                  <p className="scope-risk-reasons">
                    <strong>Why this scope risk:</strong> {app.scope_risk_reasons.join("; ")}
                  </p>
                )}
                {app.vendor_risk_source && (
                  <p className="vendor-risk-source">
                    Vendor risk from <strong>{app.vendor_risk_source.source}</strong> · category{" "}
                    {app.vendor_risk_source.category} · residency: {app.vendor_risk_source.data_residency}. Not a
                    live per-tenant assessment.
                  </p>
                )}
              </div>

              {app.org_units.length > 0 && (
                <div className="detail-card">
                  <h3 className="detail-card-title">Department breakdown</h3>
                  <OrgUnitBreakdownList orgUnits={app.org_units} />
                </div>
              )}

              {app.status === "unknown" && <EnrichmentPanel app={app} tenantId={tenantId} apiKey={apiKey} />}

              <AssessmentForm app={app} tenantId={tenantId} apiKey={apiKey} onAssessed={onAssessed} />

              <DecisionForm app={app} tenantId={tenantId} apiKey={apiKey} onDecided={onAssessed} />
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
