from fastapi.testclient import TestClient

from app.main import app


def test_cors_preflight_allows_put_for_dashboard_origin() -> None:
    """Regression test: the assessment and compliance-notice endpoints use
    PUT with a Content-Type header, which triggers a CORS preflight. This
    broke once already when allow_methods/allow_headers in main.py weren't
    updated alongside the new endpoints."""
    with TestClient(app) as client:
        response = client.options(
            "/tenants/00000000-0000-0000-0000-000000000000/compliance-notice",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "PUT",
                "Access-Control-Request-Headers": "content-type,x-api-key",
            },
        )
    assert response.status_code == 200
    assert "PUT" in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
