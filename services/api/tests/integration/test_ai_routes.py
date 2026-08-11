"""Connection tests for implemented AI-facing API routes."""


def test_assistant_route_uses_configured_provider(client):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"question": "Tell me about Stone Town", "limit": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "fake"
    assert body["success"] is True


def test_itinerary_route_uses_local_dataset(client):
    response = client.post(
        "/api/v1/itineraries/generate",
        json={
            "days": 1,
            "total_budget_tzs": 100000,
            "interests": ["history"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["days"]
