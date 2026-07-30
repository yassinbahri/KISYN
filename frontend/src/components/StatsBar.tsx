import { DiscoveredApp, Inventory } from "../api";

function isHighRisk(app: DiscoveredApp): boolean {
  return (
    app.risk_level === "high" ||
    app.scope_risk_tier === "high" ||
    app.scope_risk_tier === "unacceptable" ||
    app.act_risk_tier === "high" ||
    app.act_risk_tier === "unacceptable"
  );
}

interface Stat {
  label: string;
  value: number;
  tone: "neutral" | "serious" | "muted";
  hint?: string;
}

export function StatsBar({ inventory }: { inventory: Inventory }) {
  const allApps = [...inventory.known, ...inventory.unknown];
  const highRiskCount = allApps.filter(isHighRisk).length;
  const unassessedCount = inventory.known.filter((a) => a.act_risk_tier === "unclassified").length;

  const stats: Stat[] = [
    { label: "Known tools", value: inventory.known.length, tone: "neutral" },
    { label: "Unknown tools", value: inventory.unknown.length, tone: "neutral" },
    {
      label: "High risk",
      value: highRiskCount,
      tone: highRiskCount > 0 ? "serious" : "neutral",
      // Spell out the roll-up so "N high risk" isn't ambiguous — it's a
      // union across three independent signals, not one thing.
      hint: "Counts an app where vendor risk is High, OR permission (scope) risk is High/Unacceptable, OR the assessed EU AI Act use-case tier is High/Unacceptable.",
    },
    { label: "Unassessed", value: unassessedCount, tone: unassessedCount > 0 ? "muted" : "neutral" },
  ];

  return (
    <div className="stats-bar">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className={`stat-tile stat-tile-${stat.tone}`}
          title={stat.hint}
          aria-label={stat.hint ? `${stat.label}: ${stat.value}. ${stat.hint}` : undefined}
        >
          <span className="stat-tile-value">{stat.value}</span>
          <span className="stat-tile-label">
            {stat.label}
            {stat.hint && (
              <span className="stat-tile-info" aria-hidden="true" title={stat.hint}>
                {" ⓘ"}
              </span>
            )}
          </span>
        </div>
      ))}
      {inventory.org_units_suppressed > 0 && (
        <div className="stat-tile stat-tile-muted">
          <span className="stat-tile-value">{inventory.org_units_suppressed}</span>
          <span className="stat-tile-label">Depts. hidden (k-anonymity)</span>
        </div>
      )}
    </div>
  );
}
