import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
PLACES_FILE = BASE_DIR / "data" / "places.json"


def load_places() -> list[dict[str, Any]]:
    """
    Load Zanzibar tourism places from the local JSON dataset.
    """

    if not PLACES_FILE.exists():
        raise FileNotFoundError(
            f"Tourism dataset was not found at: {PLACES_FILE}"
        )

    with PLACES_FILE.open("r", encoding="utf-8") as file:
        places = json.load(file)

    if not isinstance(places, list):
        raise ValueError("The places dataset must contain a JSON list.")

    return places


def get_place_by_id(place_id: int) -> dict[str, Any] | None:
    """
    Return one place using its numeric ID.
    """

    places = load_places()

    for place in places:
        if place.get("id") == place_id:
            return place

    return None

def search_places(query: str) -> list[dict[str, Any]]:
    """
    Search places using name, category, location, description and interests.
    """

    places = load_places()
    query = query.strip().lower()

    if not query:
        return places

    results = []

    for place in places:
        searchable_text = " ".join(
            [
                str(place.get("name", "")),
                str(place.get("category", "")),
                str(place.get("location", "")),
                str(place.get("description", "")),
                " ".join(place.get("interests", [])),
                str(place.get("budget_level", "")),
            ]
        ).lower()

        if query in searchable_text:
            results.append(place)

    return results


def recommend_places(
    interests: list[str],
    budget_level: str | None = None,
    location: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """
    Rank places according to interests, budget level and location.
    """

    places = load_places()
    scored_places = []

    clean_interests = {
        interest.strip().lower()
        for interest in interests
        if interest.strip()
    }

    for place in places:
        score = 0
        reasons = []

        place_interests = {
            interest.lower()
            for interest in place.get("interests", [])
        }

        matched_interests = clean_interests.intersection(place_interests)

        if matched_interests:
            interest_score = len(matched_interests) * 3
            score += interest_score
            reasons.append(
                f"Matches interests: {', '.join(sorted(matched_interests))}"
            )

        if (
            budget_level
            and place.get("budget_level", "").lower()
            == budget_level.strip().lower()
        ):
            score += 2
            reasons.append(
                f"Matches {budget_level.strip().lower()} budget"
            )

        if (
            location
            and location.strip().lower()
            in place.get("location", "").lower()
        ):
            score += 2
            reasons.append(
                f"Located in or near {location.strip()}"
            )

        if score > 0:
            scored_place = place.copy()
            scored_place["recommendation_score"] = score
            scored_place["recommendation_reasons"] = reasons
            scored_places.append(scored_place)

    scored_places.sort(
        key=lambda place: place["recommendation_score"],
        reverse=True,
    )

    return scored_places[:limit]