import uuid
from dataclasses import dataclass

from app.pipeline.classify import ClassifiedGrant


@dataclass(frozen=True)
class AggregatedApp:
    app_identifier: str
    display_name: str
    catalog_entry_id: uuid.UUID | None
    risk_level: str | None
    status: str
    user_count: int
    scopes: frozenset[str] = frozenset()


def aggregate(grants: list[ClassifiedGrant]) -> list[AggregatedApp]:
    """Collapse per-user grants to org-level counts. `user_ref` goes in but
    only `len(...)` comes out — this is where the constraint that no user
    identifiers reach storage is actually enforced, not just documented."""
    buckets: dict[str, dict] = {}
    for grant in grants:
        bucket = buckets.setdefault(
            grant.app_identifier,
            {
                "display_name": grant.display_name,
                "catalog_entry_id": grant.catalog_entry_id,
                "risk_level": grant.risk_level,
                "status": grant.status,
                "user_refs": set(),
                "scopes": set(),
            },
        )
        bucket["user_refs"].add(grant.user_ref)
        bucket["scopes"].update(grant.scopes)

    return [
        AggregatedApp(
            app_identifier=app_identifier,
            display_name=bucket["display_name"],
            catalog_entry_id=bucket["catalog_entry_id"],
            risk_level=bucket["risk_level"],
            status=bucket["status"],
            user_count=len(bucket["user_refs"]),
            scopes=frozenset(bucket["scopes"]),
        )
        for app_identifier, bucket in buckets.items()
    ]


@dataclass(frozen=True)
class AggregatedAppOrgUnit:
    app_identifier: str
    org_unit: str
    user_count: int


def aggregate_by_org_unit(grants: list[ClassifiedGrant]) -> list[AggregatedAppOrgUnit]:
    """Same drop-the-user-ref discipline as aggregate(), one level finer.
    Grants with no org_unit (collector doesn't supply one) are excluded —
    there's no department to report. Callers are responsible for applying
    a k-anonymity floor before persisting any of these counts."""
    buckets: dict[tuple[str, str], set[str]] = {}
    for grant in grants:
        if grant.org_unit is None:
            continue
        key = (grant.app_identifier, grant.org_unit)
        buckets.setdefault(key, set()).add(grant.user_ref)

    return [
        AggregatedAppOrgUnit(app_identifier=app_identifier, org_unit=org_unit, user_count=len(user_refs))
        for (app_identifier, org_unit), user_refs in buckets.items()
    ]
