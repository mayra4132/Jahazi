"""Connection tests for implemented AI-facing API routes."""

from unittest.mock import AsyncMock, patch

from app.ai.provider import AIResponse


def test_assistant_route_uses_configured_provider(client):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"question": "Tell me about Stone Town", "limit": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "fake"
    assert body["success"] is True


def test_assistant_route_returns_provider_failure(client):
    failed_response = AIResponse(
        content="",
        provider="fake",
        model="jahazi-fake-v1",
        success=False,
        error_code="PROVIDER_ERROR",
    )

    with patch(
        "app.api.routes.assistant.answer_question",
        new=AsyncMock(return_value={
            "answer": failed_response.content,
            "provider": failed_response.provider,
            "model": failed_response.model,
            "success": failed_response.success,
            "sources": [],
            "error_code": failed_response.error_code,
        }),
    ):
        response = client.post(
            "/api/v1/assistant/chat",
            json={"question": "Tell me about Stone Town", "limit": 3},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["error_code"] == "PROVIDER_ERROR"
    assert body["answer"] == ""


def test_assistant_route_returns_empty_response_failure(client):
    failed_response = AIResponse(
        content="",
        provider="gemini",
        model="gemini-test",
        success=False,
        error_code="EMPTY_RESPONSE",
    )

    with patch(
        "app.api.routes.assistant.answer_question",
        new=AsyncMock(return_value={
            "answer": failed_response.content,
            "provider": failed_response.provider,
            "model": failed_response.model,
            "success": failed_response.success,
            "sources": [],
            "error_code": failed_response.error_code,
        }),
    ):
        response = client.post(
            "/api/v1/assistant/chat",
            json={"question": "Tell me about Stone Town", "limit": 3},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["error_code"] == "EMPTY_RESPONSE"
    assert body["answer"] == ""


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
