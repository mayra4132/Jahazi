"""Interactive search against the local deterministic retrieval index."""

from __future__ import annotations

from pathlib import Path
import sys


API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

from app.ai.retrieval import search_places


INDEX_DIR = API_DIR / "local_index"
COLLECTION_NAME = "jahazi_places"


def main() -> None:
    query = input("Ask for a Zanzibar place: ").strip()

    results = search_places(
        query=query,
        persist_directory=INDEX_DIR,
        limit=3,
        collection_name=COLLECTION_NAME,
    )

    print()
    if not results:
        print("No matching places were found.")
        return

    for position, place in enumerate(results, start=1):
        print(f"{position}. {place.name}")
        print(f"   Category: {place.category}")
        print(f"   Location: {place.location}")
        print(f"   Budget: {place.budget_level}")
        print(f"   Interests: {', '.join(place.interests)}")
        if place.estimated_cost_tzs is None:
            print("   Estimated cost: unavailable")
        else:
            print(f"   Estimated cost: {place.estimated_cost_tzs:,} TZS")
        print(f"   Website: {place.website or 'unavailable'}")
        if place.distance is not None:
            print(f"   Vector distance: {place.distance:.4f}")
        print()


if __name__ == "__main__":
    main()
