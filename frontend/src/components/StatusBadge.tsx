import { formatTagLabel } from "../lib/format";

type Status = "good" | "warning" | "serious" | "critical" | "neutral";

// Maps every tier value used across the three independent risk signals
// (vendor risk, scope risk, AI Act tier) onto one reserved 4-step status
// scale, so "high" vendor risk and "unacceptable" AI Act risk read at
// different severities instead of sharing one visual weight.
const STATUS_BY_TIER: Record<string, Status> = {
  low: "good",
  minimal: "good",
  medium: "warning",
  limited: "warning",
  high: "serious",
  unacceptable: "critical",
};

function resolveStatus(tier: string | null | undefined): Status {
  if (!tier) return "neutral";
  return STATUS_BY_TIER[tier] ?? "neutral";
}

// A tier is "empty" when there is no value yet, or the value is the
// placeholder the backend uses before anything has been assessed/computed.
function isEmpty(tier: string | null | undefined): boolean {
  return !tier || tier === "unclassified";
}

export function StatusBadge({
  tier,
  emptyLabel,
}: {
  tier: string | null | undefined;
  // When set, an empty tier renders as a visually distinct "awaiting
  // action" pill (dashed, muted) with this label instead of a solid grey
  // "unclassified" badge. Used for signals that are empty *by design until
  // a human acts* — the AI Act tier is blank until the use-case assessment
  // is filled in — so a fresh scan's column of blanks reads as "these need
  // your attention", not as broken or missing data.
  emptyLabel?: string;
}) {
  if (emptyLabel && isEmpty(tier)) {
    return <span className="status-badge status-unassessed">{emptyLabel}</span>;
  }
  const status = resolveStatus(tier);
  const label = tier ?? "unclassified";
  return <span className={`status-badge status-${status}`}>{formatTagLabel(label)}</span>;
}
