"""Deterministic shortlist ranking for approved itinerary candidates."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from math import asin, cos, radians, sin, sqrt

from ai.contracts import AIAttraction, ItineraryRequest
from ai.exceptions import AIValidationError


def rank_itinerary_candidates(
    request: ItineraryRequest,
    candidates: Sequence[AIAttraction],
    *,
    limit: int | None = None,
) -> list[AIAttraction]:
    """Rank candidates by request fit while preserving category/area diversity."""

    if (request.origin_latitude is None) != (request.origin_longitude is None):
        raise AIValidationError(
            "Both origin_latitude and origin_longitude are required for distance ranking."
        )
    records = list(candidates)
    if not records:
        return []
    requested_limit = limit or min(20, max(request.trip_days * 4, request.trip_days))
    if requested_limit < 1:
        raise AIValidationError("Candidate ranking limit must be at least 1.")

    interests = {_normalise(value) for value in request.interests if value.strip()}
    preferred_areas = {
        _normalise(value) for value in request.preferred_areas if value.strip()
    }
    eligible = [
        item
        for item in records
        if request.budget_tzs is None
        or item.estimated_cost_tzs is None
        or item.estimated_cost_tzs <= request.budget_tzs
    ]
    category_counts: Counter[str] = Counter()
    area_counts: Counter[str] = Counter()
    selected: list[AIAttraction] = []

    while eligible and len(selected) < requested_limit:
        ranked = sorted(
            eligible,
            key=lambda item: (
                -(
                    _base_score(item, request, interests, preferred_areas)
                    - 6.0 * category_counts[_normalise(item.category)]
                    - 1.0 * area_counts[_normalise(item.area)]
                ),
                item.id,
            ),
        )
        chosen = ranked[0]
        selected.append(chosen)
        category_counts[_normalise(chosen.category)] += 1
        area_counts[_normalise(chosen.area)] += 1
        eligible.remove(chosen)
    return selected


def _base_score(
    attraction: AIAttraction,
    request: ItineraryRequest,
    interests: set[str],
    preferred_areas: set[str],
) -> float:
    searchable = _normalise(
        " ".join((attraction.name, attraction.category, attraction.description))
    )
    score = 5.0 * sum(interest in searchable for interest in interests)
    if _normalise(attraction.area) in preferred_areas:
        score += 4.0
    if attraction.opening_info:
        score += 1.0
    if attraction.estimated_cost_tzs is not None:
        score += 1.0
    if (
        request.origin_latitude is not None
        and request.origin_longitude is not None
        and attraction.latitude is not None
        and attraction.longitude is not None
    ):
        distance = _distance_km(
            request.origin_latitude,
            request.origin_longitude,
            attraction.latitude,
            attraction.longitude,
        )
        score += max(0.0, 5.0 - distance / 10.0)
    return score


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_r, lon1_r, lat2_r, lon2_r = map(radians, (lat1, lon1, lat2, lon2))
    delta_lat = lat2_r - lat1_r
    delta_lon = lon2_r - lon1_r
    value = sin(delta_lat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(
        delta_lon / 2
    ) ** 2
    return 6371.0 * 2 * asin(sqrt(value))


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())
