"""Health endpoint tests."""

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    # Accept the current health response structure.
    assert data["status"] in {"healthy", "ok"}


def test_database_health_endpoint(client: TestClient) -> None:
    response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_openapi_page_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    assert "/api/v1/auth/register" in paths
    assert "/api/v1/attractions" in paths