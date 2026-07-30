from typing import Literal

ActRiskTier = Literal["unacceptable", "high", "limited", "minimal", "unclassified"]

# EU AI Act Annex III-style use cases. The Act's risk tiers describe *uses*,
# not vendor apps (see Project.md section 8) — this maps how an organisation
# actually uses a discovered tool to the tier that use implies, deterministically.
USE_CASE_TAGS = (
    "employee_monitoring",
    "hr_recruitment",
    "credit_scoring",
    "biometric",
    "law_enforcement",
    "education_access",
    "critical_infrastructure",
    "customer_facing",
    "general_productivity",
    "none_of_above",
)

_HIGH_RISK_TAGS = {
    "employee_monitoring",
    "hr_recruitment",
    "credit_scoring",
    "biometric",
    "law_enforcement",
    "education_access",
    "critical_infrastructure",
}

_LIMITED_RISK_TAGS = {"customer_facing"}

_MINIMAL_RISK_TAGS = {"general_productivity", "none_of_above"}


def classify(tags: set[str]) -> ActRiskTier:
    """Deterministic, no ML: any high-risk tag dominates; otherwise limited;
    otherwise minimal if only minimal-risk tags are present; otherwise
    unclassified (no tags assessed yet)."""
    if not tags:
        return "unclassified"
    if tags & _HIGH_RISK_TAGS:
        return "high"
    if tags & _LIMITED_RISK_TAGS:
        return "limited"
    if tags & _MINIMAL_RISK_TAGS:
        return "minimal"
    return "unclassified"
