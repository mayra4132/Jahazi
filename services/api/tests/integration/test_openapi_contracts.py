"""OpenAPI contract regression tests for M0/M1 endpoints."""


def test_openapi_contains_required_auth_and_attraction_operations(client):
    document = client.get("/openapi.json").json()
    paths = document["paths"]

    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/sign-in" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/attractions" in paths
    assert "/api/v1/attractions/{attraction_id}" in paths


def test_attraction_openapi_documents_shared_errors(client):
    document = client.get("/openapi.json").json()

    list_responses = document["paths"]["/api/v1/attractions"]["get"]["responses"]
    detail_responses = document["paths"]["/api/v1/attractions/{attraction_id}"]["get"]["responses"]

    assert "422" in list_responses
    assert "503" in list_responses
    assert "404" in detail_responses
    assert "503" in detail_responses
