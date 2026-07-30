from dataclasses import dataclass

from app.collectors.base import RawGrant


@dataclass(frozen=True)
class NormalizedGrant:
    app_identifier: str
    display_name: str
    domain: str | None
    user_ref: str
    org_unit: str | None = None
    scopes: tuple[str, ...] = ()


def normalize(grant: RawGrant) -> NormalizedGrant:
    return NormalizedGrant(
        app_identifier=grant.app_identifier,
        display_name=grant.display_name or grant.app_identifier,
        domain=_extract_domain(grant.app_identifier),
        user_ref=grant.user_ref,
        org_unit=grant.org_unit,
        scopes=tuple(grant.scopes),
    )


def _extract_domain(app_identifier: str) -> str | None:
    """Some non-Google OAuth client IDs are bare domains; opaque IDs
    (e.g. Google's `*.apps.googleusercontent.com`) are not treated as a
    domain and rely on the oauth_client_ids match instead."""
    looks_like_domain = (
        "." in app_identifier
        and "@" not in app_identifier
        and " " not in app_identifier
    )
    return app_identifier if looks_like_domain else None
