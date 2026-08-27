"""Unit tests for the public AI architecture boundary."""

import pytest
from pydantic import ValidationError

from ai.contracts import (
    AIAttraction,
    AssistantRequest,
    ItineraryRequest,
    RetrievalQuery,
)
from ai.exceptions import AIConfigurationError
from ai.providers import get_ai_provider


def test_attraction_contract_accepts_approved_fields() -> None:
    attraction = AIAttraction(
        id="attraction-001",
        name="Old Fort",
        category="historical_site",
        area="Stone Town",
        description="An approved attraction description.",
        latitude=-6.1616,
        longitude=39.1888,
    )

    assert attraction.id == "attraction-001"
    assert attraction.area == "Stone Town"


def test_attraction_contract_rejects_unknown_database_fields() -> None:
    with pytest.raises(ValidationError):
        AIAttraction(
            id="attraction-001",
            name="Old Fort",
            category="historical_site",
            area="Stone Town",
            description="An approved attraction description.",
            database_internal_state="must not cross the AI boundary",
        )


def test_attraction_contract_rejects_invalid_coordinates() -> None:
    with pytest.raises(ValidationError):
        AIAttraction(
            id="attraction-001",
            name="Old Fort",
            category="historical_site",
            area="Stone Town",
            description="An approved attraction description.",
            latitude=-100,
        )


def test_request_contracts_validate_their_public_limits() -> None:
    with pytest.raises(ValidationError):
        RetrievalQuery(text="", limit=0)

    with pytest.raises(ValidationError):
        ItineraryRequest(trip_days=0)

    with pytest.raises(ValidationError):
        AssistantRequest(message="")


def test_provider_factory_uses_stable_configuration_error() -> None:
    with pytest.raises(AIConfigurationError):
        get_ai_provider("not-configured")

