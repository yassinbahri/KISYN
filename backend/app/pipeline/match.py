from dataclasses import dataclass

from app.catalog.catalog import match_grant
from app.models.catalog_entry import CatalogEntry
from app.pipeline.normalize import NormalizedGrant


@dataclass(frozen=True)
class MatchedGrant:
    grant: NormalizedGrant
    catalog_entry: CatalogEntry | None


def match(grant: NormalizedGrant, catalog: list[CatalogEntry]) -> MatchedGrant:
    entry = match_grant(
        catalog, grant.app_identifier, grant.domain, display_name=grant.display_name
    )
    return MatchedGrant(grant=grant, catalog_entry=entry)
