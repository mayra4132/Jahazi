"""Tests for Week 6 itinerary ranking and constraint hardening."""

import pytest

from ai.contracts import (
    AIAttraction,
    ItineraryDay,
    ItineraryItem,
    ItineraryRequest,
    ItineraryResponse,
)
from ai.exceptions import AIValidationError
from ai.itinerary_pipeline import (
    rank_itinerary_candidates,
    validate_grounded_itinerary,
)


def attraction(
    identifier: str,
    *,
    category: str,
    area: str,
    description: str,
    cost: int | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    opening_info: str | None = None,
) -> AIAttraction:
    return AIAttraction(
        id=identifier,
        name=identifier.replace("-", " ").title(),
        category=category,
        area=area,
        description=description,
        estimated_cost_tzs=cost,
        latitude=latitude,
        longitude=longitude,
        opening_info=opening_info,
    )


def test_ranking_prefers_interest_area_and_nearby_candidate() -> None:
    nearby_history = attraction(
        "old-fort",
        category="history",
        area="Stone Town",
        description="Cultural architecture and history.",
        latitude=-6.16,
        longitude=39.19,
        opening_info="Daily",
    )
    distant_beach = attraction(
        "north-beach",
        category="beach",
        area="Nungwi",
        description="Swimming and sunset.",
        latitude=-5.73,
        longitude=39.30,
    )
    request = ItineraryRequest(
        trip_days=1,
        interests=["history"],
        preferred_areas=["Stone Town"],
        origin_latitude=-6.16,
        origin_longitude=39.19,
    )

    ranked = rank_itinerary_candidates(
        request, [distant_beach, nearby_history], limit=2
    )

    assert [item.id for item in ranked] == ["old-fort", "north-beach"]


def test_ranking_removes_individually_over_budget_candidate() -> None:
    affordable = attraction(
        "market",
        category="culture",
        area="Stone Town",
        description="Local market.",
        cost=5_000,
    )
    expensive = attraction(
        "tour",
        category="tour",
        area="Stone Town",
        description="Private tour.",
        cost=100_000,
    )

    ranked = rank_itinerary_candidates(
        ItineraryRequest(trip_days=1, budget_tzs=20_000),
        [expensive, affordable],
    )

    assert [item.id for item in ranked] == ["market"]


def test_ranking_penalizes_duplicate_categories_for_diversity() -> None:
    records = [
        attraction(
            "history-one",
            category="history",
            area="Stone Town",
            description="History culture.",
        ),
        attraction(
            "history-two",
            category="history",
            area="Stone Town",
            description="History culture.",
        ),
        attraction(
            "nature-one",
            category="nature",
            area="Jozani",
            description="Nature forest.",
        ),
    ]

    ranked = rank_itinerary_candidates(
        ItineraryRequest(trip_days=1, interests=["history"]), records, limit=3
    )

    assert ranked[0].category == "history"
    assert ranked[1].category == "nature"


def test_validation_rejects_explicit_opening_slot_conflict() -> None:
    candidate = attraction(
        "old-fort",
        category="history",
        area="Stone Town",
        description="Historic fort.",
        opening_info="Morning only",
    )
    itinerary = ItineraryResponse(
        days=[
            ItineraryDay(
                day=1,
                items=[
                    ItineraryItem(
                        attraction_id=candidate.id,
                        name=candidate.name,
                        area=candidate.area,
                        reason="Matches history interest.",
                        time_slot="evening",
                    )
                ],
            )
        ]
    )

    with pytest.raises(AIValidationError, match="opening information"):
        validate_grounded_itinerary(
            itinerary, ItineraryRequest(trip_days=1), [candidate]
        )


def test_distance_ranking_requires_complete_origin_pair() -> None:
    with pytest.raises(AIValidationError, match="Both origin_latitude"):
        rank_itinerary_candidates(
            ItineraryRequest(trip_days=1, origin_latitude=-6.16), []
        )
