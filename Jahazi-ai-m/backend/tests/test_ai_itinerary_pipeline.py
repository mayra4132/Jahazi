"""Tests for grounded itinerary behavior without external integrations."""

import json

import pytest

from ai.contracts import AIAttraction, AIResponse, ItineraryRequest
from ai.exceptions import AIInsufficientContextError, AIProviderError, AIValidationError
from ai.itinerary_pipeline import ItineraryService


def candidate(
    identifier: str = "attraction-001", cost: int | None = 10_000
) -> AIAttraction:
    return AIAttraction(
        id=identifier,
        name="Old Fort",
        category="historical_site",
        area="Stone Town",
        description="An approved attraction description.",
        estimated_cost_tzs=cost,
        source_identifier="source-001",
    )


def valid_payload(identifier: str = "attraction-001") -> dict:
    return {
        "days": [
            {
                "day": 1,
                "items": [
                    {
                        "attraction_id": identifier,
                        "name": "Old Fort",
                        "area": "Stone Town",
                        "reason": "Matches the requested historical interest.",
                        "time_slot": "morning",
                        "estimated_cost_tzs": 10_000,
                    }
                ],
            }
        ],
        "total_known_cost_tzs": 10_000,
        "warnings": [],
        "sources": [],
    }


class ScriptedProvider:
    def __init__(self, responses: list[AIResponse]) -> None:
        self.responses = responses
        self.requests = []

    async def generate(self, request):
        self.requests.append(request)
        return self.responses[len(self.requests) - 1]


def response(payload: dict) -> AIResponse:
    return AIResponse(
        content=json.dumps(payload), provider="scripted", model="test-model"
    )


@pytest.mark.asyncio
async def test_service_returns_grounded_itinerary_and_canonical_sources() -> None:
    provider = ScriptedProvider([response(valid_payload())])
    service = ItineraryService(provider)

    result = await service.generate(
        ItineraryRequest(trip_days=1, budget_tzs=20_000), [candidate()]
    )

    assert result.days[0].items[0].attraction_id == "attraction-001"
    assert result.sources[0].record_id == "attraction-001"
    assert result.sources[0].source_identifier == "source-001"
    assert provider.requests[0].metadata["prompt_version"] == "jahazi-itinerary-v1"


@pytest.mark.asyncio
async def test_service_retries_invalid_json_once() -> None:
    provider = ScriptedProvider(
        [
            AIResponse(content="not-json", provider="scripted", model="test"),
            response(valid_payload()),
        ]
    )

    result = await ItineraryService(provider).generate(
        ItineraryRequest(trip_days=1), [candidate()]
    )

    assert result.days[0].day == 1
    assert len(provider.requests) == 2
    assert "previous output was rejected" in provider.requests[1].prompt


@pytest.mark.asyncio
async def test_service_rejects_invented_attraction_after_attempt_limit() -> None:
    invented = response(valid_payload("invented-id"))
    provider = ScriptedProvider([invented, invented])

    with pytest.raises(AIValidationError, match="Unknown attraction ID"):
        await ItineraryService(provider).generate(
            ItineraryRequest(trip_days=1), [candidate()]
        )


@pytest.mark.asyncio
async def test_service_rejects_invented_cost() -> None:
    payload = valid_payload()
    payload["days"][0]["items"][0]["estimated_cost_tzs"] = 15_000
    payload["total_known_cost_tzs"] = 15_000
    provider = ScriptedProvider([response(payload)])

    with pytest.raises(AIValidationError, match="altered or invented cost"):
        await ItineraryService(provider, max_validation_attempts=1).generate(
            ItineraryRequest(trip_days=1), [candidate()]
        )


@pytest.mark.asyncio
async def test_service_requires_supplied_candidates() -> None:
    provider = ScriptedProvider([])
    with pytest.raises(AIInsufficientContextError):
        await ItineraryService(provider).generate(ItineraryRequest(trip_days=1), [])


@pytest.mark.asyncio
async def test_service_normalizes_provider_failure() -> None:
    provider = ScriptedProvider(
        [
            AIResponse(
                content="",
                provider="scripted",
                model="test",
                success=False,
                error_code="RATE_LIMITED",
            )
        ]
    )
    with pytest.raises(AIProviderError, match="RATE_LIMITED"):
        await ItineraryService(provider).generate(
            ItineraryRequest(trip_days=1), [candidate()]
        )

