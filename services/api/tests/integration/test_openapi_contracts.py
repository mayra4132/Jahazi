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


def test_openapi_contains_vendor_and_event_operations(client):
    document = client.get("/openapi.json").json()
    paths = document["paths"]

    assert "/api/v1/vendors" in paths
    assert "/api/v1/vendors/{vendor_id}" in paths
    assert "/api/v1/vendors/applications" in paths
    assert "/api/v1/events" in paths
    assert "/api/v1/events/{event_id}" in paths

    assert "get" in paths["/api/v1/vendors"]
    assert "get" in paths["/api/v1/vendors/{vendor_id}"]
    assert "post" in paths["/api/v1/vendors/applications"]
    assert "get" in paths["/api/v1/events"]
    assert "get" in paths["/api/v1/events/{event_id}"]


def test_event_openapi_exposes_date_and_category_filters(client):
    document = client.get("/openapi.json").json()
    operation = document["paths"]["/api/v1/events"]["get"]
    parameter_names = {item["name"] for item in operation["parameters"]}

    assert {
        "search",
        "category",
        "date_from",
        "date_to",
        "vendor_id",
        "attraction_id",
        "page",
        "page_size",
    } <= parameter_names


def test_vendor_openapi_exposes_filters_and_application_errors(client):
    document = client.get("/openapi.json").json()

    list_operation = document["paths"]["/api/v1/vendors"]["get"]
    parameter_names = {item["name"] for item in list_operation["parameters"]}
    assert {"search", "area", "page", "page_size"} <= parameter_names

    application_responses = document["paths"]["/api/v1/vendors/applications"]["post"][
        "responses"
    ]
    assert {"201", "409", "422", "503"} <= application_responses.keys()


def test_openapi_contains_approved_admin_event_corrections_and_analytics_contracts(client):
    document = client.get("/openapi.json").json()
    paths = document["paths"]

    assert {"get", "post"} <= paths["/api/v1/admin/events"].keys()
    assert {"get", "put", "patch", "delete"} <= paths[
        "/api/v1/admin/events/{event_id}"
    ].keys()
    assert "post" in paths["/api/v1/admin/events/{event_id}/publish"]
    assert "post" in paths["/api/v1/admin/events/{event_id}/hide"]
    assert "patch" in paths["/api/v1/admin/events/{event_id}/corrections"]
    assert "patch" in paths["/api/v1/admin/attractions/{attraction_id}/corrections"]
    assert "patch" in paths["/api/v1/admin/vendors/{vendor_id}/corrections"]
    assert "get" in paths["/api/v1/analytics/summary"]

    summary_schema = document["components"]["schemas"]["SummaryStatistics"]
    assert set(summary_schema["required"]) == {
        "attractions",
        "events",
        "vendors",
        "users",
        "itineraries",
    }
