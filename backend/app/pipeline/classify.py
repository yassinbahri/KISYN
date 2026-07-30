import uuid
from dataclasses import dataclass

from app.pipeline.match import MatchedGrant


@dataclass(frozen=True)
class ClassifiedGrant:
    app_identifier: str
    display_name: str
    user_ref: str
    catalog_entry_id: uuid.UUID | None
    risk_level: str | None
    status: str  # "known" | "unknown"
    org_unit: str | None = None
    scopes: tuple[str, ...] = ()


def classify(matched: MatchedGrant) -> ClassifiedGrant:
    entry = matched.catalog_entry
    return ClassifiedGrant(
        app_identifier=matched.grant.app_identifier,
        display_name=matched.grant.display_name,
        user_ref=matched.grant.user_ref,
        catalog_entry_id=entry.id if entry else None,
        risk_level=entry.risk_level if entry else None,
        status="known" if entry else "unknown",
        org_unit=matched.grant.org_unit,
        scopes=matched.grant.scopes,
    )
