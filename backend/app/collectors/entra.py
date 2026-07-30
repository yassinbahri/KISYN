from collections.abc import Iterable
from typing import Any

import httpx

from app.collectors.base import Collector, RawGrant

GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"

# App-only Graph permissions this collector needs. Notably narrower than the
# Google Workspace collector: tenant-wide grant/service-principal listing
# doesn't require reading full user profiles. Covers both delegated
# (oauth2PermissionGrants) and application-permission (appRoleAssignments)
# consent — verify current role names against Graph docs before wiring.
REQUIRED_SCOPES = ["https://graph.microsoft.com/.default"]
REQUIRED_APP_ROLES = ["Application.Read.All", "Directory.Read.All"]


class EntraCollector(Collector):
    def __init__(self, access_token: str, http_client: httpx.Client | None = None) -> None:
        self._client = http_client or httpx.Client(
            base_url=GRAPH_BASE_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=30.0,
        )

    def collect(self) -> Iterable[RawGrant]:
        service_principals = self._list_service_principals()

        for grant in self._list_oauth2_permission_grants():
            principal = service_principals.get(grant["clientId"])
            if principal is None:
                continue
            app_id, display_name = principal
            scopes = grant.get("scope", "").split()
            user_ref = grant.get("principalId") or f"admin-consent:{app_id}"
            yield RawGrant(
                app_identifier=app_id,
                display_name=display_name or app_id,
                scopes=scopes,
                user_ref=user_ref,
            )

        # oauth2PermissionGrants only covers *delegated* (user-consented) OAuth
        # scopes. Application permissions — granted to the app's own service
        # principal identity, typically via admin consent for client-credentials
        # integrations — are a separate Graph relationship and are otherwise
        # invisible to this collector entirely. There is no per-user count for
        # these (the grant belongs to the app, not to a user), so they're
        # represented the same way as tenant-wide delegated consent.
        for sp_id, (app_id, display_name) in service_principals.items():
            for assignment in self._list_app_role_assignments(sp_id):
                yield RawGrant(
                    app_identifier=app_id,
                    display_name=display_name or app_id,
                    scopes=[f"{assignment.get('resourceDisplayName', '?')}:{assignment.get('appRoleId', '?')}"],
                    user_ref=f"admin-consent:{app_id}",
                )

    def _list_service_principals(self) -> dict[str, tuple[str, str]]:
        principals: dict[str, tuple[str, str]] = {}
        for item in self._paginated("/servicePrincipals", params={"$select": "id,appId,displayName"}):
            principals[item["id"]] = (item["appId"], item.get("displayName", item["appId"]))
        return principals

    def _list_oauth2_permission_grants(self) -> Iterable[dict]:
        yield from self._paginated(
            "/oauth2PermissionGrants", params={"$select": "clientId,principalId,scope,consentType"}
        )

    def _list_app_role_assignments(self, service_principal_id: str) -> Iterable[dict]:
        """Application permissions this service principal (app) holds on other
        resources — e.g. Mail.Read on Microsoft Graph — as opposed to
        appRoleAssignedTo, which is the reverse relationship (who can use this
        app), and is not what we want here."""
        yield from self._paginated(
            f"/servicePrincipals/{service_principal_id}/appRoleAssignments",
            params={"$select": "appRoleId,resourceDisplayName"},
        )

    def _paginated(self, path: str, params: dict[str, Any]) -> Iterable[dict]:
        url: str | None = path
        while url:
            response = self._client.get(url, params=params if url == path else None)
            response.raise_for_status()
            body = response.json()
            yield from body.get("value", [])
            url = body.get("@odata.nextLink")
            if url:
                url = url.removeprefix(GRAPH_BASE_URL)
