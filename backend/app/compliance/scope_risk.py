import re
from dataclasses import dataclass
from typing import Literal

ScopeRiskTier = Literal["low", "medium", "high", "unclassified"]

# Keyword -> (tier, human-readable reason). Matched case-insensitively as a
# whole word/phrase (word-boundary, not bare substring — "mail" must not
# match inside "email") against each granted scope string, so this works for
# Google's URL-style scopes (".../auth/gmail.readonly"), Entra/Graph
# name-style scopes ("Mail.Read"), AND GitHub's colon-style scopes
# ("read:org"). Deterministic, no ML — same philosophy as the catalogue
# matcher.
#
# Coverage note: originally this vocabulary only understood Google Workspace
# and Entra scopes, so a genuinely dangerous GitHub grant (`repo` = full
# read/write to all private source) scored "unclassified", and a Google
# org-wide directory read (`admin.directory.user.readonly` = every
# employee's profile) scored only "low" because nothing but openid/email/
# profile matched. Both are exactly the grants a shadow-AI *compliance* tool
# most needs to surface, so GitHub scopes and org-wide directory/file reads
# are now first-class here.
_SCOPE_KEYWORDS: dict[str, tuple[ScopeRiskTier, str]] = {
    # --- Email / contacts (Google + Graph) ---
    "gmail": ("high", "can read or send email"),
    "mail": ("high", "can read or send email"),
    "contacts": ("high", "can read or export contacts"),
    # --- Org-wide directory / all-users / all-files reads (Google + Graph) ---
    # Reading the whole directory or every user's profile is an org-wide PII
    # enumeration — high for a privacy/compliance tool regardless of whether
    # it is read-only.
    "directory.readwrite": ("high", "can modify the organisation's directory"),
    "admin.directory": ("high", "can read the entire organisation's user directory"),
    "directory.read.all": ("high", "can read the entire organisation's directory"),
    "user.read.all": ("high", "can read every user's profile across the organisation"),
    "files.read.all": ("high", "can read all files across the organisation"),
    # --- GitHub (colon-style scopes) ---
    "repo": ("high", "full control of repositories, including private source code"),
    "admin:org": ("high", "can administer the GitHub organisation"),
    "delete_repo": ("high", "can delete repositories"),
    "write:packages": ("high", "can publish or overwrite packages"),
    "read:org": ("medium", "can read GitHub organisation membership"),
    "workflow": ("medium", "can modify CI/CD workflows"),
    "gist": ("low", "can read or write gists"),
    "read:user": ("low", "can read the user's own GitHub profile"),
    # --- Files / storage / collaboration (medium) ---
    "drive": ("medium", "can access files in cloud storage"),
    "files.readwrite": ("medium", "can read and write files"),
    "sites.readwrite": ("medium", "can read and write SharePoint sites"),
    "sites.read.all": ("medium", "can read all SharePoint sites"),
    "group.read.all": ("medium", "can read all groups in the organisation"),
    "calendar": ("medium", "can read or modify calendar events"),
    "chat.readwrite": ("medium", "can read or send chat messages"),
    # --- Basic identity (low) ---
    "openid": ("low", "basic sign-in identity only"),
    "email": ("low", "can read the user's own email address"),
    "profile": ("low", "can read the user's own basic profile"),
    "offline_access": ("low", "can access data when the user is offline"),
}

_TIER_ORDER: dict[ScopeRiskTier, int] = {"unclassified": 0, "low": 1, "medium": 2, "high": 3}

_KEYWORD_PATTERNS = [
    # Trailing "s?" tolerates plural resource names (Entra's "Calendars.Read"
    # vs Google's singular "calendar") without allowing "mail" to match "email".
    (re.compile(rf"\b{re.escape(keyword)}s?\b"), tier, reason)
    for keyword, (tier, reason) in _SCOPE_KEYWORDS.items()
]


@dataclass(frozen=True)
class ScopeRiskResult:
    tier: ScopeRiskTier
    reasons: list[str]


def score_scopes(scopes: set[str] | frozenset[str]) -> ScopeRiskResult:
    best_tier: ScopeRiskTier = "unclassified"
    reasons: list[str] = []

    for scope in scopes:
        lowered = scope.lower()
        for pattern, tier, reason in _KEYWORD_PATTERNS:
            if pattern.search(lowered):
                if reason not in reasons:
                    reasons.append(reason)
                if _TIER_ORDER[tier] > _TIER_ORDER[best_tier]:
                    best_tier = tier

    return ScopeRiskResult(tier=best_tier, reasons=reasons)
