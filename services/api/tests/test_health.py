from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "jahazi-api",
        "version": "0.1.0",
        "environment": "local",
        "commit": "unknown",
    }
