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


def test_discovery_openapi_exposes_week4_filters(client):
    document = client.get("/openapi.json").json()
    operation = document["paths"]["/api/v1/attractions"]["get"]
    parameter_names = {item["name"] for item in operation["parameters"]}

    assert {
        "search",
        "category",
        "area",
        "price_band",
        "min_latitude",
        "max_latitude",
        "min_longitude",
        "max_longitude",
        "has_coordinates",
        "page",
        "page_size",
    } <= parameter_names


def test_openapi_contains_persisted_itinerary_crud_and_selection(client):
    document = client.get("/openapi.json").json()
    paths = document["paths"]

    assert "/api/v1/itineraries" in paths
    assert {"get", "post"} <= paths["/api/v1/itineraries"].keys()
    assert "/api/v1/itineraries/{itinerary_id}" in paths
    assert {"get", "put", "patch", "delete"} <= paths[
        "/api/v1/itineraries/{itinerary_id}"
    ].keys()
    assert "/api/v1/itineraries/selection/attractions" in paths
    assert "/api/v1/itineraries/selection/events" in paths

    security_schemes = document["components"]["securitySchemes"]
    assert any(scheme.get("scheme") == "bearer" for scheme in security_schemes.values())
