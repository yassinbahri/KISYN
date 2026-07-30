from collections.abc import Iterable
from typing import Any

from google.auth.credentials import Credentials
from googleapiclient.discovery import build

from app.collectors.base import Collector, RawGrant

# Read-only scopes this collector needs. Verify current names against Google
# docs before wiring real credentials.
REQUIRED_SCOPES = [
    "https://www.googleapis.com/auth/admin.directory.user.readonly",
    "https://www.googleapis.com/auth/admin.directory.user.security",
]


class GoogleWorkspaceCollector(Collector):
    def __init__(
        self,
        credentials: Credentials,
        customer_id: str = "my_customer",
        directory_service: Any | None = None,
    ) -> None:
        self._customer_id = customer_id
        self._service = directory_service or build(
            "admin", "directory_v1", credentials=credentials, cache_discovery=False
        )

    def collect(self) -> Iterable[RawGrant]:
        for user in self._list_users():
            for token in self._list_tokens(user["primaryEmail"]):
                yield RawGrant(
                    app_identifier=token["clientId"],
                    display_name=token.get("displayText", token["clientId"]),
                    scopes=token.get("scopes", []),
                    user_ref=user["primaryEmail"],
                    org_unit=user.get("orgUnitPath"),
                )

    def _list_users(self) -> Iterable[dict]:
        page_token = None
        while True:
            response = (
                self._service.users()
                .list(customer=self._customer_id, maxResults=500, pageToken=page_token)
                .execute()
            )
            yield from response.get("users", [])
            page_token = response.get("nextPageToken")
            if not page_token:
                break

    def _list_tokens(self, user_key: str) -> Iterable[dict]:
        response = self._service.tokens().list(userKey=user_key).execute()
        return response.get("items", [])
