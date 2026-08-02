from __future__ import annotations

from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from ai.retrieval import search_places


def main() -> None:
    persist_directory = BACKEND_DIR / "chroma_db"

    query = input("Ask for a Zanzibar place: ").strip()

    results = search_places(
        query=query,
        persist_directory=persist_directory,
        limit=3,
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
            print(
                f"   Estimated cost: "
                f"{place.estimated_cost_tzs:,} TZS"
            )

        if place.website:
            print(f"   Website: {place.website}")
        else:
            print("   Website: unavailable")

        if place.distance is not None:
            print(f"   Vector distance: {place.distance:.4f}")

        print()

if __name__=="__main__":
    main()