import { ScanRun } from "../api";
import { formatTimestamp } from "../lib/format";

function stat(scan: ScanRun, key: string): string {
  const v = scan.stats_json?.[key];
  return v === undefined || v === null ? "—" : String(v);
}

// The "data as of" marker + recent-run list the report asks for: the
// inventory shown is a materialised snapshot from the newest completed scan,
// and staleness/last-success are only legible if that timestamp is visible.
export function ScanHistoryPanel({ scans }: { scans: ScanRun[] }) {
  if (scans.length === 0) return null;
  const latestCompleted = scans.find((s) => s.status === "completed");

  return (
    <details className="scan-history">
      <summary>
        {latestCompleted ? (
          <>
            Data as of <strong>{formatTimestamp(latestCompleted.started_at)}</strong> · {scans.length} recent
            scan{scans.length === 1 ? "" : "s"}
          </>
        ) : (
          <>No completed scan yet · {scans.length} run(s)</>
        )}
      </summary>
      <table className="scan-history-table">
        <thead>
          <tr>
            <th scope="col">Started</th>
            <th scope="col">Status</th>
            <th scope="col">Apps</th>
            <th scope="col">Unknown</th>
            <th scope="col">Depts hidden</th>
          </tr>
        </thead>
        <tbody>
          {scans.map((s) => (
            <tr key={s.id}>
              <td>{formatTimestamp(s.started_at)}</td>
              <td className={s.status === "completed" ? "scan-ok" : s.status === "failed" ? "scan-failed" : ""}>
                {s.status}
              </td>
              <td className="numeric-cell">{stat(s, "apps_discovered")}</td>
              <td className="numeric-cell">{stat(s, "unknown_apps")}</td>
              <td className="numeric-cell">{stat(s, "org_units_suppressed")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}
