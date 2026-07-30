"""Deterministic PDF report builder for a tenant's shadow-AI inventory —
the export/audit artifact a compliance function actually files (for a board
pack, a DPIA annex, or an auditor's evidence request).

Design principles, taken straight from the month-pilot assessment's
findings so the exported artifact doesn't repeat the dashboard's honesty
gaps:

- Every headline number states its definition and denominator, and is
  computed from the very rows printed below it, so a reader can reconcile
  the summary against the table by hand ("every executive number must be
  reproducible from drill-down rows").
- The "high-risk" count spells out the union it represents (vendor OR scope
  OR assessed use-case), because "4 high-risk tools" otherwise means four
  different things.
- Grant semantics are labelled honestly: "accounts with observed grant",
  not "users"; "grant last observed", not "last seen" — a stale OAuth
  consent is not proof of active use.
- A coverage-and-limitations box sits directly under the title, stating
  what the data is and, just as importantly, what it does NOT prove.

Pure reportlab (no HTML/browser engine, no system libraries) — same
"boring, auditable, cross-platform" preference as the rest of the stack.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

_HIGH_RISK_TIERS = {"high", "unacceptable"}

# Sort severity so the most serious rows print first — mirrors the
# dashboard's ordering intent.
_SEVERITY = {"unclassified": 0, "low": 1, "minimal": 1, "medium": 2, "limited": 2, "high": 3, "unacceptable": 4}


@dataclass(frozen=True)
class ReportApp:
    display_name: str
    status: str  # "known" | "unknown"
    risk_level: str | None  # vendor risk from catalogue
    scope_risk_tier: str | None
    act_risk_tier: str | None
    user_count: int
    last_seen: datetime | None
    scope_risk_reasons: list[str] = field(default_factory=list)

    def is_high_risk(self) -> bool:
        # Identical union to the dashboard's StatsBar.isHighRisk, so the
        # PDF headline and the on-screen headline never disagree.
        return (
            self.risk_level == "high"
            or self.scope_risk_tier in _HIGH_RISK_TIERS
            or self.act_risk_tier in _HIGH_RISK_TIERS
        )

    def _severity_key(self) -> tuple[int, int]:
        worst = max(
            _SEVERITY.get(self.risk_level or "", 0),
            _SEVERITY.get(self.scope_risk_tier or "", 0),
            _SEVERITY.get(self.act_risk_tier or "", 0),
        )
        return (worst, self.user_count)


@dataclass(frozen=True)
class ComplianceSummary:
    recorded: bool
    notice_text: str | None = None
    employee_reps_consulted: bool = False
    consultation_date: date | None = None
    acknowledged_by: str | None = None


def _fmt_ts(value: datetime | None) -> str:
    if value is None:
        return "—"
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _tier_label(tier: str | None, empty: str) -> str:
    if not tier or tier == "unclassified":
        return empty
    return tier.capitalize()


def build_inventory_report_pdf(
    *,
    tenant_name: str,
    idp_type: str,
    apps: list[ReportApp],
    compliance: ComplianceSummary,
    org_units_suppressed: int,
    k_anonymity_threshold: int,
    data_as_of: datetime | None,
    generated_at: datetime | None = None,
) -> bytes:
    generated_at = generated_at or datetime.now(timezone.utc)
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        title=f"Shadow-AI Register — {tenant_name}",
        author="Shadow-AI Register",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=17, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9, leading=13, alignment=TA_LEFT)
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.HexColor("#5a5a63"))
    cell = ParagraphStyle("cell", parent=body, fontSize=8, leading=11)
    cell_bold = ParagraphStyle("cellb", parent=cell, fontName="Helvetica-Bold")

    known = [a for a in apps if a.status == "known"]
    unknown = [a for a in apps if a.status == "unknown"]
    high_risk = [a for a in apps if a.is_high_risk()]
    unassessed = [a for a in known if not a.act_risk_tier or a.act_risk_tier == "unclassified"]

    story: list = []

    # --- Title ---
    story.append(Paragraph("Shadow-AI Register — compliance report", h1))
    story.append(Paragraph(tenant_name, ParagraphStyle("org", parent=body, fontSize=11)))
    story.append(
        Paragraph(
            f"Generated {_fmt_ts(generated_at)} &nbsp;·&nbsp; Data as of latest scan: {_fmt_ts(data_as_of)} "
            f"&nbsp;·&nbsp; Source: {idp_type.title()} OAuth application grants",
            small,
        )
    )
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#c9c6bd")))

    # --- Coverage & limitations (states what this is NOT) ---
    story.append(Paragraph("Coverage &amp; limitations", h2))
    story.append(
        Paragraph(
            "This report lists third-party AI-related applications that hold an OAuth grant against the "
            f"organisation's {idp_type.title()} accounts, as observed in the most recent scan. It is a "
            "<b>discovery inventory, not proof of usage</b>: it does not establish that any AI feature was "
            "actually used, that a prompt was submitted, or that activity is recent — an OAuth consent can "
            "persist long after use stops. It does not capture AI used without an OAuth grant, via personal "
            "accounts, or embedded inside non-AI products. Counts are aggregate; per-department figures below "
            f"the k-anonymity threshold ({k_anonymity_threshold} accounts) are suppressed and reported only as "
            "a hidden-count total.",
            body,
        )
    )

    # --- Summary with explicit definitions ---
    story.append(Paragraph("Summary", h2))
    summary_rows = [
        ["Metric", "Value", "Definition"],
        [
            "AI-related applications discovered",
            str(len(apps)),
            f"{len(known)} matched the catalogue (known), {len(unknown)} did not (unknown).",
        ],
        [
            "High-risk applications",
            str(len(high_risk)),
            "Union: vendor risk is High, OR permission (scope) risk is High/Unacceptable, "
            "OR the assessed EU AI Act use-case tier is High/Unacceptable.",
        ],
        [
            "Awaiting use-case assessment",
            str(len(unassessed)),
            "Known applications with no EU AI Act use-case assessment recorded yet.",
        ],
        [
            "Departments hidden (k-anonymity)",
            str(org_units_suppressed),
            f"Per-department breakdowns with fewer than {k_anonymity_threshold} accounts, suppressed to "
            "avoid identifying individuals.",
        ],
    ]
    summary_tbl = Table(
        [[Paragraph(c, cell_bold if i == 0 else (cell_bold if j == 0 else cell)) for j, c in enumerate(row)]
         for i, row in enumerate(summary_rows)],
        colWidths=[52 * mm, 18 * mm, None],
    )
    summary_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f5130")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d8d5cc")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 1), (1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f3ee")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(summary_tbl)

    # --- Compliance notice / consultation attestation ---
    story.append(Paragraph("Employee notice &amp; consultation", h2))
    if not compliance.recorded:
        story.append(
            Paragraph(
                "<b>No employee notice/consultation record is on file.</b> Under Arbeidsmiljøloven §9-1/§9-2 "
                "employees must be informed, and employee representatives consulted, before deploying a "
                "monitoring-adjacent tool. Scanning is blocked until a record exists.",
                body,
            )
        )
    else:
        consulted = "Yes" if compliance.employee_reps_consulted else "No"
        story.append(
            Paragraph(
                f"Employee representatives consulted: <b>{consulted}</b> &nbsp;·&nbsp; "
                f"Consultation date: <b>{compliance.consultation_date or '—'}</b> &nbsp;·&nbsp; "
                f"Acknowledged by: <b>{compliance.acknowledged_by or '—'}</b>",
                body,
            )
        )
        if compliance.notice_text:
            story.append(Paragraph(f"Notice: {compliance.notice_text}", small))
        if not compliance.employee_reps_consulted:
            story.append(
                Paragraph(
                    "⚠ This record was saved WITHOUT confirming employee-representative consultation. "
                    "It attests only that a record exists — not that consultation occurred.",
                    ParagraphStyle("warn", parent=small, textColor=colors.HexColor("#a34a1f")),
                )
            )

    # --- Application inventory table ---
    story.append(Paragraph("Application inventory", h2))
    header = [
        "Application",
        "Type",
        "Vendor risk",
        "Scope risk",
        "AI Act tier",
        "Accounts w/ grant",
        "Grant last observed",
    ]
    table_data = [[Paragraph(h, cell_bold) for h in header]]
    for app in sorted(apps, key=lambda a: a._severity_key(), reverse=True):
        table_data.append(
            [
                Paragraph(app.display_name, cell),
                Paragraph(app.status.capitalize(), cell),
                Paragraph(_tier_label(app.risk_level, "Unrated"), cell),
                Paragraph(_tier_label(app.scope_risk_tier, "—"), cell),
                Paragraph(_tier_label(app.act_risk_tier, "Not assessed"), cell),
                Paragraph(str(app.user_count), cell),
                Paragraph(_fmt_ts(app.last_seen), cell),
            ]
        )
    if len(table_data) == 1:
        story.append(Paragraph("No applications discovered yet.", small))
    else:
        inv = Table(
            table_data,
            colWidths=[42 * mm, 16 * mm, 20 * mm, 20 * mm, 22 * mm, 22 * mm, None],
            repeatRows=1,
        )
        inv.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f5130")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d8d5cc")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f3ee")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(inv)

    # --- High-risk reconciliation detail (ties the headline count to rows) ---
    if high_risk:
        story.append(Paragraph("Why each high-risk application is flagged", h2))
        for app in sorted(high_risk, key=lambda a: a._severity_key(), reverse=True):
            reasons = []
            if app.risk_level == "high":
                reasons.append("vendor rated high risk")
            if app.scope_risk_tier in _HIGH_RISK_TIERS:
                sr = "; ".join(app.scope_risk_reasons) if app.scope_risk_reasons else "elevated permissions granted"
                reasons.append(f"permission risk {app.scope_risk_tier} ({sr})")
            if app.act_risk_tier in _HIGH_RISK_TIERS:
                reasons.append(f"assessed EU AI Act use-case tier {app.act_risk_tier}")
            story.append(Paragraph(f"<b>{app.display_name}</b> — {'; '.join(reasons)}.", small))

    # --- Footer / methodology ---
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#c9c6bd")))
    story.append(
        Paragraph(
            "Automatic, deterministic classification — not a legal conclusion. Vendor risk comes from the "
            "internal catalogue; permission (scope) risk from the granted OAuth scopes; the EU AI Act tier "
            "from a recorded human use-case assessment. Verify before relying on any single figure.",
            small,
        )
    )

    doc.build(story)
    return buf.getvalue()
