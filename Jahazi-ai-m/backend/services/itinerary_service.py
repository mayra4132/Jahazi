from typing import Any

from backend.services.place_service import recommend_places


def calculate_known_cost(place: dict[str, Any]) -> int:
    """
    Return the recorded cost of a place.

    Unknown prices are treated as zero for calculation, but they are
    clearly marked as unverified in the response.
    """

    cost = place.get("estimated_cost_tzs")

    if isinstance(cost, int) and cost > 0:
        return cost

    return 0


def create_itinerary(
    days: int,
    total_budget_tzs: int,
    interests: list[str],
    budget_level: str | None = None,
    location: str | None = None,
) -> dict[str, Any]:
    """
    Create a simple Zanzibar itinerary using recommended places.
    """

    number_of_places = min(days * 2, 10)

    recommendations = recommend_places(
        interests=interests,
        budget_level=budget_level,
        location=location,
        limit=number_of_places,
    )

    if not recommendations:
        return {
            "status": "no_matches",
            "message": (
                "No suitable places were found for the selected "
                "preferences."
            ),
            "days": [],
            "budget_summary": {
                "total_budget_tzs": total_budget_tzs,
                "known_estimated_cost_tzs": 0,
                "remaining_budget_tzs": total_budget_tzs,
            },
        }

    itinerary_days: list[dict[str, Any]] = []
    total_known_cost = 0
    recommendation_index = 0

    for day_number in range(1, days + 1):
        day_activities: list[dict[str, Any]] = []

        time_slots = [
            ("09:00", "12:00"),
            ("14:00", "17:00"),
        ]

        for start_time, end_time in time_slots:
            if recommendation_index >= len(recommendations):
                break

            place = recommendations[recommendation_index]
            known_cost = calculate_known_cost(place)

            if (
                known_cost > 0
                and total_known_cost + known_cost > total_budget_tzs
            ):
                recommendation_index += 1
                continue

            total_known_cost += known_cost

            if place.get("estimated_cost_tzs") is None:
                cost_status = (
                    "Exact price is unavailable. Confirm before travelling."
                )
            elif place.get("estimated_cost_tzs") == 0:
                cost_status = (
                    "No entrance cost is currently recorded. "
                    "Other expenses may still apply."
                )
            else:
                cost_status = (
                    f"Recorded estimated cost: TZS {known_cost:,}"
                )

            day_activities.append(
                {
                    "start_time": start_time,
                    "end_time": end_time,
                    "place": place.get("name"),
                    "category": place.get("category"),
                    "location": place.get("location"),
                    "description": place.get("description"),
                    "known_cost_tzs": known_cost,
                    "cost_status": cost_status,
                    "recommendation_reasons": place.get(
                        "recommendation_reasons",
                        [],
                    ),
                }
            )

            recommendation_index += 1

        itinerary_days.append(
            {
                "day": day_number,
                "activities": day_activities,
            }
        )

    remaining_budget = total_budget_tzs - total_known_cost

    has_unknown_costs = any(
        activity["known_cost_tzs"] == 0
        for day in itinerary_days
        for activity in day["activities"]
    )

    return {
        "status": "success",
        "days": itinerary_days,
        "budget_summary": {
            "total_budget_tzs": total_budget_tzs,
            "known_estimated_cost_tzs": total_known_cost,
            "remaining_budget_tzs": remaining_budget,
            "has_unknown_costs": has_unknown_costs,
            "warning": (
                "The remaining budget excludes activities or transport "
                "whose prices are unavailable."
                if has_unknown_costs
                else None
            ),
        },
    }