from unittest.mock import MagicMock

import httpx

from app.collectors.base import RawGrant
from app.collectors.entra import GRAPH_BASE_URL, EntraCollector
from app.collectors.fixture import FixtureCollector
from app.collectors.google_workspace import GoogleWorkspaceCollector


def _paged_execute(pages: list[dict]):
    calls = iter(pages)

    def execute():
        return next(calls)

    return execute


def test_google_workspace_collector_paginates_users_and_lists_tokens() -> None:
    service = MagicMock()

    users_list_mock = service.users.return_value.list
    users_list_mock.return_value.execute.side_effect = [
        {"users": [{"primaryEmail": "alice@example.com"}], "nextPageToken": "p2"},
        {"users": [{"primaryEmail": "bob@example.com"}]},
    ]

    def tokens_for(user_key: str):
        if user_key == "alice@example.com":
            return {
                "items": [
                    {
                        "clientId": "client-1",
                        "displayText": "ChatGPT",
                        "scopes": ["email", "profile"],
                    }
                ]
            }
        return {
            "items": [
                {"clientId": "client-2", "displayText": "Notion AI", "scopes": ["email"]}
            ]
        }

    service.tokens.return_value.list.return_value.execute.side_effect = (
        lambda: tokens_for(
            service.tokens.return_value.list.call_args.kwargs["userKey"]
        )
    )

    collector = GoogleWorkspaceCollector(
        credentials=MagicMock(), directory_service=service
    )
    grants = list(collector.collect())

    assert grants == [
        RawGrant(
            app_identifier="client-1",
            display_name="ChatGPT",
            scopes=["email", "profile"],
            user_ref="alice@example.com",
        ),
        RawGrant(
            app_identifier="client-2",
            display_name="Notion AI",
            scopes=["email"],
            user_ref="bob@example.com",
        ),
    ]
    assert users_list_mock.call_count == 2


def test_fixture_collector_returns_supplied_grants() -> None:
    grants = [RawGrant(app_identifier="a", display_name="A", user_ref="u1")]
    collector = FixtureCollector(grants)
    assert list(collector.collect()) == grants


def _entra_mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path

        if path.endswith("/appRoleAssignments"):
            if path.endswith("/sp-3/appRoleAssignments"):
                return httpx.Response(
                    200,
                    json={
                        "value": [
                            {"appRoleId": "role-guid", "resourceDisplayName": "Microsoft Graph"}
                        ]
                    },
                )
            return httpx.Response(200, json={"value": []})

        if path.endswith("/servicePrincipals"):
            if "$skiptoken" not in request.url.params:
                return httpx.Response(
                    200,
                    json={
                        "value": [{"id": "sp-1", "appId": "app-aaa", "displayName": "ChatGPT for Entra"}],
                        "@odata.nextLink": f"{GRAPH_BASE_URL}/servicePrincipals?$skiptoken=p2",
                    },
                )
            return httpx.Response(
                200,
                json={
                    "value": [
                        {"id": "sp-2", "appId": "app-bbb", "displayName": "Notion AI"},
                        # No delegated grant for sp-3 at all - only discoverable
                        # via appRoleAssignments (the gap this test guards against).
                        {"id": "sp-3", "appId": "app-ccc", "displayName": "Backend AI Integration"},
                    ]
                },
            )

        if path.endswith("/oauth2PermissionGrants"):
            if "$skiptoken" not in request.url.params:
                return httpx.Response(
                    200,
                    json={
                        "value": [
                            {
                                "clientId": "sp-1",
                                "principalId": "user-guid-1",
                                "scope": "User.Read",
                                "consentType": "Principal",
                            }
                        ],
                        "@odata.nextLink": f"{GRAPH_BASE_URL}/oauth2PermissionGrants?$skiptoken=p2",
                    },
                )
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "clientId": "sp-2",
                            "principalId": None,
                            "scope": "Mail.Read",
                            "consentType": "AllPrincipals",
                        }
                    ]
                },
            )

        raise AssertionError(f"unexpected request path: {path}")

    return httpx.MockTransport(handler)


def test_entra_collector_paginates_and_handles_admin_consent() -> None:
    client = httpx.Client(
        base_url=GRAPH_BASE_URL, transport=_entra_mock_transport(), headers={"Authorization": "Bearer test"}
    )
    collector = EntraCollector(access_token="unused", http_client=client)

    grants = list(collector.collect())

    assert grants == [
        RawGrant(
            app_identifier="app-aaa",
            display_name="ChatGPT for Entra",
            scopes=["User.Read"],
            user_ref="user-guid-1",
        ),
        RawGrant(
            app_identifier="app-bbb",
            display_name="Notion AI",
            scopes=["Mail.Read"],
            user_ref="admin-consent:app-bbb",
        ),
        RawGrant(
            app_identifier="app-ccc",
            display_name="Backend AI Integration",
            scopes=["Microsoft Graph:role-guid"],
            user_ref="admin-consent:app-ccc",
        ),
    ]


def test_entra_collector_discovers_app_only_permission_with_no_delegated_grant() -> None:
    """Regression test for the gap where an app granted only application
    permissions (no user ever consented via the delegated flow) was
    completely invisible to the collector."""
    client = httpx.Client(
        base_url=GRAPH_BASE_URL, transport=_entra_mock_transport(), headers={"Authorization": "Bearer test"}
    )
    collector = EntraCollector(access_token="unused", http_client=client)

    grants = list(collector.collect())
    app_identifiers = {g.app_identifier for g in grants}
    assert "app-ccc" in app_identifiers
