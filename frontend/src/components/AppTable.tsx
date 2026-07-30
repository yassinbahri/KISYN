import { KeyboardEvent, useEffect, useState } from "react";
import { DiscoveredApp, Inventory } from "../api";
import { AppRow } from "./AppRow";

// Persist the view (tab/filter/sort) across reloads so a mid-review refresh
// doesn't reset the analyst's place. sessionStorage, not localStorage, so it
// clears when the tab closes and never lingers on a shared workstation.
const VIEW_STATE_KEY = "shadowai.viewState";
type ViewState = { tab: Tab; query: string; sortKey: SortKey; sortDir: SortDir };
function loadViewState(): Partial<ViewState> {
  try {
    return JSON.parse(sessionStorage.getItem(VIEW_STATE_KEY) ?? "{}") as Partial<ViewState>;
  } catch {
    return {};
  }
}

type SortKey = "name" | "risk" | "act" | "scope" | "users" | "last_seen";
type SortDir = "asc" | "desc";
type Tab = "known" | "unknown" | "retired";

const SEVERITY: Record<string, number> = {
  unclassified: 0,
  low: 1,
  minimal: 1,
  medium: 2,
  limited: 2,
  high: 3,
  unacceptable: 4,
};

function severityOf(tier: string | null | undefined): number {
  if (!tier) return 0;
  return SEVERITY[tier] ?? 0;
}

function compare(a: DiscoveredApp, b: DiscoveredApp, key: SortKey): number {
  switch (key) {
    case "name":
      return a.display_name.localeCompare(b.display_name);
    case "risk":
      return severityOf(a.risk_level) - severityOf(b.risk_level);
    case "act":
      return severityOf(a.act_risk_tier) - severityOf(b.act_risk_tier);
    case "scope":
      return severityOf(a.scope_risk_tier) - severityOf(b.scope_risk_tier);
    case "users":
      return a.user_count - b.user_count;
    case "last_seen":
      return new Date(a.last_seen).getTime() - new Date(b.last_seen).getTime();
  }
}

function SortableHeader({
  label,
  sortKey,
  activeKey,
  dir,
  onSort,
  numeric,
}: {
  label: string;
  sortKey: SortKey;
  activeKey: SortKey;
  dir: SortDir;
  onSort: (key: SortKey) => void;
  numeric?: boolean;
}) {
  const active = sortKey === activeKey;
  const ariaSort = active ? (dir === "asc" ? "ascending" : "descending") : "none";
  return (
    <th scope="col" className={numeric ? "numeric-header" : undefined} aria-sort={ariaSort}>
      <button
        type="button"
        className={`sort-header ${active ? "sort-header-active" : ""}`}
        onClick={() => onSort(sortKey)}
      >
        {label}
        <span className="sort-arrow" aria-hidden="true">
          {active ? (dir === "asc" ? "↑" : "↓") : ""}
        </span>
      </button>
    </th>
  );
}

const TABS: { key: Tab; label: string }[] = [
  { key: "known", label: "Known" },
  { key: "unknown", label: "Unknown" },
  // Apps a later scan stopped finding. Separate tab, not mixed into the two
  // above, so the headline counts only ever describe live exposure.
  { key: "retired", label: "No longer granted" },
];

export function AppTable({
  inventory,
  tenantId,
  apiKey,
  onAssessed,
}: {
  inventory: Inventory;
  tenantId: string;
  apiKey: string;
  onAssessed: () => void;
}) {
  const saved = loadViewState();
  const [tab, setTab] = useState<Tab>(saved.tab ?? "known");
  const [query, setQuery] = useState(saved.query ?? "");
  const [sortKey, setSortKey] = useState<SortKey>(saved.sortKey ?? "last_seen");
  const [sortDir, setSortDir] = useState<SortDir>(saved.sortDir ?? "desc");

  useEffect(() => {
    sessionStorage.setItem(VIEW_STATE_KEY, JSON.stringify({ tab, query, sortKey, sortDir }));
  }, [tab, query, sortKey, sortDir]);

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("desc");
    }
  }

  function onTabKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const currentIndex = TABS.findIndex((t) => t.key === tab);
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % TABS.length;
    else if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + TABS.length) % TABS.length;
    else if (event.key === "Home") nextIndex = 0;
    else if (event.key === "End") nextIndex = TABS.length - 1;
    if (nextIndex === null) return;
    event.preventDefault();
    const nextTab = TABS[nextIndex].key;
    setTab(nextTab);
    document.getElementById(`tab-${nextTab}`)?.focus();
  }

  const apps = inventory[tab] ?? [];
  const filtered = query.trim()
    ? apps.filter((a) => a.display_name.toLowerCase().includes(query.trim().toLowerCase()))
    : apps;
  const sorted = [...filtered].sort((a, b) => (sortDir === "asc" ? compare(a, b, sortKey) : -compare(a, b, sortKey)));

  return (
    <section className="panel inventory-panel">
      <div className="inventory-panel-header">
        <div className="tab-group" role="tablist" aria-label="Tool inventory" onKeyDown={onTabKeyDown}>
          {TABS.map(({ key, label }) => (
            <button
              key={key}
              id={`tab-${key}`}
              type="button"
              role="tab"
              aria-selected={tab === key}
              aria-controls="inventory-tabpanel"
              tabIndex={tab === key ? 0 : -1}
              className={`tab ${tab === key ? "tab-active" : ""}`}
              onClick={() => setTab(key)}
            >
              {label} <span className="tab-count">{inventory[key].length}</span>
            </button>
          ))}
        </div>
        <input
          className="inventory-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter by name…"
          aria-label="Filter tools by name"
        />
      </div>

      <div id="inventory-tabpanel" role="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === "retired" && sorted.length > 0 && (
          <p className="table-note">
            These tools were discovered in an earlier scan but the latest scan no longer
            finds any grant for them — every account has disconnected them, or an admin
            revoked access. They are excluded from the counts above and from the PDF
            export, and kept here so a past decision stays traceable.
          </p>
        )}
        {sorted.length === 0 ? (
          <p className="empty-state">
            {apps.length === 0
              ? tab === "known"
                ? "No known AI tools discovered yet."
                : tab === "unknown"
                  ? "No unclassified tools — everything discovered matches the catalogue."
                  : "No tools have been dropped since the first scan."
              : "No tools match that filter."}
          </p>
        ) : (
          <div className="table-scroll">
            <table className="inventory-table">
              <caption className="visually-hidden">
                {TABS.find((t) => t.key === tab)?.label} AI tools, {sorted.length} shown
              </caption>
              <thead>
                <tr>
                  <SortableHeader label="Tool" sortKey="name" activeKey={sortKey} dir={sortDir} onSort={toggleSort} />
                  <th scope="col">Vendor risk</th>
                  <th scope="col">AI Act tier</th>
                  <th scope="col">Scope risk</th>
                  {/* Honest labels: a grant is not proof of use. These are
                      accounts that hold an OAuth grant, and the scan time the
                      grant was last observed — not confirmed active usage. */}
                  <SortableHeader
                    label="Accounts w/ grant"
                    sortKey="users"
                    activeKey={sortKey}
                    dir={sortDir}
                    onSort={toggleSort}
                    numeric
                  />
                  <SortableHeader
                    label="Grant last observed"
                    sortKey="last_seen"
                    activeKey={sortKey}
                    dir={sortDir}
                    onSort={toggleSort}
                    numeric
                  />
                </tr>
              </thead>
              <tbody>
                {sorted.map((app) => (
                  <AppRow
                    key={app.app_identifier}
                    app={app}
                    tenantId={tenantId}
                    apiKey={apiKey}
                    onAssessed={onAssessed}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
