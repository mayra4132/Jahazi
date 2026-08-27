"""Parsing and grounding validation for generated itineraries."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import ValidationError

from ai.contracts import (
    AIAttraction,
    ItineraryRequest,
    ItineraryResponse,
    SourceReference,
)
from ai.exceptions import AIValidationError


def parse_itinerary_response(content: str) -> ItineraryResponse:
    """Parse strict provider JSON into the public itinerary contract."""

    if not content.strip():
        raise AIValidationError("Provider returned an empty itinerary response.")
    try:
        return ItineraryResponse.model_validate_json(content)
    except ValidationError as error:
        raise AIValidationError(
            f"Provider returned invalid itinerary JSON: {error}."
        ) from error


def validate_grounded_itinerary(
    itinerary: ItineraryResponse,
    request: ItineraryRequest,
    candidates: Sequence[AIAttraction],
) -> ItineraryResponse:
    """Reject invented or altered attraction facts and inconsistent budgets."""

    candidate_by_id = {candidate.id: candidate for candidate in candidates}
    if len(candidate_by_id) != len(candidates):
        raise AIValidationError("Candidate attraction IDs must be unique.")
    if len(itinerary.days) != request.trip_days:
        raise AIValidationError(
            f"Expected {request.trip_days} itinerary days; "
            f"received {len(itinerary.days)}."
        )
    actual_days = {day.day for day in itinerary.days}
    expected_days = set(range(1, request.trip_days + 1))
    if actual_days != expected_days or len(actual_days) != len(itinerary.days):
        raise AIValidationError("Itinerary day numbers must be unique and consecutive.")

    used_ids: list[str] = []
    known_costs: list[int] = []
    for day in itinerary.days:
        if not day.items:
            raise AIValidationError(f"Itinerary day {day.day} has no activities.")
        for item in day.items:
            candidate = candidate_by_id.get(item.attraction_id)
            if candidate is None:
                raise AIValidationError(
                    f"Unknown attraction ID in itinerary: {item.attraction_id}."
                )
            if item.attraction_id in used_ids:
                raise AIValidationError(
                    f"Attraction {item.attraction_id} appears more than once."
                )
            if item.name != candidate.name or item.area != candidate.area:
                raise AIValidationError(
                    f"Itinerary altered approved facts for {item.attraction_id}."
                )
            if item.estimated_cost_tzs != candidate.estimated_cost_tzs:
                raise AIValidationError(
                    f"Itinerary altered or invented cost for {item.attraction_id}."
                )
            if not _opening_allows_slot(candidate.opening_info, item.time_slot):
                raise AIValidationError(
                    f"Requested time slot conflicts with opening information for "
                    f"{item.attraction_id}."
                )
            used_ids.append(item.attraction_id)
            if candidate.estimated_cost_tzs is not None:
                known_costs.append(candidate.estimated_cost_tzs)

    expected_total = sum(known_costs) if known_costs else None
    if itinerary.total_known_cost_tzs != expected_total:
        raise AIValidationError(
            "Itinerary total does not equal the supplied known attraction costs."
        )
    if (
        request.budget_tzs is not None
        and expected_total is not None
        and expected_total > request.budget_tzs
    ):
        raise AIValidationError("Known itinerary costs exceed the requested budget.")

    sources = [
        SourceReference(
            record_id=identifier,
            source_identifier=candidate_by_id[identifier].source_identifier,
            source_url=candidate_by_id[identifier].source_url,
        )
        for identifier in used_ids
    ]
    return itinerary.model_copy(update={"sources": sources})


def _opening_allows_slot(opening_info: str | None, time_slot: str | None) -> bool:
    """Validate only explicit, machine-auditable opening restrictions."""

    if opening_info is None or time_slot is None:
        return True
    information = opening_info.casefold()
    slot = time_slot.casefold().strip()
    if "closed" in information and "closed on" not in information:
        return False
    explicit_slots = {
        period
        for period in ("morning", "afternoon", "evening")
        if f"{period} only" in information
    }
    return not explicit_slots or slot in explicit_slots
